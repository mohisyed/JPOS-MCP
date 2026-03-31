def chunk_text(text: str, size: int = 450, overlap: int = 70) -> list[str]:
    """
    Split into overlapping chunks. Overlap ensures answers spanning chunk
    boundaries are captured in at least one chunk.
    Target: 400-600 words. Too small = no context. Too large = diluted signal.
    """
    words = text.split()
    return [
        " ".join(words[i : i + size])
        for i in range(0, max(1, len(words) - size + 1), size - overlap)
        if len(words[i : i + size]) > 30
    ]
