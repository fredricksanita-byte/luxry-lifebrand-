# Real Estate Lead Follow-Up Engine — V1

Turn a real estate CRM CSV export into a prioritized, action-ready lead list:
cleaned data, intent and opportunity scores, A/B/C/D priorities, recommended
next actions, personalized follow-up drafts, a reactivation list for dormant
leads, a dashboard, and an exportable client report.

Built to run locally. No database. No API key required — scoring and messaging
are rule-based out of the box, with a clean seam to add an LLM later.

---

## What it does

```
CSV upload → validate → clean → score → prioritize → next action → report
```

- **Cleaned lead database** — normalized dates, phones, statuses, lead types;
  duplicate detection; missing columns handled gracefully.
- **Intent score (1–10)** — how engaged / ready a lead is, from evidence in the record.
- **Opportunity score (1–10)** — an *estimate* of deal size/quality (clearly labeled).
- **Priority** — A (now), B (7 days), C (nurture), D (low/invalid/duplicate/no-action).
- **Next best action** — one primary action per A/B lead: CALL / TEXT / EMAIL /
  RESEARCH / NURTURE / NO ACTION.
- **Explanations** — every score has a plain-language reason built only from
  facts in the record.
- **Reactivation view** — dormant leads with prior interest, ranked, with a draft message.
- **Follow-up messages** — short, natural, non-pushy, fact-only drafts by lead type.
- **Dashboard + client report** — professional, exportable.

---

## Quick start

```bash
cd lead_engine
pip install -r requirements.txt
streamlit run app.py
```

The app opens in your browser. Click **Load demo data (50 sample leads)** in the
sidebar to see it working immediately, or upload your own CRM CSV.

Run the tests (no framework needed):

```bash
python -m tests.test_pipeline
```

---

## Uploading a CRM CSV

Use the **Upload CRM CSV** control in the sidebar. Supported columns (any subset
— missing ones are handled):

```
lead_id, first_name, last_name, email, phone, lead_source, date_added,
last_contact_date, last_response, lead_status, lead_type, property_interest,
price_range, location, timeframe, financing_status, notes, agent_owner
```

Common header spellings (e.g. `Budget` → `price_range`, `Stage` → `lead_status`,
`Mobile` → `phone`) are auto-mapped. A single `Name` column is split into first/last.
**Missing information is never invented** — blanks stay blank and are flagged in
the Data Quality view.

---

## How scoring works

**Intent (1–10)** starts from a configurable base and adds/subtracts evidence:

| Signal | Points |
|---|---|
| Recent inquiry | +2 |
| Recent response | +2 |
| Requested showing | +3 |
| Explicit timeframe | +2 |
| Financing / pre-approval on file | +1 |
| Property-specific interest | +2 |
| Recent engagement | +1 |
| No contact 30+ days | −1 |
| No contact 90+ days | −2 |
| Old / incomplete lead | −1 |

Capped 1–10. The 90-day penalty supersedes the 30-day one (no double-counting).

**Opportunity (1–10, estimate)** builds from lead type (seller/investor bonus),
parsed price range, timeframe, and record completeness. If no price is present,
value is not factored and the estimate is labeled accordingly. **Never invents a price.**

**Priority** (default, all configurable): A ≥ 8, B 6–7, C 3–5, D ≤ 2. Duplicates,
do-not-contact/closed statuses, and records with no usable contact method are
forced to D / NO ACTION regardless of score.

All weights, thresholds, and windows live in **`config.yaml`** — no values are
hard-coded in the app. Edit that file and re-run; no code changes needed.

---

## Views

1. **Overview** — headline metrics and simple charts.
2. **All Leads** — full table with priority/type filters.
3. **Priority Leads** — A/B leads as cards with explanations and a draft message.
4. **Reactivation** — ranked dormant leads worth re-engaging.
5. **Follow-Up Queue** — the working table (A first, then opportunity, then intent), CSV export.
6. **Data Quality** — record health and flagged issues.
7. **Client Report** — the exportable *Real Estate Lead Opportunity Report* (Markdown).

---

## Project layout

```
lead_engine/
├── app.py                 # Streamlit interface (7 views)
├── config.yaml            # scoring weights, thresholds, windows, report sizing
├── sample_leads.csv       # 52 fictional DEMO leads (lead_id prefixed DEMO-)
├── requirements.txt
├── README.md
├── src/
│   ├── config.py          # config loader (safe defaults if file missing)
│   ├── cleaning.py        # read, normalize, de-duplicate
│   ├── parsing.py         # price / timeframe / date parsers (never invent)
│   ├── quality.py         # data-quality checker + summary
│   ├── scoring.py         # intent + opportunity scores + explanations
│   ├── prioritization.py  # A/B/C/D + next best action + follow-up dates
│   ├── messaging.py       # rule-based follow-up drafts (LLM-ready)
│   ├── reactivation.py    # dormant-lead view + ranking
│   ├── report.py          # client report generator (Markdown)
│   ├── pipeline.py        # end-to-end orchestration
│   ├── llm.py             # optional LLM seam (disabled by default)
│   └── connectors.py      # future CRM connectors (interfaces only)
└── tests/
    └── test_pipeline.py   # smoke + edge-case tests
```

---

## AI / LLM (optional, off by default)

V1 is fully rule-based and sends **no data anywhere**. `src/llm.py` defines a
clean seam: set `LEAD_ENGINE_LLM_PROVIDER` and `LEAD_ENGINE_LLM_API_KEY` and
implement `write_follow_up` to enable LLM-written messages. Until then, and on
any error, the app falls back to the rule-based templates. When wired, only the
facts already in a record are passed — never the full lead export.

---

## Privacy

Uploaded CRM data is treated as confidential: processed in memory, not logged as
full records, and never sent to an external service unless you explicitly
configure an LLM integration. `sample_leads.csv` contains only fictional data.

---

## Known limitations (V1)

- Rule-based scoring; no ML model or LLM copy yet.
- Signal detection reads structured fields + simple keyword cues in notes — it is
  not full NLP.
- Opportunity score is a rough estimate, most reliable when a price range is present.
- Duplicate detection matches on normalized email/phone only.
- No persistence — each session starts from the uploaded file.
- Single-user, single-file workflow (by design for V1).

## Recommended V2 improvements

- Wire the LLM seam for scored explanations and message copy.
- Live CRM connectors (Follow Up Boss, HubSpot, Salesforce, Google Sheets) —
  interfaces are stubbed in `src/connectors.py`.
- Editable scoring weights in the UI, saved presets per agent/team.
- Persistence + change tracking (which leads were worked, outcomes).
- Two-way sync: write next actions and follow-up dates back to the CRM.
- Configurable message tone and agent signature.

---

_Scores are decision aids, not guarantees. Opportunity scores are estimates._
