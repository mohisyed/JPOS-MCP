import logging
import sys
import re

NEVER_LOG_FIELDS = {"2", "35", "45", "52", "55", "64"}


class PaymentSafeFormatter(logging.Formatter):
    def format(self, record):
        msg = super().format(record)
        for f in NEVER_LOG_FIELDS:
            msg = re.sub(
                rf"(field_{f}[\"\s:]+)[\"']?[\w/+=]{{4,}}[\"']?",
                r"\1[REDACTED]",
                msg,
            )
        return msg


# ALWAYS stderr — never stdout
handler = logging.StreamHandler(sys.stderr)
handler.setFormatter(
    PaymentSafeFormatter("%(asctime)s [%(levelname)-8s] %(name)s: %(message)s")
)
logging.basicConfig(handlers=[handler], level=logging.INFO, force=True)

# Suppress noisy third-party loggers
logging.getLogger("chromadb").setLevel(logging.WARNING)
logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
