"""Data-quality checker.

Produces a summary of record health without mutating the data. Flags missing
fields and possibly-invalid records so an agent can trust what they see.
"""

from __future__ import annotations

import re

import pandas as pd

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _valid_email(s: str) -> bool:
    return bool(_EMAIL_RE.match(s or ""))


def _valid_phone(s: str) -> bool:
    digits = re.sub(r"\D", "", s or "")
    return len(digits) == 10


def record_issues(row: pd.Series) -> list[str]:
    """Return a list of human-readable quality issues for one record."""
    issues: list[str] = []
    if not row.get("first_name") and not row.get("last_name"):
        issues.append("no name")
    if not row.get("email"):
        issues.append("missing email")
    elif not _valid_email(row.get("email")):
        issues.append("invalid email")
    if not row.get("phone"):
        issues.append("missing phone")
    elif not _valid_phone(row.get("phone")):
        issues.append("possibly invalid phone")
    if not row.get("lead_status"):
        issues.append("missing status")
    if not row.get("last_contact_date"):
        issues.append("no last-contact date")
    if not row.get("email") and not row.get("phone"):
        issues.append("no usable contact method")
    if row.get("is_duplicate"):
        issues.append("duplicate")
    return issues


def add_quality_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Attach ``quality_issues`` (list) and ``quality_flag`` (str) columns."""
    df = df.copy()
    if df.empty:
        df["quality_issues"] = pd.Series(dtype="object")
        df["quality_flag"] = pd.Series(dtype="object")
        return df
    issues = df.apply(record_issues, axis=1)
    df["quality_issues"] = issues
    df["quality_flag"] = issues.map(lambda lst: "; ".join(lst) if lst else "ok")
    return df


def summary(df: pd.DataFrame) -> dict:
    """Return the data-quality summary dict used by the dashboard/report."""
    total = len(df)
    if total == 0:
        return {
            "total_records": 0,
            "duplicates": 0,
            "missing_phone": 0,
            "missing_email": 0,
            "missing_status": 0,
            "missing_last_contact": 0,
            "invalid_records": 0,
            "no_contact_method": 0,
        }

    def _blank(col):
        return int((df[col].fillna("") == "").sum()) if col in df else total

    invalid = 0
    for _, row in df.iterrows():
        iss = record_issues(row)
        if any(x in iss for x in ("invalid email", "possibly invalid phone", "no name", "no usable contact method")):
            invalid += 1

    dupes = int(df["is_duplicate"].sum()) if "is_duplicate" in df else 0
    no_contact = int(
        ((df.get("email", "").fillna("") == "") & (df.get("phone", "").fillna("") == "")).sum()
    )

    return {
        "total_records": total,
        "duplicates": dupes,
        "missing_phone": _blank("phone"),
        "missing_email": _blank("email"),
        "missing_status": _blank("lead_status"),
        "missing_last_contact": _blank("last_contact_date"),
        "invalid_records": invalid,
        "no_contact_method": no_contact,
    }
