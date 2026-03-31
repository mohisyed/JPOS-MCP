import json
import logging
from pathlib import Path
from typing import Annotated

from pydantic import Field
from fastmcp import FastMCP

from core.timeout import with_timeout

logger = logging.getLogger(__name__)
iso_server = FastMCP("ISO-8583")

_DATA_DIR = Path(__file__).parent.parent / "data"
_FIELDS: dict = json.loads((_DATA_DIR / "iso_fields.json").read_text())["fields"]
_MTI: dict = json.loads((_DATA_DIR / "mti_table.json").read_text())


@iso_server.tool
@with_timeout(2.0)
async def lookup_field(
    field_number: Annotated[
        int,
        Field(
            description="ISO 8583 data element number between 1 and 128.",
            ge=1,
            le=128,
        ),
    ],
) -> dict:
    """
    Return the complete ISO 8583 specification for a data element number.
    Returns: name, format (FIXED/LLVAR/LLLVAR), type, max_length,
    jpos_class_bcd, jpos_class_ascii, mandatory_for_mtis, pci_sensitive, notes.
    Use this before writing any GenericPackager XML.
    """
    key = str(field_number)
    if key not in _FIELDS:
        return {"error": f"Field {field_number} not found. Valid range: 1-128."}
    return _FIELDS[key]


@iso_server.tool
@with_timeout(2.0)
async def decode_mti(
    mti: Annotated[
        str,
        Field(
            description="4-digit ISO 8583 MTI string.",
            min_length=4,
            max_length=4,
            pattern=r"^\d{4}$",
        ),
    ],
) -> dict:
    """
    Decode a 4-digit MTI into version, message class, function, and origin.
    For request messages (function digit = 0), returns the expected response MTI.
    """
    v, cls, func, orig = mti[0], mti[1], mti[2], mti[3]
    result = {
        "mti": mti,
        "version": _MTI["versions"].get(v, f"Unknown ({v})"),
        "message_class": _MTI["classes"].get(cls, {}).get("name", f"Unknown ({cls})"),
        "message_function": _MTI["functions"].get(func, {}).get("name", f"Unknown ({func})"),
        "message_origin": _MTI["origins"].get(orig, f"Unknown ({orig})"),
    }
    if func == "0":
        result["expected_response"] = mti[0:2] + "1" + mti[3]
        result["response_note"] = (
            f"If no response to {mti} arrives within timeout, "
            f"send a {mti[0]}4{mti[2]}{mti[3]} reversal."
        )
    elif func == "1":
        result["this_is_a"] = "response"
        result["original_request"] = mti[0:2] + "0" + mti[3]
    return result
