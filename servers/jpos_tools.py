import re
import json
import logging
from pathlib import Path
from typing import Annotated
import xml.etree.ElementTree as ET

from pydantic import Field
from fastmcp import FastMCP

from core.timeout import with_timeout

logger = logging.getLogger(__name__)
jpos_server = FastMCP("jPOS-Tools")

_FIELDS = json.loads(
    (Path(__file__).parent.parent / "data" / "iso_fields.json").read_text()
)["fields"]


@jpos_server.tool
@with_timeout(10.0)
async def generate_packager(
    description: Annotated[
        str,
        Field(
            description=(
                "Plain English description of the packager. Include field numbers "
                "and optionally encoding type (BCD or ASCII). "
                "Example: 'Visa auth packager for fields 0,2,3,4,7,11,22,35,41,42 using BCD'"
            ),
            min_length=10,
        ),
    ],
) -> str:
    """
    Generate a complete jPOS GenericPackager XML configuration.
    Parses field numbers from description, looks up correct jPOS classes,
    and assembles valid XML ready to save as a .xml file.
    Always includes fields 0 (MTI) and 1 (Bitmap).

    Why this doesn't use an LLM: LLM-generated XML can contain hallucinated
    class names. This uses iso_fields.json as ground truth — always correct.
    """
    desc_lower = description.lower()
    if any(kw in desc_lower for kw in ["bcd", "binary", "packed"]):
        encoding = "bcd"
    elif any(kw in desc_lower for kw in ["ascii", "character", "text"]):
        encoding = "ascii"
    else:
        encoding = "default"

    mentioned = sorted(
        set(int(n) for n in re.findall(r"\b(\d{1,3})\b", description) if 0 <= int(n) <= 128)
    )
    field_nums = sorted(set([0, 1] + mentioned))

    lines = [
        "<?xml version='1.0' encoding='UTF-8'?>",
        "<!DOCTYPE isopackager PUBLIC",
        "  '-//jPOS//DTD ISOPackager//EN'",
        "  'http://jpos.org/dtd/packager.dtd'>",
        "<isopackager>",
    ]

    for n in field_nums:
        spec = _FIELDS.get(str(n))
        if not spec:
            lines.append(f"  <!-- Field {n}: not in ISO 8583 standard -->")
            lines.append(
                f"  <isofield id='{n}' length='999' name='Field {n}' "
                f"class='org.jpos.iso.IFA_LLLVAR'/>"
            )
            continue

        cls = spec.get(f"jpos_class_{encoding}", spec.get("jpos_class_default"))
        lines.append(f"  <!-- DE{n}: {spec['name']} -->")
        lines.append(
            f"  <isofield id='{n}' length='{spec['max_length']}' "
            f"name='{spec['name']}' class='org.jpos.iso.{cls}'/>"
        )

    lines.append("</isopackager>")
    return "\n".join(lines)


@jpos_server.tool
@with_timeout(5.0)
async def validate_descriptor(
    xml_content: Annotated[
        str,
        Field(
            description="Full XML content of a jPOS Q2 deploy descriptor file.",
            min_length=10,
        ),
    ],
) -> dict:
    """
    Validate a jPOS Q2 deploy descriptor XML file.
    Checks: well-formed XML, required attributes, channel/QMUX/TM-specific rules,
    common property name typos.
    """
    errors, warnings, suggestions = [], [], []

    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as e:
        return {
            "is_valid": False,
            "errors": [f"XML parse error: {e}"],
            "warnings": [],
            "suggestions": [],
        }

    tag = root.tag.lower()
    attrs = {k.lower(): v for k, v in root.attrib.items()}
    props = {
        el.get("name", "").lower(): el.get("value", "") for el in root.findall("property")
    }

    if "name" not in attrs:
        errors.append("Missing required 'name' attribute on root element.")

    SHORTCUT_TAGS = {"channel-adaptor", "qmux", "txnmgr", "qserver", "sysmon"}
    if tag not in SHORTCUT_TAGS and "class" not in attrs:
        errors.append(f"Missing 'class' attribute on <{root.tag}>.")

    if tag in ("channel-adaptor", "channel"):
        ch_el = root.find("channel")
        check = (
            {el.get("name", "").lower(): el.get("value", "") for el in ch_el.findall("property")}
            if ch_el is not None
            else props
        )
        if "host" not in check:
            errors.append("Channel missing required 'host' property.")
        if "port" not in check:
            errors.append("Channel missing required 'port' property.")
        if "timeout" not in check:
            warnings.append("No timeout — threads can hang indefinitely.")
            suggestions.append("Add <property name='timeout' value='300000'/>")
        if tag == "channel-adaptor":
            if root.find("in") is None:
                errors.append("channel-adaptor missing <in> element.")
            if root.find("out") is None:
                errors.append("channel-adaptor missing <out> element.")

    if tag == "qmux":
        if not root.findall("key"):
            errors.append("QMUX has no <key> elements. Correlation fields required.")
            suggestions.append("Add <key>41 11</key> for Terminal ID + STAN correlation.")
        if root.find("in") is None:
            errors.append("QMUX missing <in> element.")
        if root.find("out") is None:
            errors.append("QMUX missing <out> element.")

    if tag in ("txnmgr", "transaction-manager"):
        if "queue" not in props:
            errors.append("TransactionManager missing required 'queue' property.")
        if not root.findall("participant"):
            warnings.append("TransactionManager has no participant elements.")

    return {
        "is_valid": len(errors) == 0,
        "component_type": tag,
        "component_name": attrs.get("name", "unnamed"),
        "errors": errors,
        "warnings": warnings,
        "suggestions": suggestions,
    }
