
import pymupdf
from agents.web_scraping_agent import extract_pdf_content

pdf_path = "sample.pdf"

with open(pdf_path, "rb") as file:
    pdf_bytes = file.read()

result = extract_pdf_content(pdf_bytes)

print("\nLOCAL PDF EXTRACTION TEST")
print("------------------------------")
print("Title:", result["title"])
print("Pages:", result["page_count"])
print("Characters:", result["character_count"])

print("\nFIRST PAGE:")
if result["pages"]:
    print(result["pages"][0]["text"][:1000])

from agents.rag_agent import retrieve_evidence

pdf_sources = [
    {
        "filename": "sample.pdf",
        "page": page["page"],
        "text": page["text"],
        "source_type": "Online PDF"
    }
    for page in result["pages"]
]

rag_result = retrieve_evidence(
    query="What was the electricity consumption?",
    sources=pdf_sources,
    top_k=3
)

print("\nPDF TO RAG INTEGRATION TEST")
print("------------------------------")

for item in rag_result["results"]:
    print("\nSource:", item["source"])
    print("Page:", item["page"])
    print("Score:", item["relevance_score"])
    print("Evidence:", item["text"][:500])


from engines.structured_extractor import extract_structured_metrics

# Convert extracted PDF pages into structured ESG metrics.
structured_pages = [
    {
        "filename": "sample.pdf",
        "page": page["page"],
        "text": page["text"]
    }
    for page in result["pages"]
]

metrics = extract_structured_metrics(structured_pages)

print("\nSTRUCTURED ESG METRIC EXTRACTION TEST")
print("----------------------------------------")
print("Total Metrics Extracted:", len(metrics))

for metric in metrics:

    print("\nIndicator:", metric["indicator"])
    print("Value:", metric["value"])
    print("Unit:", metric["unit"])
    print("Reporting Period:", metric["reporting_period"])
    print("Source:", metric["filename"])
    print("Page:", metric["page"])
    print("Evidence:", metric["evidence"])
    print("Status:", metric["status"])
