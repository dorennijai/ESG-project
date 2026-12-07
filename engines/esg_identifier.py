
# ESG indicator identification engine

ESG_KEYWORDS = {
    "Electricity": [
        "electricity", "power consumption", "kwh"
    ],
    "Fuel Consumption": [
        "diesel", "petrol", "natural gas", "lpg", "fuel consumption"
    ],
    "Water": [
        "water withdrawal", "water consumption", "water usage"
    ],
    "Waste": [
        "waste generated", "waste recycled", "waste management"
    ],
    "Scope 1 Emissions": [
        "scope 1", "scope one"
    ],
    "Scope 2 Emissions": [
        "scope 2", "scope two"
    ],
    "Scope 3 Emissions": [
        "scope 3", "scope three"
    ],
    "Employee Diversity": [
        "women employees", "female employees",
        "gender diversity", "employees"
    ],
    "Workplace Safety": [
        "work-related injuries", "workplace injuries",
        "fatalities", "safety incidents"
    ],
    "Governance": [
        "code of conduct", "board of directors",
        "independent directors", "ethics training"
    ]
}


def identify_esg_indicators(pages):
    """
    Identify potential ESG evidence in extracted PDF pages.

    Each result retains its original filename and page number.
    """

    results = []

    for page in pages:
        lines = page["text"].splitlines()

        for line_number, line in enumerate(lines, start=1):
            cleaned_line = line.strip()

            if not cleaned_line:
                continue

            searchable_line = cleaned_line.lower()

            for category, keywords in ESG_KEYWORDS.items():

                matched_keywords = [
                    keyword for keyword in keywords
                    if keyword in searchable_line
                ]

                if matched_keywords:
                    results.append({
                        "category": category,
                        "matched_keyword": ", ".join(matched_keywords),
                        "evidence": cleaned_line,
                        "filename": page["filename"],
                        "page": page["page"],
                        "line": line_number
                    })

    return results
