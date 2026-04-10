import asyncio
import logging
import re
from pathlib import Path
from typing import Annotated

from pydantic import Field
from fastmcp import FastMCP

from core.timeout import with_timeout

logger = logging.getLogger(__name__)
rag_server = FastMCP("RAG")

_collection = None
_init_lock = asyncio.Lock()


# Domain term expansions to boost short, jargon-heavy queries
# Maps user terms to additional context the embedding model needs
_QUERY_EXPANSIONS = {
    "ifa_llvar": "ASCII variable length packager class jPOS field encoding",
    "ifb_llhex": "BCD binary hex packager class jPOS field encoding",
    "ifa_numeric": "ASCII fixed numeric packager class jPOS",
    "ifb_numeric": "BCD fixed numeric packager class jPOS",
    "if_char": "fixed character packager class jPOS terminal merchant",
    "qmux": "QMUX queue multiplexer message routing jPOS",
    "q2": "Q2 jPOS container deploy descriptor XML",
    "stan": "system trace audit number STAN field 11 transaction identifier",
    "track 2": "track 2 magnetic stripe data card field 35 PAN expiration",
    "track 1": "track 1 magnetic stripe data card field 45",
    "mti": "message type indicator MTI 4-digit version class function origin",
    "pan": "primary account number PAN field 2 card number",
    "bitmap": "bitmap field 1 ISO 8583 bit positions data elements",
    "pkcs": "encryption cryptography key management",
    "emv": "EMV ICC chip card field 55 TLV tags",
    "lllvar": "variable length LLLVAR 3-digit length prefix",
    "llvar": "variable length LLVAR 2-digit length prefix",
    "iso 8583": "ISO 8583 financial transaction message standard payment",
    "jpos": "jPOS Java open-source ISO 8583 framework payment",
}


def _expand_query(query: str) -> str:
    """
    Expand short or jargon-heavy queries with related terms before embedding.

    The mpnet model produces better cosine similarity when the query has
    enough context to disambiguate. "field 35" alone is too sparse;
    "field 35 Track 2 magnetic stripe data" matches much better.

    Returns the original query unchanged if no expansions apply or if the
    query is already long (>15 words).
    """
    word_count = len(query.split())
    if word_count > 15:
        return query  # already detailed enough

    lower = query.lower()
    expansions = []
    for term, expansion in _QUERY_EXPANSIONS.items():
        if term in lower and expansion.lower() not in lower:
            expansions.append(expansion)

    # Add field-specific context: "field 35" → "field 35 (Track 2 Data)"
    field_match = re.search(r"\b(?:field|de|bit)\s*(\d{1,3})\b", lower)
    if field_match:
        # We don't import iso_fields here to avoid coupling. The expansion
        # term is enough to push the embedding toward field-related chunks.
        expansions.append(f"ISO 8583 data element field number {field_match.group(1)}")

    if not expansions:
        return query

    return query + " " + " ".join(expansions)


async def _get_collection():
    """Lazy initialization — importing rag_server doesn't trigger model download."""
    global _collection
    if _collection is not None:
        return _collection
    async with _init_lock:
        if _collection is not None:
            return _collection
        import chromadb
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

        chroma_path = Path(__file__).parent.parent / "knowledge" / "chroma_db"
        if not chroma_path.exists():
            return None
        embed_fn = SentenceTransformerEmbeddingFunction(model_name="all-mpnet-base-v2")
        client = chromadb.PersistentClient(path=str(chroma_path))
        _collection = client.get_or_create_collection(
            name="jpos_docs",
            embedding_function=embed_fn,
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(f"RAG ready: {_collection.count()} chunks indexed")
        return _collection


@rag_server.tool
@with_timeout(15.0)
async def search_jpos(
    query: Annotated[
        str,
        Field(
            description="Natural language question about jPOS configuration or usage.",
            min_length=5,
        ),
    ],
) -> list:
    """
    Search jPOS documentation using semantic similarity.

    Returns up to 5 matches with source, section, page, and similarity score.
    Scores are calibrated for the all-mpnet-base-v2 embedding model:
    - strong  >= 0.55  (direct answer expected in chunk)
    - good    >= 0.40  (relevant context, may need synthesis)
    - partial >= 0.25  (tangentially related)
    Chunks below 0.25 are filtered out as noise.

    Short or acronym-heavy queries are automatically expanded with related
    terms before embedding to improve recall on jargon-specific questions.

    Why return raw chunks instead of summarizing: the calling LLM can reason
    about conflicting chunks, notice version differences, and assess confidence
    from similarity scores. Pre-summarizing loses this nuance.
    """
    col = await _get_collection()
    if col is None:
        return [
            {
                "error": "Knowledge base not initialized.",
                "suggestion": "Run: uv run python knowledge/ingest.py",
            }
        ]
    if col.count() == 0:
        return [
            {
                "error": "Knowledge base is empty.",
                "suggestion": "Run: uv run python knowledge/ingest.py",
            }
        ]

    expanded = _expand_query(query)
    if expanded != query:
        logger.debug(f"Expanded query: {query!r} -> {expanded!r}")

    results = col.query(query_texts=[expanded], n_results=min(5, col.count()))
    return [
        {
            "chunk": results["documents"][0][i],
            "source": results["metadatas"][0][i].get("source", "Unknown"),
            "section": results["metadatas"][0][i].get("section", ""),
            "page": results["metadatas"][0][i].get("page", ""),
            "score": round(1.0 - results["distances"][0][i], 3),
            "quality": (
                "strong"
                if (1 - results["distances"][0][i]) >= 0.55
                else "good" if (1 - results["distances"][0][i]) >= 0.40 else "partial"
            ),
        }
        for i in range(len(results["documents"][0]))
        if (1 - results["distances"][0][i]) >= 0.25  # filter noise
    ]
