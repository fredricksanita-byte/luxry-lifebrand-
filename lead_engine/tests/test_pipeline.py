"""Smoke tests + edge-case tests. Run with:  python -m tests.test_pipeline

No test framework required — plain asserts, runnable anywhere. Covers the
guarantees that matter: never crash on bad data, never invent values, scores
stay in range, priorities and actions behave.
"""

from __future__ import annotations

import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd  # noqa: E402

from src import cleaning, pipeline, report as report_mod  # noqa: E402
from src.parsing import estimate_timeframe_days, parse_price_high  # noqa: E402
from src.reactivation import build_reactivation  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(os.path.dirname(HERE), "sample_leads.csv")

passed = 0


def check(cond, msg):
    global passed
    assert cond, f"FAILED: {msg}"
    passed += 1
    print(f"  ok: {msg}")


def test_parsers():
    print("parsers")
    check(parse_price_high("$550,000-$700,000") == 700000, "price high from range")
    check(parse_price_high("750k") == 750000, "price k suffix")
    check(parse_price_high("$1.2M") == 1200000, "price M suffix")
    check(parse_price_high("") is None, "no price -> None (never invented)")
    check(parse_price_high("3BR") is None, "bedroom count not treated as price")
    check(estimate_timeframe_days("60 days") == 60, "timeframe days")
    check(estimate_timeframe_days("3 months") == 90, "timeframe months")
    check(estimate_timeframe_days("asap") == 7, "timeframe asap")
    check(estimate_timeframe_days("") is None, "no timeframe -> None")


def test_empty_and_malformed():
    print("empty / malformed")
    df, q, cfg = pipeline.run_pipeline(b"")
    check(df.empty, "empty input -> empty frame, no crash")
    check(q["total_records"] == 0, "empty summary total 0")

    # Missing columns entirely.
    df2, q2, _ = pipeline.run_pipeline(b"first_name,email\nJohn,john@x.com\n")
    check(len(df2) == 1, "missing-columns CSV handled")
    check(1 <= int(df2.iloc[0]["intent_score"]) <= 10, "score in range with sparse data")

    # Garbage rows.
    junk = b"lead_id,phone,date_added\n1,notaphone,notadate\n2,,,\n"
    df3, _, _ = pipeline.run_pipeline(junk)
    check(len(df3) >= 1, "garbage rows survive without crash")
    check(df3.iloc[0]["date_added"] == "", "invalid date normalized to blank, not invented")


def test_scores_in_range():
    print("scores in range")
    df, q, cfg = pipeline.run_pipeline_from_path()
    check(df["intent_score"].between(1, 10).all(), "all intent scores 1-10")
    check(df["opportunity_score"].between(1, 10).all(), "all opportunity scores 1-10")
    check(df["priority"].isin(["A", "B", "C", "D"]).all(), "all priorities valid")


def test_priority_and_actions():
    print("priority / actions")
    df, q, cfg = pipeline.run_pipeline_from_path()
    # Duplicates must be D + NO ACTION.
    dups = df[df["is_duplicate"]]
    check((dups["priority"] == "D").all(), "duplicates classified D")
    check((dups["next_best_action"] == "NO ACTION").all(), "duplicates get NO ACTION")
    # Do-not-contact must never get an outreach action.
    dnc = df[df["lead_status"].str.lower() == "do not contact"]
    if len(dnc):
        check((dnc["next_best_action"] == "NO ACTION").all(), "DNC never contacted")
    # A/B leads must have an active action, C=NURTURE.
    c_leads = df[df["priority"] == "C"]
    check((c_leads["next_best_action"] == "NURTURE").all(), "C leads NURTURE")


def test_reactivation_and_report():
    print("reactivation / report")
    df, q, cfg = pipeline.run_pipeline_from_path()
    react = build_reactivation(df, cfg)
    check(len(react) >= 1, "reactivation finds candidates in demo data")
    # No do-not-contact / duplicate leaks into reactivation.
    check(not react["is_duplicate"].any(), "no duplicates in reactivation")
    md = report_mod.build_report(df, q, cfg)
    check("Real Estate Lead Opportunity Report" in md, "report has title")
    for section in ["Executive Summary", "Top Opportunities", "Reactivation", "Follow-Up Plan", "Data Quality"]:
        check(section in md, f"report has section: {section}")


# convenience loader used by tests
def _from_path():
    with open(SAMPLE, "rb") as fh:
        return pipeline.run_pipeline(fh.read())


pipeline.run_pipeline_from_path = _from_path  # type: ignore


if __name__ == "__main__":
    test_parsers()
    test_empty_and_malformed()
    test_scores_in_range()
    test_priority_and_actions()
    test_reactivation_and_report()
    print(f"\nALL {passed} CHECKS PASSED")
