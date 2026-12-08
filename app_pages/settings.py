import os
import pandas as pd

import streamlit as st
import json
from pathlib import Path

from engines.database import get_database_path
from engines.llm_client import get_llm_status
from engines.database_backup import backup_database
from engines.accuracy_benchmarks import load_and_evaluate_benchmark


st.subheader("Reporting configuration")
st.text_input("Company", value=st.session_state.company, disabled=True)
st.text_input("Reporting year", value=st.session_state.reporting_year, disabled=True)

st.subheader("Integration status")
llm_status = get_llm_status()
st.metric("AI provider", llm_status["status"], border=True)
st.caption(llm_status["message"])

factor_path = os.getenv("ESG_EMISSION_FACTORS_JSON")
st.metric(
    "Emission factor source",
    "Configured JSON" if factor_path else "Bundled demonstrations",
    border=True,
)
st.caption("Database: " + get_database_path())

st.subheader("Database maintenance")
if st.button("Create SQLite backup", icon=":material/backup:", width="stretch"):
    try:
        backup_path = backup_database()
        st.success(f"Backup created: {backup_path}")
    except Exception as error:
        st.error(f"Backup failed: {error}")

st.subheader("Ground-truth benchmark")
benchmark_path = st.text_input(
    "Benchmark JSON path",
    key="benchmark_json_path",
)
if st.button("Run benchmark", key="run_ground_truth_benchmark"):
    if not benchmark_path.strip():
        st.warning("Provide a benchmark JSON file path.")
    elif not Path(benchmark_path).is_file():
        st.error("Benchmark JSON file not found.")
    else:
        try:
            benchmark = load_and_evaluate_benchmark(benchmark_path)
            st.dataframe(
                pd.DataFrame([{
                    "Benchmark": benchmark["benchmark"],
                    "Extraction accuracy": benchmark["extraction"]["extraction_accuracy"],
                    "False-positive rate": benchmark["extraction"]["false_positive_rate"],
                    "Auto-fill accuracy": benchmark["questionnaire"]["auto_fill_accuracy"],
                    "Evidence coverage": benchmark["questionnaire"]["evidence_coverage"],
                }]),
                hide_index=True,
                alt="Ground-truth benchmark scores",
                width="stretch",
            )
        except Exception as error:
            st.error(f"Benchmark evaluation failed: {error}")
