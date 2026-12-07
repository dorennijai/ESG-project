
from agents.web_scraping_agent import scrape_webpage

url = "https://powermin.gov.in/static/uploads/2026/05/df68cb7bf21a7e46d1b01529930c137d.pdf"

result = scrape_webpage(url)

print("\nONLINE PDF SCRAPING TEST")
print("------------------------------")
print("Status:", result.get("status"))
print("Title:", result.get("title"))
print("Source Type:", result.get("source_type"))
print("HTTP Status:", result.get("http_status"))
print("Page Count:", result.get("page_count"))
print("Characters:", result.get("character_count"))
print("Robots:", result.get("robots_status"))
print("Message:", result.get("message"))

if result.get("status") == "Success":
    print("\nEXTRACTED PDF PREVIEW")
    print(result["content"][:2000])

    print("\nFIRST PAGE TEST")
    if result.get("pages"):
        print(result["pages"][0]["text"][:1000])
