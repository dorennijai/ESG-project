
from agents.rag_agent import retrieve_evidence


# Sample evidence sources for testing.
# Later, we will replace these samples with actual uploaded documents.

sample_sources = [
    {
        "filename": "annual_report.pdf",
        "page": 12,
        "source_type": "Uploaded PDF",
        "text": """
        During FY 2025-26, the company consumed
        1,250,000 kWh of electricity across its facilities.
        Electricity consumption was monitored monthly.
        """
    },
    {
        "filename": "environment_report.pdf",
        "page": 18,
        "source_type": "Uploaded PDF",
        "text": """
        The company withdrew 24,000 kilolitres of water
        during FY 2025-26. Water recycling initiatives
        were implemented at manufacturing facilities.
        """
    },
    {
        "filename": "energy_report.docx",
        "page": 4,
        "source_type": "Uploaded Word Document",
        "text": """
        Diesel consumption during FY 2025-26 was
        18,500 litres. Diesel was used in company
        generators and operational vehicles.
        """
    }
]


query = "What was the electricity consumption in FY 2025-26?"

result = retrieve_evidence(
    query=query,
    sources=sample_sources,
    top_k=3
)


print("\nESG RAG AGENT TEST")
print("------------------------------")
print("Query:", result["query"])
print("Status:", result["status"])
print("Total chunks:", result["total_chunks"])

print("\nRETRIEVED EVIDENCE")

for item in result["results"]:

    print("\nSource:", item["source"])
    print("Page:", item["page"])
    print("Relevance:", item["relevance_score"])
    print("Matched keywords:", item["matched_keywords"])
    print("Evidence:", item["text"])
