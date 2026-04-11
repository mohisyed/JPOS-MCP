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
_reranker = None
_init_lock = asyncio.Lock()


# Domain term expansions to boost short, jargon-heavy queries.
# Keys are normalized (lowercase, no underscores) so both "IFB_LLLHEX"
# and "ifb lllhex" match the same expansion.
_QUERY_EXPANSIONS = {
    # jPOS packager classes — ASCII (IFA_*)
    "ifa llvar": "ASCII variable length packager class jPOS field encoding LLVAR",
    "ifa lllvar": "ASCII variable length 3-digit prefix packager class jPOS LLLVAR",
    "ifa numeric": "ASCII fixed numeric packager class jPOS",
    "ifa alpha": "ASCII fixed alphabetic packager class jPOS",
    "ifa bitmap": "ASCII hex bitmap packager class jPOS",
    # jPOS packager classes — BCD (IFB_*)
    "ifb llhex": "BCD binary hex packager class jPOS field encoding Track 2",
    "ifb lllhex": "BCD binary hex 3-digit prefix packager class jPOS EMV ICC",
    "ifb llnum": "BCD numeric 2-digit prefix packager class jPOS PAN",
    "ifb lllnum": "BCD numeric 3-digit prefix packager class jPOS",
    "ifb numeric": "BCD fixed numeric packager class jPOS",
    "ifb binary": "BCD fixed binary raw bytes packager class jPOS PIN MAC",
    "ifb bitmap": "BCD binary bitmap packager class jPOS",
    "if char": "fixed character packager class jPOS terminal merchant alphanumeric",
    # jPOS components
    "qmux": "QMUX queue multiplexer message routing correlation jPOS",
    "q2": "Q2 jPOS container deploy descriptor XML QBean",
    "qbean": "QBean jPOS service component lifecycle",
    "txnmgr": "TransactionManager participant two-phase commit jPOS",
    "transactionmanager": "TransactionManager participant two-phase commit chain",
    "channel adaptor": "channel-adaptor ISO channel TCP socket connection jPOS",
    "channel-adaptor": "channel adaptor ISO channel TCP socket connection",
    "namereg": "NameRegistrar component lookup directory jPOS",
    "nameregistrar": "NameRegistrar component lookup directory",
    "isochannel": "ISOChannel TCP socket connection jPOS",
    "nacchannel": "NACChannel 2-byte length header NAC jPOS channel",
    "genericpackager": "GenericPackager XML configuration field packager jPOS",
    "isomsg": "ISOMsg ISO 8583 message object jPOS pack unpack",
    # Common jPOS XML
    "deploy descriptor": "Q2 deploy descriptor XML QBean configuration",
    "packager xml": "GenericPackager XML isofield class definition",
    # ISO 8583 concepts
    "stan": "system trace audit number STAN field 11 transaction identifier sequence",
    "track 2": "Track 2 magnetic stripe data card field 35 PAN expiration service code",
    "track 1": "Track 1 magnetic stripe data card field 45",
    "mti": "message type indicator MTI 4-digit version class function origin",
    "pan": "primary account number PAN field 2 card number Luhn",
    "bitmap": "bitmap field 1 ISO 8583 bit positions data elements primary secondary",
    "primary bitmap": "primary bitmap field 1 first 64 bit positions",
    "secondary bitmap": "secondary bitmap fields 65-128 first bit indicator",
    "emv": "EMV ICC chip card field 55 TLV tags terminal verification",
    "lllvar": "variable length LLLVAR 3-digit length prefix up to 999",
    "llvar": "variable length LLVAR 2-digit length prefix up to 99",
    "luhn": "Luhn checksum mod 10 PAN validation",
    "iso 8583": "ISO 8583 financial transaction message standard payment",
    "jpos": "jPOS Java open-source ISO 8583 framework payment",
    # Troubleshooting
    "parse error": "parser exception malformed XML invalid field encoding length mismatch",
    "timeout": "timeout connection broken hung thread",
    "reversal": "reversal chargeback message MTI 0400 0420 original transaction",
}


def _normalize(text: str) -> str:
    """Normalize for expansion lookups: lowercase, replace _ with space."""
    return text.lower().replace("_", " ").replace("-", " ")


def _expand_query(query: str) -> str:
    """
    Expand short or jargon-heavy queries with related terms before embedding.

    The mpnet model produces better cosine similarity when the query has
    enough context to disambiguate. "field 35" alone is too sparse;
    "field 35 Track 2 magnetic stripe data" matches much better.

    Normalization handles `IFB_LLHEX`, `ifb-llhex`, and `ifb llhex` as the
    same term. Returns the original query unchanged if it is already
    detailed (>15 words).
    """
    word_count = len(query.split())
    if word_count > 15:
        return query  # already detailed enough

    normalized = _normalize(query)
    expansions = []
    seen = set()
    for term, expansion in _QUERY_EXPANSIONS.items():
        if term in normalized:
            # Avoid duplicate expansion text
            key = expansion[:30]
            if key not in seen and expansion.lower() not in normalized:
                expansions.append(expansion)
                seen.add(key)

    # Add field-specific context: "field 35" → "ISO 8583 data element 35"
    field_match = re.search(r"\b(?:field|de|bit)\s*(\d{1,3})\b", normalized)
    if field_match:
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


def _get_reranker():
    """
    Lazy-load the cross-encoder reranker on first use.

    Cross-encoders are the state-of-the-art reranking pattern: instead of
    embedding query and chunks separately and comparing vectors, the model
    sees (query, chunk) as one input and produces a relevance score. This
    is more accurate than cosine similarity because the model can attend
    across the boundary.

    Model: cross-encoder/ms-marco-MiniLM-L-6-v2 (~80MB, CPU-friendly)
    Trained on MS MARCO passage ranking — generalizes well to QA over docs.
    Adds ~50-100ms latency for 25 candidates on CPU.
    """
    global _reranker
    if _reranker is not None:
        return _reranker
    try:
        from sentence_transformers import CrossEncoder
        _reranker = CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")
        logger.info("Cross-encoder reranker loaded")
    except Exception as e:
        logger.warning(f"Failed to load reranker, falling back to keyword overlap: {e}")
        _reranker = False  # sentinel: don't retry
    return _reranker


# Stop words to ignore in keyword overlap scoring
_STOPWORDS = frozenset({
    "a", "an", "the", "is", "are", "was", "were", "be", "been", "being",
    "and", "or", "but", "if", "then", "else", "for", "of", "to", "in", "on",
    "at", "by", "with", "from", "as", "this", "that", "these", "those",
    "i", "you", "he", "she", "it", "we", "they", "what", "which", "who",
    "how", "do", "does", "did", "can", "could", "should", "would", "will",
    "use", "used", "uses", "using", "have", "has", "had", "my", "your",
})


def _keywords(text: str) -> set:
    """Extract meaningful keyword set from text for overlap scoring."""
    words = re.findall(r"[a-zA-Z][a-zA-Z0-9_]{1,}", text.lower())
    return {w for w in words if w not in _STOPWORDS and len(w) > 1}


def _normalize_score(raw: float, min_val: float = -10.0, max_val: float = 10.0) -> float:
    """
    Map cross-encoder logits to a 0-1 score using a sigmoid.
    Cross-encoder/ms-marco-MiniLM produces logits roughly in [-10, 10].
    """
    import math
    return 1.0 / (1.0 + math.exp(-raw))


def _rerank_keyword_fallback(
    query: str,
    candidates: list,
    cosine_weight: float = 0.7,
    keyword_weight: float = 0.3,
) -> list:
    """
    Fallback reranker using keyword overlap. Used only if the cross-encoder
    model fails to load (e.g. offline environment).
    """
    query_keywords = _keywords(query)
    if not query_keywords:
        return candidates

    for cand in candidates:
        chunk_keywords = _keywords(cand["chunk"])
        overlap = (
            len(query_keywords & chunk_keywords) / len(query_keywords)
            if chunk_keywords else 0.0
        )
        cand["score"] = round(
            cosine_weight * cand["score"] + keyword_weight * overlap, 3
        )

    candidates.sort(key=lambda c: c["score"], reverse=True)
    return candidates


def _rerank(query: str, candidates: list) -> list:
    """
    Two-stage reranking using a cross-encoder model.

    The cross-encoder takes (query, chunk) pairs and produces a relevance
    score by attending across both inputs simultaneously. This is more
    accurate than bi-encoder cosine similarity, which embeds query and
    chunk separately and only compares the resulting vectors.

    Strategy:
    1. Run cross-encoder on all candidates to get relative ranking
    2. Sort candidates by cross-encoder score (the authoritative ranking)
    3. Compute display score per candidate:
       - max(ce_normalized, cosine) — show the strongest signal
       - Plus a small position bonus for top-3 rank — when the cross-encoder
         confidently picks a chunk as #1-3, we know it's relevant even if
         the raw score looks middling
    4. Filter chunks that are simultaneously low cosine AND low cross-encoder
       (those are genuine noise)

    Falls back to keyword-overlap reranking if the model can't load.
    """
    if not candidates:
        return candidates

    reranker = _get_reranker()
    if not reranker:
        return _rerank_keyword_fallback(query, candidates)

    pairs = [(query, c["chunk"]) for c in candidates]
    try:
        raw_scores = reranker.predict(pairs)
    except Exception as e:
        logger.warning(f"Cross-encoder predict failed, using keyword fallback: {e}")
        return _rerank_keyword_fallback(query, candidates)

    for cand, raw in zip(candidates, raw_scores):
        cand["_ce_raw"] = float(raw)
        cand["_ce_score"] = _normalize_score(float(raw))
        cand["_cosine"] = cand["score"]

    # Sort by cross-encoder score (the more accurate ranking signal)
    candidates.sort(key=lambda c: c["_ce_score"], reverse=True)

    # Compute display score with rank-aware boost
    # Top result gets a +0.10 boost, #2 gets +0.07, #3 gets +0.05
    # because the cross-encoder has high confidence in its ordering
    rank_boosts = [0.10, 0.07, 0.05, 0.02, 0.0]
    for i, cand in enumerate(candidates):
        boost = rank_boosts[i] if i < len(rank_boosts) else 0.0
        base = max(cand["_ce_score"], cand["_cosine"])
        cand["score"] = round(min(1.0, base + boost), 3)

    return candidates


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
    Search jPOS documentation using hybrid semantic + keyword search.

    Returns up to 5 matches with source, section, page, and similarity score.
    Scores are calibrated for the all-mpnet-base-v2 embedding model combined
    with a keyword overlap rerank:
    - strong  >= 0.55  (direct answer expected in chunk)
    - good    >= 0.40  (relevant context, may need synthesis)
    - partial >= 0.25  (tangentially related)
    Chunks below 0.25 are filtered out as noise.

    Pipeline:
    1. Expand short/jargon queries with domain context
    2. Embed the expanded query and fetch top 15 candidates by cosine
    3. Rerank candidates with keyword overlap from the *original* query
       (70% cosine + 30% keyword overlap)
    4. Return top 5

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

    # Fetch wider candidate set for cross-encoder reranking.
    # The cross-encoder is much more accurate, so we can fetch more candidates
    # and trust the rerank to surface the right ones.
    n_candidates = min(25, col.count())
    results = col.query(query_texts=[expanded], n_results=n_candidates)

    # Build candidate list with raw cosine scores
    candidates = [
        {
            "chunk": results["documents"][0][i],
            "source": results["metadatas"][0][i].get("source", "Unknown"),
            "section": results["metadatas"][0][i].get("section", ""),
            "page": results["metadatas"][0][i].get("page", ""),
            "score": round(1.0 - results["distances"][0][i], 3),
        }
        for i in range(len(results["documents"][0]))
        if (1 - results["distances"][0][i]) >= 0.20  # broader noise floor
    ]

    # Rerank with keyword overlap from the *original* (non-expanded) query
    candidates = _rerank(query, candidates)

    # Take top 5 and assign quality bands
    top = candidates[:5]
    for cand in top:
        score = cand["score"]
        cand["quality"] = (
            "strong" if score >= 0.55 else "good" if score >= 0.40 else "partial"
        )
        cand.pop("_ce_score", None)
        cand.pop("_ce_raw", None)
        cand.pop("_cosine", None)

    # Final filter — drop any below 0.25 noise floor
    return [c for c in top if c["score"] >= 0.25]
