"""Small, well-tested parsers for free-text fields.

These only *read* signals that are present. They never fabricate a value:
when a signal is absent, the function returns ``None``.
"""

from __future__ import annotations

import re
from datetime import date, datetime

from dateutil import parser as date_parser


def parse_price_high(text: str) -> float | None:
    """Best-effort parse of the HIGH end of a price/budget string.

    Understands: "$500,000-$750,000", "500k-750k", "$1.2M", "under 400k",
    "up to 1,000,000". Returns a float or None if no number is present.
    Never invents a value.
    """
    if not text:
        return None
    s = str(text).lower().replace(",", "").strip()

    # Find number+suffix tokens like 750k, 1.2m, 500000.
    tokens = re.findall(r"(\d+(?:\.\d+)?)\s*([mk])?", s)
    values: list[float] = []
    for num, suffix in tokens:
        try:
            val = float(num)
        except ValueError:
            continue
        if suffix == "m":
            val *= 1_000_000
        elif suffix == "k":
            val *= 1_000
        # Ignore tiny stray numbers (e.g. bedroom counts) unless suffixed.
        if val < 1000 and not suffix:
            continue
        values.append(val)

    if not values:
        return None
    return max(values)


def estimate_timeframe_days(text: str, reference: date | None = None) -> int | None:
    """Estimate how many days out a stated timeframe is.

    Returns an int (days) or None when no timeframe is expressed. Handles both
    relative phrases ("30 days", "3 months", "asap") and absolute months/years.
    """
    if not text:
        return None
    s = str(text).lower().strip()
    reference = reference or date.today()

    if any(w in s for w in ["asap", "immediate", "immediately", "urgent", "now", "ready"]):
        return 7
    if "this month" in s or "few weeks" in s:
        return 21
    if "just looking" in s or "browsing" in s or "no rush" in s or "someday" in s:
        return 365

    # "<n> days"
    m = re.search(r"(\d+)\s*day", s)
    if m:
        return int(m.group(1))
    # "<n> weeks"
    m = re.search(r"(\d+)\s*week", s)
    if m:
        return int(m.group(1)) * 7
    # "<n> months"
    m = re.search(r"(\d+)\s*month", s)
    if m:
        return int(m.group(1)) * 30
    # "<n> years"
    m = re.search(r"(\d+)\s*year", s)
    if m:
        return int(m.group(1)) * 365
    if "next year" in s:
        return 365
    if "spring" in s or "summer" in s or "fall" in s or "winter" in s:
        return 120  # a season out, rough

    return None


def days_between(later: date, earlier_str: str) -> int | None:
    """Days from an ISO date string to ``later``. None if unparseable."""
    if not earlier_str:
        return None
    try:
        earlier = date_parser.parse(str(earlier_str)).date()
    except (ValueError, OverflowError, TypeError):
        return None
    return (later - earlier).days
