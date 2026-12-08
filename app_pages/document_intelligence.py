import json

import pandas as pd
import streamlit as st

from agents.orchestrator_agent import run_esg_workflow


MAX_UPLOAD_MB = 20
ALLOWED_TYPES = {"pdf", "xlsx", "docx"}

st.subheader("Document upload")
uploaded_files = st.file_uploader(
    "Upload ESG documents",
    type=["pdf", "xlsx", "docx"],
    accept_multiple_files=True,
    max_upload_size=20,
    key="esg_document_upload",
)

valid_files = []
invalid_files = []
for uploaded_file in uploaded_files or []:
    extension = uploaded_file.name.rsplit(".", 1)[-1].lower()
    size_mb = uploaded_file.size / (1024 * 1024)
    if extension not in ALLOWED_TYPES:
        invalid_files.append(f"{uploaded_file.name}: unsupported file type")
    elif size_mb > MAX_UPLOAD_MB:
        invalid_files.append(f"{uploaded_file.name}: exceeds {MAX_UPLOAD_MB} MB")
    else:
        valid_files.append(uploaded_file)

if invalid_files:
    st.error("\n".join(invalid_files), title="Upload validation failed")

if valid_files:
    st.dataframe(
        pd.DataFrame([
            {
                "Document": item.name,
                "Type": item.name.rsplit(".", 1)[-1].upper(),
                "Size KB": round(item.size / 1024, 1),
            }
            for item in valid_files
        ]),
        hide_index=True,
        alt="Valid uploaded ESG documents",
        width="stretch",
    )

with st.expander("Workflow options"):
    include_ai = st.toggle(
        "Use configured AI extraction",
        value=False,
        help="Optional. Enabled runs can take longer and require a Gemini API key.",
    )
    include_calculations = st.toggle("Run GHG calculations", value=True)
    include_questionnaire = st.toggle("Run questionnaire mapping", value=True)
    save_results = st.toggle("Persist workflow results", value=True)
    research_question = st.text_input("Optional research question")
    urls_text = st.text_area("Optional public URLs", height=90)
    questionnaire_file = st.file_uploader(
        "Optional questionnaire catalog",
        type=["json", "csv"],
        key="questionnaire_catalog_upload",
    )

run_disabled = not valid_files or st.session_state.get("workflow_running", False)
if st.button(
    "Run ESG intelligence workflow",
    icon=":material/play_arrow:",
    type="primary",
    width="stretch",
    disabled=run_disabled,
):
    st.session_state.workflow_running = True
    urls = [line.strip() for line in urls_text.splitlines() if line.strip()]
    questionnaire_catalog = None
    if questionnaire_file is not None:
        try:
            if questionnaire_file.name.lower().endswith(".json"):
                questionnaire_catalog = json.loads(
                    questionnaire_file.getvalue().decode("utf-8")
                )
            else:
                catalog_df = pd.read_csv(questionnaire_file)
                questionnaire_catalog = []
                for row in catalog_df.fillna("").to_dict("records"):
                    questionnaire_catalog.append({
                        "id": str(row.get("id") or row.get("question_id") or ""),
                        "framework": str(row.get("framework") or "Custom"),
                        "reference": str(row.get("reference") or ""),
                        "text": str(row.get("text") or row.get("question") or ""),
                        "indicators": [
                            item.strip()
                            for item in str(row.get("indicators") or "").split("|")
                            if item.strip()
                        ],
                        "keywords": [
                            item.strip()
                            for item in str(row.get("keywords") or "").split("|")
                            if item.strip()
                        ],
                    })
        except Exception as error:
            st.error(f"Questionnaire catalog could not be parsed: {error}")
            st.session_state.workflow_running = False
            st.stop()
    try:
        with st.spinner("Running extraction and agent workflow..."):
            result = run_esg_workflow(
                company=st.session_state.company,
                reporting_year=st.session_state.reporting_year,
                files=valid_files,
                research_question=research_question,
                urls=urls,
                include_ai=include_ai,
                include_calculations=include_calculations,
                include_questionnaire=include_questionnaire,
                save_results=save_results,
                questionnaire_catalog=questionnaire_catalog,
            )
        st.session_state.workflow_result = result
        st.success("Workflow completed.", title=result["workflow_status"])
    except Exception as error:
        st.session_state.workflow_result = None
        st.error(f"The workflow could not start: {error}")
    finally:
        st.session_state.workflow_running = False

result = st.session_state.workflow_result
if result:
    outputs = result.get("outputs") or {}
    pages = outputs.get("pages") or []
    documents = outputs.get("documents") or []

    st.divider()
    cols = st.columns(3)
    cols[0].metric("Documents processed", len(documents), border=True)
    cols[1].metric("Pages or sections", len(pages), border=True)
    cols[2].metric("Metrics extracted", len(outputs.get("structured_metrics") or []), border=True)

    if documents:
        st.subheader("Processing status")
        st.dataframe(
            pd.DataFrame(documents),
            hide_index=True,
            alt="Document processing status",
            width="stretch",
        )

    if pages:
        st.subheader("Extracted content")
        extracted_df = pd.DataFrame(pages)
        st.dataframe(
            extracted_df,
            hide_index=True,
            alt="Extracted document text and source locations",
            width="stretch",
        )
        st.download_button(
            "Download extracted content",
            data=extracted_df.to_csv(index=False).encode("utf-8"),
            file_name=f"{st.session_state.company}_{st.session_state.reporting_year}_extracted.csv",
            mime="text/csv",
        )
