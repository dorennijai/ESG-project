
# engines/brsr_mapper.py

BRSR_MAPPINGS = {
    "Electricity Consumption": {
        "section": "Principle 6",
        "question": "Essential Indicator 1",
        "disclosure": "Energy consumption and energy intensity",
        "note": "Convert kWh into the required energy unit before reporting."
    },
    "Diesel Consumption": {
        "section": "Principle 6",
        "question": "Essential Indicator 1",
        "disclosure": "Fuel consumption and energy intensity",
        "note": "Fuel consumption needs a verified calorific value for energy conversion."
    },
    "LPG Consumption": {
        "section": "Principle 6",
        "question": "Essential Indicator 1",
        "disclosure": "Fuel consumption and energy intensity",
        "note": "LPG mass must be converted using a verified calorific value."
    },
    "Water Withdrawal": {
        "section": "Principle 6",
        "question": "Essential Indicator 3",
        "disclosure": "Water withdrawal by source",
        "note": "Water source breakdown is also required."
    },
    "Waste Generated": {
        "section": "Principle 6",
        "question": "Essential Indicator 9",
        "disclosure": "Total waste generated and waste categories",
        "note": "Waste category details are needed for the full disclosure."
    },
    "Waste Recycled": {
        "section": "Principle 6",
        "question": "Essential Indicator 9",
        "disclosure": "Waste recovery and recycling details",
        "note": "Confirm the recycling figure and waste category breakdown."
    },
    "Scope 1 Emissions": {
        "section": "Principle 6",
        "question": "Essential Indicator 7",
        "disclosure": "Total Scope 1 GHG emissions",
        "note": "Verify methodology, boundary and reporting period."
    },
    "Scope 2 Emissions": {
        "section": "Principle 6",
        "question": "Essential Indicator 7",
        "disclosure": "Total Scope 2 GHG emissions",
        "note": "Verify location/market-based method and reporting boundary."
    },
    "Scope 2 Location-Based Emissions": {
        "section": "Principle 6",
        "question": "Essential Indicator 7",
        "disclosure": "Location-based Scope 2 GHG emissions",
        "note": "Verify the location-based grid factor, boundary and reporting period."
    },
    "Scope 3 Emissions": {
        "section": "Principle 6",
        "question": "Leadership Indicator 2",
        "disclosure": "Total Scope 3 emissions and intensity",
        "note": "Leadership indicator; verify the relevant categories and boundary."
    },
    "Total Employees": {
        "section": "Section A",
        "question": "Question 20(a)",
        "disclosure": "Employee and worker details",
        "note": "Separate permanent/non-permanent employees and workers."
    },
    "Women Employees": {
        "section": "Section A",
        "question": "Question 20(a)",
        "disclosure": "Gender-wise employee and worker details",
        "note": "Verify the employee category and reporting denominator."
    },
    "Men Employees": {
        "section": "Section A",
        "question": "Question 20(a)",
        "disclosure": "Gender-wise employee and worker details",
        "note": "Verify the employee category and reporting denominator."
    },
    "Work-Related Injuries": {
        "section": "Principle 3",
        "question": "Essential Indicator 11",
        "disclosure": "Details of safety-related incidents",
        "note": "Separate employees and workers; verify injury definitions."
    },
    "Work-related Injuries": {
        "section": "Principle 3",
        "question": "Essential Indicator 11",
        "disclosure": "Details of safety-related incidents",
        "note": "Separate employees and workers; verify injury definitions."
    }
}


def map_to_brsr(records):
    mapped_records = []

    for record in records:
        indicator = record.get("indicator", "")

        mapping = BRSR_MAPPINGS.get(indicator)

        if mapping:
            mapped_record = record.copy()
            mapped_record.update(mapping)
            mapped_record["mapping_status"] = "Mapped - Review Required"
        else:
            mapped_record = record.copy()
            mapped_record.update({
                "section": "Not mapped",
                "question": "Not identified",
                "disclosure": "Manual mapping required",
                "note": "No matching BRSR mapping was found.",
                "mapping_status": "Unmapped"
            })

        mapped_records.append(mapped_record)

    return mapped_records
