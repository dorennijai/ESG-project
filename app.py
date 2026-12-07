import json
from datetime import datetime

import pandas as pd
import streamlit as st

from agents.orchestrator_agent import run_esg_workflow
from engines.evidence_register import get_all_evidence, initialize_database
from engines.ghg_results_store import get_ghg_results, initialize_ghg_database


MAX_UPLOAD_MB = 20
ALLOWED_TYPES = {"pdf", "xlsx", "docx"}


st.set_page_config(
    page_title="ESG Sustainability Intelligence",
    page_icon="🌱",
    layout="wide",
)

initialize_database()
initialize_ghg_database()

if "workflow_result" not in st.session_state:
    st.session_state.workflow_result = None


def _format_status(status):
    status_text = str(status)
    if status_text.startswith("Success") or status_text == "Completed":
        return f":green-badge[{status_text}]"
    if status_text.startswith("Failed"):
        return f":red-badge[{status_text}]"
    if status_text.startswith("Skipped"):
        return f":gray-badge[{status_text}]"
    if status_text.startswith("Running"):
        return f":blue-badge[{status_text}]"
    return f":orange-badge[{status_text}]"


def _to_dataframe(records, columns=None):
    if not records:
        return pd.DataFrame(columns=columns or [])
    return pd.DataFrame(records)


st.sidebar.title("Project Settings")
company = st.sidebar.text_input("Company name", value="Demo Company")
reporting_year = st.sidebar.selectbox(
    "Reporting year",
    ["2026", "2025", "2024", "2023"],
)
country = st.sidebar.selectbox("Country", ["India"])
include_ai = st.sidebar.toggle("Use configured AI extraction", value=True)
include_calculations = st.sidebar.toggle("Run GHG calculations", value=True)
include_questionnaire = st.sidebar.toggle("Run questionnaire mapping", value=True)
save_results = st.sidebar.toggle("Persist workflow results", value=True)

with st.sidebar.expander("Optional external research"):
    research_question = st.text_input(
        "Research question",
        placeholder="Public ESG disclosure context",
    )
    urls_text = st.text_area(
        "Public URLs",
        placeholder="https://example.org/report.pdf",
        height=100,
    )

st.title("ESG Sustainability Intelligence")
st.caption(
    "Evidence-based document review, BRSR mapping, GHG calculations and reporting"
)

st.subheader("Document management")
uploaded_files = st.file_uploader(
    "Upload ESG documents",
    type=["pdf", "xlsx", "docx"],
    accept_multiple_files=True,
)

invalid_files = []
valid_files = []
if uploaded_files:
    for uploaded_file in uploaded_files:
        extension = uploaded_file.name.rsplit(".", 1)[-1].lower()
        size_mb = uploaded_file.size / (1024 * 1024)
        if extension not in ALLOWED_TYPES:
            invalid_files.append(
                f"{uploaded_file.name}: unsupported file type"
            )
        elif size_mb > MAX_UPLOAD_MB:
            invalid_files.append(
                f"{uploaded_file.name}: exceeds {MAX_UPLOAD_MB} MB"
            )
        else:
            valid_files.append(uploaded_file)

if invalid_files:
    st.error("\n".join(invalid_files), title="Upload validation failed")

if valid_files:
    st.dataframe(
        pd.DataFrame(
            [
                {
                    "Document": item.name,
                    "Type": item.name.rsplit(".", 1)[-1].upper(),
                    "Size KB": round(item.size / 1024, 1),
                }
                for item in valid_files
            ]
        ),
        hide_index=True,
        alt="Uploaded ESG documents and file sizes",
        width="stretch",
    )

workflow_disabled = not valid_files
run_workflow = st.button(
    "Run ESG intelligence workflow",
    icon=":material/play_arrow:",
    type="primary",
    width="stretch",
    disabled=workflow_disabled,
)

if workflow_disabled:
    st.info("Upload at least one valid PDF, XLSX or DOCX document to continue.")

if run_workflow:
    urls = [
        line.strip()
        for line in urls_text.splitlines()
        if line.strip()
    ]
    with st.spinner("Running the ESG intelligence workflow..."):
        try:
            result = run_esg_workflow(
                company=company,
                reporting_year=reporting_year,
                files=valid_files,
                research_question=research_question,
                urls=urls,
                include_ai=include_ai,
                include_calculations=include_calculations,
                include_questionnaire=include_questionnaire,
                save_results=save_results,
                country=country,
            )
            st.session_state.workflow_result = result
        except Exception as error:
            st.session_state.workflow_result = None
            st.error(f"The workflow could not start: {error}")

result = st.session_state.workflow_result

if result:
    outputs = result.get("outputs") or {}
    summary = result.get("summary") or {}

    st.divider()
    st.subheader("Dashboard")
    st.write(
        f"**Company:** {result.get('company')}  "
        f"**Reporting year:** {result.get('reporting_year')}"
    )
    with st.container(horizontal=True):
        st.metric("Documents", summary.get("documents", 0), border=True)
        st.metric("Pages / sections", summary.get("pages", 0), border=True)
        st.metric("Metrics identified", summary.get("structured_metrics", 0), border=True)
        st.metric("Verified metrics", summary.get("verified", 0), border=True)
        st.metric(
            "BRSR coverage",
            (
                f"{round((summary.get('compliance_coverage') or 0) * 100, 1)}%"
                if summary.get("compliance_coverage") is not None
                else "N/A"
            ),
            border=True,
        )

    st.write(
        "Workflow status:",
        _format_status(result.get("workflow_status")),
    )

    tabs = st.tabs(
        [
            "Workflow",
            "Documents",
            "ESG metrics",
            "BRSR mapping",
            "Evidence",
            "GHG",
            "Compliance",
            "Reports",
        ]
    )

    with tabs[0]:
        task_rows = [
            {
                "Agent": task["agent"],
                "Task": task["task_id"],
                "Status": task["status"],
                "Duration (seconds)": task["duration_seconds"],
                "Error": task["error"] or "",
            }
            for task in result.get("tasks") or []
        ]
        st.dataframe(
            _to_dataframe(task_rows),
            hide_index=True,
            alt="Workflow task status and execution details",
            width="stretch",
        )
        st.download_button(
            "Download workflow summary",
            data=json.dumps(result, default=str, indent=2).encode("utf-8"),
            file_name=f"{company.replace(' ', '_')}_{reporting_year}_workflow.json",
            mime="application/json",
        )

    with tabs[1]:
        st.dataframe(
            _to_dataframe(outputs.get("documents")),
            hide_index=True,
            alt="Document extraction summaries",
            width="stretch",
        )
        pages = outputs.get("pages") or []
        st.metric("Extracted pages or sections", len(pages), border=True)
        for page in pages:
            with st.expander(
                f"{page.get('filename')} - {page.get('page')}",
            ):
                text = page.get("text") or ""
                st.text_area(
                    "Extracted text",
                    value=text,
                    height=180,
                    key=f"extracted_{page.get('filename')}_{page.get('page')}",
                    disabled=True,
                )
        if pages:
            extracted_df = _to_dataframe(pages)
            st.download_button(
                "Download extracted content",
                data=extracted_df.to_csv(index=False).encode("utf-8"),
                file_name=f"{company.replace(' ', '_')}_{reporting_year}_extracted.csv",
                mime="text/csv",
            )

    with tabs[2]:
        metrics = outputs.get("structured_metrics") or []
        st.dataframe(
            _to_dataframe(
                metrics,
                [
                    "indicator",
                    "value",
                    "unit",
                    "reporting_period",
                    "filename",
                    "page",
                    "evidence",
                    "status",
                ],
            ),
            hide_index=True,
            alt="Structured ESG metrics with source evidence",
            width="stretch",
        )
        if metrics:
            st.download_button(
                "Download structured ESG metrics",
                data=_to_dataframe(metrics).to_csv(index=False).encode("utf-8"),
                file_name=f"{company.replace(' ', '_')}_{reporting_year}_metrics.csv",
                mime="text/csv",
            )

    with tabs[3]:
        brsr = outputs.get("brsr") or []
        st.dataframe(
            _to_dataframe(brsr),
            hide_index=True,
            alt="BRSR mapping results",
            width="stretch",
        )
        if outputs.get("mapping_limitation"):
            st.info(outputs["mapping_limitation"])

    with tabs[4]:
        verification = outputs.get("verification") or {}
        st.dataframe(
            _to_dataframe(verification.get("results")),
            hide_index=True,
            alt="Evidence verification results",
            width="stretch",
        )
        passages = outputs.get("passages") or []
        st.subheader("Retrieved passages")
        st.dataframe(
            _to_dataframe(passages),
            hide_index=True,
            alt="Retrieved evidence passages",
            width="stretch",
        )
        conflicts = (outputs.get("conflicts") or {}).get("conflicts") or []
        if conflicts:
            st.warning(
                f"{len(conflicts)} conflicting ESG records require human review.",
                title="Evidence conflict review",
            )

    with tabs[5]:
        ghg = outputs.get("ghg") or {}
        assessment = ghg.get("assessment") or {}
        records = assessment.get("calculation_results") or []
        st.write(
            "**Calculation status:**",
            _format_status(assessment.get("status", "Not calculated")),
        )
        st.dataframe(
            _to_dataframe(records),
            hide_index=True,
            alt="GHG calculation records",
            width="stretch",
        )
        if ghg.get("factor_notice"):
            st.warning(ghg["factor_notice"])

    with tabs[6]:
        compliance = outputs.get("compliance") or []
        st.dataframe(
            _to_dataframe(compliance),
            hide_index=True,
            alt="Period-aware BRSR compliance coverage",
            width="stretch",
        )
        st.caption(
            "Evidence coverage is preliminary and does not constitute a legal compliance opinion."
        )

    with tabs[7]:
        report = (outputs.get("report") or {}).get("pdf_bytes")
        if report:
            st.download_button(
                "Download ESG PDF report",
                data=report,
                file_name=f"{company.replace(' ', '_')}_{reporting_year}_ESG_Report.pdf",
                mime="application/pdf",
            )
        evidence_rows = get_all_evidence()
        st.download_button(
            "Download evidence register",
            data=_to_dataframe(evidence_rows).to_csv(index=False).encode("utf-8"),
            file_name="evidence_register.csv",
            mime="text/csv",
        )

else:
    st.divider()
    st.subheader("Saved assessment history")
    history = get_ghg_results()
    if history:
        st.dataframe(
            _to_dataframe(history),
            hide_index=True,
            alt="Previously saved GHG assessment history",
            width="stretch",
        )
    else:
        st.caption("No GHG calculations have been saved yet.")
