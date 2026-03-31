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

embed_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path=str(CHROMA_PATH))
col = client.get_or_create_collection(
    name="jpos_docs",
    embedding_function=embed_fn,
    metadata={"hnsw:space": "cosine"},
)


def ingest_pdf(path: Path, source_name: str) -> int:
    doc = fitz.open(str(path))
    added = 0
    for page_num in range(len(doc)):
        text = doc[page_num].get_text("text")
        if not text.strip():
            continue
        for i, chunk in enumerate(chunk_text(text)):
            chunk_id = f"{source_name}_p{page_num}_c{i}"
            if col.get(ids=[chunk_id])["ids"]:
                continue  # idempotent — skip existing
            prefixed = f"[{source_name} > Page {page_num + 1}]\n{chunk}"
            col.add(
                documents=[prefixed],
                metadatas=[{"source": source_name, "page": page_num + 1}],
                ids=[chunk_id],
            )
            added += 1
    logger.info(f"{source_name}: added {added} new chunks")
    return added


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    total = 0
    for pdf in sorted(SOURCES_PATH.glob("*.pdf")):
        total += ingest_pdf(pdf, pdf.stem)
    print(f"Done. New chunks: {total}. Total in DB: {col.count()}")
