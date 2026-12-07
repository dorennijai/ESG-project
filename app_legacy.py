import streamlit as st
import pandas as pd
from datetime import datetime

# --------------------------------------------------
# 1. IMPORT PROJECT ENGINES
# --------------------------------------------------

from engines.document_extractor import extract_pdf
from engines.excel_extractor import extract_excel
from engines.word_extractor import extract_word

from engines.esg_identifier import identify_esg_indicators
from engines.structured_extractor import extract_structured_metrics
from agents.document_agent import extract_document_metrics
from agents.evidence_verification_agent import verify_all_metrics
from agents.brsr_mapping_agent import review_brsr_mapping
from agents.web_search_agent import search_web, search_multiple_queries
from agents.web_scraping_agent import scrape_webpage
from agents.rag_agent import retrieve_evidence
from engines.brsr_mapper import map_to_brsr
from engines.compliance_checker import check_brsr_compliance
from engines.conflict_detector import detect_conflicts

from engines.ghg_workflow import run_ghg_assessment
from engines.ghg_results_store import (
    initialize_ghg_database,
    get_ghg_results
)
from engines.report_generator import generate_esg_report

from engines.evidence_register import (
    initialize_database,
    save_evidence,
    get_all_evidence
)


# --------------------------------------------------
# 2. PAGE CONFIGURATION AND DATABASES
# --------------------------------------------------

st.set_page_config(
    page_title="ESG Intelligence Platform",
    page_icon="🌱",
    layout="wide"
)

initialize_database()
initialize_ghg_database()


# --------------------------------------------------
# 3. HEADER AND COMPANY SETTINGS
# --------------------------------------------------

st.title("🌱 ESG Sustainability Intelligence Platform")

st.write(
    "An evidence-based platform for sustainability "
    "reporting and emissions intelligence."
)

st.sidebar.header("Project Settings")

company = st.sidebar.text_input(
    "Company Name",
    value="Demo Company"
)

year = st.sidebar.selectbox(
    "Reporting Year",
    ["2026", "2025", "2024", "2023"]
)

st.sidebar.success("System Status: Ready")


# --------------------------------------------------
# 4. DOCUMENT UPLOAD
# --------------------------------------------------

st.subheader("📁 Document Management")

uploaded_files = st.file_uploader(
    "Upload ESG Documents",
    type=["pdf", "xlsx", "docx"],
    accept_multiple_files=True
)


if uploaded_files:

    all_pages = []
    successful_files = 0

    for file in uploaded_files:

        try:

            if file.name.lower().endswith(".pdf"):
                pages = extract_pdf(file)

            elif file.name.lower().endswith(".xlsx"):
                pages = extract_excel(file)

            elif file.name.lower().endswith(".docx"):
                pages = extract_word(file)

            else:
                continue

            all_pages.extend(pages)
            successful_files += 1

            st.success(
                f"Successfully extracted: {file.name}"
            )

        except Exception as error:

            st.error(
                f"Error processing {file.name}: {error}"
            )


    # --------------------------------------------------
    # 5. DOCUMENT OVERVIEW
    # --------------------------------------------------

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Documents Uploaded",
        len(uploaded_files)
    )

    col2.metric(
        "Documents Processed",
        successful_files
    )

    col3.metric(
        "Pages / Sheets / Sections",
        len(all_pages)
    )


    if all_pages:

        # ----------------------------------------------
        # 6. EXTRACTED DOCUMENT INFORMATION
        # ----------------------------------------------

        st.divider()
        st.subheader("📄 Extracted Document Information")

        document_data = []

        for page in all_pages:

            document_data.append({
                "Filename": page["filename"],
                "Location": page["page"],
                "Characters": len(page["text"])
            })

        document_df = pd.DataFrame(document_data)

        st.dataframe(
            document_df,
            use_container_width=True
        )


        # ----------------------------------------------
        # 7. EXTRACTED TEXT PREVIEW
        # ----------------------------------------------

        st.subheader("📖 Actual Extracted Document Text")

        for index, page in enumerate(all_pages):

            with st.expander(
                f"{page['filename']} - {page['page']}"
            ):

                if page["text"]:

                    st.text_area(
                        "Extracted Text",
                        value=page["text"],
                        height=200,
                        key=f"document_text_{index}"
                    )

                else:

                    st.warning(
                        "No readable text found."
                    )

        
        # ----------------------------------------------
        # 7A. ESG RAG EVIDENCE SEARCH
        # ----------------------------------------------

        st.divider()
        st.subheader("🧠 ESG Evidence Intelligence (RAG)")

        st.write(
            "Ask questions about your uploaded ESG documents "
            "and retrieve relevant evidence with source references."
        )

        # Prepare uploaded document sources
        rag_sources = []

        for page in all_pages:

            rag_sources.append({
                "filename": page.get(
                    "filename",
                    "Unknown document"
                ),
                "page": page.get("page"),
                "text": page.get("text", ""),
                "source_type": "Uploaded Document"
            })

        # Add successfully scraped webpage as another source
        scraped_source = st.session_state.get(
            "esg_web_scraping_result"
        )

        if (
            scraped_source
            and scraped_source.get("status") == "Success"
        ):

            rag_sources.append({
                "filename": scraped_source.get(
                    "title",
                    "Scraped webpage"
                ),
                "source": scraped_source.get(
                    "title",
                    "Scraped webpage"
                ),
                "url": scraped_source.get("url"),
                "content": scraped_source.get("content", ""),
                "source_type": "Scraped Webpage"
            })

        st.metric(
            "Available Evidence Sources",
            len(rag_sources)
        )

        rag_query = st.text_input(
            "Ask an ESG Evidence Question",
            placeholder=(
                "Example: What was the electricity consumption "
                "during FY 2025-26?"
            ),
            key="esg_rag_query"
        )

        rag_top_k = st.slider(
            "Number of Evidence Results",
            min_value=1,
            max_value=10,
            value=5,
            key="esg_rag_top_k"
        )

        if st.button(
            "🔍 Retrieve ESG Evidence",
            key="run_esg_rag"
        ):

            if rag_query.strip():

                with st.spinner(
                    "Searching documents and webpage evidence..."
                ):

                    rag_result = retrieve_evidence(
                        query=rag_query,
                        sources=rag_sources,
                        top_k=rag_top_k
                    )

                st.session_state["esg_rag_result"] = rag_result

            else:

                st.warning(
                    "Please enter an ESG question."
                )

        # Display saved RAG results
        saved_rag_result = st.session_state.get(
            "esg_rag_result"
        )

        if saved_rag_result:

            st.divider()
            st.subheader("Retrieved ESG Evidence")

            st.write(
                "Search Status:",
                saved_rag_result["status"]
            )

            st.metric(
                "Document Chunks Searched",
                saved_rag_result["total_chunks"]
            )

            if saved_rag_result["results"]:

                for index, evidence in enumerate(
                    saved_rag_result["results"],
                    start=1
                ):

                    with st.expander(
                        f"Evidence {index} — "
                        f"Relevance: {evidence['relevance_score']}"
                    ):

                        st.write(
                            "**Source:**",
                            evidence["source"]
                        )

                        st.write(
                            "**Source Type:**",
                            evidence["source_type"]
                        )

                        if evidence.get("page") is not None:

                            st.write(
                                "**Page / Location:**",
                                evidence["page"]
                            )

                        if evidence.get("url"):

                            st.write(
                                "**Source URL:**",
                                evidence["url"]
                            )

                        st.write(
                            "**Matched Keywords:**",
                            evidence["matched_keywords"]
                        )

                        st.write(
                            "**TF-IDF Score:**",
                            evidence["tfidf_score"]
                        )

                        st.write(
                            "**Keyword Score:**",
                            evidence["keyword_score"]
                        )

                        st.write("**Evidence Text:**")

                        st.write(evidence["text"])

                rag_export_df = pd.DataFrame(
                    saved_rag_result["results"]
                )

                st.download_button(
                    label="Download Retrieved ESG Evidence",
                    data=rag_export_df.to_csv(
                        index=False
                    ).encode("utf-8"),
                    file_name="esg_retrieved_evidence.csv",
                    mime="text/csv",
                    key="download_esg_rag_evidence"
                )

                st.info(
                    "Retrieved passages are evidence candidates. "
                    "They are not automatically verified disclosures "
                    "or final questionnaire answers."
                )

            else:

                st.warning(
                    "No relevant evidence was found."
                )

        
        # ----------------------------------------------
        # 7B. STRUCTURED ESG METRIC INTELLIGENCE
        # ----------------------------------------------

        st.divider()
        st.subheader("📊 Structured ESG Metric Extraction")

        st.write(
            "Identify numerical ESG indicators from uploaded documents "
            "with reporting periods, units and source references."
        )

        if st.button(
            "⚙️ Extract Structured ESG Metrics",
            key="run_structured_esg_extraction"
        ):

            with st.spinner(
                "Identifying ESG metrics from uploaded documents..."
            ):

                structured_metrics = extract_structured_metrics(
                    all_pages
                )

                st.session_state[
                    "structured_esg_metrics"
                ] = structured_metrics

        # Display previously extracted metrics
        saved_structured_metrics = st.session_state.get(
            "structured_esg_metrics",
            []
        )

        if saved_structured_metrics:

            st.success(
                "Structured ESG metric extraction completed."
            )

            st.metric(
                "Total Metrics Identified",
                len(saved_structured_metrics)
            )

            metrics_df = pd.DataFrame(
                saved_structured_metrics
            )

            st.dataframe(
                metrics_df,
                use_container_width=True
            )

            st.download_button(
                label="Download Structured ESG Metrics",
                data=metrics_df.to_csv(
                    index=False
                ).encode("utf-8"),
                file_name="structured_esg_metrics.csv",
                mime="text/csv",
                key="download_structured_esg_metrics"
            )

            st.info(
                "Extracted metrics are pending human review. "
                "Extraction does not independently verify the figures."
            )

        else:

            st.info(
                "Click the extraction button to identify ESG metrics."
            )

        
        # ----------------------------------------------
        # 8. ESG INDICATOR IDENTIFICATION
        # ----------------------------------------------

        st.divider()
        st.subheader("🌱 Identified ESG Indicators")

        indicators = identify_esg_indicators(all_pages)

        if indicators:

            indicator_df = pd.DataFrame(indicators)

            st.metric(
                "Potential ESG Indicators Found",
                len(indicators)
            )

            st.dataframe(
                indicator_df,
                use_container_width=True
            )

        else:

            st.warning(
                "No matching ESG indicators found."
            )


        # ----------------------------------------------
        # 9. STRUCTURED ESG EXTRACTION
        # ----------------------------------------------

        st.divider()
        st.subheader("📊 Structured ESG Data")

        structured_data = extract_structured_metrics(
            all_pages
        )
        
        # ----------------------------------------------
        # 9A. GEMINI AI DOCUMENT INTELLIGENCE
        # ----------------------------------------------

        st.divider()
        st.subheader("🤖 Gemini AI Document Intelligence")

        st.write(
            "Use Gemini to understand uploaded documents "
            "and extract ESG metrics using natural language understanding."
        )

        if st.button(
            "🚀 Run Gemini AI Extraction",
            key="run_gemini_extraction"
        ):

            with st.spinner(
                "Gemini is analysing your ESG documents..."
            ):

                try:
                    ai_result = extract_document_metrics(
                        all_pages
                    )

                    st.session_state["gemini_extraction_result"] = (
                        ai_result
                    )

                    st.success(
                        "Gemini document analysis completed."
                    )

                except Exception as error:

                    st.error(
                        f"Gemini extraction failed: {error}"
                    )

        # Display saved AI extraction results
        ai_result = st.session_state.get(
            "gemini_extraction_result"
        )

        if ai_result:

            ai_metrics = ai_result.get("metrics", [])
            ai_errors = ai_result.get("errors", [])

            col1, col2 = st.columns(2)

            col1.metric(
                "AI Metrics Extracted",
                len(ai_metrics)
            )

            col2.metric(
                "AI Processing Errors",
                len(ai_errors)
            )

            if ai_metrics:

                ai_df = pd.DataFrame(ai_metrics)

                st.subheader("Gemini Extracted ESG Metrics")

                st.dataframe(
                    ai_df,
                    use_container_width=True
                )

                st.download_button(
                    label="Download Gemini ESG Extraction",
                    data=ai_df.to_csv(
                        index=False
                    ).encode("utf-8"),
                    file_name="gemini_esg_extraction.csv",
                    mime="text/csv",
                    key="download_gemini_extraction"
                )

            else:

                st.warning(
                    "Gemini did not identify any structured ESG metrics."
                )

            if ai_errors:

                st.subheader("AI Processing Errors")

                st.dataframe(
                    pd.DataFrame(ai_errors),
                    use_container_width=True
                )
        
        # ----------------------------------------------
        # 9B. AI EVIDENCE VERIFICATION
        # ----------------------------------------------

        st.divider()
        st.subheader("🔎 AI Evidence Verification")

        saved_ai_result = st.session_state.get(
            "gemini_extraction_result"
        )

        if saved_ai_result:

            ai_metrics_for_verification = saved_ai_result.get(
                "metrics", []
            )

            if st.button(
                "Verify AI Extracted Evidence",
                key="verify_ai_evidence"
            ):

                with st.spinner(
                    "Checking AI evidence against original documents..."
                ):

                    verification = verify_all_metrics(
                        ai_metrics_for_verification,
                        all_pages
                    )

                    st.session_state["evidence_verification"] = (
                        verification
                    )

            verification = st.session_state.get(
                "evidence_verification"
            )

            if verification:

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Verified",
                    verification["verified"]
                )

                col2.metric(
                    "Partial",
                    verification["partial"]
                )

                col3.metric(
                    "Failed",
                    verification["failed"]
                )

                verification_df = pd.DataFrame(
                    verification["results"]
                )

                st.dataframe(
                    verification_df,
                    use_container_width=True
                )

                st.download_button(
                    label="Download Evidence Verification Report",
                    data=verification_df.to_csv(
                        index=False
                    ).encode("utf-8"),
                    file_name="evidence_verification_report.csv",
                    mime="text/csv",
                    key="download_evidence_verification"
                )

        else:

            st.info(
                "Run Gemini AI Document Intelligence first "
                "to generate metrics for verification."
            )

        
        if structured_data:

            structured_df = pd.DataFrame(
                structured_data
            )

            st.metric(
                "Structured Metrics Extracted",
                len(structured_data)
            )

            st.dataframe(
                structured_df,
                use_container_width=True
            )
            
            # ------------------------------------------
            # 10. ESG DATA CONFLICT DETECTION
            # ------------------------------------------

            st.divider()
            st.subheader("⚠️ ESG Data Conflict Detection")

            conflict_result = detect_conflicts(
                structured_data
            )
            
            # ------------------------------------------
            # IDENTICAL DUPLICATE DETECTION
            # ------------------------------------------

            st.subheader("🔁 Identical Duplicate ESG Records")

            st.metric(
                "Identical Duplicate Groups",
                conflict_result["duplicate_count"]
            )

            if conflict_result["duplicates"]:

                duplicate_rows = []

                for duplicate in conflict_result["duplicates"]:

                    for source in duplicate["sources"]:

                        duplicate_rows.append({
                            "Indicator": duplicate["indicator"],
                            "Value": duplicate["value"],
                            "Unit": duplicate["unit"],
                            "Reporting Period": duplicate["reporting_period"],
                            "Source File": source.get("filename"),
                            "Page": source.get("page"),
                            "Status": duplicate["status"]
                        })

                duplicate_df = pd.DataFrame(duplicate_rows)

                st.warning(
                    "Identical values were found in multiple sources. "
                    "Review the source documents before reporting."
                )

                st.dataframe(
                    duplicate_df,
                    use_container_width=True
                )

                st.download_button(
                    label="Download Duplicate Records",
                    data=duplicate_df.to_csv(
                        index=False
                    ).encode("utf-8"),
                    file_name="esg_duplicate_records.csv",
                    mime="text/csv"
                )

            else:

                st.success(
                    "No identical duplicate records detected."
                )

            st.metric(
                "Conflicts Detected",
                conflict_result["conflict_count"]
            )
            
            if conflict_result["conflicts"]:

                conflict_rows = []

                for conflict in conflict_result["conflicts"]:

                    for source in conflict["reported_values"]:

                        conflict_rows.append({
                            "Indicator": conflict["indicator"],
                            "Reporting Period": conflict["reporting_period"],
                            "Unit": conflict["unit"],
                            "Reported Value": source["value"],
                            "Source File": source["filename"],
                            "Page": source["page"],
                            "Evidence": source["evidence"],
                            "Review Status": conflict["status"]
                        })

                conflict_df = pd.DataFrame(conflict_rows)

                st.warning(
                    "Conflicting ESG values detected. "
                    "Human verification is required."
                )

                st.dataframe(
                    conflict_df,
                    use_container_width=True
                )

                st.download_button(
                    label="Download Conflict Report",
                    data=conflict_df.to_csv(
                        index=False
                    ).encode("utf-8"),
                    file_name="esg_conflict_report.csv",
                    mime="text/csv"
                )

            else:

                st.success(
                    "No conflicting ESG values detected."
                )


            # ------------------------------------------
            # 11. GHG EMISSIONS INTELLIGENCE
            # ------------------------------------------

            st.divider()
            st.subheader("🌍 GHG Emissions Intelligence")

            st.write(
                "Calculate Scope 1 and Scope 2 emissions "
                "using extracted energy consumption data."
            )

            scope_mapping = {
                "Electricity Consumption": "Scope 2",
                "Diesel Consumption": "Scope 1",
                "LPG Consumption": "Scope 1"
            }

            ghg_activity_records = []

            for record in structured_data:

                indicator = record.get("indicator")

                if indicator not in scope_mapping:
                    continue

                value = record.get("value")
                unit = record.get("unit")

                if value is None or not unit:
                    continue

                try:

                    activity_value = float(
                        str(value).replace(",", "")
                    )

                    ghg_activity_records.append({
                        "indicator": indicator,
                        "activity_value": activity_value,
                        "activity_unit": unit,
                        "country": "India",
                        "reporting_year": year,
                        "scope": scope_mapping[indicator],
                        "filename": record.get("filename"),
                        "page": record.get("page"),
                        "line": record.get("line"),
                        "evidence": record.get("evidence"),
                        "reporting_period": record.get(
                            "reporting_period"
                        )
                    })

                except (ValueError, TypeError):

                    continue


            st.metric(
                "GHG Activities Available",
                len(ghg_activity_records)
            )

            if ghg_activity_records:

                activity_df = pd.DataFrame(
                    ghg_activity_records
                )

                st.write(
                    "Extracted activities available for calculation"
                )

                st.dataframe(
                    activity_df,
                    use_container_width=True
                )

                if st.button(
                    "Calculate GHG Emissions",
                    key="calculate_ghg"
                ):

                    try:

                        assessment = run_ghg_assessment(
                            activity_records=ghg_activity_records,
                            company=company
                        )

                        st.success(
                            f"Assessment Status: {assessment['status']}"
                        )

                        if assessment["calculation_results"]:

                            st.subheader(
                                "📊 GHG Calculation Results"
                            )

                            calculation_df = pd.DataFrame(
                                assessment["calculation_results"]
                            )

                            st.dataframe(
                                calculation_df,
                                use_container_width=True
                            )

                            st.subheader(
                                "🌍 Emissions by Scope"
                            )

                            scope_df = pd.DataFrame(
                                assessment["aggregation"]["scope_totals"]
                            )

                            st.dataframe(
                                scope_df,
                                use_container_width=True
                            )

                            st.subheader(
                                "📈 Overall Emissions"
                            )

                            overall_df = pd.DataFrame(
                                assessment["aggregation"]["overall_totals"]
                            )

                            st.dataframe(
                                overall_df,
                                use_container_width=True
                            )

                            st.download_button(
                                label="Download GHG Calculation Report",
                                data=calculation_df.to_csv(
                                    index=False
                                ).encode("utf-8"),
                                file_name="ghg_calculation_report.csv",
                                mime="text/csv"
                            )

                            if assessment.get("database_save"):

                                st.success(
                                    "GHG results saved successfully. "
                                    f"Records saved: "
                                    f"{assessment['database_save']['saved_count']}"
                                )

                        if assessment["failed_records"]:

                            st.warning(
                                "Some activities could not be calculated."
                            )

                            failed_df = pd.DataFrame(
                                assessment["failed_records"]
                            )

                            st.dataframe(
                                failed_df,
                                use_container_width=True
                            )

                    except Exception as error:

                        st.error(
                            f"GHG assessment failed: {error}"
                        )

                st.info(
                    "Demonstration emission factors are currently "
                    "being used. Results require human verification "
                    "and must not be treated as official ESG figures."
                )

            else:

                st.warning(
                    "No supported electricity, diesel or LPG "
                    "consumption metrics were found."
                )


            # ------------------------------------------
            # 12. BRSR FRAMEWORK MAPPING
            # ------------------------------------------

            st.divider()
            st.subheader("📋 BRSR Framework Mapping")

            brsr_data = map_to_brsr(structured_data)

            if brsr_data:

                brsr_df = pd.DataFrame(brsr_data)

                mapped_count = sum(
                    1 for record in brsr_data
                    if record["mapping_status"].startswith("Mapped")
                )

                review_count = sum(
                    1 for record in brsr_data
                    if "Review Required" in record["mapping_status"]
                )

                col1, col2 = st.columns(2)

                col1.metric(
                    "Metrics Mapped (Preliminary)",
                    mapped_count
                )

                col2.metric(
                    "Require Human Review",
                    review_count
                )

                display_columns = [
                    "indicator",
                    "value",
                    "unit",
                    "section",
                    "question",
                    "disclosure",
                    "mapping_status",
                    "filename",
                    "page"
                ]

                available_columns = [
                    column for column in display_columns
                    if column in brsr_df.columns
                ]

                st.dataframe(
                    brsr_df[available_columns],
                    use_container_width=True
                )

                st.download_button(
                    label="Download BRSR Mapping CSV",
                    data=brsr_df.to_csv(
                        index=False
                    ).encode("utf-8"),
                    file_name="brsr_mapping.csv",
                    mime="text/csv"
                )
                
                # ------------------------------------------
                # GEMINI AI BRSR MAPPING REVIEW
                # ------------------------------------------

                st.divider()
                st.subheader("🤖 Gemini AI BRSR Mapping Review")

                if st.button(
                    "Review BRSR Mappings with Gemini",
                    key="gemini_brsr_review"
                ):

                    ai_mapping_reviews = []
                    mapping_errors = []

                    # Keep successful Gemini reviews for reuse
                    review_cache = st.session_state.setdefault(
                        "gemini_brsr_review_cache",
                        {}
                    )

                    progress_text = st.empty()

                    for index, record in enumerate(brsr_data):

                        progress_text.write(
                            f"Reviewing mapping {index + 1} "
                            f"of {len(brsr_data)}..."
                        )

                        candidate_mapping = {
                            "section": record.get("section"),
                            "question": record.get("question"),
                            "disclosure": record.get("disclosure"),
                            "mapping_status": record.get("mapping_status")
                        }

                        metric = {
                            "indicator": record.get("indicator"),
                            "value": record.get("value"),
                            "unit": record.get("unit"),
                            "filename": record.get("filename"),
                            "page": record.get("page")
                        }

                        # Identify a unique metric-to-BRSR mapping
                        cache_key = (
                            str(metric.get("indicator") or "").strip().lower(),
                            str(candidate_mapping.get("section") or "").strip().lower(),
                            str(candidate_mapping.get("question") or "").strip().lower(),
                            str(candidate_mapping.get("disclosure") or "").strip().lower(),
                            str(candidate_mapping.get("mapping_status") or "").strip().lower()
                        )

                        try:

                            # Reuse an existing successful review
                            if cache_key in review_cache:
                                review = review_cache[cache_key]

                            else:
                                # Call Gemini only for a new mapping
                                review = review_brsr_mapping(
                                    metric,
                                    candidate_mapping
                                )

                                # Save successful result
                                review_cache[cache_key] = review

                            ai_mapping_reviews.append({
                                "indicator": record.get("indicator"),
                                "section": record.get("section"),
                                "question": record.get("question"),
                                "relevant": review["relevant"],
                                "confidence": review["confidence"],
                                "reason": review["reason"],
                                "review_status": review["review_status"]
                            })

                        except Exception as error:
                            mapping_errors.append({
                                "indicator": record.get("indicator"),
                                "error": str(error)
                            })

                    progress_text.empty()

                    progress_text = st.empty()

                    for index, record in enumerate(brsr_data):

                        progress_text.write(
                            f"Reviewing mapping {index + 1} "
                            f"of {len(brsr_data)}..."
                        )

                        candidate_mapping = {
                            "section": record.get("section"),
                            "question": record.get("question"),
                            "disclosure": record.get("disclosure"),
                            "mapping_status": record.get("mapping_status")
                        }

                        metric = {
                            "indicator": record.get("indicator"),
                            "value": record.get("value"),
                            "unit": record.get("unit"),
                            "filename": record.get("filename"),
                            "page": record.get("page")
                        }

                        try:
                            review = review_brsr_mapping(
                                metric,
                                candidate_mapping
                            )

                            ai_mapping_reviews.append({
                                "indicator": record.get("indicator"),
                                "section": record.get("section"),
                                "question": record.get("question"),
                                "relevant": review["relevant"],
                                "confidence": review["confidence"],
                                "reason": review["reason"],
                                "review_status": review["review_status"]
                            })

                        except Exception as error:
                            mapping_errors.append({
                                "indicator": record.get("indicator"),
                                "error": str(error)
                            })

                    progress_text.empty()

                    st.session_state["gemini_brsr_reviews"] = (
                        ai_mapping_reviews
                    )

                    st.session_state["gemini_brsr_errors"] = (
                        mapping_errors
                    )

                ai_mapping_reviews = st.session_state.get(
                    "gemini_brsr_reviews",
                    []
                )

                mapping_errors = st.session_state.get(
                    "gemini_brsr_errors",
                    []
                )

                if ai_mapping_reviews:

                    st.subheader("Gemini Mapping Review Results")

                    ai_mapping_df = pd.DataFrame(
                        ai_mapping_reviews
                    )

                    st.dataframe(
                        ai_mapping_df,
                        use_container_width=True
                    )

                    st.download_button(
                        label="Download AI BRSR Review",
                        data=ai_mapping_df.to_csv(
                            index=False
                        ).encode("utf-8"),
                        file_name="gemini_brsr_review.csv",
                        mime="text/csv",
                        key="download_gemini_brsr_review"
                    )

                if mapping_errors:

                    st.warning(
                        f"{len(mapping_errors)} mapping reviews failed."
                    )

                    st.dataframe(
                        pd.DataFrame(mapping_errors),
                        use_container_width=True
                    )

                st.info(
                    "Automatic mappings are preliminary. "
                    "Human verification is required before "
                    "formal BRSR reporting."
                )

            else:

                st.warning(
                    "No BRSR mappings available."
                )


             # ------------------------------------------
            # 13. BRSR COMPLIANCE EVIDENCE CHECKER
            # ------------------------------------------

            st.divider()
            st.subheader("🔍 BRSR Evidence Coverage Checker")

            ghg_records_for_compliance = get_ghg_results(
                company=company,
                reporting_year=year
            )

            compliance_data = check_brsr_compliance(
                structured_data,
                ghg_records_for_compliance,
                reporting_year=year
            )

            if compliance_data:

                compliance_df = pd.DataFrame(
                    compliance_data
                )

                evidence_found_count = sum(
                    1 for record in compliance_data
                    if record["status"] ==
                    "Evidence Located - Review Required"
                )

                partial_count = sum(
                    1 for record in compliance_data
                    if record["status"] ==
                    "Partial Evidence - Review Required"
                )

                activity_calculated_count = sum(
                    1 for record in compliance_data
                    if record["status"].startswith(
                        "Activity Data and Calculated Emissions"
                    )
                )

                missing_count = sum(
                    1 for record in compliance_data
                    if record["status"] == "No Evidence Located"
                )
                period_review_count = sum(
                    1 for record in compliance_data
                    if record["status"] == "Reporting Period Review Required"
                )

                col1, col2, col3, col4, col5 = st.columns(5)

                col1.metric(
                    "Evidence Located",
                    evidence_found_count
                )

                col2.metric(
                    "Partial Evidence",
                    partial_count
                )

                col3.metric(
                    "Activity Data / Calculated",
                    activity_calculated_count
                )

                col4.metric(
                    "No Evidence Located",
                    missing_count
                )
                with col5:
                   st.metric("Period Review", period_review_count)
                
                st.dataframe(
                    compliance_df,
                    use_container_width=True
                )

                st.download_button(
                    label="Download BRSR Evidence Coverage Report",
                    data=compliance_df.to_csv(
                        index=False
                    ).encode("utf-8"),
                    file_name="brsr_evidence_coverage.csv",
                    mime="text/csv"
                )

                st.info(
                    "This checker identifies evidence found "
                    "in uploaded documents. Missing evidence "
                    "does not automatically mean non-compliance. "
                    "Human verification is required."
                )

            else:

                st.warning(
                    "No compliance results available."
                )
            
            # ------------------------------------------
            # 13A. ESG WEB SEARCH AGENT
            # ------------------------------------------

            st.divider()
            st.subheader("🌐 ESG Web Research")

            st.write(
                "Search external sources for ESG information, "
                "regulatory requirements and sustainability standards."
            )

            research_query = st.text_input(
                "Enter ESG Research Query",
                placeholder=(
                    "Example: India BRSR reporting requirements SEBI"
                ),
                key="esg_web_search_query"
            )

            search_limit = st.slider(
                "Maximum Search Results",
                min_value=1,
                max_value=10,
                value=5,
                key="esg_web_search_limit"
            )

            if st.button(
                "🔎 Search ESG Information",
                key="run_esg_web_search"
            ):

                if research_query.strip():

                    with st.spinner(
                        "Searching external ESG sources..."
                    ):

                        search_result = search_web(
                            research_query,
                            max_results=search_limit
                        )

                    st.session_state["esg_web_search_result"] = (
                        search_result
                    )

                else:

                    st.warning(
                        "Please enter a research query."
                    )

            # Display previously saved search results
            web_search_result = st.session_state.get(
                "esg_web_search_result"
            )

            if web_search_result:

                st.divider()
                st.subheader("Web Search Results")

                st.write(
                    "Search Status:",
                    web_search_result["status"]
                )
                if web_search_result.get("search_backend"):
                    st.caption(
                        "Search provider: "
                        + web_search_result["search_backend"]
                    )

                if web_search_result.get("fallback_used"):
                    st.info(
                        "Primary search provider unavailable. "
                        "A backup search provider was used."
                    )
                st.metric(
                    "Total Search Results",
                    web_search_result["total_results"]
                )

                if web_search_result["status"] == "Search Failed":

                    st.error("External search provider failed.")

                    st.code(
                        web_search_result.get(
                            "error",
                            "No detailed error was returned."
                        )
                    )

                elif web_search_result["results"]:

                    web_results_df = pd.DataFrame(
                        web_search_result["results"]
                    )

                    st.dataframe(
                        web_results_df,
                        use_container_width=True
                    )

                    st.download_button(
                        label="Download Web Search Results",
                        data=web_results_df.to_csv(
                            index=False
                        ).encode("utf-8"),
                        file_name="esg_web_search_results.csv",
                        mime="text/csv",
                        key="download_esg_web_search"
                    )

                    st.info(
                        "Search results are external research leads. "
                        "Their content and accuracy must be checked "
                        "before using them as ESG evidence."
                    )

                else:

                    st.warning(
                        "No external search results were found."
                    )
            
            # ------------------------------------------
            # 14. SAVE ESG EVIDENCE TO SQLITE
            # ------------------------------------------

            st.divider()
            st.subheader("💾 Save ESG Evidence")

            if st.button(
                "Save Extracted Metrics to Evidence Register",
                key="save_esg_evidence"
            ):

                saved_count = save_evidence(
                    structured_data,
                    company,
                    year
                )

                st.success(
                    f"{saved_count} new evidence records saved."
                )


            # ------------------------------------------
            # 15. ESG PDF REPORT GENERATION
            # ------------------------------------------

            st.divider()
            st.subheader("📑 ESG Report Generation")

            st.write(
                "Generate a consolidated PDF report containing "
                "extracted ESG metrics, BRSR mapping, evidence "
                "coverage, conflicts and GHG calculations."
            )

            ghg_report_records = get_ghg_results(
                company=company,
                reporting_year=year
            )

            st.metric(
                "GHG Records Available for Report",
                len(ghg_report_records)
            )

            try:

                report_pdf = generate_esg_report(
                    company=company,
                    reporting_year=year,
                    structured_data=structured_data,
                    brsr_data=brsr_data,
                    compliance_data=compliance_data,
                    conflict_result=conflict_result,
                    ghg_records=ghg_report_records
                )

                st.download_button(
                    label="📥 Generate & Download ESG PDF Report",
                    data=report_pdf,
                    file_name=(
                        f"{company.replace(' ', '_')}_ESG_Report_{year}.pdf"
                    ),
                    mime="application/pdf",
                    key="download_esg_pdf"
                )

                st.success(
                    "ESG PDF report is ready for download."
                )

            except Exception as error:

                st.error(
                    f"Could not generate ESG report: {error}"
                )

        else:

            st.warning(
                "No structured ESG metrics found."
            )


        # ----------------------------------------------
        # 16. DOWNLOAD EXTRACTED DOCUMENT TEXT
        # ----------------------------------------------

        full_text = "\n\n".join(
            f"DOCUMENT: {page['filename']}\n"
            f"LOCATION: {page['page']}\n"
            f"{page['text']}"
            for page in all_pages
        )

        st.download_button(
            label="Download Extracted Document Text",
            data=full_text,
            file_name="extracted_esg_text.txt",
            mime="text/plain"
        )

    else:

        st.warning(
            "No document content could be extracted."
        )

else:

    st.info(
        "Upload PDF, Excel or Word documents to begin."
    )


# --------------------------------------------------
# 17. ESG EVIDENCE REGISTER
# --------------------------------------------------

st.divider()
st.subheader("📚 ESG Evidence Register")

evidence_records = get_all_evidence()

if evidence_records:

    evidence_df = pd.DataFrame(evidence_records)

    st.metric(
        "Total Stored Evidence Records",
        len(evidence_records)
    )

    st.dataframe(
        evidence_df,
        use_container_width=True
    )

    st.download_button(
        label="Download ESG Evidence Register",
        data=evidence_df.to_csv(
            index=False
        ),
        file_name="esg_evidence_register.csv",
        mime="text/csv"
    )

else:

    st.info(
        "No evidence records stored yet."
    )


# --------------------------------------------------
# 18. SAVED GHG ASSESSMENT HISTORY
# --------------------------------------------------

st.divider()
st.subheader("🌍 Saved GHG Assessment History")

saved_ghg_records = get_ghg_results()

if saved_ghg_records:

    ghg_history_df = pd.DataFrame(saved_ghg_records)

    st.subheader("Filter Assessment History")

    company_options = [
        "All Companies"
    ] + sorted(
        ghg_history_df["company"].dropna().unique().tolist()
    )

    year_options = [
        "All Years"
    ] + sorted(
        ghg_history_df["reporting_year"].dropna().unique().tolist(),
        reverse=True
    )

    col1, col2 = st.columns(2)

    selected_company = col1.selectbox(
        "Select Company",
        company_options,
        key="ghg_company_filter"
    )

    selected_year = col2.selectbox(
        "Select Reporting Year",
        year_options,
        key="ghg_year_filter"
    )

    filtered_df = ghg_history_df.copy()

    if selected_company != "All Companies":

        filtered_df = filtered_df[
            filtered_df["company"] == selected_company
        ]

    if selected_year != "All Years":

        filtered_df = filtered_df[
            filtered_df["reporting_year"] == selected_year
        ]

    st.divider()
    st.subheader("Assessment Summary")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Calculation Records",
        len(filtered_df)
    )

    col2.metric(
        "Companies",
        filtered_df["company"].nunique()
        if not filtered_df.empty else 0
    )

    col3.metric(
        "Reporting Years",
        filtered_df["reporting_year"].nunique()
        if not filtered_df.empty else 0
    )

    if not filtered_df.empty:

        co2e_records = filtered_df[
            filtered_df["emissions_basis"] == "CO2e"
        ].copy()

        co2e_records["emissions_tonnes"] = pd.to_numeric(
            co2e_records["emissions_tonnes"],
            errors="coerce"
        )

        total_co2e = co2e_records[
            "emissions_tonnes"
        ].sum()

        st.metric(
            "Total Recorded Emissions",
            f"{total_co2e:,.3f} tonnes CO2e",
            help=(
                "Sum of saved CO2e calculation records. "
                "This is not necessarily a complete company inventory."
            )
        )

        st.subheader("Emissions by Scope")

        if not co2e_records.empty:

            scope_summary = (
                co2e_records
                .groupby("scope", as_index=False)
                ["emissions_tonnes"]
                .sum()
            )

            st.dataframe(
                scope_summary,
                use_container_width=True
            )

    st.divider()
    st.subheader("Saved Calculation Records")

    if not filtered_df.empty:

        st.dataframe(
            filtered_df,
            use_container_width=True
        )

        st.download_button(
            label="Download Filtered GHG Results",
            data=filtered_df.to_csv(
                index=False
            ).encode("utf-8"),
            file_name="filtered_ghg_results.csv",
            mime="text/csv"
        )

    else:

        st.info(
            "No GHG records match the selected filters."
        )

else:

    st.info(
        "No GHG calculations have been saved yet."
    )


# --------------------------------------------------
# 19. PROJECT INFORMATION
# --------------------------------------------------

st.divider()
st.subheader("Project Information")

st.write("Company:", company)
st.write("Reporting Year:", year)

st.write(
    "Date:",
    datetime.now().strftime("%d-%m-%Y")
)

st.caption(
    "ESG Intelligence Platform | 2026"
)
