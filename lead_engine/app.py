"""Real Estate Lead Follow-Up Engine — Streamlit interface.

Run with:  streamlit run app.py

A professional real-estate operations tool: upload a CRM CSV, get cleaned,
scored, prioritized leads with recommended actions, a reactivation list, a
follow-up queue, and an exportable client report. Works fully offline with
rule-based scoring; no API key required.
"""

from __future__ import annotations

import os
from datetime import date

import pandas as pd
import streamlit as st

from src import pipeline, report as report_mod
from src.reactivation import build_reactivation

APP_DIR = os.path.dirname(os.path.abspath(__file__))
SAMPLE_PATH = os.path.join(APP_DIR, "sample_leads.csv")

st.set_page_config(page_title="Lead Follow-Up Engine", page_icon="🏠", layout="wide")

# --- Light, professional styling (restrained) ------------------------------
st.markdown(
    """
    <style>
      .stApp { background-color: #fbfbfa; }
      .metric-row { margin-bottom: 0.5rem; }
      h1, h2, h3 { color: #1f2a37; }
    </style>
    """,
    unsafe_allow_html=True,
)


# --- Data loading (cached per uploaded content) ----------------------------
@st.cache_data(show_spinner=False)
def _process(source_bytes: bytes, key: str):
    df, qsummary, cfg = pipeline.run_pipeline(source_bytes)
    return df, qsummary, cfg


def _load_from_upload(uploaded) -> None:
    content = uploaded.read()
    df, qsummary, cfg = _process(content, key=uploaded.name)
    st.session_state["df"] = df
    st.session_state["qsummary"] = qsummary
    st.session_state["cfg"] = cfg
    st.session_state["source_name"] = uploaded.name


def _load_demo() -> None:
    if not os.path.exists(SAMPLE_PATH):
        st.error("sample_leads.csv not found next to app.py.")
        return
    with open(SAMPLE_PATH, "rb") as fh:
        content = fh.read()
    df, qsummary, cfg = _process(content, key="DEMO")
    st.session_state["df"] = df
    st.session_state["qsummary"] = qsummary
    st.session_state["cfg"] = cfg
    st.session_state["source_name"] = "sample_leads.csv (DEMO DATA)"


# --- Sidebar ---------------------------------------------------------------
st.sidebar.title("Lead Follow-Up Engine")
st.sidebar.caption("Real estate lead prioritization")

uploaded = st.sidebar.file_uploader("Upload CRM CSV", type=["csv"])
if uploaded is not None:
    _load_from_upload(uploaded)

if st.sidebar.button("Load demo data (50 sample leads)"):
    _load_demo()

st.sidebar.divider()
view = st.sidebar.radio(
    "View",
    [
        "Overview",
        "All Leads",
        "Priority Leads",
        "Reactivation",
        "Follow-Up Queue",
        "Data Quality",
        "Client Report",
    ],
)

if "source_name" in st.session_state:
    st.sidebar.divider()
    st.sidebar.caption(f"Loaded: {st.session_state['source_name']}")


# --- Empty state -----------------------------------------------------------
if "df" not in st.session_state:
    st.title("Real Estate Lead Follow-Up Engine")
    st.write(
        "Upload a CRM export (CSV) to prioritize your leads, get recommended "
        "next actions, surface reactivation opportunities, and generate a "
        "client-ready report."
    )
    st.info("No file yet. Use the sidebar to upload a CSV or load the demo data.")
    st.stop()

df: pd.DataFrame = st.session_state["df"]
qsummary: dict = st.session_state["qsummary"]
cfg: dict = st.session_state["cfg"]

if df.empty:
    st.warning("The file was read but contained no usable records. Check the CSV and try again.")
    st.stop()

counts = pipeline.counts(df)
react = build_reactivation(df, cfg)
fq = pipeline.follow_up_queue(df)


def _full_name(row) -> str:
    name = f"{row.get('first_name','')} {row.get('last_name','')}".strip()
    return name if name else str(row.get("lead_id", ""))


df = df.copy()
df["lead"] = df.apply(_full_name, axis=1)


# --- Views -----------------------------------------------------------------
if view == "Overview":
    st.title("Overview")
    today = date.today()
    followups_today = fq[fq["recommended_follow_up_date"] == today.strftime("%Y-%m-%d")]

    r1 = st.columns(4)
    r1[0].metric("Total Leads", counts["total"])
    r1[1].metric("A — Immediate", counts["A"])
    r1[2].metric("B — This Week", counts["B"])
    r1[3].metric("C — Nurture", counts["C"])

    r2 = st.columns(4)
    r2[0].metric("D — Low / No Action", counts["D"])
    r2[1].metric("Reactivation Opportunities", len(react))
    r2[2].metric("Needs Follow-Up Today", len(followups_today))
    r2[3].metric("Data Quality Issues", qsummary.get("invalid_records", 0) + qsummary.get("duplicates", 0))

    r3 = st.columns(2)
    r3[0].metric("Average Intent Score", f"{round(df['intent_score'].mean(),1)}/10")
    r3[1].metric("Average Opportunity Score (est.)", f"{round(df['opportunity_score'].mean(),1)}/10")

    st.divider()
    left, right = st.columns(2)
    with left:
        st.subheader("Priority Distribution")
        pdist = df["priority"].value_counts().reindex(["A", "B", "C", "D"]).fillna(0).astype(int)
        st.bar_chart(pdist)
    with right:
        st.subheader("Lead Types")
        types = df["lead_type"].replace("", "Unknown").value_counts()
        st.bar_chart(types)

elif view == "All Leads":
    st.title("All Leads")
    st.caption(f"{len(df)} records. Opportunity score is an estimate.")
    cols = [
        "lead", "lead_type", "lead_status", "priority", "intent_score",
        "opportunity_score", "next_best_action", "last_contact_date",
        "recommended_follow_up_date", "quality_flag",
    ]
    f1, f2 = st.columns(2)
    pfilter = f1.multiselect("Priority", ["A", "B", "C", "D"], default=["A", "B", "C", "D"])
    tfilter = f2.multiselect(
        "Lead type", sorted([t for t in df["lead_type"].unique() if t]), default=[]
    )
    show = df[df["priority"].isin(pfilter)]
    if tfilter:
        show = show[show["lead_type"].isin(tfilter)]
    st.dataframe(show[cols], use_container_width=True, hide_index=True)

elif view == "Priority Leads":
    st.title("Priority Leads")
    st.caption("A = immediate, B = within 7 days. Sorted A first, then opportunity, then intent.")
    ab = pipeline.follow_up_queue(df.assign(lead=df["lead"]))
    ab["lead"] = ab.apply(_full_name, axis=1)
    for _, row in ab.iterrows():
        with st.container(border=True):
            top = st.columns([3, 1, 1, 1])
            top[0].markdown(f"**{row['lead']}**  ·  {row.get('lead_type','') or '—'}")
            top[1].markdown(f"Priority **{row['priority']}**")
            top[2].markdown(f"Intent **{row['intent_score']}/10**")
            top[3].markdown(f"Opp **{row['opportunity_score']}/10**")
            st.markdown(f"**Next action: {row['next_best_action']}** · follow up by {row['recommended_follow_up_date']}")
            st.caption(row["intent_explanation"])
            st.caption(row["opportunity_explanation"])
            with st.expander("Suggested message"):
                st.write(row["draft_message"])

elif view == "Reactivation":
    st.title("Reactivation Opportunities")
    st.caption("Dormant leads that previously showed real interest and are still reachable.")
    if react.empty:
        st.info("No dormant leads currently qualify for reactivation.")
    else:
        react = react.copy()
        react["lead"] = react.apply(_full_name, axis=1)
        for _, row in react.iterrows():
            with st.container(border=True):
                top = st.columns([3, 1, 1])
                top[0].markdown(f"**{row['lead']}**  ·  {row.get('lead_type','') or '—'}")
                top[1].markdown(f"Intent **{row['intent_score']}/10**")
                top[2].markdown(f"Opp **{row['opportunity_score']}/10**")
                st.markdown(f"Last contact: {row.get('last_contact_date','') or 'unknown'}  ·  **{row['next_best_action']}**")
                st.caption(f"Previous interest: {row['prior_interest']}")
                st.caption(f"Why reactivate: {row['reactivation_reason']}")
                with st.expander("Draft message"):
                    st.write(row["draft_message"])

elif view == "Follow-Up Queue":
    st.title("Follow-Up Queue")
    st.caption("A/B leads, sorted A first, then opportunity score, then intent score.")
    if fq.empty:
        st.info("No A/B leads to work right now.")
    else:
        q = fq.copy()
        q["lead"] = q.apply(_full_name, axis=1)
        q["reason"] = q["intent_explanation"].str.replace(
            r"Intent \d+/10 because the lead ", "", regex=True
        ).str.rstrip(".")
        display = q[[
            "priority", "lead", "lead_type", "intent_score", "opportunity_score",
            "reason", "next_best_action", "last_contact_date",
            "recommended_follow_up_date", "draft_message",
        ]].rename(columns={
            "priority": "Priority", "lead": "Lead", "lead_type": "Lead Type",
            "intent_score": "Intent", "opportunity_score": "Opportunity",
            "reason": "Reason", "next_best_action": "Next Best Action",
            "last_contact_date": "Last Contact",
            "recommended_follow_up_date": "Follow-Up Date", "draft_message": "AI Message",
        })
        st.dataframe(display, use_container_width=True, hide_index=True)
        st.download_button(
            "Download queue (CSV)",
            display.to_csv(index=False).encode("utf-8"),
            file_name="follow_up_queue.csv",
            mime="text/csv",
        )

elif view == "Data Quality":
    st.title("Data Quality")
    st.caption("Record health. Missing data is flagged, never invented.")
    m = st.columns(4)
    m[0].metric("Total Records", qsummary["total_records"])
    m[1].metric("Duplicates", qsummary["duplicates"])
    m[2].metric("Missing Phone", qsummary["missing_phone"])
    m[3].metric("Missing Email", qsummary["missing_email"])
    m2 = st.columns(4)
    m2[0].metric("Missing Status", qsummary["missing_status"])
    m2[1].metric("Missing Last Contact", qsummary["missing_last_contact"])
    m2[2].metric("No Contact Method", qsummary["no_contact_method"])
    m2[3].metric("Possibly Invalid", qsummary["invalid_records"])
    st.divider()
    st.subheader("Records with issues")
    flagged = df[df["quality_flag"] != "ok"]
    if flagged.empty:
        st.success("No data-quality issues found.")
    else:
        st.dataframe(
            flagged[["lead", "email", "phone", "lead_status", "last_contact_date", "quality_flag"]],
            use_container_width=True, hide_index=True,
        )

elif view == "Client Report":
    st.title("Client Report")
    st.caption("Real Estate Lead Opportunity Report — exportable.")
    report_md = report_mod.build_report(df, qsummary, cfg)
    st.download_button(
        "Download report (Markdown)",
        report_md.encode("utf-8"),
        file_name="lead_opportunity_report.md",
        mime="text/markdown",
    )
    st.divider()
    st.markdown(report_md)
