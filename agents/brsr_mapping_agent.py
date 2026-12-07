
import json
import re

from engines.llm_client import generate_response


def build_mapping_review_prompt(metric, candidate_mapping):
    """
    Ask Gemini to review an existing preliminary BRSR mapping.
    Gemini must not invent official BRSR identifiers.
    """

    return f"""
You are an ESG and BRSR framework mapping review agent.

Your task is to assess an EXISTING preliminary BRSR mapping.

You must not invent or modify official BRSR principle,
section, question or indicator numbers.

ESG METRIC:
{json.dumps(metric, ensure_ascii=False)}

EXISTING PRELIMINARY BRSR MAPPING:
{json.dumps(candidate_mapping, ensure_ascii=False)}

Review whether the proposed mapping is semantically relevant.

Return valid JSON only, using this structure:

{{
    "relevant": true,
    "confidence": 0.90,
    "reason": "Explain why the metric is relevant to the proposed disclosure.",
    "review_status": "Human Review Required"
}}

Rules:
1. Assess only the supplied candidate mapping.
2. Do not invent official BRSR identifiers.
3. Do not change the metric value or unit.
4. If the mapping is unclear, set relevant to false.
5. Confidence must be between 0 and 1.
6. Human verification is always required.
7. Return JSON only.
"""


def parse_mapping_response(response_text):
    cleaned = response_text.strip()

    cleaned = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        cleaned,
        flags=re.IGNORECASE
    ).strip()

    result = json.loads(cleaned)

    if not isinstance(result, dict):
        raise ValueError("Gemini returned an invalid JSON object.")

    relevant = result.get("relevant")
    confidence = result.get("confidence")
    reason = result.get("reason")

    if not isinstance(relevant, bool):
        raise ValueError("Invalid relevance result.")

    if not isinstance(confidence, (int, float)):
        raise ValueError("Invalid confidence score.")

    if not 0 <= confidence <= 1:
        raise ValueError("Confidence must be between 0 and 1.")

    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("Missing mapping explanation.")

    return {
        "relevant": relevant,
        "confidence": float(confidence),
        "reason": reason.strip(),
        "review_status": "Human Review Required"
    }


def review_brsr_mapping(metric, candidate_mapping):
    """
    Review one metric and its existing preliminary BRSR mapping.
    """

    prompt = build_mapping_review_prompt(
        metric,
        candidate_mapping
    )

    response = generate_response(prompt)

    return parse_mapping_response(response)
