"""Priority classification, next-best-action, and follow-up dates.

Priority tiers (default logic, all configurable):
  A = immediate human follow-up   (intent >= 8)
  B = follow-up within 7 days     (intent 6-7)
  C = nurture                     (intent 3-5)
  D = low-value / invalid / duplicate / no-action  (intent <= 2)

D also captures records that should not be worked regardless of intent:
duplicates, do-not-contact/closed statuses, and records with no usable data.
"""

from __future__ import annotations

from datetime import date, timedelta

import pandas as pd


def _is_do_not_contact(row: pd.Series, cfg: dict) -> bool:
    status = (row.get("lead_status") or "").strip().lower()
    return status in {s.lower() for s in cfg["do_not_contact_statuses"]}


def _has_contact_method(row: pd.Series) -> bool:
    return bool((row.get("email") or "").strip()) or bool((row.get("phone") or "").strip())


def classify_priority(row: pd.Series, cfg: dict) -> str:
    """Return the priority letter A/B/C/D for one scored record."""
    th = cfg["priority_thresholds"]
    intent = int(row.get("intent_score") or 0)

    # Hard D conditions override intent.
    if row.get("is_duplicate"):
        return "D"
    if _is_do_not_contact(row, cfg):
        return "D"
    if not _has_contact_method(row):
        return "D"

    if intent >= th["A_min_intent"]:
        return "A"
    if intent >= th["B_min_intent"]:
        return "B"
    if intent >= th["C_min_intent"]:
        return "C"
    return "D"


def next_best_action(row: pd.Series, priority: str, cfg: dict) -> str:
    """Recommend exactly one primary action for a lead.

    Only A/B leads get an active outreach action; C = NURTURE, D = NO ACTION.
    Never recommends contact for do-not-contact / opted-out records.
    """
    if _is_do_not_contact(row, cfg) or row.get("is_duplicate"):
        return "NO ACTION"
    if priority == "D":
        return "NO ACTION"
    if priority == "C":
        return "NURTURE"

    signals = row.get("_signals") or {}
    has_phone = bool((row.get("phone") or "").strip())
    has_email = bool((row.get("email") or "").strip())
    lead_type = (row.get("lead_type") or "").lower()
    days_since = row.get("days_since_contact")
    opp = int(row.get("opportunity_score") or 0)

    # Fresh inquiry -> call if reachable by phone, else email.
    if signals.get("recent_inquiry"):
        return "CALL" if has_phone else "EMAIL"

    # They responded recently -> keep the thread going by text/call.
    if signals.get("recent_response"):
        return "TEXT" if has_phone else "EMAIL"

    if signals.get("requested_showing"):
        return "CALL" if has_phone else "EMAIL"

    # Dormant but high-value seller -> research before reaching out.
    dormant = days_since is not None and days_since >= cfg["windows"]["dormant_days"]
    if dormant and "seller" in lead_type and opp >= 7:
        return "RESEARCH"

    # Default active-outreach fallback.
    if has_phone:
        return "CALL"
    if has_email:
        return "EMAIL"
    return "RESEARCH"


def recommended_follow_up_date(priority: str, cfg: dict, today: date | None = None) -> str:
    """ISO date for when the follow-up should happen, based on priority."""
    today = today or date.today()
    fw = cfg["follow_up_windows"]
    days = {"A": fw["A_days"], "B": fw["B_days"], "C": fw["C_days"], "D": fw["D_days"]}.get(
        priority, fw["D_days"]
    )
    return (today + timedelta(days=days)).strftime("%Y-%m-%d")


def prioritize_dataframe(df: pd.DataFrame, cfg: dict, today: date | None = None) -> pd.DataFrame:
    """Add priority, next_best_action, and recommended_follow_up_date columns."""
    today = today or date.today()
    df = df.copy()

    priorities = df.apply(lambda r: classify_priority(r, cfg), axis=1)
    df["priority"] = priorities
    df["next_best_action"] = df.apply(
        lambda r: next_best_action(r, r["priority"], cfg), axis=1
    )
    df["recommended_follow_up_date"] = df["priority"].map(
        lambda p: recommended_follow_up_date(p, cfg, today)
    )
    return df


# Sort helper used by the follow-up queue and reports.
_PRIORITY_RANK = {"A": 0, "B": 1, "C": 2, "D": 3}


def priority_sort(df: pd.DataFrame) -> pd.DataFrame:
    """Sort by A first, then opportunity score desc, then intent score desc."""
    df = df.copy()
    df["_prank"] = df["priority"].map(_PRIORITY_RANK).fillna(9)
    df = df.sort_values(
        by=["_prank", "opportunity_score", "intent_score"],
        ascending=[True, False, False],
    ).drop(columns=["_prank"])
    return df.reset_index(drop=True)
