import pytest
from servers.message import build_message


@pytest.mark.asyncio
async def test_build_message_valid():
    result = await build_message({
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
    })
    assert result["is_valid"] is True
    assert result["mti"] == "0200"


@pytest.mark.asyncio
async def test_build_message_missing_mti():
    result = await build_message({"2": "4111111111111111"})
    assert result["is_valid"] is False
    assert any("MTI" in e for e in result["errors"])


@pytest.mark.asyncio
async def test_build_message_missing_mandatory():
    result = await build_message({"0": "0200", "2": "4111111111111111"})
    assert result["is_valid"] is False
    assert len(result["missing_mandatory"]) > 0


@pytest.mark.asyncio
async def test_build_message_real_pan_rejected():
    # 4532015112830366 is a Luhn-valid number NOT in the test whitelist
    result = await build_message({
        "0": "0200",
        "2": "4532015112830366",
        "3": "000000",
    })
    assert result["is_valid"] is False
    assert any("SECURITY" in e for e in result["errors"])


@pytest.mark.asyncio
async def test_build_message_test_pan_accepted():
    result = await build_message({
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
    })
    assert not any("SECURITY" in e for e in result["errors"])
