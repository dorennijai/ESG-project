
import json
import re

from engines.llm_client import generate_response


def build_extraction_prompt(document_text):
    return f"""
You are an ESG document intelligence agent.

Extract explicitly disclosed ESG metrics from the document text.

Look for:
- Electricity consumption
- Diesel consumption
- LPG consumption
- Water withdrawal
- Waste generated
- Waste recycled
- Scope 1 emissions
- Scope 2 emissions
- Scope 3 emissions
- Other clearly disclosed ESG metrics

Rules:
1. Extract only values explicitly present in the text.
2. Never invent values, units or reporting periods.
3. Preserve the original metric meaning.
4. Include a short exact supporting evidence quotation.
5. If a value or unit is missing, do not invent it.
6. Return an empty metrics list if no metrics are found.
7. Return valid JSON only. No Markdown or explanations.

Required JSON structure:

{{
    "metrics": [
        {{
            "indicator": "Water Withdrawal",
            "value": 24000,
            "unit": "kilolitres",
            "reporting_period": "FY 2025-26",
            "evidence": "Water withdrawal was 24,000 kilolitres."
        }}
    ]
}}

DOCUMENT TEXT:
{document_text}
"""


def parse_json_response(response_text):
    """Convert Gemini's JSON response into Python data."""

    cleaned = response_text.strip()

    # Remove Markdown JSON fences if present
    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        cleaned,
        flags=re.IGNORECASE
    ).strip()

    return json.loads(cleaned)


def extract_document_metrics(pages):
    """
    Use Gemini to extract ESG metrics from document pages.

    Expected page format:
    {
        "filename": "report.pdf",
        "page": 1,
        "text": "..."
    }
    """

    results = []
    errors = []

    for page in pages:

        document_text = page.get("text", "")

        if not document_text.strip():
            continue

        prompt = build_extraction_prompt(document_text)

        try:
            response = generate_response(prompt)
            extracted = parse_json_response(response)

            metrics = extracted.get("metrics", [])

            if not isinstance(metrics, list):
                raise ValueError("Gemini returned an invalid metrics list.")

            for metric in metrics:

                if not isinstance(metric, dict):
                    continue

                value = metric.get("value")
                indicator = metric.get("indicator")
                unit = metric.get("unit")
                evidence = metric.get("evidence")

                if (
                    not indicator
                    or value is None
                    or not unit
                    or not evidence
                ):
                    continue

                try:
                    numeric_value = float(
                        str(value).replace(",", "")
                    )
                except (ValueError, TypeError):
                    continue

                if numeric_value < 0:
                    continue

                results.append({
                    "indicator": str(indicator),
                    "value": numeric_value,
                    "unit": str(unit),
                    "reporting_period": metric.get(
                        "reporting_period"
                    ) or "Not identified",
                    "filename": page.get(
                        "filename", "Unknown"
                    ),
                    "page": page.get(
                        "page", "Unknown"
                    ),
                    "evidence": str(evidence),
                    "status": "Pending Human Review",
                    "extraction_method": "Gemini AI"
                })

        except Exception as error:
            errors.append({
                "filename": page.get("filename", "Unknown"),
                "page": page.get("page", "Unknown"),
                "error": str(error)
            })

    return {
        "metrics": results,
        "errors": errors,
        "total_metrics": len(results),
        "total_errors": len(errors)
    }
