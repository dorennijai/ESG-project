import pandas as pd
import streamlit as st

from engines.dashboard_data import get_dashboard_context, ghg_trend_dataframe
from engines.emission_factor_registry import get_all_emission_factors


company = st.session_state.company
year = st.session_state.reporting_year
context = get_dashboard_context(company, year)

scope1 = context["scope_totals"].get("Scope 1", 0.0)
scope2 = context["scope_totals"].get("Scope 2", 0.0)

with st.container(horizontal=True):
    st.metric("Scope 1 tonnes CO2e", round(scope1, 3), border=True)
    st.metric("Scope 2 tonnes CO2e", round(scope2, 3), border=True)
    st.metric("Total tonnes", round(scope1 + scope2, 3), border=True)

trend = ghg_trend_dataframe(context["ghg"])
with st.container(border=True):
    st.subheader("Historical emissions")
    if len(trend):
        st.bar_chart(
            trend,
            x="Reporting year",
            y=["Scope 1", "Scope 2"],
            alt="Historical Scope 1 and Scope 2 tonnes",
            height=300,
        )
    else:
        st.caption("No persisted GHG records are available.")

tabs = st.tabs(["Activity records", "Emission factors", "Methodology"])
with tabs[0]:
    if context["ghg"]:
        st.dataframe(
            pd.DataFrame(context["ghg"]),
            hide_index=True,
            alt="Persisted GHG activity and calculation records",
            width="stretch",
        )
    else:
        st.caption("No persisted activity records for this company and reporting year.")

with tabs[1]:
    st.dataframe(
        pd.DataFrame(get_all_emission_factors()),
        hide_index=True,
        alt="Registered demonstration emission factors",
        width="stretch",
    )
    st.warning(
        "Bundled factors are demonstrations and are not official reporting factors.",
        title="Factor limitation",
    )

with tabs[2]:
    st.markdown(
        """
        - Activity values are converted to the factor's supported unit.
        - Reported emissions remain separate from calculated emissions.
        - Demonstration factors are visibly labelled and require human review.
        - Scope 3 coverage is incomplete until category activity data and reviewed factors are supplied.
        """
    )
