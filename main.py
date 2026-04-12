import os
import logging
from pathlib import Path

import core.logging  # noqa: F401 — sets up stderr-only logging first
from fastmcp import FastMCP
from servers.iso import iso_server
from servers.jpos_tools import jpos_server
from servers.message import msg_server
from servers.rag import rag_server

logger = logging.getLogger(__name__)

VERSION = "0.1.1"

mcp = FastMCP(name="jPOS Expert", version=VERSION)
mcp.mount(iso_server, namespace="iso")
mcp.mount(jpos_server, namespace="jpos")
mcp.mount(msg_server, namespace="msg")
mcp.mount(rag_server, namespace="docs")


@mcp.tool
async def health() -> dict:
    """Return server health status: version, tool count, and ChromaDB chunk count."""
    chroma_path = Path(__file__).parent / "knowledge" / "chroma_db"
    chunk_count = 0
    if chroma_path.exists():
        try:
            import chromadb

            client = chromadb.PersistentClient(path=str(chroma_path))
            col = client.get_or_create_collection(name="jpos_docs")
            chunk_count = col.count()
        except Exception:
            chunk_count = -1

    return {
        "status": "healthy",
        "version": VERSION,
        "tool_count": 6,
        "chroma_chunks": chunk_count,
    }


def run():
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    port = int(os.getenv("MCP_PORT", "8000"))
    logger.info(f"Starting jPOS MCP server v{VERSION} (transport={transport})")
    if transport == "stdio":
        mcp.run()
    else:
        mcp.run(transport="http", host="0.0.0.0", port=port)


if __name__ == "__main__":
    run()
