
from agents.evidence_verification_agent import verify_all_metrics


source_pages = [
    {
        "filename": "sample_report.pdf",
        "page": 1,
        "text": (
            "Total water withdrawal was 24,000 kilolitres "
            "during FY 2025-26."
        )
    }
]

metrics = [
    {
        "indicator": "Water Withdrawal",
        "value": 24000,
        "unit": "kilolitres",
        "filename": "sample_report.pdf",
        "page": 1,
        "evidence": (
            "Total water withdrawal was 24,000 kilolitres "
            "during FY 2025-26."
        )
    }
]

result = verify_all_metrics(metrics, source_pages)

print("\nEVIDENCE VERIFICATION RESULTS")
print("-----------------------------")
print("Total checked:", result["total_checked"])
print("Verified:", result["verified"])
print("Partial:", result["partial"])
print("Failed:", result["failed"])

for record in result["results"]:
    print("\n", record)
