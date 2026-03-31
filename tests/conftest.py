import json
from pathlib import Path
from unittest.mock import MagicMock

import pytest

DATA_DIR = Path(__file__).parent.parent / "data"


@pytest.fixture
def iso_fields():
    return json.loads((DATA_DIR / "iso_fields.json").read_text())["fields"]


@pytest.fixture
def mti_table():
    return json.loads((DATA_DIR / "mti_table.json").read_text())


@pytest.fixture
def mandatory_fields():
    return json.loads((DATA_DIR / "mandatory_fields.json").read_text())


@pytest.fixture
def mock_chroma_collection():
    """Mock ChromaDB collection for RAG tests without requiring ChromaDB."""
    mock = MagicMock()
    mock.count.return_value = 100
    mock.query.return_value = {
        "documents": [["chunk1 about QMUX configuration", "chunk2 about channel setup"]],
        "metadatas": [
            [
                {"source": "proguide", "section": "QMUX", "page": 42},
                {"source": "proguide", "section": "Channel", "page": 15},
            ]
        ],
        "distances": [[0.15, 0.35]],
    }
    return mock
