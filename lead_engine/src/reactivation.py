"""Reactivation (dormant lead) view.

Finds leads worth re-engaging: gone quiet, previously showed real interest,
still reachable, and not closed / lost / invalid / do-not-contact. Ranks them
by a reactivation score that balances prior interest, opportunity, and how
recoverable the timing is.
"""

from __future__ import annotations

import pandas as pd

from .prioritization import _has_contact_method, _is_do_not_contact


def _prior_interest(row: pd.Series) -> str:
    """Describe the previously-demonstrated interest, facts only."""
    bits = []
    prop = (row.get("property_interest") or "").strip()
    if prop and prop.lower() not in {"unknown", "general", "browsing"}:
        bits.append(prop)
    tf = (row.get("timeframe") or "").strip()
    if tf:
        bits.append(f"timeframe: {tf}")
    fin = (row.get("financing_status") or "").strip()
    if fin and fin.lower() not in {"unknown", "n/a", "none"}:
        bits.append(f"financing: {fin}")
    src = (row.get("lead_source") or "").strip()
    if src and not bits:
        bits.append(f"source: {src}")
    return "; ".join(bits) if bits else "prior contact on record"


def is_reactivation_candidate(row: pd.Series, cfg: dict) -> bool:
    """True if the lead qualifies for the reactivation list."""
    if row.get("is_duplicate"):
        return False
    if _is_do_not_contact(row, cfg):
        return False
    if not _has_contact_method(row):
        return False

    days_since = row.get("days_since_contact")
    if days_since is None or pd.isna(days_since) or days_since < cfg["windows"]["dormant_days"]:
        return False

    # Must have shown *meaningful* prior interest.
    signals = row.get("_signals") or {}
    had_interest = (
        signals.get("property_specific")
        or signals.get("explicit_timeframe")
        or signals.get("financing_info")
        or int(row.get("opportunity_score") or 0) >= 6
        or (row.get("timeframe") or "").strip() != ""
    )
    return bool(had_interest)


def reactivation_score(row: pd.Series, cfg: dict) -> float:
    """Rank score for reactivation. Higher = better opportunity to recover."""
    opp = int(row.get("opportunity_score") or 0)
    intent = int(row.get("intent_score") or 0)
    days_since = row.get("days_since_contact")
    if days_since is None or pd.isna(days_since):
        days_since = cfg["windows"]["dormant_days"]

    # Weight opportunity heavily; give partial credit for residual intent;
    # slightly favor leads that are dormant but not ancient (more recoverable).
    recency_factor = max(0.0, 1.0 - (days_since - cfg["windows"]["dormant_days"]) / 365.0)
    return round(opp * 2.0 + intent * 0.5 + recency_factor * 2.0, 2)


def reactivation_reason(row: pd.Series) -> str:
    """Why this dormant lead is worth reactivating — facts only."""
    reasons = []
    signals = row.get("_signals") or {}
    if int(row.get("opportunity_score") or 0) >= 7:
        reasons.append("high estimated value")
    if signals.get("property_specific"):
        reasons.append("had a specific property in mind")
    if signals.get("explicit_timeframe"):
        reasons.append("previously gave a timeframe")
    if signals.get("financing_info"):
        reasons.append("financing was in progress")
    days_since = row.get("days_since_contact")
    if days_since is not None and not pd.isna(days_since):
        reasons.append(f"quiet for {int(days_since)} days")
    return "; ".join(reasons) if reasons else "prior interest, now gone quiet"


def build_reactivation(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Return the ranked reactivation table (a filtered, sorted view)."""
    if df.empty:
        return df.copy()
    mask = df.apply(lambda r: is_reactivation_candidate(r, cfg), axis=1)
    view = df[mask].copy()
    if view.empty:
        return view
    view["reactivation_score"] = view.apply(lambda r: reactivation_score(r, cfg), axis=1)
    view["reactivation_reason"] = view.apply(reactivation_reason, axis=1)
    view["prior_interest"] = view.apply(_prior_interest, axis=1)
    view = view.sort_values(by="reactivation_score", ascending=False).reset_index(drop=True)
    return view
