import json
import logging
from pathlib import Path
from typing import Annotated

from pydantic import Field
from fastmcp import FastMCP

from core.timeout import with_timeout
from core.validators import contains_likely_real_pan

logger = logging.getLogger(__name__)
msg_server = FastMCP("Message")

_DATA_DIR = Path(__file__).parent.parent / "data"
_FIELDS = json.loads((_DATA_DIR / "iso_fields.json").read_text())["fields"]
_MANDATORY = json.loads((_DATA_DIR / "mandatory_fields.json").read_text())


@msg_server.tool
@with_timeout(5.0)
async def build_message(
    fields: Annotated[
        dict,
        Field(
            description=(
                'Dict mapping field number strings to values. '
                'Field "0" must be the MTI. '
                'Example: {"0": "0200", "2": "4111111111111111", "3": "000000"}'
            )
        ),
    ],
) -> dict:
    """
    Validate an ISO 8583 message field dictionary.
    Checks MTI validity, missing mandatory fields, value length violations,
    and potential real PANs (detected via Luhn algorithm — rejected for safety).
    Only test PANs (4111111111111111 etc.) are accepted.
    """
    errors, warnings, field_analysis = [], [], {}

    mti = str(fields.get("0", ""))
    if not mti or len(mti) != 4 or not mti.isdigit():
        return {
            "is_valid": False,
            "errors": ["Field 0 (MTI) missing or invalid."],
            "warnings": [],
            "field_analysis": {},
            "missing_mandatory": [],
        }

    # PAN detection — FIRST, before any other processing
    for field_num, value in fields.items():
        is_pan, msg = contains_likely_real_pan(str(value))
        if is_pan:
            return {
                "is_valid": False,
                "errors": [f"SECURITY: {msg} in field {field_num}."],
                "warnings": [],
                "field_analysis": {},
                "missing_mandatory": [],
            }

    # Mandatory field check
    mandatory = _MANDATORY.get(mti, [])
    present = set(str(k) for k in fields.keys()) - {"0"}
    missing = [f for f in mandatory if str(f) not in present]
    for f in missing:
        fname = _FIELDS.get(str(f), {}).get("name", f"Field {f}")
        errors.append(f"Field {f} ({fname}) is mandatory for {mti} but missing.")

    # Per-field validation
    for field_num, value in fields.items():
        if field_num == "0":
            continue
        spec = _FIELDS.get(str(field_num))
        if not spec:
            warnings.append(f"Field {field_num} not in ISO 8583 standard.")
            continue
        val_len = len(str(value))
        max_len = spec["max_length"]
        ok = val_len <= max_len
        if not ok:
            errors.append(
                f"Field {field_num} ({spec['name']}): length {val_len} > max {max_len}."
            )
        field_analysis[field_num] = {
            "name": spec["name"],
            "value_length": val_len,
            "max_length": max_len,
            "ok": ok,
        }

    return {
        "mti": mti,
        "is_valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "missing_mandatory": missing,
        "field_analysis": field_analysis,
    }
