import pytest
from servers.jpos_tools import generate_packager, validate_descriptor


@pytest.mark.asyncio
async def test_generate_packager_bcd():
    result = await generate_packager(
        "Visa auth packager for fields 2,3,4,7,11,35,41,42 using BCD"
    )
    assert "<isopackager>" in result
    assert "org.jpos.iso.IFB_" in result
    assert "id='0'" in result  # always includes MTI
    assert "id='1'" in result  # always includes bitmap


@pytest.mark.asyncio
async def test_generate_packager_ascii():
    result = await generate_packager(
        "ASCII packager for fields 2,3,4,11,41,42 using ASCII encoding"
    )
    assert "org.jpos.iso.IFA_" in result


@pytest.mark.asyncio
async def test_validate_descriptor_valid_qmux():
    xml = """<qmux name="test-mux">
        <in>test-in</in>
        <out>test-out</out>
        <key>41 11</key>
    </qmux>"""
    result = await validate_descriptor(xml)
    assert result["is_valid"] is True
    assert result["component_type"] == "qmux"


@pytest.mark.asyncio
async def test_validate_descriptor_missing_key():
    xml = """<qmux name="test-mux">
        <in>test-in</in>
        <out>test-out</out>
    </qmux>"""
    result = await validate_descriptor(xml)
    assert result["is_valid"] is False
    assert any("key" in e.lower() for e in result["errors"])


@pytest.mark.asyncio
async def test_validate_descriptor_malformed_xml():
    result = await validate_descriptor("<broken><xml")
    assert result["is_valid"] is False
    assert any("parse error" in e.lower() for e in result["errors"])
