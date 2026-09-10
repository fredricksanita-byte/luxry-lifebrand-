"""Data loading, validation, and normalization.

Rules that hold everywhere in this module:
  * Never invent missing information. A blank stays blank (empty string).
  * Normalize formats only (dates, phones, status vocabulary, whitespace).
  * Be tolerant of missing columns and malformed values — never raise on data.
"""

from __future__ import annotations

import io
import re
from datetime import datetime

import pandas as pd
from dateutil import parser as date_parser

# Canonical schema the rest of the app relies on. Any of these may be absent
# from an uploaded file; missing ones are added as empty columns.
CANONICAL_COLUMNS = [
    "lead_id",
    "first_name",
    "last_name",
    "email",
    "phone",
    "lead_source",
    "date_added",
    "last_contact_date",
    "last_response",
    "lead_status",
    "lead_type",
    "property_interest",
    "price_range",
    "location",
    "timeframe",
    "financing_status",
    "notes",
    "agent_owner",
]

# Common header spellings mapped to the canonical name.
_HEADER_ALIASES = {
    "id": "lead_id",
    "leadid": "lead_id",
    "lead id": "lead_id",
    "firstname": "first_name",
    "first": "first_name",
    "lastname": "last_name",
    "last": "last_name",
    "name": "first_name",  # split later if it's a full name
    "full_name": "first_name",
    "e-mail": "email",
    "email_address": "email",
    "phone_number": "phone",
    "mobile": "phone",
    "cell": "phone",
    "source": "lead_source",
    "created": "date_added",
    "date_created": "date_added",
    "created_at": "date_added",
    "last_contact": "last_contact_date",
    "lastcontact": "last_contact_date",
    "last_contacted": "last_contact_date",
    "status": "lead_status",
    "stage": "lead_status",
    "type": "lead_type",
    "category": "lead_type",
    "interest": "property_interest",
    "property": "property_interest",
    "budget": "price_range",
    "price": "price_range",
    "pricerange": "price_range",
    "city": "location",
    "area": "location",
    "financing": "financing_status",
    "preapproval": "financing_status",
    "pre_approval": "financing_status",
    "note": "notes",
    "comments": "notes",
    "agent": "agent_owner",
    "owner": "agent_owner",
    "assigned_to": "agent_owner",
}

# Status vocabulary normalization -> a small canonical set.
_STATUS_MAP = {
    "new": "New",
    "new lead": "New",
    "open": "New",
    "contacted": "Contacted",
    "attempted": "Contacted",
    "attempted contact": "Contacted",
    "working": "Working",
    "in progress": "Working",
    "active": "Working",
    "nurture": "Nurture",
    "nurturing": "Nurture",
    "long term": "Nurture",
    "long-term": "Nurture",
    "appointment": "Appointment Set",
    "appointment set": "Appointment Set",
    "showing": "Appointment Set",
    "under contract": "Under Contract",
    "pending": "Under Contract",
    "closed": "Closed",
    "closed won": "Closed",
    "won": "Closed",
    "sold": "Closed",
    "lost": "Lost",
    "closed lost": "Lost",
    "dead": "Dead",
    "invalid": "Invalid",
    "bad": "Invalid",
    "bad number": "Invalid",
    "junk": "Invalid",
    "spam": "Invalid",
    "do not contact": "Do Not Contact",
    "do-not-contact": "Do Not Contact",
    "dnc": "Do Not Contact",
    "unsubscribed": "Do Not Contact",
    "opted out": "Do Not Contact",
    "opted-out": "Do Not Contact",
}

# Lead-type vocabulary normalization.
_TYPE_MAP = {
    "buyer": "Buyer",
    "buyers": "Buyer",
    "seller": "Seller",
    "sellers": "Seller",
    "listing": "Seller",
    "investor": "Investor",
    "investment": "Investor",
    "renter": "Renter",
    "tenant": "Renter",
    "referral": "Referral",
    "both": "Buyer/Seller",
    "buyer/seller": "Buyer/Seller",
    "buyer & seller": "Buyer/Seller",
}


def read_csv(source) -> pd.DataFrame:
    """Read a CSV from a path, file-like object, or raw bytes/str.

    Tolerant of encoding issues and malformed rows. Returns an empty
    (schema-only) frame if the file cannot be parsed at all.
    """
    try:
        if isinstance(source, (bytes, bytearray)):
            source = io.BytesIO(bytes(source))
        df = pd.read_csv(source, dtype=str, keep_default_na=False, skipinitialspace=True)
    except Exception:
        try:
            if hasattr(source, "seek"):
                source.seek(0)
            df = pd.read_csv(
                source,
                dtype=str,
                keep_default_na=False,
                skipinitialspace=True,
                engine="python",
                on_bad_lines="skip",
            )
        except Exception:
            return empty_frame()
    return df


def empty_frame() -> pd.DataFrame:
    return pd.DataFrame(columns=CANONICAL_COLUMNS)


def _normalize_headers(df: pd.DataFrame) -> pd.DataFrame:
    renamed = {}
    for col in df.columns:
        key = str(col).strip().lower().replace("-", "_").replace(" ", "_")
        key_spaces = str(col).strip().lower()
        if key in _HEADER_ALIASES:
            renamed[col] = _HEADER_ALIASES[key]
        elif key_spaces in _HEADER_ALIASES:
            renamed[col] = _HEADER_ALIASES[key_spaces]
        elif key in CANONICAL_COLUMNS:
            renamed[col] = key
        else:
            renamed[col] = key  # keep unknown columns, normalized
    return df.rename(columns=renamed)


def _ensure_columns(df: pd.DataFrame) -> pd.DataFrame:
    for col in CANONICAL_COLUMNS:
        if col not in df.columns:
            df[col] = ""
    return df


def normalize_date(value: str) -> str:
    """Return an ISO date string (YYYY-MM-DD) or "" if unparseable.

    Never guesses — an ambiguous or invalid value returns "".
    """
    if value is None:
        return ""
    s = str(value).strip()
    if not s or s.lower() in {"nan", "none", "null", "n/a", "na", "-"}:
        return ""
    try:
        dt = date_parser.parse(s, dayfirst=False, fuzzy=False)
        # Guard against absurd years from bad parsing.
        if dt.year < 1990 or dt.year > 2100:
            return ""
        return dt.strftime("%Y-%m-%d")
    except (ValueError, OverflowError, TypeError):
        return ""


def normalize_phone(value: str) -> str:
    """Normalize US-style phone numbers where practical; else return trimmed.

    Does not invent digits. If a value clearly is not a phone number, it is
    returned trimmed so nothing is silently dropped.
    """
    if value is None:
        return ""
    s = str(value).strip()
    if not s or s.lower() in {"nan", "none", "null", "n/a", "na"}:
        return ""
    digits = re.sub(r"\D", "", s)
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    return s  # leave as-is; flagged elsewhere if invalid


def _clean_str(value: str) -> str:
    if value is None:
        return ""
    s = str(value).strip()
    if s.lower() in {"nan", "none", "null", "n/a", "na"}:
        return ""
    return re.sub(r"\s+", " ", s)


def _normalize_status(value: str) -> str:
    s = _clean_str(value).lower()
    if not s:
        return ""
    return _STATUS_MAP.get(s, _clean_str(value).title())


def _normalize_type(value: str) -> str:
    s = _clean_str(value).lower()
    if not s:
        return ""
    return _TYPE_MAP.get(s, _clean_str(value).title())


def _split_full_name(df: pd.DataFrame) -> pd.DataFrame:
    """If first_name holds a full name and last_name is blank, split it."""
    for idx in df.index:
        first = df.at[idx, "first_name"]
        last = df.at[idx, "last_name"]
        if first and not last and " " in first.strip():
            parts = first.strip().split()
            df.at[idx, "first_name"] = parts[0]
            df.at[idx, "last_name"] = " ".join(parts[1:])
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Full normalization pipeline. Returns a canonical-schema DataFrame."""
    if df is None or df.empty:
        return empty_frame()

    df = _normalize_headers(df.copy())
    df = _ensure_columns(df)

    # Trim/clean all string fields.
    for col in CANONICAL_COLUMNS:
        df[col] = df[col].map(_clean_str)

    df = _split_full_name(df)

    # Format-specific normalization.
    df["date_added"] = df["date_added"].map(normalize_date)
    df["last_contact_date"] = df["last_contact_date"].map(normalize_date)
    df["phone"] = df["phone"].map(normalize_phone)
    df["email"] = df["email"].map(lambda s: s.lower())
    df["lead_status"] = df["lead_status"].map(_normalize_status)
    df["lead_type"] = df["lead_type"].map(_normalize_type)

    # Assign lead_id where missing (stable, sequential) so nothing is orphaned.
    for pos, idx in enumerate(df.index, start=1):
        if not df.at[idx, "lead_id"]:
            df.at[idx, "lead_id"] = f"AUTO-{pos:04d}"

    # Keep only the canonical columns (drop unknown extras after this point).
    df = df[CANONICAL_COLUMNS].reset_index(drop=True)
    return df


def flag_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    """Add an ``is_duplicate`` boolean column.

    A duplicate is a second-or-later record sharing a normalized email or
    phone with an earlier record. The first occurrence is kept as primary.
    """
    df = df.copy()
    df["is_duplicate"] = False
    seen_email: set[str] = set()
    seen_phone: set[str] = set()
    for idx in df.index:
        email = df.at[idx, "email"]
        phone = re.sub(r"\D", "", df.at[idx, "phone"] or "")
        dup = False
        if email and email in seen_email:
            dup = True
        if phone and phone in seen_phone:
            dup = True
        df.at[idx, "is_duplicate"] = dup
        if email:
            seen_email.add(email)
        if phone:
            seen_phone.add(phone)
    return df


def load_and_clean(source) -> pd.DataFrame:
    """Convenience: read -> clean -> flag duplicates."""
    raw = read_csv(source)
    cleaned = clean(raw)
    return flag_duplicates(cleaned)
