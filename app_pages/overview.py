import pandas as pd
import streamlit as st

from engines.dashboard_data import get_dashboard_context, ghg_trend_dataframe
from engines.audit_store import get_compliance_history


company = st.session_state.company
year = st.session_state.reporting_year
context = get_dashboard_context(company, year)

result = st.session_state.workflow_result
if result:
    summary = result.get("summary") or {}
    metrics_extracted = summary.get("structured_metrics", len(context["evidence"]))
    evidence_verified = summary.get("verified", context["verified_evidence"])
    documents_processed = summary.get("documents", context["documents"])
    coverage = summary.get("compliance_coverage")
    coverage_label = "N/A" if coverage is None else f"{coverage * 100:.1f}%"
else:
    metrics_extracted = len(context["evidence"])
    evidence_verified = context["verified_evidence"]
    documents_processed = context["documents"]
    persisted_compliance = get_compliance_history(company, year)
    if persisted_compliance:
        located = sum(
            str(row.get("status", "")).startswith("Evidence Located")
            for row in persisted_compliance
        )
        coverage_label = f"{located / len(persisted_compliance) * 100:.1f}%"
    else:
        coverage_label = "No workflow run"

evidence_verified = min(
    max(int(evidence_verified or 0), 0),
    int(metrics_extracted or 0),
)

with st.container(horizontal=True):
    st.metric("Documents processed", documents_processed, border=True)
    st.metric("ESG metrics extracted", metrics_extracted, border=True)
    st.metric("Evidence verified", evidence_verified, border=True)
    st.metric("Scope 1 tonnes", round(context["scope_totals"].get("Scope 1", 0), 3), border=True)
    st.metric("Scope 2 tonnes", round(context["scope_totals"].get("Scope 2", 0), 3), border=True)

col1, col2 = st.columns(2)
with col1:
    with st.container(border=True):
        st.subheader("BRSR evidence coverage")
        st.metric("Latest workflow coverage", coverage_label)
        if result:
            compliance = result.get("outputs", {}).get("compliance") or []
            if compliance:
                statuses = pd.Series(
                    [str(row["status"]) for row in compliance],
                )
                located = sum(status.startswith("Evidence Located") for status in statuses)
                partial = sum(status.startswith("Partial") for status in statuses)
                missing = sum(
                    status.startswith("No Evidence")
                    or status.startswith("Reporting Period")
                    for status in statuses
                )
                count_cols = st.columns(3)
                count_cols[0].metric("Evidence located", located)
                count_cols[1].metric("Partial", partial)
                count_cols[2].metric("Missing/review", missing)
            else:
                st.caption("No compliance requirement results are available.")
        else:
            st.caption("Run an ESG workflow to create current coverage results.")

with col2:
    with st.container(border=True):
        st.subheader("Emissions trend")
        trend = ghg_trend_dataframe(context["ghg"])
        if len(trend):
            st.bar_chart(
                trend,
                x="Reporting year",
                y=["Scope 1", "Scope 2"],
                alt="Historical Scope 1 and Scope 2 emissions in tonnes",
                height=260,
            )
        else:
            st.caption("No persisted GHG calculations are available.")

with st.container(border=True):
    st.subheader("Recent workflow activity")
    workflows = context["workflows"]
    if workflows:
        st.dataframe(
            pd.DataFrame(workflows)[[
                "id", "status", "started_at", "ended_at", "duration_seconds", "task_count"
            ]],
            hide_index=True,
            alt="Recent persisted workflow runs",
            width="stretch",
        )
    else:
        st.caption("No workflow runs have been persisted.")
