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
async def test_generate_packager_default_encoding():
    """No encoding keyword defaults to 'default' jpos_class."""
    result = await generate_packager(
        "Generic packager for fields 2,3,4,7,11,41,42 standard encoding"
    )
    assert "<isopackager>" in result
    assert "id='2'" in result


@pytest.mark.asyncio
async def test_generate_packager_includes_mandatory_fields():
    """Even if not mentioned, fields 0 and 1 are always included."""
    result = await generate_packager(
        "Simple packager for field 41 only, default encoding"
    )
    assert "id='0'" in result
    assert "id='1'" in result
    assert "id='41'" in result


@pytest.mark.asyncio
async def test_validate_descriptor_channel_adaptor():
    """Channel-adaptor needs host, port, in, out."""
    xml = """<channel-adaptor name="test-channel">
        <channel class="org.jpos.iso.channel.NACChannel">
            <property name="host" value="127.0.0.1"/>
            <property name="port" value="8000"/>
            <property name="timeout" value="300000"/>
        </channel>
        <in>channel-in</in>
        <out>channel-out</out>
    </channel-adaptor>"""
    result = await validate_descriptor(xml)
    assert result["is_valid"] is True
    assert result["component_type"] == "channel-adaptor"


@pytest.mark.asyncio
async def test_validate_descriptor_channel_adaptor_missing_props():
    """Channel-adaptor without host/port/in/out should fail."""
    xml = '<channel-adaptor name="bad-channel"></channel-adaptor>'
    result = await validate_descriptor(xml)
    assert result["is_valid"] is False
    assert any("host" in e.lower() for e in result["errors"])
    assert any("port" in e.lower() for e in result["errors"])
    assert any("<in>" in e.lower() for e in result["errors"])


@pytest.mark.asyncio
async def test_validate_descriptor_channel_no_timeout():
    """Channel without timeout gets a warning."""
    xml = """<channel-adaptor name="ch">
        <property name="host" value="127.0.0.1"/>
        <property name="port" value="8000"/>
        <in>in</in>
        <out>out</out>
    </channel-adaptor>"""
    result = await validate_descriptor(xml)
    assert any("timeout" in w.lower() for w in result["warnings"])
    assert len(result["suggestions"]) > 0


@pytest.mark.asyncio
async def test_validate_descriptor_txnmgr():
    """TransactionManager needs queue property and participants."""
    xml = """<txnmgr name="test-tm">
        <property name="queue" value="txn-queue"/>
        <participant class="org.jpos.transaction.Open"/>
    </txnmgr>"""
    result = await validate_descriptor(xml)
    assert result["is_valid"] is True


@pytest.mark.asyncio
async def test_validate_descriptor_txnmgr_missing_queue():
    """TransactionManager without queue should fail."""
    xml = '<txnmgr name="bad-tm"></txnmgr>'
    result = await validate_descriptor(xml)
    assert result["is_valid"] is False
    assert any("queue" in e.lower() for e in result["errors"])
    assert any("participant" in w.lower() for w in result["warnings"])


@pytest.mark.asyncio
async def test_validate_descriptor_missing_name():
    """Root element without name attribute should error."""
    xml = '<qmux><in>in</in><out>out</out><key>41</key></qmux>'
    result = await validate_descriptor(xml)
    assert any("name" in e.lower() for e in result["errors"])


@pytest.mark.asyncio
async def test_validate_descriptor_missing_class():
    """Non-shortcut tag without class attribute should error."""
    xml = '<custom-bean name="test"></custom-bean>'
    result = await validate_descriptor(xml)
    assert any("class" in e.lower() for e in result["errors"])


@pytest.mark.asyncio
async def test_validate_descriptor_malformed_xml():
    result = await validate_descriptor("<broken><xml")
    assert result["is_valid"] is False
    assert any("parse error" in e.lower() for e in result["errors"])
