
import re
import math
from collections import Counter


STOP_WORDS = {
    "the", "and", "for", "with", "from", "that", "this",
    "was", "were", "are", "is", "in", "on", "of", "to",
    "a", "an", "by", "as", "at", "be", "it", "or",
    "what", "which", "how", "much", "many", "company"
}


def tokenize(text):
    """Convert text into useful searchable words."""

    words = re.findall(r"[a-zA-Z0-9]+", text.lower())

    return [
        word for word in words
        if word not in STOP_WORDS and len(word) > 1
    ]


def split_into_chunks(text, chunk_size=1000, overlap=150):
    """Split long text into smaller overlapping passages."""

    if not text or not text.strip():
        return []

    text = re.sub(r"\s+", " ", text).strip()

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        # Avoid cutting a word in half.
        if end < len(text):
            space_position = text.rfind(" ", start, end)
            if space_position > start:
                end = space_position

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(end - overlap, start + 1)

    return chunks


def prepare_corpus(sources):
    """
    Convert source documents and webpages into searchable chunks.

    Each source should contain:
    - text or content
    - filename or source
    - page (optional)
    - url (optional)
    - source_type (optional)
    """

    corpus = []

    for source in sources:

        text = source.get("text") or source.get("content") or ""

        if not text.strip():
            continue

        chunks = split_into_chunks(text)

        for chunk_number, chunk in enumerate(chunks, start=1):

            corpus.append({
                "text": chunk,
                "source": source.get(
                    "filename",
                    source.get("source", "Unknown source")
                ),
                "page": source.get("page"),
                "url": source.get("url"),
                "source_type": source.get(
                    "source_type",
                    "Uploaded Document"
                ),
                "chunk_id": chunk_number,
                "tokens": tokenize(chunk)
            })

    return corpus


def calculate_tfidf_scores(query_tokens, corpus):
    """Calculate TF-IDF cosine similarity for each chunk."""

    if not corpus or not query_tokens:
        return [0.0] * len(corpus)

    document_frequency = Counter()

    for item in corpus:
        unique_tokens = set(item["tokens"])
        document_frequency.update(unique_tokens)

    total_documents = len(corpus)

    def create_vector(tokens):
        counts = Counter(tokens)
        total_terms = max(len(tokens), 1)

        vector = {}

        for word, count in counts.items():
            idf = math.log(
                (total_documents + 1) /
                (document_frequency[word] + 1)
            ) + 1

            tf = count / total_terms
            vector[word] = tf * idf

        return vector

    query_vector = create_vector(query_tokens)
    query_norm = math.sqrt(
        sum(value ** 2 for value in query_vector.values())
    )

    scores = []

    for item in corpus:

        document_vector = create_vector(item["tokens"])

        dot_product = sum(
            query_vector.get(word, 0) * document_vector.get(word, 0)
            for word in query_vector
        )

        document_norm = math.sqrt(
            sum(value ** 2 for value in document_vector.values())
        )

        if query_norm == 0 or document_norm == 0:
            similarity = 0.0
        else:
            similarity = dot_product / (
                query_norm * document_norm
            )

        scores.append(similarity)

    return scores


def retrieve_evidence(query, sources, top_k=5):
    """
    Retrieve relevant ESG evidence using hybrid text search.

    Combines:
    - TF-IDF similarity
    - Exact keyword matching
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not isinstance(top_k, int) or not 1 <= top_k <= 20:
        raise ValueError("top_k must be between 1 and 20.")

    corpus = prepare_corpus(sources)
    query_tokens = tokenize(query)
    query_terms = set(query_tokens)

    if not corpus:
        return {
            "status": "No Evidence",
            "query": query,
            "total_chunks": 0,
            "results": []
        }

    if not query_terms:
        raise ValueError("Search query contains no searchable keywords.")

    tfidf_scores = calculate_tfidf_scores(
        query_tokens,
        corpus
    )

    results = []

    for index, item in enumerate(corpus):

        document_terms = set(item["tokens"])

        matched_keywords = sorted(
            query_terms.intersection(document_terms)
        )

        keyword_score = (
            len(matched_keywords) / len(query_terms)
        )

        tfidf_score = tfidf_scores[index]

        # Hybrid score: statistical similarity + keyword coverage.
        combined_score = (
            0.70 * tfidf_score +
            0.30 * keyword_score
        )

        results.append({
            "text": item["text"],
            "source": item["source"],
            "page": item["page"],
            "url": item["url"],
            "source_type": item["source_type"],
            "chunk_id": item["chunk_id"],
            "tfidf_score": round(tfidf_score, 4),
            "keyword_score": round(keyword_score, 4),
            "relevance_score": round(combined_score, 4),
            "matched_keywords": ", ".join(matched_keywords)
        })

    results.sort(
        key=lambda item: item["relevance_score"],
        reverse=True
    )

    return {
        "status": "Evidence Found" if results else "No Evidence",
        "query": query,
        "total_chunks": len(corpus),
        "results": results[:top_k]
    }
