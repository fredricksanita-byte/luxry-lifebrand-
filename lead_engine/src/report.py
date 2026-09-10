"""Client-ready report generator.

Produces the "Real Estate Lead Opportunity Report" as Markdown (easy to export,
print, or paste into an email). Five sections:

  1. Executive Summary
  2. Top Opportunities
  3. Reactivation Opportunities
  4. Follow-Up Plan (practical 7-day)
  5. CRM / Data Quality
"""

from __future__ import annotations

from datetime import date

import pandas as pd

from . import pipeline
from .prioritization import priority_sort
from .reactivation import build_reactivation


def _full_name(row: pd.Series) -> str:
    name = f"{row.get('first_name', '')} {row.get('last_name', '')}".strip()
    return name if name else str(row.get("lead_id", "Unknown"))


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    def esc(v):
        return str(v).replace("|", "\\|").replace("\n", " ").strip()

    out = ["| " + " | ".join(headers) + " |"]
    out.append("| " + " | ".join(["---"] * len(headers)) + " |")
    for r in rows:
        out.append("| " + " | ".join(esc(c) for c in r) + " |")
    return "\n".join(out)


def build_report(df: pd.DataFrame, qsummary: dict, cfg: dict, today: date | None = None) -> str:
    today = today or date.today()
    lines: list[str] = []
    lines.append("# Real Estate Lead Opportunity Report")
    lines.append(f"_Generated {today.strftime('%B %d, %Y')}_")
    lines.append("")

    c = pipeline.counts(df)
    react = build_reactivation(df, cfg)
    fq = pipeline.follow_up_queue(df)

    # --- Section 1: Executive Summary -------------------------------------
    lines.append("## 1. Executive Summary")
    lines.append("")
    priority_ops = c["A"] + c["B"]
    avg_intent = round(df["intent_score"].mean(), 1) if not df.empty else 0
    avg_opp = round(df["opportunity_score"].mean(), 1) if not df.empty else 0
    lines.append(f"- **Total leads analyzed:** {c['total']}")
    lines.append(f"- **Priority opportunities (A + B):** {priority_ops}  "
                 f"(A: {c['A']}, B: {c['B']})")
    lines.append(f"- **Reactivation opportunities:** {len(react)}")
    lines.append(f"- **Average intent score:** {avg_intent}/10")
    lines.append(f"- **Average opportunity score (estimate):** {avg_opp}/10")
    lines.append("")
    dq_bits = []
    if qsummary.get("duplicates"):
        dq_bits.append(f"{qsummary['duplicates']} duplicate(s)")
    if qsummary.get("missing_phone"):
        dq_bits.append(f"{qsummary['missing_phone']} missing phone")
    if qsummary.get("missing_email"):
        dq_bits.append(f"{qsummary['missing_email']} missing email")
    if qsummary.get("missing_last_contact"):
        dq_bits.append(f"{qsummary['missing_last_contact']} missing last-contact date")
    if qsummary.get("invalid_records"):
        dq_bits.append(f"{qsummary['invalid_records']} possibly invalid")
    lines.append("**Major data-quality issues:** " + (", ".join(dq_bits) if dq_bits else "none material"))
    lines.append("")
    lines.append("**Recommended immediate actions:**")
    a_leads = priority_sort(df[df["priority"] == "A"]) if not df.empty else df
    if len(a_leads) == 0:
        lines.append("- No A-priority leads today. Focus on the B queue and reactivation list below.")
    else:
        for _, row in a_leads.head(5).iterrows():
            lines.append(f"- **{row['next_best_action']}** {_full_name(row)} — {row['intent_explanation']}")
    lines.append("")

    # --- Section 2: Top Opportunities -------------------------------------
    n_top = cfg["report"]["top_opportunities"]
    lines.append(f"## 2. Top Opportunities (up to {n_top})")
    lines.append("")
    top = priority_sort(df).head(n_top) if not df.empty else df
    if top.empty:
        lines.append("_No leads to display._")
    else:
        rows = []
        for _, r in top.iterrows():
            rows.append([
                _full_name(r),
                r.get("lead_type", "") or "—",
                f"{r['intent_score']}/10",
                f"{r['opportunity_score']}/10*",
                r["intent_explanation"].replace("Intent " + str(r["intent_score"]) + "/10 because the lead ", "").rstrip("."),
                r["next_best_action"],
                r.get("draft_message", ""),
            ])
        lines.append(_md_table(
            ["Lead", "Type", "Intent", "Opp*", "Reason", "Next Action", "Follow-Up Message"],
            rows,
        ))
        lines.append("")
        lines.append("_*Opportunity score is an estimate._")
    lines.append("")

    # --- Section 3: Reactivation Opportunities ----------------------------
    n_react = cfg["report"]["reactivation_count"]
    lines.append(f"## 3. Reactivation Opportunities (up to {n_react})")
    lines.append("")
    if react.empty:
        lines.append("_No dormant leads currently qualify for reactivation._")
    else:
        rows = []
        for _, r in react.head(n_react).iterrows():
            rows.append([
                _full_name(r),
                r.get("lead_type", "") or "—",
                r.get("last_contact_date", "") or "unknown",
                f"{r['intent_score']}/10",
                f"{r['opportunity_score']}/10*",
                r["reactivation_reason"],
                r["next_best_action"],
            ])
        lines.append(_md_table(
            ["Lead", "Type", "Last Contact", "Intent", "Opp*", "Why Reactivate", "Action"],
            rows,
        ))
        lines.append("")
        lines.append("_*Opportunity score is an estimate._")
    lines.append("")

    # --- Section 4: Follow-Up Plan ----------------------------------------
    lines.append("## 4. Follow-Up Plan — Next 7 Days")
    lines.append("")
    if fq.empty:
        lines.append("_No A/B leads in the follow-up queue._")
    else:
        a_today = fq[fq["priority"] == "A"]
        b_week = fq[fq["priority"] == "B"]
        lines.append(f"**Today (A — {len(a_today)}):** immediate human follow-up.")
        for _, r in a_today.head(10).iterrows():
            lines.append(f"- {r['next_best_action']} {_full_name(r)} ({r.get('lead_type','')}) — due {r['recommended_follow_up_date']}")
        lines.append("")
        lines.append(f"**This week (B — {len(b_week)}):** follow up within 7 days.")
        for _, r in b_week.head(15).iterrows():
            lines.append(f"- {r['next_best_action']} {_full_name(r)} ({r.get('lead_type','')}) — due {r['recommended_follow_up_date']}")
        lines.append("")
        lines.append(f"**Nurture (C):** {pipeline.counts(df)['C']} leads on long-term drip.")
    lines.append("")

    # --- Section 5: CRM / Data Quality ------------------------------------
    lines.append("## 5. CRM / Data Quality")
    lines.append("")
    lines.append(f"- Total records: {qsummary.get('total_records', 0)}")
    lines.append(f"- Duplicates: {qsummary.get('duplicates', 0)}")
    lines.append(f"- Missing phone: {qsummary.get('missing_phone', 0)}")
    lines.append(f"- Missing email: {qsummary.get('missing_email', 0)}")
    lines.append(f"- Missing status: {qsummary.get('missing_status', 0)}")
    lines.append(f"- Missing last-contact date: {qsummary.get('missing_last_contact', 0)}")
    lines.append(f"- No usable contact method: {qsummary.get('no_contact_method', 0)}")
    lines.append(f"- Possibly invalid records: {qsummary.get('invalid_records', 0)}")
    lines.append("")
    lines.append("**Suggested cleanup:** de-duplicate flagged records, backfill missing "
                 "phone/email where possible, and confirm status on stale leads before working them.")
    lines.append("")
    lines.append("---")
    lines.append("_Scores are decision aids, not guarantees. Opportunity scores are estimates. "
                 "This report contains confidential lead data — handle accordingly._")
    return "\n".join(lines)
