"""Follow-up message generator.

Produces short, natural, non-pushy real-estate follow-ups. Rule-based by
default; if an LLM client is supplied (see ``llm.py``) it is used instead, but
the same guarantees hold either way:

  * Use only facts present in the record.
  * Never fabricate property details or claim knowledge the agent lacks.
  * No fake urgency, no pressure, no generic AI filler.
  * Always end with a natural, low-friction call to action.
"""

from __future__ import annotations

import pandas as pd

# Message variants supported.
VARIANTS = [
    "buyer",
    "seller",
    "past_lead",
    "dormant",
    "recent_inquiry",
    "open_house",
    "property_inquiry",
]


def choose_variant(row: pd.Series, cfg: dict) -> str:
    """Pick the most appropriate message variant from the record."""
    signals = row.get("_signals") or {}
    lead_type = (row.get("lead_type") or "").lower()
    source = (row.get("lead_source") or "").lower()
    prop = (row.get("property_interest") or "").strip()
    days_since = row.get("days_since_contact")
    dormant_days = cfg["windows"]["dormant_days"]

    if "open house" in source or "open-house" in source or "openhouse" in source:
        return "open_house"
    if signals.get("recent_inquiry"):
        return "recent_inquiry"
    if days_since is not None and days_since >= dormant_days:
        return "dormant"
    if prop and "seller" not in lead_type:
        return "property_inquiry"
    if "seller" in lead_type:
        return "seller"
    if "buyer" in lead_type:
        return "buyer"
    return "past_lead"


def _first_name(row: pd.Series) -> str:
    fn = (row.get("first_name") or "").strip()
    return fn if fn else "there"


def _location_clause(row: pd.Series) -> str:
    loc = (row.get("location") or "").strip()
    return f" in {loc}" if loc else ""


def _property_clause(row: pd.Series) -> str:
    prop = (row.get("property_interest") or "").strip()
    if prop and prop.lower() not in {"unknown", "general", "browsing"}:
        return prop
    return ""


def _rule_based(row: pd.Series, variant: str, cfg: dict) -> str:
    """Deterministic, fact-safe templates. Missing facts are simply omitted."""
    name = _first_name(row)
    loc = _location_clause(row)
    prop = _property_clause(row)

    if variant == "recent_inquiry":
        if prop:
            return (
                f"Hi {name}, thanks for reaching out about {prop}. "
                f"Happy to answer any questions or set up a time to see it — "
                f"what works best for you?"
            )
        return (
            f"Hi {name}, thanks for reaching out. I'd be glad to help with your "
            f"search{loc}. What are you hoping to find, and what's your timing?"
        )

    if variant == "open_house":
        if prop:
            return (
                f"Hi {name}, great meeting you at the open house for {prop}. "
                f"What did you think of it? Happy to pull together a few similar "
                f"options if it's helpful."
            )
        return (
            f"Hi {name}, great meeting you at the open house. If you'd like, I can "
            f"send over a few similar listings{loc}. Want me to put something together?"
        )

    if variant == "seller":
        return (
            f"Hi {name}, checking in about your plans to sell{loc}. If it's useful, "
            f"I can put together a current value estimate for your home — no "
            f"obligation. Would that be helpful?"
        )

    if variant == "buyer":
        if prop:
            return (
                f"Hi {name}, still keeping an eye out on {prop} for you. Are you "
                f"still looking, or has your timing shifted? Happy to adjust the search."
            )
        return (
            f"Hi {name}, checking in on your home search{loc}. Are you still looking, "
            f"or has your timing changed? I can update what I'm sending you either way."
        )

    if variant == "property_inquiry":
        if prop:
            return (
                f"Hi {name}, following up on {prop}. Would you like more details or "
                f"to arrange a time to see it? Happy to help however's easiest."
            )
        return (
            f"Hi {name}, following up on the property you asked about. Want more "
            f"details, or should I send a few comparable options?"
        )

    if variant == "dormant":
        return (
            f"Hi {name}, it's been a little while since we last spoke about your "
            f"move{loc}. Are you still thinking about it, or has the timing changed? "
            f"No rush — just wanted to check in."
        )

    # past_lead / default
    return (
        f"Hi {name}, just checking in since we last connected. Is buying or selling "
        f"still on your radar? Happy to help whenever the timing's right."
    )


def generate_message(row: pd.Series, cfg: dict, variant: str | None = None, llm=None) -> str:
    """Return a follow-up message for a lead.

    If ``llm`` is provided and enabled, it generates the copy from the same
    fact set; otherwise the rule-based template is used. Both paths are safe to
    ship with no API key.
    """
    variant = variant or choose_variant(row, cfg)

    if llm is not None and getattr(llm, "enabled", False):
        try:
            facts = _extract_facts(row)
            text = llm.write_follow_up(variant=variant, facts=facts)
            if text and text.strip():
                return text.strip()
        except Exception:
            pass  # fall back to rule-based on any error

    return _rule_based(row, variant, cfg)


def _extract_facts(row: pd.Series) -> dict:
    """Only the facts present in the record — passed to an LLM if configured."""
    keys = [
        "first_name",
        "lead_type",
        "property_interest",
        "location",
        "timeframe",
        "financing_status",
        "lead_source",
        "last_contact_date",
    ]
    return {k: (row.get(k) or "").strip() for k in keys if (row.get(k) or "").strip()}


def add_messages(df: pd.DataFrame, cfg: dict, llm=None) -> pd.DataFrame:
    """Attach a ``draft_message`` column and the chosen ``message_variant``."""
    df = df.copy()
    variants = df.apply(lambda r: choose_variant(r, cfg), axis=1)
    df["message_variant"] = variants
    df["draft_message"] = df.apply(
        lambda r: generate_message(r, cfg, variant=r["message_variant"], llm=llm), axis=1
    )
    return df
