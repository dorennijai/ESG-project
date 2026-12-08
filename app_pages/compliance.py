import pandas as pd
import streamlit as st
import json

from engines.audit_store import (
    get_compliance_history,
    get_evidence_approvals,
    save_evidence_approval,
)


result = st.session_state.workflow_result
compliance = (
    result.get("outputs", {}).get("compliance")
    if result else []
)
if not compliance:
    compliance = get_compliance_history(
        st.session_state.company,
        st.session_state.reporting_year,
    )
    for row in compliance:
        try:
            payload = json.loads(row.get("payload") or "{}")
            row.update(payload)
        except (json.JSONDecodeError, TypeError):
            pass

if not compliance:
    st.info("No current compliance results. Run the ESG workflow to evaluate the selected reporting year.")
else:
    st.dataframe(
        pd.DataFrame(compliance),
        hide_index=True,
        alt="Requirement-wise BRSR evidence coverage",
        width="stretch",
    )

    missing = []
    partial = []
    mismatches = []
    for row in compliance:
        status = str(row.get("status", ""))
        if "No Evidence" in status or "Missing" in status:
            missing.append(row)
        if "Partial" in status:
            partial.append(row)
        if str(row.get("period_mismatch", "None")) != "None":
            mismatches.append(row)
        if str(row.get("period_not_identified", "None")) != "None":
            mismatches.append(row)

    cols = st.columns(3)
    cols[0].metric("Missing disclosures", len(missing), border=True)
    cols[1].metric("Partial disclosures", len(partial), border=True)
    cols[2].metric("Period review items", len(mismatches), border=True)

    st.caption(
        "Coverage indicates evidence located for review; it is not a legal compliance opinion."
    )

questionnaire = (
    result.get("outputs", {}).get("questionnaire")
    if result else None
)
if questionnaire:
    st.subheader("Questionnaire evidence")
    rows = questionnaire.get("results") or []
    if rows:
        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            alt="Auto-filled questionnaire answers and evidence",
            width="stretch",
        )

        with st.expander("Human approval"):
            selected = st.selectbox(
                "Question",
                rows,
                format_func=lambda row: (
                    f"{row['question_id']} — {row['question']}"
                ),
                key="questionnaire_approval_question",
            )
            decision = st.segmented_control(
                "Decision",
                ["Approve", "Reject", "Needs revision"],
                selection_mode="single",
                default="Needs revision",
                key="questionnaire_approval_decision",
            )
            reviewer = st.text_input("Reviewer", key="questionnaire_approval_reviewer")
            comment = st.text_area("Review comment", key="questionnaire_approval_comment")
            if st.button("Record approval", key="record_questionnaire_approval"):
                save_evidence_approval(
                    company=st.session_state.company,
                    reporting_year=st.session_state.reporting_year,
                    question_id=selected["question_id"],
                    indicator=", ".join(selected.get("matched_indicators") or []),
                    decision=decision,
                    reviewer=reviewer or "Human reviewer",
                    comment=comment,
                    workflow_id=result.get("workflow_id"),
                )
                st.success("Human-review decision saved.", title="Approval recorded")

approvals = get_evidence_approvals(
    st.session_state.company,
    st.session_state.reporting_year,
)
if approvals:
    st.subheader("Approval history")
    st.dataframe(
        pd.DataFrame(approvals),
        hide_index=True,
        alt="Human approval and audit history",
        width="stretch",
    )
