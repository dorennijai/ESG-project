import json

import pandas as pd
import streamlit as st

from engines.dashboard_data import get_dashboard_context
from engines.audit_store import get_generated_reports, get_workflow_runs
import os


company = st.session_state.company
year = st.session_state.reporting_year
context = get_dashboard_context(company, year)
result = st.session_state.workflow_result
if result is None:
    persisted_runs = get_workflow_runs(company, year)
    persisted_reports = get_generated_reports(company, year)
else:
    persisted_reports = []
    persisted_runs = []

cols = st.columns(2)
with cols[0]:
    with st.container(border=True):
        st.subheader("PDF report")
        report = (
            result.get("outputs", {}).get("report", {}).get("pdf_bytes")
            if result else None
        )
        if report is None and persisted_reports:
            report_path = persisted_reports[0].get("file_path")
            if report_path and os.path.isfile(report_path):
                with open(report_path, "rb") as handle:
                    report = handle.read()
        if report:
            st.download_button(
                "Download ESG PDF report",
                data=report,
                file_name=f"{company}_{year}_ESG_Report.pdf",
                mime="application/pdf",
                width="stretch",
            )
        else:
            st.caption("Generate a workflow report first.")

with cols[1]:
    with st.container(border=True):
        st.subheader("Structured evidence")
        st.download_button(
            "Download evidence register",
            data=pd.DataFrame(context["evidence"]).to_csv(index=False).encode("utf-8"),
            file_name=f"{company}_{year}_evidence_register.csv",
            mime="text/csv",
            width="stretch",
        )

st.divider()
st.subheader("Structured metrics")
metrics = (
    result.get("outputs", {}).get("structured_metrics")
    if result else context["evidence"]
) or []
if metrics:
    df = pd.DataFrame(metrics)
    st.dataframe(
        df,
        hide_index=True,
        alt="Structured ESG metrics export",
        width="stretch",
    )
    st.download_button(
        "Download structured ESG metrics",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name=f"{company}_{year}_structured_metrics.csv",
        mime="text/csv",
    )

if result:
    st.subheader("Workflow execution summary")
    st.download_button(
        "Download workflow summary",
        data=json.dumps(result, default=str, indent=2).encode("utf-8"),
        file_name=f"{company}_{year}_workflow.json",
        mime="application/json",
    )
