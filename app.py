import os

import streamlit as st

from engines.evidence_register import initialize_database
from engines.ghg_results_store import initialize_ghg_database


st.set_page_config(
    page_title="ESG Sustainability Intelligence",
    page_icon="🌱",
    layout="wide",
    initial_sidebar_state="expanded",
)

try:
    auth_configured = bool(st.secrets["auth"])
except Exception:
    auth_configured = False

auth_required = os.getenv("ESG_REQUIRE_AUTH", "").strip().lower() in {"1", "true", "yes"}
if auth_required and not auth_configured:
    st.error("Sign-in configuration is required before this app can be used.", title="Sign-in unavailable")
    st.stop()

if auth_configured and not st.user.is_logged_in:
    st.title("ESG Sustainability Intelligence")
    st.info("Authentication is required to access ESG documents.", title="Sign in required")
    st.login()
    st.stop()

initialize_database()
initialize_ghg_database()

if "workflow_result" not in st.session_state:
    st.session_state.workflow_result = None
if "_selected_company" not in st.session_state:
    st.session_state._selected_company = None
if "_selected_reporting_year" not in st.session_state:
    st.session_state._selected_reporting_year = None

allowed_companies = [
    item.strip()
    for item in os.getenv("ESG_ALLOWED_COMPANIES", "").split(",")
    if item.strip()
]

with st.sidebar:
    st.markdown("**ESG Intelligence**")
    st.caption("Sustainability analytics")
    if allowed_companies:
        company = st.selectbox("Company", allowed_companies)
    else:
        company = st.text_input("Company", value="Demo Company")
    reporting_year = st.selectbox(
        "Reporting year",
        ["2026", "2025", "2024", "2023"],
    )
    if (
        st.session_state._selected_company != company
        or st.session_state._selected_reporting_year != reporting_year
    ):
        st.session_state.workflow_result = None
        st.session_state._selected_company = company
        st.session_state._selected_reporting_year = reporting_year
    st.session_state.company = company
    st.session_state.reporting_year = reporting_year

    if auth_configured:
        st.divider()
        st.caption(str(getattr(st.user, "email", "Authenticated user")))
        st.logout("Sign out")

pages = {
    "Workspace": [
        st.Page("app_pages/overview.py", title="Overview", icon=":material/dashboard:", url_path="overview",
                help="Executive ESG metrics, recent workflows and actual database trends."),
        st.Page("app_pages/document_intelligence.py", title="Document Intelligence", icon=":material/upload_file:",
                url_path="documents", help="Upload and extract PDF, Excel and Word ESG evidence."),
        st.Page("app_pages/agent_workflow.py", title="AI Agent Workflow", icon=":material/account_tree:",
                url_path="workflow", help="Plan, execute and inspect the 12 logical ESG agents."),
    ],
    "Intelligence": [
        st.Page("app_pages/compliance.py", title="BRSR Compliance", icon=":material/fact_check:",
                url_path="brsr", help="Principle-wise evidence coverage and reporting-period review."),
        st.Page("app_pages/carbon.py", title="Carbon Intelligence", icon=":material/analytics:",
                url_path="carbon", help="Scope 1 and Scope 2 activity data, factors and totals."),
        st.Page("app_pages/evidence.py", title="Evidence and Verification", icon=":material/verified:",
                url_path="evidence", help="Source passages, verification results and conflicts."),
    ],
    "Outputs": [
        st.Page("app_pages/reports.py", title="Reports and Exports", icon=":material/description:",
                url_path="reports", help="PDF reports, structured metrics and evidence exports."),
        st.Page("app_pages/settings.py", title="Settings", icon=":material/settings:",
                url_path="settings", help="Reporting, calculation, AI and database preferences."),
    ],
}

page = st.navigation(pages, position="sidebar")
st.header(page.title, divider=False)
st.caption(page.help)
page.run()
