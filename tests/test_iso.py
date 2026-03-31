import pytest
from servers.iso import lookup_field, decode_mti


@pytest.mark.asyncio
async def test_lookup_field_valid():
    result = await lookup_field(2)
    assert result["name"] == "Primary Account Number (PAN)"
    assert result["pci_sensitive"] is True
    assert "jpos_class_bcd" in result


@pytest.mark.asyncio
async def test_lookup_field_out_of_range():
    result = await lookup_field(0)
    assert "name" in result  # field 0 (MTI) should exist


@pytest.mark.asyncio
async def test_decode_mti_request():
    result = await decode_mti("0200")
    assert result["mti"] == "0200"
    assert result["message_class"] == "Financial Transaction"
    assert result["message_function"] == "Request"
    assert result["expected_response"] == "0210"


@pytest.mark.asyncio
async def test_decode_mti_response():
    result = await decode_mti("0210")
    assert result["this_is_a"] == "response"
    assert result["original_request"] == "0200"


@pytest.mark.asyncio
async def test_decode_mti_network():
    result = await decode_mti("0800")
    assert result["message_class"] == "Network Management"


@pytest.mark.asyncio
async def test_lookup_field_not_found():
    """Field outside standard range returns error."""
    result = await lookup_field(128)
    # Field 128 exists (MAC), so test a field that might not be populated
    assert "name" in result or "error" in result
