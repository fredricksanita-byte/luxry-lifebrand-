"""End-to-end pipeline orchestration.

    CSV -> validate/clean -> quality -> score -> prioritize -> messages

One call, ``run_pipeline``, takes a CSV source and returns a fully enriched
DataFrame plus the data-quality summary. The Streamlit app and the report
generator both build on this.
"""

from __future__ import annotations

from datetime import date

import pandas as pd

from . import cleaning, messaging, prioritization, quality, scoring
from .config import load_config
from .llm import get_client


def run_pipeline(source, config_path: str | None = None, today: date | None = None, use_llm: bool = False):
    """Run the full workflow.

    Returns a tuple ``(leads_df, quality_summary, cfg)``. Never raises on bad
    data — an unreadable or empty file yields an empty, schema-correct frame.
    """
    cfg = load_config(config_path)
    today = today or date.today()

    df = cleaning.load_and_clean(source)
    df = quality.add_quality_columns(df)

    if df.empty:
        return df, quality.summary(df), cfg

    df = scoring.score_dataframe(df, cfg, today=today)
    df = prioritization.prioritize_dataframe(df, cfg, today=today)

    llm = get_client() if use_llm else None
    df = messaging.add_messages(df, cfg, llm=llm)

    qsummary = quality.summary(df)
    return df, qsummary, cfg


def follow_up_queue(df: pd.DataFrame) -> pd.DataFrame:
    """A/B leads only, sorted for action (A first, then opportunity, intent)."""
    if df.empty:
        return df.copy()
    ab = df[df["priority"].isin(["A", "B"])].copy()
    return prioritization.priority_sort(ab)


def counts(df: pd.DataFrame) -> dict:
    """Dashboard headline counts."""
    if df.empty:
        return {k: 0 for k in ["total", "A", "B", "C", "D"]}
    vc = df["priority"].value_counts().to_dict()
    return {
        "total": len(df),
        "A": int(vc.get("A", 0)),
        "B": int(vc.get("B", 0)),
        "C": int(vc.get("C", 0)),
        "D": int(vc.get("D", 0)),
    }
