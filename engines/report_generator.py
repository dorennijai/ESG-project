
from io import BytesIO
from datetime import datetime

from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak
)


# --------------------------------------------------
# 1. TABLE HELPER
# --------------------------------------------------

def add_report_table(story, title, headers, rows, styles):
    """
    Add a formatted table to the PDF report.
    """

    story.append(Paragraph(escape(title), styles["Section"]))
    story.append(Spacer(1, 5))

    if not rows:

        story.append(
            Paragraph("No data available.", styles["BodyText"])
        )

        story.append(Spacer(1, 12))
        return

    table_data = []

    table_data.append([
        Paragraph(escape(str(header)), styles["TableHeader"])
        for header in headers
    ])

    for row in rows:

        table_data.append([
            Paragraph(
                escape(str(value if value is not None else "—")),
                styles["TableCell"]
            )
            for value in row
        ])

    page_width = landscape(A4)[0] - 30 * mm
    column_width = page_width / len(headers)

    table = Table(
        table_data,
        colWidths=[column_width] * len(headers),
        repeatRows=1
    )

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#183B32")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor("#F1F5F3")
        ]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6)
    ]))

    story.append(table)
    story.append(Spacer(1, 14))


# --------------------------------------------------
# 2. REPORT FOOTER
# --------------------------------------------------

def add_page_footer(canvas, document):

    canvas.saveState()

    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.grey)

    canvas.drawString(
        15 * mm,
        10 * mm,
        "ESG Sustainability Intelligence Platform"
    )

    canvas.drawRightString(
        landscape(A4)[0] - 15 * mm,
        10 * mm,
        f"Page {document.page}"
    )

    canvas.restoreState()


# --------------------------------------------------
# 3. MAIN ESG REPORT GENERATOR
# --------------------------------------------------

def generate_esg_report(
    company,
    reporting_year,
    structured_data=None,
    brsr_data=None,
    compliance_data=None,
    conflict_result=None,
    ghg_records=None
):
    """
    Generate an evidence-based ESG PDF report.

    Returns PDF content as bytes so Streamlit can
    provide it as a download.
    """

    structured_data = structured_data or []
    brsr_data = brsr_data or []
    compliance_data = compliance_data or []
    ghg_records = ghg_records or []

    conflict_result = conflict_result or {
        "conflicts": [],
        "conflict_count": 0
    }

    # ----------------------------------------------
    # CREATE PDF IN MEMORY
    # ----------------------------------------------

    pdf_buffer = BytesIO()

    document = SimpleDocTemplate(
        pdf_buffer,
        pagesize=landscape(A4),
        rightMargin=15 * mm,
        leftMargin=15 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontSize=23,
        leading=28,
        textColor=colors.HexColor("#183B32"),
        spaceAfter=12
    ))

    styles.add(ParagraphStyle(
        name="Section",
        parent=styles["Heading2"],
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#183B32"),
        spaceBefore=12,
        spaceAfter=8
    ))

    styles.add(ParagraphStyle(
        name="TableHeader",
        parent=styles["Normal"],
        fontSize=7,
        leading=9,
        textColor=colors.white
    ))

    styles.add(ParagraphStyle(
        name="TableCell",
        parent=styles["Normal"],
        fontSize=7,
        leading=9,
        wordWrap="CJK"
    ))

    story = []

    # ----------------------------------------------
    # SECTION 1: REPORT TITLE
    # ----------------------------------------------

    story.append(
        Paragraph(
            "ESG SUSTAINABILITY REPORT",
            styles["ReportTitle"]
        )
    )

    story.append(
        Paragraph(
            "Evidence-Based Sustainability Intelligence",
            styles["Heading2"]
        )
    )

    story.append(Spacer(1, 15))

    story.append(Paragraph(
        f"<b>Company:</b> {escape(str(company))}",
        styles["BodyText"]
    ))

    story.append(Paragraph(
        f"<b>Reporting Year:</b> {escape(str(reporting_year))}",
        styles["BodyText"]
    ))

    story.append(Paragraph(
        f"<b>Generated On:</b> {datetime.now().strftime('%d-%m-%Y %H:%M')}",
        styles["BodyText"]
    ))

    story.append(Spacer(1, 18))

    story.append(Paragraph(
        "This report summarizes information extracted from "
        "uploaded documents and processed by the ESG "
        "Sustainability Intelligence Platform.",
        styles["BodyText"]
    ))

    # ----------------------------------------------
    # SECTION 2: EXECUTIVE SUMMARY
    # ----------------------------------------------

    story.append(Paragraph(
        "1. Executive Summary",
        styles["Section"]
    ))

    summary_rows = [
        ["Structured ESG Metrics", len(structured_data)],
        ["BRSR Mappings", len(brsr_data)],
        ["Compliance Evidence Checks", len(compliance_data)],
        ["Conflicts Detected", conflict_result.get("conflict_count", 0)],
        ["Saved GHG Calculation Records", len(ghg_records)]
    ]

    summary_table = Table(
        [["Category", "Count"]] + summary_rows,
        colWidths=[100 * mm, 35 * mm]
    )

    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#183B32")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor("#F1F5F3")
        ]),
        ("PADDING", (0, 0), (-1, -1), 7)
    ]))

    story.append(summary_table)
    story.append(Spacer(1, 18))

    # ----------------------------------------------
    # SECTION 3: STRUCTURED ESG METRICS
    # ----------------------------------------------

    metric_rows = []

    for record in structured_data:

        metric_rows.append([
            record.get("indicator"),
            record.get("value"),
            record.get("unit"),
            record.get("reporting_period"),
            record.get("filename"),
            record.get("page"),
            record.get("evidence")
        ])

    add_report_table(
        story,
        "2. Extracted ESG Metrics",
        [
            "Indicator",
            "Value",
            "Unit",
            "Period",
            "Source File",
            "Page",
            "Evidence"
        ],
        metric_rows,
        styles
    )

    # ----------------------------------------------
    # SECTION 4: BRSR MAPPING
    # ----------------------------------------------

    brsr_rows = []

    for record in brsr_data:

        brsr_rows.append([
            record.get("indicator"),
            record.get("section"),
            record.get("question"),
            record.get("disclosure"),
            record.get("mapping_status"),
            record.get("filename"),
            record.get("page")
        ])

    add_report_table(
        story,
        "3. BRSR Framework Mapping",
        [
            "Indicator",
            "Section",
            "Question",
            "Disclosure",
            "Mapping Status",
            "Source File",
            "Page"
        ],
        brsr_rows,
        styles
    )

    # ----------------------------------------------
    # SECTION 5: COMPLIANCE EVIDENCE
    # ----------------------------------------------

    compliance_rows = []

    for record in compliance_data:

        compliance_rows.append([
            record.get("requirement", record.get("indicator", "—")),
            record.get("status"),
            record.get("evidence", "—")
        ])

    add_report_table(
        story,
        "4. BRSR Evidence Coverage",
        [
            "Requirement",
            "Evidence Status",
            "Evidence Details"
        ],
        compliance_rows,
        styles
    )

    # ----------------------------------------------
    # SECTION 6: CONFLICT DETECTION
    # ----------------------------------------------

    conflict_rows = []

    for conflict in conflict_result.get("conflicts", []):

        for source in conflict.get("reported_values", []):

            conflict_rows.append([
                conflict.get("indicator"),
                conflict.get("reporting_period"),
                source.get("value"),
                conflict.get("unit"),
                source.get("filename"),
                source.get("page"),
                conflict.get("status")
            ])

    add_report_table(
        story,
        "5. Conflicting ESG Information",
        [
            "Indicator",
            "Period",
            "Value",
            "Unit",
            "Source File",
            "Page",
            "Review Status"
        ],
        conflict_rows,
        styles
    )

    # ----------------------------------------------
    # SECTION 7: GHG CALCULATION RESULTS
    # ----------------------------------------------

    ghg_rows = []

    for record in ghg_records:

        ghg_rows.append([
            record.get("indicator"),
            record.get("scope"),
            record.get("activity_value"),
            record.get("activity_unit"),
            record.get("emission_factor"),
            record.get("emissions_tonnes"),
            record.get("emissions_basis"),
            record.get("source_filename"),
            record.get("status")
        ])

    add_report_table(
        story,
        "6. GHG Emissions Calculation Results",
        [
            "Activity",
            "Scope",
            "Activity Value",
            "Unit",
            "Factor",
            "Emissions (tonnes)",
            "Basis",
            "Source File",
            "Status"
        ],
        ghg_rows,
        styles
    )

    # ----------------------------------------------
    # SECTION 8: LIMITATIONS
    # ----------------------------------------------

    story.append(Paragraph(
        "7. Important Limitations and Review Requirements",
        styles["Section"]
    ))

    limitations = [
        "Automatically extracted values require human verification.",
        "BRSR mappings are preliminary and should be checked against "
        "the applicable official reporting requirements.",
        "Evidence coverage does not independently establish regulatory compliance.",
        "Conflicting values require investigation and human resolution.",
        "Demonstration emission factors must not be used for official "
        "corporate greenhouse gas reporting. They are not official factors.",
        "Reported emissions and calculated emissions are kept separate "
        "and are not added together.",
        "Scope 3 coverage is incomplete unless every relevant category "
        "has activity data and a traceable factor. This platform does not "
        "claim complete Scope 3 coverage.",
        "Evidence search uses TF-IDF and keyword matching. It does not "
        "use semantic embeddings.",
        "This report is a prototype-generated summary, not an "
        "independently assured sustainability disclosure."
    ]

    for item in limitations:

        story.append(
            Paragraph(
                "• " + escape(item),
                styles["BodyText"]
            )
        )

        story.append(Spacer(1, 5))

    # ----------------------------------------------
    # BUILD PDF
    # ----------------------------------------------

    document.build(
        story,
        onFirstPage=add_page_footer,
        onLaterPages=add_page_footer
    )

    pdf_buffer.seek(0)

    return pdf_buffer.getvalue()
