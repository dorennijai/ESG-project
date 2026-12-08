
from datetime import datetime, timezone

from engines.llm_client import client, MODEL


def research_esg_topic(research_question):
    """
    Research an ESG topic using Gemini with Google Search grounding.

    Returns:
        research_answer: Gemini's research summary.
        sources: URLs and titles returned by Gemini citations.
        research_timestamp: Time the research was performed.
    """

    if client is None:
        raise RuntimeError("Gemini API key is missing.")

    if not research_question or not research_question.strip():
        raise ValueError("Research question cannot be empty.")

    prompt = f"""
You are an ESG web research agent.

Research the following question using Google Search.

RESEARCH QUESTION:
{research_question}

Research instructions:

1. Prioritize official government, regulatory, company and
   recognized standards-body sources.
2. Prefer primary sources over news articles or blogs.
3. Clearly distinguish verified facts from interpretations.
4. Include relevant dates and reporting periods.
5. Do not invent statistics, disclosures or source URLs.
6. If reliable evidence is unavailable, say so.
7. Do not treat general industry information as proof
   of a particular company's ESG performance.
8. Summarize findings clearly and concisely.
"""

    try:
        interaction = client.interactions.create(
            model=MODEL,
            input=prompt,
            tools=[
                {"type": "google_search"}
            ]
        )
    except Exception as error:
        return {
            "question": research_question,
            "answer": (
                "External research is unavailable. "
                f"The provider returned: {error}"
            ),
            "sources": [],
            "source_count": 0,
            "research_timestamp": datetime.now(timezone.utc).isoformat(),
            "research_status": "Provider unavailable",
            "provider_error": str(error)
        }

    answer = interaction.output_text

    if not answer:
        raise RuntimeError("Gemini returned an empty research response.")

    sources = []
    seen_urls = set()

    # Extract source citations from Gemini response annotations
    for step in getattr(interaction, "steps", []) or []:

        if getattr(step, "type", None) != "model_output":
            continue

        for content in getattr(step, "content", []) or []:

            if getattr(content, "type", None) != "text":
                continue

            annotations = getattr(content, "annotations", []) or []

            for annotation in annotations:

                if getattr(annotation, "type", None) != "url_citation":
                    continue

                url = getattr(annotation, "url", None)
                title = getattr(annotation, "title", None)

                if url and url not in seen_urls:

                    seen_urls.add(url)

                    sources.append({
                        "title": title or "Untitled source",
                        "url": url
                    })

    return {
        "question": research_question,
        "answer": answer,
        "sources": sources,
        "source_count": len(sources),
        "research_timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "research_status": (
            "Sources Found" if sources else "No Source Citations Returned"
        )
    }
