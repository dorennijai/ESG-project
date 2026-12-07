
from datetime import datetime, timezone
from urllib.parse import urlparse

from ddgs import DDGS


# Domains we prefer for ESG research
PREFERRED_DOMAINS = [
    "sebi.gov.in",
    "mca.gov.in",
    "moef.gov.in",
    "beeindia.gov.in",
    "ghgprotocol.org",
    "globalreporting.org",
    "ifrs.org"
]


def normalize_url(url):
    """Normalize URLs to help identify duplicate search results."""

    return str(url or "").strip().rstrip("/")


def calculate_source_priority(url):
    """Give priority to official ESG and regulatory sources."""

    domain = urlparse(url).netloc.lower()
    domain = domain.removeprefix("www.")

    for preferred in PREFERRED_DOMAINS:
        if domain == preferred or domain.endswith("." + preferred):
            return "High"

    return "Standard"




def search_web(query, max_results=5):
    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not isinstance(max_results, int) or not 1 <= max_results <= 10:
        raise ValueError("max_results must be between 1 and 10.")

    search_backends = [
        "google",
        "yahoo",
        "duckduckgo",
        "brave",
        "bing",
        "mojeek",
        "yandex"
    ]

    all_results = []
    seen_urls = set()
    errors = []
    successful_backends = []

    for backend in search_backends:
        # Stop when we have collected enough unique results.
        if len(all_results) >= max_results:
            break

        remaining = max_results - len(all_results)

        try:
            search_results = list(
                DDGS(timeout=12).text(
                    query.strip(),
                    region="in-en",
                    max_results=remaining,
                    backend=backend
                )
            )

            if not search_results:
                errors.append(f"{backend}: No results returned")
                continue

            backend_added_results = 0

            for result in search_results:
                url = normalize_url(result.get("href"))

                if not url or url in seen_urls:
                    continue

                seen_urls.add(url)

                domain = (
                    urlparse(url)
                    .netloc.lower()
                    .removeprefix("www.")
                )

                all_results.append({
                    "title": result.get("title", ""),
                    "url": url,
                    "snippet": result.get("body", ""),
                    "domain": domain,
                    "source_priority": calculate_source_priority(url),
                    "source_type": "External Web Search",
                    "search_backend": backend,
                    "verification_status": "Not Yet Verified"
                })

                backend_added_results += 1

                if len(all_results) >= max_results:
                    break

            if backend_added_results > 0:
                successful_backends.append(backend)
            else:
                errors.append(f"{backend}: No new unique results")

        except Exception as error:
            errors.append(f"{backend}: {str(error)}")

    # Prioritize preferred and authoritative domains.
    all_results.sort(
        key=lambda item: item["source_priority"] != "High"
    )

    return {
        "query": query.strip(),
        "results": all_results,
        "total_results": len(all_results),
        "search_timestamp": datetime.now(timezone.utc).isoformat(),
        "search_backend": ", ".join(successful_backends) if successful_backends else None,
        "fallback_used": bool(
            successful_backends and successful_backends[0] != "google"
        ),
        "attempted_backends": [
            *successful_backends,
            *[
                error.split(":")[0]
                for error in errors
            ]
        ],
        "status": "Results Found" if all_results else "Search Failed",
        "error": " | ".join(errors) if errors else None
    }

def search_multiple_queries(queries, max_results=5):
    """
    Run multiple ESG search queries and combine unique results.
    """

    if not isinstance(queries, list) or not queries:
        raise ValueError("Provide at least one search query.")

    combined_results = []
    seen_urls = set()
    query_errors = []

    for query in queries:

        result = search_web(
            query,
            max_results=max_results
        )

        if result["status"] == "Search Failed":
            query_errors.append({
                "query": query,
                "error": result.get("error", "Unknown error")
            })
            continue

        for item in result["results"]:

            if item["url"] not in seen_urls:
                seen_urls.add(item["url"])

                combined_results.append({
                    **item,
                    "matched_query": query
                })

    return {
        "queries": queries,
        "results": combined_results,
        "total_results": len(combined_results),
        "errors": query_errors,
        "search_timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "status": (
            "Results Found"
            if combined_results
            else "No Results Found"
        )
    }
