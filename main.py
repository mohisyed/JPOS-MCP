import os
import logging
import core.logging  # noqa: F401 — sets up stderr-only logging first
from fastmcp import FastMCP
from servers.iso import iso_server
from servers.jpos_tools import jpos_server
from servers.message import msg_server
from servers.rag import rag_server

logger = logging.getLogger(__name__)

mcp = FastMCP(name="jPOS Expert", version="0.1.0")
mcp.mount(iso_server, namespace="iso")
mcp.mount(jpos_server, namespace="jpos")
mcp.mount(msg_server, namespace="msg")
mcp.mount(rag_server, namespace="docs")


def run():
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    port = int(os.getenv("MCP_PORT", "8000"))
    logger.info(f"Starting jPOS MCP server (transport={transport})")
    if transport == "stdio":
        mcp.run()
    else:
        mcp.run(transport="http", host="0.0.0.0", port=port)


if __name__ == "__main__":
    run()
