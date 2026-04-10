"""
Document chunking for the RAG pipeline.

Quality matters more than quantity. A small number of high-signal chunks
produces better retrieval than a large number of polluted chunks. The
filters here remove TOC dot-leaders, copyright boilerplate, page headers,
and any chunk where the information density is too low to be useful.
"""

import re


# Patterns that indicate a chunk is mostly junk and should be dropped
_PDF_BOILERPLATE_PATTERNS = [
    re.compile(r"©.*?All rights reserved\.?", re.IGNORECASE),
    re.compile(r"Copyright.*?Organization.*?Standardization", re.IGNORECASE | re.DOTALL),
    re.compile(r"Provided by IHS.*?$", re.MULTILINE),
    re.compile(r"Not for Resale.*?$", re.MULTILINE),
    re.compile(r"No reproduction or networking permitted.*?$", re.MULTILINE),
    re.compile(r"--`[\s\S]*?---", re.MULTILINE),
    # ISO spec page headers like "ISO 8583-1:2003(E) iv"
    re.compile(r"ISO 8583-\d+:\d{4}\(E\)\s*[ivxlcdm0-9]+\b", re.MULTILINE),
]

# Dot-leader patterns: "Section name . . . . . . . . 99"
_DOT_LEADER_LINE = re.compile(r"^.*?\.{3,}.*?\d+\s*$", re.MULTILINE)


def _clean_text(text: str) -> str:
    """Strip PDF noise and dot-leader TOC entries from raw extracted text."""
    for pattern in _PDF_BOILERPLATE_PATTERNS:
        text = pattern.sub("", text)
    # Remove TOC dot-leader lines entirely
    text = _DOT_LEADER_LINE.sub("", text)
    # Collapse runs of dots/spaces (left over from broken TOC entries)
    text = re.sub(r"\.{4,}", "", text)
    # Collapse whitespace
    text = re.sub(r"\n{3,}", "\n\n", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def _is_high_signal(chunk: str, min_words: int = 25) -> bool:
    """
    Reject chunks that lack genuine content.

    A chunk is high-signal if it has at least `min_words` real words and
    isn't dominated by table-of-contents dot-leaders. Markdown tables and
    XML examples are explicitly allowed (they have lower letter ratios but
    high information density).
    """
    if not chunk or not chunk.strip():
        return False

    words = chunk.split()
    real_words = [w for w in words if any(c.isalpha() for c in w) and len(w) > 1]
    if len(real_words) < min_words:
        return False

    # Reject TOC dot-leader chunks: more than 25% pure-dot or pure-number tokens
    junk_tokens = sum(
        1 for w in words
        if w.replace(".", "").replace(",", "").isdigit() or set(w) <= {".", " "}
    )
    if junk_tokens / max(1, len(words)) > 0.25:
        return False

    # Letter ratio check — use a lenient threshold for tables/code
    # Markdown tables (| | |) and XML (<>) have lots of structural chars
    # but real content. Only reject if letters are *very* sparse.
    letters = sum(1 for c in chunk if c.isalpha())
    non_space = sum(1 for c in chunk if not c.isspace())
    if non_space == 0:
        return False
    letter_ratio = letters / non_space

    # Detect tables/code: lots of | or <> means structured content
    is_structured = (chunk.count("|") + chunk.count("<") + chunk.count(">")) > 5
    threshold = 0.35 if is_structured else 0.55
    if letter_ratio < threshold:
        return False

    return True


def chunk_text(text: str, size: int = 200, overlap: int = 40) -> list[str]:
    """
    Split text into overlapping word-based chunks for embedding.

    Strategy:
    - Strip PDF boilerplate and TOC dot-leaders before chunking
    - 200-word chunks with 40-word overlap (focused signal, captures
      answers spanning boundaries)
    - Drop any chunk that fails the high-signal filter

    Args:
        text: Raw text to chunk
        size: Target words per chunk
        overlap: Word overlap between adjacent chunks

    Returns:
        List of chunks that passed quality filtering
    """
    text = _clean_text(text)
    if not text:
        return []

    words = text.split()
    if len(words) < 30:
        return []

    chunks = []
    step = max(1, size - overlap)
    for i in range(0, max(1, len(words) - size + 1), step):
        candidate = " ".join(words[i : i + size])
        if _is_high_signal(candidate):
            chunks.append(candidate)

    # Edge case: short documents that fit in one chunk
    if not chunks and _is_high_signal(text):
        chunks.append(text)

    return chunks
