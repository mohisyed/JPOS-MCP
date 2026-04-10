import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
from pathlib import Path

CHROMA_PATH = Path(__file__).parent / "chroma_db"

_client = None
_collection = None


def get_collection():
    """Singleton ChromaDB collection wrapper for the jpos_docs collection."""
    global _client, _collection
    if _collection is not None:
        return _collection
    embed_fn = SentenceTransformerEmbeddingFunction(model_name="all-mpnet-base-v2")
    _client = chromadb.PersistentClient(path=str(CHROMA_PATH))
    _collection = _client.get_or_create_collection(
        name="jpos_docs",
        embedding_function=embed_fn,
        metadata={"hnsw:space": "cosine"},
    )
    return _collection
