"""Report generation agent. PDF layout stays in the report engine."""

from engines.report_generator import generate_esg_report


def generate_report(
    company,
    reporting_year,
    structured_data,
    brsr_data,
    compliance_data,
    conflict_result,
    ghg_records
):
    compliance_for_report = []

    for item in compliance_data or []:
        row = dict(item)
        row["evidence"] = item.get("evidence_found") or item.get("evidence")
        compliance_for_report.append(row)

    pdf_bytes = generate_esg_report(
        company=company,
        reporting_year=reporting_year,
        structured_data=structured_data or [],
        brsr_data=brsr_data or [],
        compliance_data=compliance_for_report,
        conflict_result=conflict_result or {"conflicts": [], "conflict_count": 0},
        ghg_records=ghg_records or []
    )

    if not pdf_bytes.startswith(b"%PDF"):
        raise ValueError("Report generator did not return a PDF.")

    return {
        "agent": "Report Generation Agent",
        "responsibility": "Generate the ESG PDF report from workflow evidence",
        "status": "Success",
        "pdf_bytes": pdf_bytes,
        "byte_size": len(pdf_bytes)
    }
