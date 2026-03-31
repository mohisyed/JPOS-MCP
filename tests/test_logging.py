import logging
from core.logging import PaymentSafeFormatter


def test_payment_safe_formatter_redacts_fields():
    formatter = PaymentSafeFormatter("%(message)s")
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname="", lineno=0,
        msg='field_2: "4111111111111111"', args=(), exc_info=None,
    )
    result = formatter.format(record)
    assert "[REDACTED]" in result
    assert "4111111111111111" not in result


def test_payment_safe_formatter_passes_safe_fields():
    formatter = PaymentSafeFormatter("%(message)s")
    record = logging.LogRecord(
        name="test", level=logging.INFO, pathname="", lineno=0,
        msg='field_3: "000000"', args=(), exc_info=None,
    )
    result = formatter.format(record)
    assert "000000" in result
    assert "[REDACTED]" not in result


def test_stderr_handler_configured():
    """core.logging module should have configured stderr handler."""
    import sys
    root = logging.getLogger()
    stderr_handlers = [h for h in root.handlers if hasattr(h, 'stream') and h.stream == sys.stderr]
    assert len(stderr_handlers) > 0
