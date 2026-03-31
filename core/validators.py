import re
import logging

logger = logging.getLogger(__name__)


def luhn_check(number: str) -> bool:
    """Returns True if number passes Luhn checksum. All major card PANs satisfy this."""
    digits = [int(d) for d in number if d.isdigit()]
    if not (13 <= len(digits) <= 19):
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


SAFE_TEST_PANS = {
    "4111111111111111",  # Visa test
    "4012888888881881",  # Visa test
    "5500005555555559",  # Mastercard test
    "5105105105105100",  # Mastercard test
    "378282246310005",  # Amex test
    "6011111111111117",  # Discover test
}


def contains_likely_real_pan(value: str) -> tuple[bool, str]:
    """Returns (is_likely_real_pan, message). Safe test PANs always return (False, '')."""
    stripped = re.sub(r"[\s\-.]", "", str(value))
    if stripped in SAFE_TEST_PANS:
        return False, ""
    for match in re.finditer(r"\d{13,19}", stripped):
        candidate = match.group()
        if candidate in SAFE_TEST_PANS:
            continue
        if luhn_check(candidate):
            masked = candidate[:6] + "*" * (len(candidate) - 10) + candidate[-4:]
            logger.warning(f"Potential real PAN detected (masked): {masked}")
            return True, (
                f"Potential real card number detected: {masked}. "
                f"This server only accepts test PANs. Use 4111111111111111."
            )
    return False, ""
