
from engines.compliance_checker import check_brsr_compliance

# Sample results from our structured extraction test.
structured_data = [
    {"indicator": "Electricity Consumption"},
    {"indicator": "Diesel Consumption"},
    {"indicator": "LPG Consumption"},
    {"indicator": "Water Withdrawal"},
    {"indicator": "Waste Generated"},
    {"indicator": "Waste Recycled"},
    {"indicator": "Scope 1 Emissions"},
    {"indicator": "Scope 2 Location-Based Emissions"}
]

results = check_brsr_compliance(
    structured_data=structured_data,
    ghg_records=[]
)

print("\nBRSR COMPLIANCE CHECKER TEST")
print("--------------------------------")

for result in results:

    print("\nRequirement:", result["requirement"])
    print("Principle:", result["principle"])
    print("Reference:", result["reference"])
    print("Evidence Found:", result["evidence_found"])
    print("Missing:", result["not_found_in_uploads"])
    print("Status:", result["status"])

# ------------------------------------------
# TEST 2: MISSING EVIDENCE
# ------------------------------------------

print("\n\nMISSING EVIDENCE TEST")
print("--------------------------------")

incomplete_data = [
    {"indicator": "Electricity Consumption"},
    {"indicator": "Water Withdrawal"},
    {"indicator": "Scope 1 Emissions"},
    {"indicator": "Waste Generated"}
]

incomplete_results = check_brsr_compliance(
    structured_data=incomplete_data,
    ghg_records=[]
)

for result in incomplete_results:

    print("\nRequirement:", result["requirement"])
    print("Evidence Found:", result["evidence_found"])
    print("Missing:", result["not_found_in_uploads"])
    print("Status:", result["status"])
