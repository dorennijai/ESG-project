import requests
import pymupdf
import ipaddress
import socket

from bs4 import BeautifulSoup
from urllib.parse import urlparse, urljoin
from urllib.robotparser import RobotFileParser
from datetime import datetime, timezone


USER_AGENT = "ESGResearchBot/1.0"
MAX_REDIRECTS = 5


def validate_url(url):
    """Validate URLs and reject local or private IP addresses."""

    if not isinstance(url, str) or not url.strip():
        raise ValueError("URL cannot be empty.")

    url = url.strip()
    parsed = urlparse(url)

    if parsed.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS URLs are allowed.")

    if not parsed.hostname:
        raise ValueError("Invalid URL: hostname is missing.")

    if parsed.username or parsed.password:
        raise ValueError("URLs containing login credentials are not allowed.")

    hostname = parsed.hostname.lower()

    if hostname == "localhost" or hostname.endswith(".localhost"):
        raise ValueError("Localhost URLs are not allowed.")

    try:
        ip = ipaddress.ip_address(hostname)
    except ValueError:
        try:
            addresses = {
                socket.getaddrinfo(hostname, None)[item][4][0]
                for item in range(len(socket.getaddrinfo(hostname, None)))
            }
        except socket.gaierror as error:
            raise ValueError(f"Could not resolve hostname: {error}")
        for address in addresses:
            resolved_ip = ipaddress.ip_address(address)
            if not resolved_ip.is_global:
                raise ValueError(
                    "Host resolves to a private or non-public IP address."
                )
        ip = ipaddress.ip_address(next(iter(addresses)))

    if ip is not None and not ip.is_global:
        raise ValueError("Private or non-public IP addresses are not allowed.")

    return url


def safe_get(url, timeout=15):
    """Follow a limited number of redirects after validating each URL."""

    current_url = validate_url(url)

    for redirect_number in range(MAX_REDIRECTS + 1):

        response = requests.get(
            current_url,
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
            allow_redirects=False
        )

        if response.status_code not in (301, 302, 303, 307, 308):
            return response

        location = response.headers.get("Location")

        if not location:
            raise ValueError("Redirect response has no destination.")

        if redirect_number == MAX_REDIRECTS:
            raise ValueError("Maximum redirect limit exceeded.")

        next_url = urljoin(current_url, location)
        current_url = validate_url(next_url)

    raise ValueError("Unable to retrieve URL.")


def check_robots_permission(url):
    """Check whether the website permits our crawler."""

    parsed = urlparse(url)
    robots_url = f"{parsed.scheme}://{parsed.netloc}/robots.txt"

    try:
        response = safe_get(robots_url, timeout=10)

        # A 404 means no robots.txt file is published.
        if response.status_code == 404:
            return True, "No robots.txt file found (HTTP 404)."

        if response.status_code != 200:
            return False, (
                f"Could not verify robots.txt "
                f"(HTTP {response.status_code})."
            )

        parser = RobotFileParser()
        parser.parse(response.text.splitlines())

        allowed = parser.can_fetch(USER_AGENT, url)

        if not allowed:
            return False, (
                "Website robots.txt does not permit this page to be scraped."
            )

        return True, "Scraping permitted by robots.txt."

    except requests.RequestException as error:
        return False, f"Robots check failed: {str(error)}"

    except Exception as error:
        return False, f"Robots check failed: {str(error)}"


def extract_pdf_content(pdf_bytes):
    """Extract text from every page of an online PDF."""

    document = pymupdf.open(
    stream=pdf_bytes,
    filetype="pdf"
)

    pages = []
    combined_text = []

    try:
        for page_number, page in enumerate(document, start=1):

            page_text = page.get_text("text").strip()

            pages.append({
                "page": page_number,
                "text": page_text
            })

            if page_text:
                combined_text.append(
                    f"[Page {page_number}]\n{page_text}"
                )

        return {
            "title": document.metadata.get("title") or "Online PDF Document",
            "content": "\n\n".join(combined_text),
            "pages": pages,
            "page_count": len(document),
            "character_count": sum(
                len(page["text"]) for page in pages
            )
        }

    finally:
        document.close()


def extract_html_content(html):
    """Extract readable text from an HTML webpage."""

    soup = BeautifulSoup(html, "html.parser")

    for element in soup([
        "script",
        "style",
        "nav",
        "footer",
        "header",
        "aside",
        "noscript"
    ]):
        element.decompose()

    title = (
        soup.title.get_text(strip=True)
        if soup.title
        else "Untitled webpage"
    )

    main_content = (
        soup.find("main")
        or soup.find("article")
        or soup.body
        or soup
    )

    text = main_content.get_text(
        separator="\n",
        strip=True
    )

    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    extracted_text = "\n".join(lines)

    return {
        "title": title,
        "content": extracted_text,
        "character_count": len(extracted_text)
    }


def scrape_webpage(url):
    """Fetch and extract content from an HTML webpage or online PDF."""

    try:
        url = validate_url(url)

        allowed, robots_message = check_robots_permission(url)

        if not allowed:
            return {
                "status": "Blocked",
                "url": url,
                "message": robots_message
            }

        response = safe_get(url, timeout=30)
        response.raise_for_status()

        content_type = response.headers.get(
            "Content-Type", ""
        ).lower()

        is_pdf = (
            "application/pdf" in content_type
            or urlparse(response.url).path.lower().endswith(".pdf")
            or response.content.startswith(b"%PDF")
        )

        if is_pdf:

            extracted = extract_pdf_content(response.content)

            if not extracted["content"]:
                return {
                    "status": "Empty Content",
                    "url": response.url,
                    "message": (
                        "PDF downloaded, but no readable text was found. "
                        "The PDF may be scanned and require OCR."
                    )
                }

            source_type = "PDF"

        elif "text/html" in content_type:

            extracted = extract_html_content(response.text)

            if not extracted["content"]:
                return {
                    "status": "Empty Content",
                    "url": response.url,
                    "message": "No readable webpage text was found."
                }

            source_type = "HTML"

        else:

            return {
                "status": "Unsupported Content",
                "url": response.url,
                "message": (
                    f"Unsupported content type: {content_type}"
                )
            }

        return {
            "status": "Success",
            "url": response.url,
            "title": extracted["title"],
            "content": extracted["content"],
            "character_count": extracted["character_count"],
            "source_type": source_type,
            "pages": extracted.get("pages", []),
            "page_count": extracted.get("page_count"),
            "http_status": response.status_code,
            "robots_status": robots_message,
            "retrieved_at": datetime.now(timezone.utc).isoformat()
        }

    except Exception as error:

        return {
            "status": "Failed",
            "url": url,
            "message": str(error)
        }
