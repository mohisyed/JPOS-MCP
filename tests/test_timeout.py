import asyncio
import pytest
from core.timeout import with_timeout


@pytest.mark.asyncio
async def test_timeout_fires():
    """Slow coroutine should return error dict, not hang."""

    @with_timeout(0.1)
    async def slow_tool():
        await asyncio.sleep(10)
        return "should not reach"

    result = await slow_tool()
    assert isinstance(result, dict)
    assert "error" in result
    assert "timed out" in result["error"].lower()
    assert result["tool"] == "slow_tool"


@pytest.mark.asyncio
async def test_timeout_passes():
    """Fast coroutine should return normally."""

    @with_timeout(2.0)
    async def fast_tool():
        return {"status": "ok"}

    result = await fast_tool()
    assert result == {"status": "ok"}


@pytest.mark.asyncio
async def test_timeout_catches_exceptions():
    """Exceptions should return error dict, not propagate."""

    @with_timeout(2.0)
    async def broken_tool():
        raise ValueError("something broke")

    result = await broken_tool()
    assert isinstance(result, dict)
    assert "error" in result
    assert "ValueError" in result["error"]
