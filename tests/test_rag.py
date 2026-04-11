import pytest
from unittest.mock import patch, AsyncMock
from servers.rag import search_jpos, _expand_query


def test_expand_query_adds_field_context():
    """Field number queries should get field context added."""
    expanded = _expand_query("How does field 35 work?")
    assert "data element" in expanded
    assert "35" in expanded


def test_expand_query_expands_jpos_classes():
    """jPOS class names should expand to encoding context."""
    expanded = _expand_query("IFA_LLVAR")
    assert "ASCII" in expanded
    assert "packager" in expanded.lower()


def test_expand_query_expands_acronyms():
    """Acronyms like STAN, MTI should get full context."""
    expanded = _expand_query("What is STAN?")
    assert "system trace" in expanded.lower()


def test_expand_query_skips_long_queries():
    """Already-detailed queries should not be expanded."""
    long_q = " ".join(["word"] * 20)
    assert _expand_query(long_q) == long_q


def test_expand_query_no_duplicate_expansion():
    """Don't add expansion if those terms are already in the query."""
    q = "ASCII variable length packager class jPOS field encoding LLVAR"
    expanded = _expand_query(q)
    # The expansion text should not be added again
    assert expanded.lower().count("ascii variable length") == 1


@pytest.mark.asyncio
async def test_search_jpos_no_collection():
    """When ChromaDB dir doesn't exist, return helpful error."""
    with patch("servers.rag._collection", None):
        with patch("servers.rag._get_collection", new_callable=AsyncMock, return_value=None):
            result = await search_jpos("how to configure QMUX")
    assert len(result) == 1
    assert "error" in result[0]
    assert "ingest" in result[0]["suggestion"].lower()


@pytest.mark.asyncio
async def test_search_jpos_with_results(mock_chroma_collection):
    """With a populated collection, return scored chunks."""
    # Disable cross-encoder to make the test deterministic and fast
    with patch("servers.rag._get_collection", new_callable=AsyncMock, return_value=mock_chroma_collection), \
         patch("servers.rag._get_reranker", return_value=False):
        result = await search_jpos("how to configure QMUX")
    assert len(result) == 2
    # With keyword-fallback rerank, top result should still be strong (>= 0.55)
    assert result[0]["quality"] == "strong"
    assert result[0]["score"] >= 0.55
    assert "source" in result[0]


@pytest.mark.asyncio
async def test_search_jpos_empty_collection():
    """Empty collection should return helpful error."""
    from unittest.mock import MagicMock

    empty_col = MagicMock()
    empty_col.count.return_value = 0
    with patch("servers.rag._get_collection", new_callable=AsyncMock, return_value=empty_col):
        result = await search_jpos("how to configure QMUX")
    assert len(result) == 1
    assert "error" in result[0]
    assert "empty" in result[0]["error"].lower()
