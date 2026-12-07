
from agents.research_agent import research_esg_topic


result = research_esg_topic(
    "Find official Indian government sources explaining "
    "BRSR reporting requirements for companies."
)

print("\nESG RESEARCH RESULTS")
print("--------------------")

print("\nQuestion:")
print(result["question"])

print("\nResearch Answer:")
print(result["answer"])

print("\nSources:")

for source in result["sources"]:
    print("\nTitle:", source["title"])
    print("URL:", source["url"])

print("\nTotal Sources:", result["source_count"])
print("Status:", result["research_status"])
print("Research Time:", result["research_timestamp"])
