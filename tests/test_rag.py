import pytest
from unittest.mock import patch, AsyncMock
from servers.rag import search_jpos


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
    with patch("servers.rag._get_collection", new_callable=AsyncMock, return_value=mock_chroma_collection):
        result = await search_jpos("how to configure QMUX")
    assert len(result) == 2
    assert result[0]["score"] == 0.85
    assert result[0]["quality"] == "strong"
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
