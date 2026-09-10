"""Lead scoring: intent + opportunity, each with a plain-language explanation.

Two independent scores, both 1-10:

  * Intent      — how engaged / ready-to-act the lead appears (fact-based).
  * Opportunity — the estimated size/quality of the deal (an ESTIMATE, labeled).

Every scored lead carries an explanation built only from evidence found in the
record. No explanation ever references information that is not present.
"""

from __future__ import annotations

from datetime import date

import pandas as pd

from .parsing import days_between, estimate_timeframe_days, parse_price_high


# ---------------------------------------------------------------------------
# Signal detection — reads only what the record contains.
# ---------------------------------------------------------------------------
def detect_signals(row: pd.Series, cfg: dict, today: date) -> dict:
    """Return a dict of booleans/values describing evidence in the record."""
    win = cfg["windows"]
    notes = (row.get("notes") or "").lower()
    status = (row.get("lead_status") or "").lower()
    last_resp = (row.get("last_response") or "").lower()
    prop = (row.get("property_interest") or "").strip()
    tf = row.get("timeframe") or ""
    fin = (row.get("financing_status") or "").strip()

    days_since_contact = days_between(today, row.get("last_contact_date"))
    days_since_added = days_between(today, row.get("date_added"))

    # Recent inquiry: newly added, or notes/status indicate a fresh inquiry.
    recent_inquiry = (
        (days_since_added is not None and days_since_added <= win["recent_inquiry_days"])
        or any(w in notes for w in ["inquired", "inquiry", "requested info", "reached out", "new lead"])
        or status in {"new"}
        and (days_since_added is None or days_since_added <= win["recent_inquiry_days"])
    )

    # Recent response: the lead replied recently (positive/neutral response text
    # plus a recent contact date), or notes explicitly say they responded.
    responded_text = bool(last_resp) and last_resp not in {"no response", "none", "no reply", "unresponsive"}
    recent_response = (
        responded_text
        and days_since_contact is not None
        and days_since_contact <= win["recent_response_days"]
    ) or ("responded" in notes and days_since_contact is not None and days_since_contact <= win["recent_response_days"])

    requested_showing = any(
        w in notes or w in status
        for w in ["showing", "tour", "walk-through", "walkthrough", "appointment", "viewing", "open house visit"]
    )

    tf_days = estimate_timeframe_days(tf, today)
    if tf_days is None:
        tf_days = estimate_timeframe_days(notes, today)
    explicit_timeframe = tf_days is not None and tf_days <= win["mid_term_days"]

    financing_info = bool(fin) and fin.lower() not in {"unknown", "n/a", "none", "not started"}

    property_specific = bool(prop) and prop.lower() not in {"unknown", "n/a", "browsing", "general"}

    recent_engagement = (
        days_since_contact is not None and days_since_contact <= win["recent_engagement_days"]
    )

    no_response_30 = days_since_contact is not None and days_since_contact >= 30
    no_response_90 = days_since_contact is not None and days_since_contact >= 90

    sparse = sum(
        1
        for f in ["email", "phone", "lead_type", "property_interest", "price_range", "timeframe"]
        if (row.get(f) or "").strip()
    )
    old_incomplete = (
        days_since_added is not None
        and days_since_added >= win["stale_days"]
        and sparse <= 2
    )

    return {
        "recent_inquiry": bool(recent_inquiry),
        "recent_response": bool(recent_response),
        "requested_showing": bool(requested_showing),
        "explicit_timeframe": bool(explicit_timeframe),
        "financing_info": bool(financing_info),
        "property_specific": bool(property_specific),
        "recent_engagement": bool(recent_engagement),
        "no_response_30": bool(no_response_30),
        "no_response_90": bool(no_response_90),
        "old_incomplete": bool(old_incomplete),
        # raw values used downstream
        "days_since_contact": days_since_contact,
        "days_since_added": days_since_added,
        "timeframe_days": tf_days,
        "responded_text": responded_text,
        "fields_present": sparse,
    }


# ---------------------------------------------------------------------------
# Intent score
# ---------------------------------------------------------------------------
_INTENT_REASON = {
    "recent_inquiry": "inquired recently",
    "recent_response": "responded recently",
    "requested_showing": "requested a showing",
    "explicit_timeframe": "has a stated timeframe",
    "financing_info": "financing information on file",
    "property_specific": "interested in a specific property",
    "recent_engagement": "recent engagement",
}
_INTENT_NEGATIVE = {
    "no_response_30": "no contact for 30+ days",
    "no_response_90": "no contact for 90+ days",
    "old_incomplete": "old lead with limited information",
}


def score_intent(signals: dict, cfg: dict) -> tuple[int, str]:
    """Compute the 1-10 intent score and its explanation."""
    w = cfg["intent_weights"]
    score = w.get("base", 0)  # additive rubric; starts from configured base
    positives: list[str] = []
    negatives: list[str] = []

    # Avoid double-counting: 90+ days supersedes 30+ days.
    applied = dict(signals)
    if applied.get("no_response_90"):
        applied["no_response_30"] = False

    for key, reason in _INTENT_REASON.items():
        if applied.get(key):
            score += w.get(key, 0)
            positives.append(reason)
    for key, reason in _INTENT_NEGATIVE.items():
        if applied.get(key):
            score += w.get(key, 0)
            negatives.append(reason)

    score = max(1, min(10, int(round(score))))

    if positives and negatives:
        why = f"{', '.join(positives)}; offset by {', '.join(negatives)}"
    elif positives:
        why = ", ".join(positives)
    elif negatives:
        why = ", ".join(negatives)
    else:
        why = "limited engagement signals in the record"

    explanation = f"Intent {score}/10 because the lead {why}."
    return score, explanation


# ---------------------------------------------------------------------------
# Opportunity score (ESTIMATE)
# ---------------------------------------------------------------------------
def score_opportunity(row: pd.Series, signals: dict, cfg: dict) -> tuple[int, str, bool]:
    """Compute the 1-10 opportunity ESTIMATE and its explanation.

    Returns (score, explanation, has_price). When no price information is
    present, the value tier contributes nothing and the estimate is flagged.
    """
    opp = cfg["opportunity"]
    score = opp["base_score"]
    parts: list[str] = []

    lead_type = (row.get("lead_type") or "").lower()
    if "seller" in lead_type:
        score += opp["seller_bonus"]
        parts.append("seller opportunity")
    if "investor" in lead_type:
        score += opp["investor_bonus"]
        parts.append("investor")
    if lead_type == "buyer":
        score += opp["buyer_bonus"]

    price_high = parse_price_high(row.get("price_range"))
    has_price = price_high is not None
    if has_price:
        pts = 0
        for tier in opp["value_tiers"]:
            if price_high >= tier["min"]:
                pts = tier["points"]
                break
        score += pts
        if pts > 0:
            parts.append(f"price range up to ~${int(price_high):,}")

    tf_days = signals.get("timeframe_days")
    if tf_days is not None:
        if tf_days <= cfg["windows"]["near_term_days"]:
            score += opp["timeframe_soon_bonus"]
            parts.append("near-term timeframe")
        elif tf_days <= cfg["windows"]["mid_term_days"]:
            score += opp["timeframe_mid_bonus"]
            parts.append("mid-term timeframe")

    if signals.get("fields_present", 0) >= 5:
        score += opp["completeness_bonus"]
        parts.append("complete profile")

    score = max(1, min(10, int(round(score))))

    if parts:
        basis = ", ".join(parts)
    else:
        basis = "limited value indicators"
    note = "" if has_price else " (no price on file — value not factored)"
    explanation = f"Opportunity ~{score}/10 (estimate) based on {basis}{note}."
    return score, explanation, has_price


# ---------------------------------------------------------------------------
# Batch application
# ---------------------------------------------------------------------------
def score_dataframe(df: pd.DataFrame, cfg: dict, today: date | None = None) -> pd.DataFrame:
    """Add intent/opportunity scores, explanations, and signal columns."""
    today = today or date.today()
    df = df.copy()

    intent_scores, intent_expl = [], []
    opp_scores, opp_expl, opp_has_price = [], [], []
    days_contact, signal_store = [], []

    for _, row in df.iterrows():
        signals = detect_signals(row, cfg, today)
        i_score, i_exp = score_intent(signals, cfg)
        o_score, o_exp, has_price = score_opportunity(row, signals, cfg)

        intent_scores.append(i_score)
        intent_expl.append(i_exp)
        opp_scores.append(o_score)
        opp_expl.append(o_exp)
        opp_has_price.append(has_price)
        days_contact.append(signals.get("days_since_contact"))
        signal_store.append(signals)

    df["intent_score"] = intent_scores
    df["intent_explanation"] = intent_expl
    df["opportunity_score"] = opp_scores
    df["opportunity_explanation"] = opp_expl
    df["opportunity_has_price"] = opp_has_price
    df["days_since_contact"] = days_contact
    df["_signals"] = signal_store
    return df
