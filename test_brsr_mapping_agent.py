
from agents.brsr_mapping_agent import review_brsr_mapping


metric = {
    "indicator": "Water Withdrawal",
    "value": 24000,
    "unit": "kilolitres",
    "reporting_period": "FY 2025-26",
    "evidence": "Water withdrawal was 24,000 kilolitres."
}

candidate_mapping = {
    "section": "Principle 6",
    "question": "Essential Indicator 3",
    "disclosure": "Water withdrawal"
}


result = review_brsr_mapping(
    metric,
    candidate_mapping
)

print("\nGEMINI BRSR MAPPING REVIEW")
print("-------------------------")

for key, value in result.items():
    print(f"{key}: {value}")
