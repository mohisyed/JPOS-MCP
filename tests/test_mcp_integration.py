"""
Integration tests that exercise tools through the MCP protocol layer.

Unit tests (test_iso.py, etc.) call tool functions directly.
These tests verify the full stack: FastMCP server → tool registration →
namespace mounting → JSON-RPC call → response.
"""

import pytest
from fastmcp import Client
from main import mcp


@pytest.fixture
async def client():
    """Create a FastMCP test client connected to the real server."""
    async with Client(mcp) as c:
        yield c


@pytest.mark.asyncio
async def test_server_lists_all_tools(client):
    """All 7 tools (6 domain + health) should be registered."""
    tools = await client.list_tools()
    tool_names = {t.name for t in tools}
    assert "iso_lookup_field" in tool_names
    assert "iso_decode_mti" in tool_names
    assert "jpos_generate_packager" in tool_names
    assert "jpos_validate_descriptor" in tool_names
    assert "msg_build_message" in tool_names
    assert "docs_search_jpos" in tool_names
    assert "health" in tool_names
    assert len(tool_names) >= 7


@pytest.mark.asyncio
async def test_tool_has_json_schema(client):
    """Tools should have inputSchema generated from Pydantic annotations."""
    tools = await client.list_tools()
    lookup = next(t for t in tools if t.name == "iso_lookup_field")
    schema = lookup.inputSchema
    assert "properties" in schema
    assert "field_number" in schema["properties"]


@pytest.mark.asyncio
async def test_call_lookup_field_via_mcp(client):
    """End-to-end: JSON-RPC tool call → correct ISO 8583 field spec."""
    result = await client.call_tool("iso_lookup_field", {"field_number": 2})
    assert result.is_error is False
    text = result.content[0].text
    assert "Primary Account Number" in text


@pytest.mark.asyncio
async def test_call_decode_mti_via_mcp(client):
    """End-to-end: MTI decode through MCP protocol."""
    result = await client.call_tool("iso_decode_mti", {"mti": "0200"})
    assert result.is_error is False
    text = result.content[0].text
    assert "Financial Transaction" in text
    assert "0210" in text  # expected response


@pytest.mark.asyncio
async def test_call_build_message_via_mcp(client):
    """End-to-end: message validation through MCP protocol."""
    result = await client.call_tool("msg_build_message", {
        "fields": {
            "0": "0200",
            "2": "4111111111111111",
            "3": "000000",
            "4": "000000001000",
            "7": "0325120000",
            "11": "123456",
            "22": "051",
            "25": "00",
            "41": "TERM0001",
            "42": "MERCHANT0000001",
        }
    })
    assert result.is_error is False
    assert result.data["is_valid"] is True


@pytest.mark.asyncio
async def test_call_generate_packager_via_mcp(client):
    """End-to-end: packager XML generation through MCP protocol."""
    result = await client.call_tool("jpos_generate_packager", {
        "description": "Visa auth packager for fields 2,3,4,7,11,41,42 using BCD"
    })
    assert result.is_error is False
    text = result.content[0].text
    assert "<isopackager>" in text
    assert "org.jpos.iso" in text


@pytest.mark.asyncio
async def test_call_health_via_mcp(client):
    """Health endpoint returns version and tool count."""
    result = await client.call_tool("health", {})
    assert result.is_error is False
    assert result.data["version"] == "0.1.1"
    assert result.data["status"] == "healthy"


@pytest.mark.asyncio
async def test_call_with_invalid_input_via_mcp(client):
    """Invalid input should return structured error, not crash the server."""
    result = await client.call_tool("msg_build_message", {
        "fields": {"0": "XX"}
    })
    assert result.is_error is False  # tool returns error dict, not MCP error
    assert result.data["is_valid"] is False
    assert any("MTI" in e for e in result.data["errors"])


@pytest.mark.asyncio
async def test_real_pan_rejected_via_mcp(client):
    """PAN safety works through the full MCP protocol stack."""
    result = await client.call_tool("msg_build_message", {
        "fields": {"0": "0200", "2": "4532015112830366", "3": "000000"}
    })
    assert result.data["is_valid"] is False
    assert any("SECURITY" in e for e in result.data["errors"])
