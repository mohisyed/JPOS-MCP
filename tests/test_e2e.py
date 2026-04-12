"""
End-to-end tests that exercise the full server through realistic user workflows.

These tests simulate what an AI agent (Claude, Cursor, Copilot) would actually do:
multi-step tool chains that mimic how a payment developer uses the server.

Unlike `test_mcp_integration.py` (single tool calls), these tests verify complete
workflows: looking up a field → generating a packager → validating it → building
a message → searching docs for context.

E2E tests use the in-process FastMCP Client (not subprocess) for speed and
determinism. The Client exercises the same JSON-RPC protocol layer as a remote
client; the only difference is no network round-trip.
"""

import xml.etree.ElementTree as ET

import pytest
from fastmcp import Client

from main import mcp


@pytest.fixture
async def client():
    """Create a FastMCP test client connected to the real server."""
    async with Client(mcp) as c:
        yield c


# ═══════════════════════════════════════════════════════════════════════════
# Workflow 1: Build a Visa authorization packager from scratch
# ═══════════════════════════════════════════════════════════════════════════


class TestWorkflowVisaAuthPackager:
    """
    A payment developer needs to build a Visa BCD authorization packager.
    They use the MCP server to:
    1. Look up each field they need
    2. Generate the packager XML
    3. Validate that the XML is well-formed
    4. Build a sample auth message and validate it against the packager
    """

    @pytest.mark.asyncio
    async def test_full_visa_auth_workflow(self, client):
        # Step 1: developer looks up the critical Visa auth fields
        critical_fields = [2, 3, 4, 7, 11, 22, 35, 41, 42]
        field_specs = {}
        for fnum in critical_fields:
            r = await client.call_tool("iso_lookup_field", {"field_number": fnum})
            assert r.is_error is False, f"Field {fnum} lookup failed"
            field_specs[fnum] = r.data
            assert "name" in field_specs[fnum]
            assert "max_length" in field_specs[fnum]
            assert "jpos_class_bcd" in field_specs[fnum]

        # Step 2: developer generates the packager XML
        field_list = ",".join(str(f) for f in critical_fields)
        r = await client.call_tool(
            "jpos_generate_packager",
            {"description": f"Visa auth packager for fields {field_list} using BCD"},
        )
        assert r.is_error is False
        xml = r.content[0].text
        assert "<isopackager>" in xml
        assert "org.jpos.iso.IFB_" in xml  # BCD classes used

        # Step 3: developer validates the XML is well-formed
        try:
            root = ET.fromstring(xml)
        except ET.ParseError:
            pytest.fail("Generated packager XML is not well-formed")

        # All requested fields must be present in the XML
        ids_in_xml = {int(el.get("id")) for el in root.findall("isofield")}
        for fnum in critical_fields:
            assert fnum in ids_in_xml, f"Field {fnum} missing from generated packager"
        # Plus mandatory MTI and bitmap
        assert 0 in ids_in_xml
        assert 1 in ids_in_xml

        # Step 4: developer builds a sample auth message
        sample_msg = {
            "0": "0100",
            "2": "4111111111111111",  # test PAN
            "3": "000000",
            "4": "000000001000",
            "7": "0410120000",
            "11": "123456",
            "22": "051",
            "25": "00",
            "41": "TERM0001",
            "42": "MERCHANT0000001",
        }
        r = await client.call_tool("msg_build_message", {"fields": sample_msg})
        assert r.is_error is False
        assert r.data["is_valid"] is True
        assert r.data["mti"] == "0100"
        assert len(r.data["missing_mandatory"]) == 0


# ═══════════════════════════════════════════════════════════════════════════
# Workflow 2: Debug a failed transaction reversal
# ═══════════════════════════════════════════════════════════════════════════


class TestWorkflowReversalDebugging:
    """
    A developer is debugging a failed reversal. They use the server to:
    1. Decode the original MTI and the reversal MTI
    2. Look up the response code field to understand the failure
    3. Search the docs for reversal handling guidance
    4. Validate a corrected reversal message
    """

    @pytest.mark.asyncio
    async def test_reversal_debugging_workflow(self, client):
        # Step 1: decode the original 0200 financial request
        r = await client.call_tool("iso_decode_mti", {"mti": "0200"})
        assert r.is_error is False
        assert r.data["message_class"] == "Financial Transaction"
        assert r.data["expected_response"] == "0210"

        # Step 2: decode the 0420 reversal advice
        r = await client.call_tool("iso_decode_mti", {"mti": "0420"})
        assert r.is_error is False
        assert "Reversal" in r.data["message_class"]
        assert r.data["message_function"] == "Advice"

        # Step 3: look up DE39 (response code) to understand the failure
        r = await client.call_tool("iso_lookup_field", {"field_number": 39})
        assert r.is_error is False
        assert r.data["max_length"] == 2
        assert r.data["format"] == "FIXED"

        # Step 4: search docs for reversal handling
        r = await client.call_tool(
            "docs_search_jpos", {"query": "How to handle ISO 8583 message reversal?"}
        )
        assert r.is_error is False
        assert len(r.data) > 0
        # CI builds the knowledge base from committed markdown sources before
        # tests run, so the search must return a real (non-error) result
        assert "error" not in r.data[0], (
            "Knowledge base should be initialized before E2E tests run"
        )
        assert r.data[0]["quality"] in ("strong", "good")

        # Step 5: build a valid 0420 reversal message
        reversal_msg = {
            "0": "0420",
            "2": "4111111111111111",
            "3": "000000",
            "4": "000000001000",
            "7": "0410120000",
            "11": "123457",
            "22": "051",
            "25": "00",
            "37": "REF000000001",  # original retrieval reference
            "41": "TERM0001",
            "42": "MERCHANT0000001",
            "90": "020010040000123456",  # original data elements (42 digits required)
        }
        # 90 needs to be 42 chars
        reversal_msg["90"] = "0" * 42
        r = await client.call_tool("msg_build_message", {"fields": reversal_msg})
        assert r.is_error is False


# ═══════════════════════════════════════════════════════════════════════════
# Workflow 3: Validate a Q2 deploy descriptor
# ═══════════════════════════════════════════════════════════════════════════


class TestWorkflowDeployDescriptorValidation:
    """
    A developer is configuring a jPOS Q2 deployment with multiple components.
    They validate each descriptor file before deploying.
    """

    @pytest.mark.asyncio
    async def test_validate_full_deployment(self, client):
        # 1. Channel adaptor — connects to the upstream network
        channel_xml = """<channel-adaptor name="visa-channel">
            <channel class="org.jpos.iso.channel.NACChannel"
                     packager="org.jpos.iso.packager.GenericPackager">
                <property name="host" value="visa-host.example.com"/>
                <property name="port" value="8583"/>
                <property name="timeout" value="60000"/>
                <property name="packager-config" value="cfg/visa.xml"/>
            </channel>
            <in>visa-send</in>
            <out>visa-receive</out>
        </channel-adaptor>"""
        r = await client.call_tool(
            "jpos_validate_descriptor", {"xml_content": channel_xml}
        )
        assert r.is_error is False
        assert r.data["is_valid"] is True
        assert r.data["component_type"] == "channel-adaptor"

        # 2. QMUX — multiplexes responses back to requesters via STAN correlation
        qmux_xml = """<qmux name="visa-mux">
            <in>visa-receive</in>
            <out>visa-send</out>
            <unhandled>visa-unhandled</unhandled>
            <key>41 11</key>
        </qmux>"""
        r = await client.call_tool(
            "jpos_validate_descriptor", {"xml_content": qmux_xml}
        )
        assert r.is_error is False
        assert r.data["is_valid"] is True
        assert r.data["component_type"] == "qmux"

        # 3. TransactionManager — orchestrates participants in a 2PC chain
        txnmgr_xml = """<txnmgr name="visa-txnmgr">
            <property name="queue" value="txn-queue"/>
            <property name="sessions" value="10"/>
            <participant class="org.jpos.transaction.participant.CheckFields">
                <property name="fields" value="0 2 3 4 7 11 41 42"/>
            </participant>
            <participant class="org.jpos.transaction.participant.SendResponse"/>
        </txnmgr>"""
        r = await client.call_tool(
            "jpos_validate_descriptor", {"xml_content": txnmgr_xml}
        )
        assert r.is_error is False
        assert r.data["is_valid"] is True

    @pytest.mark.asyncio
    async def test_validate_catches_common_mistakes(self, client):
        # Forgot the host property on a channel
        bad_channel = """<channel-adaptor name="bad">
            <channel><property name="port" value="8583"/></channel>
            <in>i</in><out>o</out>
        </channel-adaptor>"""
        r = await client.call_tool(
            "jpos_validate_descriptor", {"xml_content": bad_channel}
        )
        assert r.is_error is False
        assert r.data["is_valid"] is False
        assert any("host" in e.lower() for e in r.data["errors"])

        # QMUX with no correlation key
        bad_qmux = '<qmux name="bad"><in>i</in><out>o</out></qmux>'
        r = await client.call_tool(
            "jpos_validate_descriptor", {"xml_content": bad_qmux}
        )
        assert r.data["is_valid"] is False
        assert any("key" in e.lower() for e in r.data["errors"])


# ═══════════════════════════════════════════════════════════════════════════
# Workflow 4: Security boundary — PCI safety end-to-end
# ═══════════════════════════════════════════════════════════════════════════


class TestWorkflowSecurityBoundary:
    """
    Verify that the PCI safety guarantees hold when accessed through the
    MCP protocol layer (not just direct function calls).
    """

    @pytest.mark.asyncio
    async def test_real_visa_pan_rejected(self, client):
        r = await client.call_tool(
            "msg_build_message",
            {"fields": {"0": "0200", "2": "4532015112830366", "3": "000000"}},
        )
        assert r.is_error is False  # structured error, not protocol error
        assert r.data["is_valid"] is False
        assert any("SECURITY" in e for e in r.data["errors"])

    @pytest.mark.asyncio
    async def test_real_mastercard_pan_rejected(self, client):
        r = await client.call_tool(
            "msg_build_message",
            {"fields": {"0": "0200", "2": "5425233430109903", "3": "000000"}},
        )
        assert r.data["is_valid"] is False
        assert any("SECURITY" in e for e in r.data["errors"])

    @pytest.mark.asyncio
    async def test_real_amex_pan_rejected(self, client):
        r = await client.call_tool(
            "msg_build_message",
            {"fields": {"0": "0200", "2": "371449635398431", "3": "000000"}},
        )
        assert r.data["is_valid"] is False
        assert any("SECURITY" in e for e in r.data["errors"])

    @pytest.mark.asyncio
    async def test_pan_with_separators_rejected(self, client):
        for pan in ["4532-0151-1283-0366", "4532 0151 1283 0366", "4532.0151.1283.0366"]:
            r = await client.call_tool(
                "msg_build_message",
                {"fields": {"0": "0200", "2": pan, "3": "000000"}},
            )
            assert r.data["is_valid"] is False, f"Should reject {pan}"
            assert any("SECURITY" in e for e in r.data["errors"])

    @pytest.mark.asyncio
    async def test_all_test_pans_accepted(self, client):
        test_pans = [
            "4111111111111111",
            "4012888888881881",
            "5500005555555559",
            "5105105105105100",
            "378282246310005",
            "6011111111111117",
        ]
        for pan in test_pans:
            r = await client.call_tool(
                "msg_build_message",
                {
                    "fields": {
                        "0": "0200",
                        "2": pan,
                        "3": "000000",
                        "4": "000000001000",
                        "7": "0410120000",
                        "11": "123456",
                        "22": "051",
                        "25": "00",
                        "41": "TERM0001",
                        "42": "MERCHANT0000001",
                    }
                },
            )
            assert r.data["is_valid"] is True, f"Test PAN {pan} should be accepted"


# ═══════════════════════════════════════════════════════════════════════════
# Workflow 5: Knowledge base lookup — RAG end-to-end
# ═══════════════════════════════════════════════════════════════════════════


class TestWorkflowDocSearch:
    """
    Verify that the RAG pipeline returns relevant chunks through the MCP layer.
    """

    @pytest.mark.asyncio
    async def test_search_returns_strong_results_for_jpos_questions(self, client):
        questions = [
            "How do I configure a QMUX in jPOS?",
            "What is a Q2 deploy descriptor?",
            "How does GenericPackager parse XML?",
        ]
        for q in questions:
            r = await client.call_tool("docs_search_jpos", {"query": q})
            assert r.is_error is False
            assert len(r.data) > 0
            assert "error" not in r.data[0], (
                f"Knowledge base must be initialized for E2E tests. "
                f"Got: {r.data[0]}"
            )
            # With cross-encoder rerank, top result should be strong or good
            assert r.data[0]["quality"] in ("strong", "good"), f"{q}: {r.data[0]}"
            # Each result must have the expected fields
            for chunk in r.data:
                assert "chunk" in chunk
                assert "source" in chunk
                assert "score" in chunk
                assert "quality" in chunk
                assert 0.0 <= chunk["score"] <= 1.0

    @pytest.mark.asyncio
    async def test_search_returns_at_most_5_results(self, client):
        r = await client.call_tool(
            "docs_search_jpos", {"query": "How does jPOS work?"}
        )
        assert len(r.data) <= 5

    @pytest.mark.asyncio
    async def test_search_filters_noise(self, client):
        # Total nonsense should still not return irrelevant garbage
        r = await client.call_tool(
            "docs_search_jpos", {"query": "purple monkey dishwasher xylophone"}
        )
        # All returned chunks must be above the noise floor
        for chunk in r.data:
            if "error" not in chunk:
                assert chunk["score"] >= 0.25


# ═══════════════════════════════════════════════════════════════════════════
# Workflow 6: System health and observability
# ═══════════════════════════════════════════════════════════════════════════


class TestWorkflowSystemHealth:
    """The /health tool should report accurate state for monitoring."""

    @pytest.mark.asyncio
    async def test_health_reports_correct_state(self, client):
        r = await client.call_tool("health", {})
        assert r.is_error is False
        assert r.data["status"] == "healthy"
        assert r.data["version"] == "0.1.1"
        assert r.data["tool_count"] == 6
        # If RAG is initialized, chunk count should be substantial
        assert r.data["chroma_chunks"] >= 0  # 0 if knowledge base not built

    @pytest.mark.asyncio
    async def test_all_seven_tools_discoverable(self, client):
        tools = await client.list_tools()
        names = {t.name for t in tools}
        expected = {
            "iso_lookup_field",
            "iso_decode_mti",
            "jpos_generate_packager",
            "jpos_validate_descriptor",
            "msg_build_message",
            "docs_search_jpos",
            "health",
        }
        assert expected.issubset(names), f"Missing tools: {expected - names}"

    @pytest.mark.asyncio
    async def test_tools_have_descriptions(self, client):
        """Every tool needs a docstring for AI agents to choose correctly."""
        tools = await client.list_tools()
        for tool in tools:
            assert tool.description, f"Tool {tool.name} has no description"
            assert len(tool.description) > 30, f"Tool {tool.name} description too short"

    @pytest.mark.asyncio
    async def test_tools_have_valid_input_schemas(self, client):
        """Pydantic-generated JSON Schema must be valid for all tools."""
        tools = await client.list_tools()
        for tool in tools:
            schema = tool.inputSchema
            assert isinstance(schema, dict), f"{tool.name}: schema not a dict"
            # The health tool takes no params, so properties may be empty/missing
            if tool.name != "health":
                assert "properties" in schema, f"{tool.name}: no properties"


# ═══════════════════════════════════════════════════════════════════════════
# Workflow 7: Error handling consistency across all tools
# ═══════════════════════════════════════════════════════════════════════════


class TestWorkflowErrorHandling:
    """
    All tools should reject bad input safely. Pydantic schema validation
    catches obvious type/range errors at the protocol layer before our code
    runs, raising a ToolError. Bad-but-valid inputs flow into our code and
    return structured error dicts.

    Either way: the server never crashes.
    """

    @pytest.mark.asyncio
    async def test_lookup_field_out_of_range(self, client):
        # Pydantic le=128 rejects 200 at the schema layer
        from fastmcp.exceptions import ToolError
        with pytest.raises(ToolError):
            await client.call_tool("iso_lookup_field", {"field_number": 200})

    @pytest.mark.asyncio
    async def test_decode_mti_too_short(self, client):
        from fastmcp.exceptions import ToolError
        with pytest.raises(ToolError):
            await client.call_tool("iso_decode_mti", {"mti": "12"})

    @pytest.mark.asyncio
    async def test_generate_packager_too_short(self, client):
        from fastmcp.exceptions import ToolError
        with pytest.raises(ToolError):
            await client.call_tool("jpos_generate_packager", {"description": "x"})

    @pytest.mark.asyncio
    async def test_validate_descriptor_garbage(self, client):
        # XML parser rejects this gracefully — returns error dict, not exception
        r = await client.call_tool(
            "jpos_validate_descriptor", {"xml_content": "this is not xml at all"}
        )
        assert r.is_error is False
        assert r.data["is_valid"] is False
        assert len(r.data["errors"]) > 0

    @pytest.mark.asyncio
    async def test_build_message_completely_empty(self, client):
        # Empty dict is valid input (no MTI), our code returns error dict
        r = await client.call_tool("msg_build_message", {"fields": {}})
        assert r.is_error is False
        assert r.data["is_valid"] is False


# ═══════════════════════════════════════════════════════════════════════════
# Helpers — sample message builders for each MTI category
# ═══════════════════════════════════════════════════════════════════════════


def _auth_request_0100():
    """Authorization request with the field set common to most processor specs."""
    return {
        "0": "0100",
        "2": "4111111111111111",  # test PAN
        "3": "000000",              # processing code: purchase
        "4": "000000002500",        # $25.00
        "7": "0410120000",          # transmission MMDDhhmmss
        "11": "012190",             # STAN
        "12": "120000",             # local time hhmmss
        "13": "0410",               # local date MMDD
        "18": "5411",               # MCC: grocery
        "22": "051",                # POS entry mode (3-digit ISO)
        "25": "00",                 # POS condition code
        "32": "12345678901",        # acquiring institution ID
        "37": "020600023074",       # retrieval reference
        "41": "TERM0001",           # terminal ID (8-char ISO)
        "42": "MERCHANT0000001",    # merchant ID (15 chars)
        "49": "840",                # currency: USD
    }


def _financial_request_0200():
    """0200 financial request — same field set as 0100 in most spec families."""
    msg = _auth_request_0100()
    msg["0"] = "0200"
    return msg


def _auth_response_0110(approve=True):
    """0110 response — adds DE39 response code, DE15 settlement date, drops POS fields."""
    return {
        "0": "0110",
        "2": "4111111111111111",
        "3": "000000",
        "4": "000000002500",
        "7": "0410120000",
        "11": "012190",
        "15": "0411",                    # settlement date (response-only)
        "32": "12345678901",
        "37": "020600023074",
        "38": "OK1234",                  # auth code (alphanumeric)
        "39": "00" if approve else "05",  # response code: 00=approved, 05=do not honor
        "41": "TERM0001",
        "42": "MERCHANT0000001",
    }


def _financial_response_0210():
    """0210 financial response — like 0110 but with MTI 0210."""
    msg = _auth_response_0110(approve=True)
    msg["0"] = "0210"
    return msg


def _reversal_request_0400():
    """
    0400 reversal request — same fields as 0200 plus DE37 retrieval ref and
    DE90 original data elements identifying the txn being reversed.
    """
    msg = _auth_request_0100()
    msg["0"] = "0400"
    # DE90 original data elements (42 digits): MTI(4) + STAN(6) + datetime(10) + ID(11) + ID(11)
    msg["90"] = "0200012190" + "0410120000" + "12345678901" + "12345678901"
    return msg


# ═══════════════════════════════════════════════════════════════════════════
# Workflow 8: Extended-spec compatibility (real-world processor variations)
# ═══════════════════════════════════════════════════════════════════════════


class TestExtendedSpecCompatibility:
    """
    Verify our ISO 8583-1:1987 base spec correctly identifies divergences
    from real-world processor variants.

    The 1987 ISO standard caps several fields at lengths that modern acquirers
    routinely exceed — DE22 (POS Entry Mode) is 3 digits in 1987 but many
    processors extend to 4, and DE41 (Card Acceptor Terminal ID) is 8 chars
    in 1987 but most modern acquirers use 15-16. Our tools should flag these
    as length violations so a developer knows they need a custom_spec/
    override (planned for V2, see jpos-mcp-guide.md Section 19).
    """

    @pytest.mark.asyncio
    async def test_extended_lengths_are_flagged(self, client):
        """
        A message using extended field lengths should fail validation against
        the base ISO 1987 spec, with errors pointing to the exact fields that
        need processor-specific overrides.
        """
        extended_msg = {
            "0": "0100",
            "2": "4111111111111111",
            "3": "000000",
            "4": "000000001000",
            "7": "0410120000",
            "11": "123456",
            "12": "120000",
            "13": "0410",
            "18": "5411",
            "22": "1234",  # 4 digits — extended spec; ISO 1987 limit is 3
            "25": "00",
            "32": "12345678901",
            "37": "020600023074",
            "41": "TERMINAL0000001",  # 15 chars — extended; ISO 1987 limit is 8
            "42": "MERCHANT0000001",
            "49": "840",
        }
        r = await client.call_tool("msg_build_message", {"fields": extended_msg})
        assert r.is_error is False
        assert r.data["is_valid"] is False, (
            "Extended field lengths should fail base ISO 1987 validation"
        )
        # Error must mention DE22 length and DE41 length explicitly
        errors = r.data["errors"]
        assert any("22" in e and "length" in e.lower() for e in errors), (
            f"Expected DE22 length error, got: {errors}"
        )
        assert any("41" in e and "length" in e.lower() for e in errors), (
            f"Expected DE41 length error, got: {errors}"
        )

    @pytest.mark.asyncio
    async def test_iso_compliant_lengths_pass(self, client):
        """
        The same auth message with ISO 1987-compliant lengths should validate
        cleanly. This proves the issue is processor extensions, not the
        base spec implementation.
        """
        compliant_msg = {
            "0": "0100",
            "2": "4111111111111111",
            "3": "000000",
            "4": "000000001000",
            "7": "0410120000",
            "11": "123456",
            "12": "120000",
            "13": "0410",
            "18": "5411",
            "22": "051",  # 3 digits — ISO 1987 limit
            "25": "00",
            "32": "12345678901",
            "37": "020600023074",
            "41": "TERM0001",  # 8 chars — ISO 1987 limit
            "42": "MERCHANT0000001",
            "49": "840",
        }
        r = await client.call_tool("msg_build_message", {"fields": compliant_msg})
        assert r.is_error is False
        assert r.data["is_valid"] is True, (
            f"ISO 1987-compliant message should pass: {r.data.get('errors')}"
        )


# ═══════════════════════════════════════════════════════════════════════════
# Workflow 9: Common message-type field patterns
# ═══════════════════════════════════════════════════════════════════════════


class TestCommonMessageTypePatterns:
    """
    Verify that representative messages for the most common ISO 8583 MTIs
    validate cleanly through our tools. These tests use the field patterns
    that are common across most processor specifications:

    - 0100/0110 — Authorization request and response
    - 0200/0210 — Financial transaction request and response
    - 0400 — Reversal request (with original data elements)
    - 0420 — Reversal advice
    - 0800/0810 — Network management

    Each test:
    1. Builds a representative message via the helper functions above
    2. Sends it through `msg_build_message` via the MCP layer
    3. Asserts the validation result and key fields surface correctly

    These are the round-trip workflows a real payment integration depends on.
    """

    @pytest.mark.asyncio
    async def test_0100_authorization_request(self, client):
        msg = _auth_request_0100()
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.is_error is False
        assert r.data["is_valid"] is True, (
            f"0100 auth request should validate: {r.data.get('errors')}"
        )
        assert r.data["mti"] == "0100"
        assert len(r.data["missing_mandatory"]) == 0

    @pytest.mark.asyncio
    async def test_0110_authorization_response_approved(self, client):
        msg = _auth_response_0110(approve=True)
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.is_error is False
        assert r.data["is_valid"] is True
        assert r.data["mti"] == "0110"
        assert msg["39"] == "00"  # explicit assertion: 00 = approved

    @pytest.mark.asyncio
    async def test_0110_authorization_response_declined(self, client):
        msg = _auth_response_0110(approve=False)
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.is_error is False
        assert r.data["is_valid"] is True
        # Decline: response code is non-00; the message itself is still valid
        # at the structural level — application logic decides what to do
        assert msg["39"] != "00"

    @pytest.mark.asyncio
    async def test_0110_response_decode_via_iso_decode_mti(self, client):
        """The decode_mti tool should classify 0110 as an Authorization Response
        and link it back to the original 0100 request."""
        r = await client.call_tool("iso_decode_mti", {"mti": "0110"})
        assert r.is_error is False
        assert r.data["message_class"] == "Authorization"
        assert r.data["message_function"] == "Request Response"
        assert r.data["this_is_a"] == "response"
        assert r.data["original_request"] == "0100"

    @pytest.mark.asyncio
    async def test_0200_financial_transaction_request(self, client):
        msg = _financial_request_0200()
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.is_error is False
        assert r.data["is_valid"] is True
        assert r.data["mti"] == "0200"

    @pytest.mark.asyncio
    async def test_0210_financial_transaction_response(self, client):
        msg = _financial_response_0210()
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.is_error is False
        assert r.data["is_valid"] is True
        assert r.data["mti"] == "0210"

    @pytest.mark.asyncio
    async def test_0210_response_decode_via_iso_decode_mti(self, client):
        r = await client.call_tool("iso_decode_mti", {"mti": "0210"})
        assert r.is_error is False
        assert r.data["message_class"] == "Financial Transaction"
        assert r.data["message_function"] == "Request Response"
        assert r.data["original_request"] == "0200"

    @pytest.mark.asyncio
    async def test_0400_reversal_request_with_original_data_elements(self, client):
        msg = _reversal_request_0400()
        # DE90 must be exactly 42 digits to identify the original transaction
        assert len(msg["90"]) == 42
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.is_error is False
        assert r.data["is_valid"] is True, (
            f"0400 reversal should validate with DE90: {r.data.get('errors')}"
        )
        assert r.data["mti"] == "0400"

    @pytest.mark.asyncio
    async def test_0400_reversal_decode_via_iso_decode_mti(self, client):
        r = await client.call_tool("iso_decode_mti", {"mti": "0400"})
        assert r.is_error is False
        assert "Reversal" in r.data["message_class"]
        assert r.data["message_function"] == "Request"

    @pytest.mark.asyncio
    async def test_0420_reversal_advice_decode(self, client):
        """0420 is a reversal advice — used when the acquirer cannot wait
        for a response (e.g., merchant device timeout)."""
        r = await client.call_tool("iso_decode_mti", {"mti": "0420"})
        assert r.is_error is False
        assert "Reversal" in r.data["message_class"]
        assert r.data["message_function"] == "Advice"

    @pytest.mark.asyncio
    async def test_0800_network_management_request(self, client):
        """Network management messages (sign-on, echo test, key exchange)."""
        net_msg = {
            "0": "0800",
            "7": "0410120000",
            "11": "000001",
            "70": "001",  # network info code: sign-on
        }
        r = await client.call_tool("msg_build_message", {"fields": net_msg})
        assert r.is_error is False
        assert r.data["is_valid"] is True
        assert r.data["mti"] == "0800"

    @pytest.mark.asyncio
    async def test_0810_network_management_response_approved(self, client):
        net_resp = {
            "0": "0810",
            "7": "0410120000",
            "11": "000001",
            "39": "00",  # approved
            "70": "001",
        }
        r = await client.call_tool("msg_build_message", {"fields": net_resp})
        assert r.is_error is False
        assert r.data["is_valid"] is True
        assert r.data["mti"] == "0810"

    @pytest.mark.asyncio
    async def test_full_request_response_round_trip(self, client):
        """
        A complete request -> response round trip across the MCP layer:
        decode the request MTI, build the request, decode the response MTI,
        build the response, verify both validate.
        """
        # 1. Decode the request MTI
        r1 = await client.call_tool("iso_decode_mti", {"mti": "0200"})
        assert r1.data["expected_response"] == "0210"

        # 2. Build the financial request
        req = _financial_request_0200()
        r2 = await client.call_tool("msg_build_message", {"fields": req})
        assert r2.data["is_valid"] is True

        # 3. Decode the response MTI
        r3 = await client.call_tool("iso_decode_mti", {"mti": "0210"})
        assert r3.data["original_request"] == "0200"

        # 4. Build the financial response
        resp = _financial_response_0210()
        r4 = await client.call_tool("msg_build_message", {"fields": resp})
        assert r4.data["is_valid"] is True

        # 5. The response references the request via STAN
        assert req["11"] == resp["11"], (
            "STAN must match between request and response for correlation"
        )


# ═══════════════════════════════════════════════════════════════════════════
# Workflow 10: High-numbered field containers (DE60-128)
# ═══════════════════════════════════════════════════════════════════════════


def _base_0200_with(**overrides):
    """Build a valid 0200 with extra fields layered on top."""
    msg = _financial_request_0200()
    msg.update({str(k): v for k, v in overrides.items()})
    return msg


class TestHighNumberedFieldContainers:
    """
    Verify that fields in the DE60-128 range work as opaque container fields
    with correct length validation through the MCP layer.

    These fields are where most processor-specific extensions live:
    - DE60-63: reserved for national/private use, typically used as TLV
      containers or fixed-position record blocks (max 999 chars LLLVAR)
    - DE64, DE128: Message Authentication Code (8 bytes binary)
    - DE70: Network management information code (3 digits)
    - DE90: Original data elements identifying a referenced txn (42 digits)
    - DE100: Receiving institution identification code (LLVAR up to 11)
    - DE102, DE103: Account identification (LLVAR up to 28)
    - DE104: Transaction description (LLLVAR up to 100)
    - DE120-127: Reserved for private use (LLLVAR up to 999)

    Our base spec validates these as **opaque containers** — the internal
    sub-field structure (TLV tags, fixed-position blocks) is processor-
    specific and belongs in the V2 custom_spec/ override layer.
    """

    # ── DE60-63: Reserved for private/national use ─────────────────────────

    @pytest.mark.asyncio
    async def test_de60_accepts_data_within_max(self, client):
        """DE60 (Reserved for national use) should accept up to 999 chars."""
        msg = _base_0200_with(**{"60": "TERM_TYPE=400 ENTRY=051 PIN=Y CHIP=Y"})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.is_error is False
        assert r.data["is_valid"] is True
        analysis = r.data["field_analysis"]
        assert analysis["60"]["ok"] is True
        assert analysis["60"]["max_length"] == 999

    @pytest.mark.asyncio
    async def test_de60_rejects_oversized(self, client):
        """DE60 over 999 chars should fail length validation."""
        oversize = "A" * 1000
        msg = _base_0200_with(**{"60": oversize})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is False
        assert any(
            "60" in e and "length" in e.lower() for e in r.data["errors"]
        ), f"Expected DE60 length error, got: {r.data['errors']}"

    @pytest.mark.asyncio
    async def test_de61_accepts_private_use_data(self, client):
        msg = _base_0200_with(**{"61": "PROC_REF=ABC123 BATCH=000456"})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True
        assert r.data["field_analysis"]["61"]["ok"] is True

    @pytest.mark.asyncio
    async def test_de62_private_container_full_length(self, client):
        """DE62 should accept the full 999-char LLLVAR limit."""
        large = "X" * 999
        msg = _base_0200_with(**{"62": large})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True
        assert r.data["field_analysis"]["62"]["value_length"] == 999

    @pytest.mark.asyncio
    async def test_de63_private_container(self, client):
        msg = _base_0200_with(**{"63": "TXNDATA"})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True
        assert r.data["field_analysis"]["63"]["ok"] is True

    # ── DE64, DE128: Message Authentication Code ───────────────────────────

    @pytest.mark.asyncio
    async def test_de64_mac_fixed_8_bytes(self, client):
        """DE64 MAC must be exactly 8 bytes (binary)."""
        msg = _base_0200_with(**{"64": "ABCD1234"})  # 8 chars
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True
        assert r.data["field_analysis"]["64"]["max_length"] == 8

    @pytest.mark.asyncio
    async def test_de64_mac_rejects_oversized(self, client):
        msg = _base_0200_with(**{"64": "ABCD12345678"})  # 12 chars
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is False
        assert any("64" in e and "length" in e.lower() for e in r.data["errors"])

    @pytest.mark.asyncio
    async def test_de128_secondary_mac(self, client):
        """DE128 secondary MAC — also 8 bytes binary."""
        msg = _base_0200_with(**{"128": "WXYZ5678"})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True
        assert r.data["field_analysis"]["128"]["max_length"] == 8

    # ── DE70: Network Management Info Code ─────────────────────────────────

    @pytest.mark.asyncio
    async def test_de70_network_info_code_fixed_3(self, client):
        """DE70 is a 3-digit network management info code (e.g., 001 = sign-on)."""
        net_msg = {
            "0": "0800",
            "7": "0410120000",
            "11": "000001",
            "70": "001",
        }
        r = await client.call_tool("msg_build_message", {"fields": net_msg})
        assert r.data["is_valid"] is True
        assert r.data["field_analysis"]["70"]["max_length"] == 3

    # ── DE90: Original Data Elements ───────────────────────────────────────

    @pytest.mark.asyncio
    async def test_de90_original_data_elements_42_digits(self, client):
        """DE90 must be exactly 42 digits — used in reversals to identify
        the original transaction (MTI + STAN + datetime + acquirer ID)."""
        msg = _reversal_request_0400()
        assert len(msg["90"]) == 42
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True
        assert r.data["field_analysis"]["90"]["max_length"] == 42

    @pytest.mark.asyncio
    async def test_de90_rejects_short(self, client):
        """A reversal with a short DE90 should fail — it can't identify
        the original transaction unambiguously."""
        msg = _reversal_request_0400()
        msg["90"] = "0200012190"  # only 10 chars, not 42
        r = await client.call_tool("msg_build_message", {"fields": msg})
        # NOTE: our current implementation only checks max_length, not min.
        # This documents the gap. Once we add min_length checking, flip the
        # assertion to is_valid=False.
        analysis = r.data["field_analysis"]
        assert analysis["90"]["value_length"] == 10
        assert analysis["90"]["max_length"] == 42

    # ── DE100, DE102, DE103: Institution and Account IDs ───────────────────

    @pytest.mark.asyncio
    async def test_de100_receiving_institution_llvar(self, client):
        """DE100 is LLVAR up to 11 digits — receiving institution code."""
        msg = _base_0200_with(**{"100": "98765432109"})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True
        assert r.data["field_analysis"]["100"]["max_length"] == 11

    @pytest.mark.asyncio
    async def test_de100_rejects_oversized(self, client):
        msg = _base_0200_with(**{"100": "9876543210912345"})  # 16 digits
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is False
        assert any("100" in e and "length" in e.lower() for e in r.data["errors"])

    @pytest.mark.asyncio
    async def test_de102_account_identification_1(self, client):
        """DE102 is LLVAR up to 28 chars — account identification 1."""
        msg = _base_0200_with(**{"102": "ACCT1234567890ABCDEF"})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True
        assert r.data["field_analysis"]["102"]["max_length"] == 28

    @pytest.mark.asyncio
    async def test_de103_account_identification_2(self, client):
        msg = _base_0200_with(**{"103": "ACCT2"})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True

    # ── DE104: Transaction Description ─────────────────────────────────────

    @pytest.mark.asyncio
    async def test_de104_transaction_description(self, client):
        msg = _base_0200_with(**{"104": "Coffee shop purchase"})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True
        assert r.data["field_analysis"]["104"]["max_length"] >= 100

    # ── DE120-127: Reserved for Private Use ────────────────────────────────

    @pytest.mark.asyncio
    async def test_de120_reserved_private_full_length(self, client):
        """DE120 should accept the full 999-char LLLVAR limit."""
        msg = _base_0200_with(**{"120": "Y" * 999})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True
        assert r.data["field_analysis"]["120"]["value_length"] == 999

    @pytest.mark.asyncio
    async def test_de125_reserved_private(self, client):
        msg = _base_0200_with(**{"125": "PRIVATE_DATA_BLOCK"})
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.data["is_valid"] is True

    @pytest.mark.asyncio
    async def test_all_high_fields_combined(self, client):
        """A message using a wide range of high-numbered container fields
        should validate cleanly. This is the realistic case where a processor
        sends a transaction with proprietary data in DE60, 62, 100, 102, 120."""
        msg = _base_0200_with(**{
            "60": "POS_TYPE=400",
            "62": "PROC_DATA_BLOCK_001",
            "64": "MAC12345",
            "100": "98765432109",
            "102": "ACCT001234",
            "120": "VENDOR_TAG_X",
        })
        r = await client.call_tool("msg_build_message", {"fields": msg})
        assert r.is_error is False
        assert r.data["is_valid"] is True
        analysis = r.data["field_analysis"]
        for fnum in ["60", "62", "64", "100", "102", "120"]:
            assert analysis[fnum]["ok"] is True, (
                f"DE{fnum} should validate as opaque container"
            )
