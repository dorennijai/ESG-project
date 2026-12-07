import streamlit as st
import pandas as pd
from datetime import datetime

# --------------------------------------------------
# 1. IMPORT PROJECT ENGINES
# --------------------------------------------------

from engines.document_extractor import extract_pdf
from engines.excel_extractor import extract_excel
from engines.word_extractor import extract_word
from agents.document_agent import extract_document_metrics
from engines.esg_identifier import identify_esg_indicators
from engines.structured_extractor import extract_structured_metrics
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
                ghg_records_for_compliance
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

                col1, col2, col3, col4 = st.columns(4)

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
