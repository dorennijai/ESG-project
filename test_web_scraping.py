from agents.web_scraping_agent import scrape_webpage

url = "https://www.sebi.gov.in/"

result = scrape_webpage(url)

print("\nHTML WEB SCRAPING TEST")
print("-------------------------")
print("Status:", result.get("status"))
print("Title:", result.get("title"))
print("Source Type:", result.get("source_type"))
print("HTTP Status:", result.get("http_status"))
print("Characters:", result.get("character_count"))
print("Message:", result.get("message"))

if result.get("status") == "Success":
    print("\nEXTRACTED CONTENT PREVIEW")
    print(result["content"][:1500])