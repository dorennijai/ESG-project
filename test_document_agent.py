
from agents.document_agent import extract_document_metrics


sample_pages = [
    {
        "filename": "sample_sustainability_report.pdf",
        "page": 1,
        "text": """
        Sustainability Report FY 2025-26

        Purchased electricity consumption was
        1250000 kWh.

        Total water withdrawal was
        24000 kilolitres.

        Diesel consumed by company vehicles
        was 18500 litres.
        """
    }
]


result = extract_document_metrics(sample_pages)

print("\nDOCUMENT AGENT RESULTS")
print("----------------------")

print("Total metrics:", result["total_metrics"])
print("Total errors:", result["total_errors"])

for metric in result["metrics"]:
    print("\nMetric:", metric["indicator"])
    print("Value:", metric["value"])
    print("Unit:", metric["unit"])
    print("Period:", metric["reporting_period"])
    print("Source:", metric["filename"])
    print("Page:", metric["page"])
    print("Evidence:", metric["evidence"])

if result["errors"]:
    print("\nErrors:", result["errors"])
