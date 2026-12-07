
from agents.web_search_agent import (
    search_web,
    search_multiple_queries
)


print("\nSINGLE QUERY TEST")
print("=================")

result = search_web(
    "India BRSR reporting requirements SEBI",
    max_results=5
)

print("Status:", result["status"])
print("Total Results:", result["total_results"])

for item in result["results"]:

    print("\nTitle:", item["title"])
    print("URL:", item["url"])
    print("Domain:", item["domain"])
    print("Priority:", item["source_priority"])
    print("Snippet:", item["snippet"])


print("\nMULTIPLE QUERY TEST")
print("===================")

multi_result = search_multiple_queries(
    [
        "India BRSR reporting requirements",
        "GHG Protocol Scope 1 Scope 2 emissions",
        "GRI sustainability reporting standards"
    ],
    max_results=3
)

print("Status:", multi_result["status"])
print("Total Unique Results:", multi_result["total_results"])
print("Search Errors:", len(multi_result["errors"]))
