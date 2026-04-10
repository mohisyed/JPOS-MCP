import asyncio
import logging
from pathlib import Path
from typing import Annotated

from pydantic import Field
from fastmcp import FastMCP

from core.timeout import with_timeout

logger = logging.getLogger(__name__)
rag_server = FastMCP("RAG")

_collection = None
_init_lock = asyncio.Lock()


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
    Returns top 3 matches with source, section, page, and similarity score.
    Scores: 0.9+ = very strong, 0.7-0.9 = good, 0.5-0.7 = partial.

    Why return raw chunks instead of summarizing: Claude can reason about
    conflicting chunks, notice version differences, and assess confidence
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

    results = col.query(query_texts=[query], n_results=min(5, col.count()))
    # Quality thresholds calibrated for all-mpnet-base-v2:
    # 0.55+ = strong (direct answer), 0.40-0.55 = good (relevant context),
    # 0.25-0.40 = partial (tangential), <0.25 = filter out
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
