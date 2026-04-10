import re


def chunk_text(text: str, size: int = 200, overlap: int = 40) -> list[str]:
    """
    Split into overlapping chunks optimized for retrieval quality.

    Smaller chunks (200 words vs 450) produce better cosine similarity scores
    because the embedding captures a more focused topic per vector.
    Overlap ensures answers spanning chunk boundaries are captured.

    Min chunk size of 20 words filters out copyright headers and boilerplate.
    """
    # Clean common PDF noise
    text = re.sub(r"©.*?All rights reserved\.?", "", text)
    text = re.sub(r"Copyright International Organization.*?$", "", text, flags=re.MULTILINE)
    text = re.sub(r"Provided by IHS.*?$", "", text, flags=re.MULTILINE)
    text = re.sub(r"Not for Resale.*?$", "", text, flags=re.MULTILINE)
    text = re.sub(r"--`.*?---", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)

    words = text.split()
    return [
        " ".join(words[i : i + size])
        for i in range(0, max(1, len(words) - size + 1), size - overlap)
        if len(words[i : i + size]) > 20
    ]
