
import json
import re

from engines.llm_client import generate_response


def build_extraction_prompt(document_text):
    bounded_text = str(document_text or "")[:4000]
    return f"""
You are an ESG document intelligence agent.

Extract ESG metrics explicitly disclosed in the document.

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

Rules:
1. Extract only values explicitly present.
2. Never invent values, units or reporting periods.
3. Include exact supporting evidence.
4. Return valid JSON only.

Required structure:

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
{bounded_text}
"""


def parse_json_response(response_text):
    cleaned = response_text.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        cleaned,
        flags=re.IGNORECASE
    ).strip()

    return json.loads(cleaned)


def extract_document_metrics(pages):
    results = []
    errors = []

    selected_pages = [
        page for page in (pages or [])
        if str(page.get("text") or "").strip()
    ][:8]

    for page in selected_pages:
        document_text = page.get("text", "")

        if not document_text.strip():
            continue

        try:
            prompt = build_extraction_prompt(document_text)

            response = generate_response(prompt)

            extracted = parse_json_response(response)

            metrics = extracted.get("metrics", [])

            if not isinstance(metrics, list):
                raise ValueError("Invalid metrics list")

            for metric in metrics:
                if not isinstance(metric, dict):
                    continue

                indicator = metric.get("indicator")
                value = metric.get("value")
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
