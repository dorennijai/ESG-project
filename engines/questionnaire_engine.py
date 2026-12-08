"""
Match questionnaire questions to extracted ESG evidence.

Questions are data. The matcher does not contain one code path
per question, so a catalog of hundreds of questions uses the same logic.
"""

import json
import os
import re


DEFAULT_CATALOG = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "knowledge",
    "question_catalog.json"
)


def load_question_catalog(path=None):
    catalog_path = path or DEFAULT_CATALOG

    try:
        with open(catalog_path, encoding="utf-8") as handle:
            questions = json.load(handle)
    except (FileNotFoundError, json.JSONDecodeError):
        questions = [
            {
                "id": "brsr-p6-i1",
                "framework": "SEBI BRSR",
                "reference": "Essential Indicator 1",
                "text": "Provide energy consumption and fuel usage disclosures.",
                "indicators": [
                    "Electricity Consumption",
                    "Diesel Consumption",
                    "LPG Consumption"
                ],
                "keywords": ["energy", "electricity", "fuel", "diesel", "lpg"]
            },
            {
                "id": "brsr-p6-i3",
                "framework": "SEBI BRSR",
                "reference": "Essential Indicator 3",
                "text": "Provide water withdrawal by source and reporting period.",
                "indicators": ["Water Withdrawal"],
                "keywords": ["water", "withdrawal", "source", "kilolitres"]
            },
            {
                "id": "brsr-p6-i7",
                "framework": "SEBI BRSR",
                "reference": "Essential Indicator 7",
                "text": "Provide Scope 1 and Scope 2 greenhouse gas emissions.",
                "indicators": [
                    "Scope 1 Emissions",
                    "Scope 2 Location-Based Emissions"
                ],
                "keywords": ["scope", "ghg", "emissions", "co2e"]
            },
            {
                "id": "brsr-p6-i9",
                "framework": "SEBI BRSR",
                "reference": "Essential Indicator 9",
                "text": "Provide waste generated and waste recovered or recycled.",
                "indicators": ["Waste Generated", "Waste Recycled"],
                "keywords": ["waste", "generated", "recycled", "tonnes"]
            }
        ]

    if not isinstance(questions, list):
        raise ValueError("Question catalog must be a list.")

    validated = []

    for question in questions:
        if not isinstance(question, dict):
            continue
        if not question.get("id") or not question.get("text"):
            continue
        validated.append({
            "id": str(question["id"]),
            "framework": question.get("framework", "Unspecified"),
            "reference": question.get("reference", ""),
            "text": str(question["text"]),
            "indicators": list(question.get("indicators") or []),
            "keywords": [
                str(word).lower()
                for word in (question.get("keywords") or [])
            ]
        })

    return validated


def _tokens(text):
    return set(re.findall(r"[a-z0-9]+", str(text).lower()))


def match_questions(
    questions,
    metrics,
    passages=None,
    reporting_year=None
):
    """
    Score every question against metrics and retrieved passages.

    A match is a review lead. It is not a verified disclosure.
    """

    from engines.compliance_checker import normalize_period

    metrics = metrics or []
    passages = passages or []
    selected_period = (
        normalize_period(reporting_year)
        if reporting_year is not None else None
    )
    passage_text = " ".join(
        str(item.get("text") or item.get("passage") or "")
        for item in passages
    )
    passage_tokens = _tokens(passage_text)

    results = []

    for question in questions:
        indicator_names = set(question.get("indicators") or [])
        matched_metrics = [
            metric for metric in metrics
            if metric.get("indicator") in indicator_names
        ]
        period_matches = []
        period_mismatches = []

        for metric in matched_metrics:
            actual = normalize_period(metric.get("reporting_period"))
            if selected_period is None or actual == selected_period:
                period_matches.append(metric)
            else:
                period_mismatches.append(metric)

        evidence_parts = [
            str(metric.get("evidence") or "")
            for metric in matched_metrics
        ]
        evidence_tokens = _tokens(" ".join(evidence_parts))
        keywords = set(question.get("keywords") or [])
        keyword_pool = evidence_tokens | passage_tokens
        matched_terms = sorted(keywords & keyword_pool)

        keyword_score = (
            len(matched_terms) / len(keywords) if keywords else 0
        )
        indicator_score = 0.75 if period_matches else 0
        if not period_matches and period_mismatches:
            indicator_score = 0.35
        relevance = round(
            min(1.0, indicator_score + (0.25 * keyword_score)),
            4
        )

        if period_matches:
            status = "Human review"
            missing = []
        elif period_mismatches:
            status = "Reporting-period mismatch"
            missing = ["Evidence belongs to a different reporting period."]
        elif matched_terms:
            status = "Weak keyword lead - human review"
            missing = ["No structured metric matched this question."]
        else:
            status = "Missing information"
            missing = ["No extracted metric or keyword evidence matched."]

        source = period_matches[0] if period_matches else (
            matched_metrics[0] if matched_metrics else None
        )

        results.append({
            "question_id": question.get("id"),
            "framework": question.get("framework"),
            "reference": question.get("reference"),
            "question": question.get("text"),
            "relevance_score": relevance,
            "status": status,
            "matched_indicators": sorted({
                metric.get("indicator") for metric in matched_metrics
            }),
            "matched_terms": matched_terms,
            "missing_information": missing,
            "filename": None if source is None else source.get("filename"),
            "page": None if source is None else source.get("page"),
            "evidence": None if source is None else source.get("evidence"),
            "human_review": status != "Missing information"
        })

    matched = sum(
        1 for item in results
        if item["status"] == "Human review"
    )
    missing = sum(
        1 for item in results
        if item["status"] == "Missing information"
    )

    return {
        "results": results,
        "question_count": len(results),
        "matched_for_review": matched,
        "missing": missing,
        "method": (
            "Indicator and keyword matching. "
            "Questions are catalog data, not individual code branches."
        )
    }
