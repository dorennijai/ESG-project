
import re
from decimal import Decimal, InvalidOperation

def normalize_text(text):
    """
    Normalize text for reliable evidence comparison.
    """

    text = str(text).lower()
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"[^\w\s.,%-]", "", text)

    return text.strip()


def verify_metric_evidence(metric, source_pages):
    """
    Verify whether an extracted metric and its evidence
    are supported by the original extracted document text.
    """

    evidence = metric.get("evidence", "")
    value = metric.get("value")
    unit = metric.get("unit")
    filename = metric.get("filename")
    page_number = metric.get("page")

    result = {
        "indicator": metric.get("indicator"),
        "value": value,
        "unit": unit,
        "filename": filename,
        "page": page_number,
        "evidence": evidence,
        "evidence_found": False,
        "value_found": False,
        "unit_found": False,
        "verification_status": "Failed",
        "verification_reason": ""
    }

    if not evidence or value is None or not filename:
        result["verification_reason"] = (
            "Missing evidence, value or source filename."
        )
        return result

    matching_pages = [
        page for page in source_pages
        if page.get("filename") == filename
        and (
            str(page.get("page")) == str(page_number)
            or page_number is None
        )
    ]

    if not matching_pages:
        result["verification_reason"] = (
            "Original source page could not be located."
        )
        return result

    source_text = " ".join(
        page.get("text", "")
        for page in matching_pages
    )

    normalized_source = normalize_text(source_text)
    normalized_evidence = normalize_text(evidence)

    result["evidence_found"] = (
        normalized_evidence in normalized_source
    )

    try:
        expected_value = Decimal(
            str(value).replace(",", "")
        )

        source_numbers = re.findall(
            r"\d[\d,]*(?:\.\d+)?",
            source_text
        )

        result["value_found"] = any(
            Decimal(number.replace(",", "")) == expected_value
            for number in source_numbers
        )

    except (InvalidOperation, ValueError):
        result["value_found"] = False

    if unit:
        result["unit_found"] = (
            normalize_text(unit) in normalized_source
        )

    if (
        result["evidence_found"]
        and result["value_found"]
        and result["unit_found"]
    ):
        result["verification_status"] = "Verified"
        result["verification_reason"] = (
            "Evidence, value and unit were found in the source page."
        )

    elif result["value_found"] and result["unit_found"]:
        result["verification_status"] = "Partial Verification"
        result["verification_reason"] = (
            "Value and unit were found, but the exact evidence "
            "sentence was not found."
        )

    else:
        result["verification_status"] = "Failed"
        result["verification_reason"] = (
            "The extracted evidence, value or unit could not "
            "be fully verified against the source page."
        )

    return result


def verify_all_metrics(metrics, source_pages):
    """
    Verify all extracted metrics against their source pages.
    """

    results = []

    for metric in metrics:
        results.append(
            verify_metric_evidence(metric, source_pages)
        )

    verified_count = sum(
        1 for result in results
        if result["verification_status"] == "Verified"
    )

    partial_count = sum(
        1 for result in results
        if result["verification_status"] == "Partial Verification"
    )

    failed_count = sum(
        1 for result in results
        if result["verification_status"] == "Failed"
    )

    return {
        "results": results,
        "total_checked": len(results),
        "verified": verified_count,
        "partial": partial_count,
        "failed": failed_count
    }


def review_extracted_metrics(metrics, source_pages, reporting_year=None):
    """
    Verify metrics and run conflict, unit and period checks.

    AI-extracted values stay unverified until this comparison passes.
    """

    from engines.conflict_detector import review_metric_quality

    verification = verify_all_metrics(metrics or [], source_pages or [])
    quality = review_metric_quality(metrics or [], reporting_year)

    verified_metrics = []
    for metric, check in zip(metrics or [], verification["results"]):
        combined = dict(metric)
        combined.update({
            "verification_status": check["verification_status"],
            "verification_reason": check["verification_reason"]
        })
        if check["verification_status"] == "Verified":
            verified_metrics.append(combined)

    return {
        "agent": "Verification Agent",
        "responsibility": (
            "Verify evidence and detect conflicts, unit mismatches, "
            "period mismatches and missing evidence"
        ),
        "status": "Success",
        "verification": verification,
        "quality": quality,
        "verified_metrics": verified_metrics
    }
