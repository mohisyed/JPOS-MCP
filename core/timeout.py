import asyncio
import logging
from functools import wraps
from typing import Any, Callable

logger = logging.getLogger(__name__)


def with_timeout(seconds: float):
    """
    Decorator wrapping async tools with a hard deadline.
    Returns a structured error dict on timeout instead of hanging.

    Why return dict instead of raising: MCP tool errors should be
    recoverable by the AI. A dict tells Claude "this timed out,
    try again." An exception is a harder error to reason about.
    """

    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        async def wrapper(*args, **kwargs) -> Any:
            try:
                return await asyncio.wait_for(fn(*args, **kwargs), timeout=seconds)
            except asyncio.TimeoutError:
                logger.warning(f"Tool {fn.__name__} timed out after {seconds}s")
                return {
                    "error": f"Tool timed out after {seconds} seconds.",
                    "tool": fn.__name__,
                    "timeout_seconds": seconds,
                    "suggestion": "Try a more specific query, or retry.",
                }
            except Exception as e:
                logger.error(f"Tool {fn.__name__} failed: {e}", exc_info=True)
                return {
                    "error": f"Tool failed: {type(e).__name__}",
                    "message": str(e)[:200],
                    "tool": fn.__name__,
                }

        return wrapper

    return decorator
