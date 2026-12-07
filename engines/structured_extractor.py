
import re


# --------------------------------------------------
# 1. ESG METRIC EXTRACTION RULES
# --------------------------------------------------

METRIC_RULES = [

    # Environmental metrics
    {
        "indicator": "Electricity Consumption",
        "pattern": r"(?:purchased\s+)?electricity(?:\s+(?:consumption|consumed|used|purchase|purchased))?\s*(?:was|of|:)?\s*([\d,]+(?:\.\d+)?)\s*(kwh)\b",
    },
    {
        "indicator": "Electricity Consumption",
        "pattern": r"([\d,]+(?:\.\d+)?)\s*(kwh)\b[^.]{0,40}(?:purchased\s+)?electricity\b",
    },
    {
        "indicator": "Diesel Consumption",
        "pattern": r"diesel consumed by company vehicles\s*([\d,]+(?:\.\d+)?)\s*(litres?)\b",
    },
    {
        "indicator": "LPG Consumption",
        "pattern": r"lpg consumed in production\s*([\d,]+(?:\.\d+)?)\s*(kg)\b",
    },
    {
        "indicator": "Water Withdrawal",
        "pattern": r"water\s+(?:withdrawal|withdrawn|withdrawal\s+of|withdrew)\s*(?:was|of|:)?\s*([\d,]+(?:\.\d+)?)\s*(kilolitres?|kl)\b",
    },
    {
        "indicator": "Water Withdrawal",
        "pattern": r"([\d,]+(?:\.\d+)?)\s*(kilolitres?|kl)\b[^.]{0,40}(?:of\s+)?water\b",
    },
    {
        "indicator": "Waste Generated",
        "pattern": r"total waste generated\s*([\d,]+(?:\.\d+)?)\s*(tonnes?)\b",
    },
    {
        "indicator": "Waste Recycled",
        "pattern": r"waste recycled or reused\s*([\d,]+(?:\.\d+)?)\s*(tonnes?)\b",
    },

    # Greenhouse gas emissions
    {
        "indicator": "Scope 1 Emissions",
        "pattern": r"scope 1 emissions of\s*([\d,]+(?:\.\d+)?)\s*tonnes?\s+of carbon dioxide equivalent\s*\(tco2e\)",
        "fixed_unit": "tCO2e",
    },
    {
        "indicator": "Scope 2 Location-Based Emissions",
        "pattern": r"scope 2 location-based emissions of\s*([\d,]+(?:\.\d+)?)\s*tco2e\b",
        "fixed_unit": "tCO2e",
    },

    # Social metrics
    {
        "indicator": "Total Employees",
        "pattern": r"(?:employs|employed)\s*([\d,]+)\s*(people|employees)\b",
    },
    {
        "indicator": "Women Employees",
        "pattern": r"([\d,]+)\s+were women\b",
        "fixed_unit": "people",
    },
    {
        "indicator": "Men Employees",
        "pattern": r"([\d,]+)\s+were men\b",
        "fixed_unit": "people",
    },
    {
        "indicator": "Work-Related Injuries",
        "pattern": r"recorded\s*([\d,]+)\s*work-related injuries\b",
        "fixed_unit": "incidents",
    },

    # Governance metrics
    {
        "indicator": "Ethics Training Completed",
        "pattern": r"([\d,]+)\s+employees completed the training\b",
        "fixed_unit": "employees",
    },
]


# --------------------------------------------------
# 2. EXTRACT REPORTING PERIOD
# --------------------------------------------------

def extract_reporting_period(text):

    period_match = re.search(
        r"FY\s+\d{4}\s*[–-]\s*\d{2,4}",
        text,
        re.IGNORECASE
    )

    if period_match:
        return period_match.group(0)

    return "Not identified"


# --------------------------------------------------
# 3. EXTRACT ALL STRUCTURED ESG METRICS
# --------------------------------------------------

def extract_structured_metrics(pages):

    results = []

    for page in pages:

        page_text = page.get("text", "")

        if not page_text:
            continue

        reporting_period = extract_reporting_period(page_text)

        normalized_text = re.sub(
            r"\s+",
            " ",
            page_text
        )

        for rule in METRIC_RULES:

            matches = re.finditer(
                rule["pattern"],
                normalized_text,
                re.IGNORECASE
            )

            for match in matches:

                value = float(
                    match.group(1).replace(",", "")
                )

                if "fixed_unit" in rule:
                    unit = rule["fixed_unit"]
                else:
                    unit = match.group(2)

                results.append({

                    "indicator": rule["indicator"],

                    "value": value,

                    "unit": unit,

                    "reporting_period": reporting_period,

                    "filename": page.get(
                        "filename",
                        "Unknown"
                    ),

                    "page": page.get(
                        "page",
                        "Unknown"
                    ),

                    "evidence": match.group(0).strip(),

                    "status": "Pending Human Review"

                })

    return results
