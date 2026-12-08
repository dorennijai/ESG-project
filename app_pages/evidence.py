import pandas as pd
import streamlit as st

from engines.dashboard_data import get_dashboard_context


company = st.session_state.company
year = st.session_state.reporting_year
context = get_dashboard_context(company, year)
result = st.session_state.workflow_result

metrics = (
    result.get("outputs", {}).get("structured_metrics")
    if result else context["evidence"]
) or []

if not metrics:
    st.info("No evidence records are available for the selected company and reporting year.")
else:
    st.dataframe(
        pd.DataFrame(metrics),
        hide_index=True,
        alt="Extracted ESG evidence with source references",
        width="stretch",
    )

verification = (
    result.get("outputs", {}).get("verification")
    if result else None
)
if verification:
    st.subheader("Verification results")
    st.dataframe(
        pd.DataFrame(verification.get("results") or []),
        hide_index=True,
        alt="Evidence verification status",
        width="stretch",
    )

    review_count = sum(
        1 for item in verification.get("results") or []
        if item.get("verification_status") != "Verified"
    )
    st.metric("Human-review items", review_count, border=True)

passages = (
    result.get("outputs", {}).get("passages")
    if result else []
) or []
if passages:
    st.subheader("Retrieved evidence passages")
    st.dataframe(
        pd.DataFrame(passages),
        hide_index=True,
        alt="Retrieved source passages",
        width="stretch",
    )
