
from engines.compliance_checker import check_brsr_compliance

sample_data = [
    {
        "indicator": "Electricity Consumption",
        "reporting_period": "FY 2025–26"
    },
    {
        "indicator": "Diesel Consumption",
        "reporting_period": "FY 2024-25"
    },
    {
        "indicator": "LPG Consumption",
        "reporting_period": "Not identified"
    },
    {
        "indicator": "Water Withdrawal",
        "reporting_period": "FY 2025-26"
    }
]

results = check_brsr_compliance(
    structured_data=sample_data,
    ghg_records=[],
    reporting_year="2025-26"
)

print("\nREPORTING PERIOD COMPLIANCE TEST")
print("--------------------------------")

for result in results:

    print("\nRequirement:", result["requirement"])
    print("Evidence Found:", result["evidence_found"])
    print("Missing:", result["not_found_in_uploads"])
    print("Wrong Period:", result["period_mismatch"])
    print("Period Unknown:", result["period_not_identified"])
    print("Status:", result["status"])
