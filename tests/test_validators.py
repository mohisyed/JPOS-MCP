from core.validators import luhn_check, contains_likely_real_pan, SAFE_TEST_PANS


def test_luhn_check_valid_test_pan():
    assert luhn_check("4111111111111111") is True


def test_luhn_check_invalid():
    assert luhn_check("1234567890123456") is False


def test_luhn_check_too_short():
    assert luhn_check("123") is False


def test_luhn_check_too_long():
    assert luhn_check("1" * 20) is False


def test_contains_likely_real_pan_test_pan():
    """All test PANs should be safe."""
    for pan in SAFE_TEST_PANS:
        is_real, msg = contains_likely_real_pan(pan)
        assert is_real is False, f"Test PAN {pan} was flagged as real"


def test_contains_likely_real_pan_detected():
    """Luhn-valid non-test PAN should be caught."""
    is_real, msg = contains_likely_real_pan("4532015112830366")
    assert is_real is True
    assert "Potential real card" in msg


def test_contains_likely_real_pan_safe_string():
    """Regular text should not trigger."""
    is_real, msg = contains_likely_real_pan("hello world")
    assert is_real is False


def test_contains_likely_real_pan_with_separators():
    """PANs with dashes/spaces should still be detected."""
    is_real, msg = contains_likely_real_pan("4532-0151-1283-0366")
    assert is_real is True
