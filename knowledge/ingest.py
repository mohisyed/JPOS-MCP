import fitz  # PyMuPDF
import chromadb
import logging
from pathlib import Path
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
try:
    from knowledge.chunker import chunk_text
except ModuleNotFoundError:
    from chunker import chunk_text

logger = logging.getLogger(__name__)

CHROMA_PATH = Path(__file__).parent / "chroma_db"
SOURCES_PATH = Path(__file__).parent / "sources"

embed_fn = SentenceTransformerEmbeddingFunction(model_name="all-mpnet-base-v2")
client = chromadb.PersistentClient(path=str(CHROMA_PATH))
col = client.get_or_create_collection(
    name="jpos_docs",
    embedding_function=embed_fn,
    metadata={"hnsw:space": "cosine"},
)


DOCS_PATH = Path(__file__).parent.parent / "docs"


def _short_source(source_name: str) -> str:
    """Shorten verbose PDF filenames for display only — embeddings see clean text."""
    if "ISO 8583" in source_name:
        return "ISO 8583 Spec"
    if "proguide" in source_name.lower():
        return "jPOS Programmer Guide"
    return source_name[:40]


def ingest_pdf(path: Path, source_name: str) -> int:
    doc = fitz.open(str(path))
    added = 0
    short_name = _short_source(source_name)
    for page_num in range(len(doc)):
        text = doc[page_num].get_text("text")
        if not text.strip():
            continue
        for i, chunk in enumerate(chunk_text(text)):
            chunk_id = f"{source_name}_p{page_num}_c{i}"
            if col.get(ids=[chunk_id])["ids"]:
                continue  # idempotent — skip existing
            # Embed pure content without metadata prefix —
            # the metadata is stored separately and surfaced at query time
            col.add(
                documents=[chunk],
                metadatas=[
                    {
                        "source": short_name,
                        "source_full": source_name,
                        "page": page_num + 1,
                    }
                ],
                ids=[chunk_id],
            )
            added += 1
    logger.info(f"{short_name}: added {added} new chunks")
    return added


def ingest_markdown(path: Path, source_name: str) -> int:
    """Ingest a markdown file, splitting on ## headings for section metadata."""
    text = path.read_text(encoding="utf-8")
    added = 0
    # Split by ## headings to preserve section context
    sections = []
    current_section = "Introduction"
    current_text = []
    for line in text.split("\n"):
        if line.startswith("## "):
            if current_text:
                sections.append((current_section, "\n".join(current_text)))
            current_section = line.lstrip("# ").strip()
            current_text = []
        else:
            current_text.append(line)
    if current_text:
        sections.append((current_section, "\n".join(current_text)))

    for section_name, section_text in sections:
        if not section_text.strip():
            continue
        for i, chunk in enumerate(chunk_text(section_text)):
            chunk_id = f"{source_name}_{section_name[:30].replace(' ', '_')}_c{i}"
            if col.get(ids=[chunk_id])["ids"]:
                continue
            # Prepend the section name once at the start so the embedding
            # captures topical context without polluting with file paths
            embedded = f"{section_name}\n\n{chunk}"
            col.add(
                documents=[embedded],
                metadatas=[{"source": source_name, "section": section_name}],
                ids=[chunk_id],
            )
            added += 1
    logger.info(f"{source_name}: added {added} new chunks")
    return added


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    total = 0

    # Ingest PDFs from knowledge/sources/ (recursive)
    for pdf in sorted(SOURCES_PATH.rglob("*.pdf")):
        total += ingest_pdf(pdf, pdf.stem)

    # Ingest markdown docs from docs/ (recursive)
    for md in sorted(DOCS_PATH.rglob("*.md")):
        total += ingest_markdown(md, md.stem)

    # Ingest any markdown in knowledge/sources/ too (recursive — for tutorials)
    for md in sorted(SOURCES_PATH.rglob("*.md")):
        total += ingest_markdown(md, md.stem)

    print(f"Done. New chunks: {total}. Total in DB: {col.count()}")
