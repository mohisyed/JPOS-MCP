# Contributing to jPOS MCP Server

Thanks for your interest in contributing! This guide covers everything you need to get productive quickly.

---

## Getting Started

```bash
git clone https://github.com/mohisyed/JPOS-MCP.git
cd JPOS-MCP
uv sync --dev
uv run pytest tests/ -v        # should see 45 passed
uv run ruff check .             # should see All checks passed
```

### Project layout

```
main.py              ← Entry point, mounts 4 sub-servers
servers/             ← Tool implementations (one file per domain)
core/                ← Shared utilities (timeout, validators, logging)
data/                ← Static JSON lookup tables (iso_fields, mti_table, mandatory_fields)
knowledge/           ← RAG pipeline (ingest, chunker, loader)
tests/               ← pytest-asyncio tests (one file per module)
docs/                ← Engineering guide and roadmap
examples/            ← Sample JSON/XML files
docker/              ← Dockerfile and docker-compose.yml
```

---

## Development Workflow

1. **Branch from `dev`** — never commit directly to `main`
2. **Make your changes** — follow the patterns in existing code
3. **Run tests** — `uv run pytest tests/ -v`
4. **Run lint** — `uv run ruff check .`
5. **PR into `dev`** — keep PRs focused (one feature or fix per PR)

---

## Adding a New ISO 8583 Field

1. Edit `data/iso_fields.json` — add the field entry following the existing schema:
   ```json
   {
     "number": 130,
     "name": "Your Field Name",
     "format": "LLVAR",
     "type": "alphanumeric",
     "max_length": 99,
     "jpos_class_bcd": "IFB_LLVAR",
     "jpos_class_ascii": "IFA_LLVAR",
     "jpos_class_default": "IFA_LLVAR",
     "description": "What this field contains",
     "mandatory_for_mtis": [],
     "pci_sensitive": false,
     "notes": ""
   }
   ```
2. If the field is mandatory for any MTI, update `data/mandatory_fields.json`
3. Add a test in `tests/test_iso.py` verifying the field loads correctly
4. Run `uv run pytest tests/test_iso.py -v`

## Adding a New Tool

1. **Choose or create a sub-server** in `servers/`
2. **Decorate** with `@server.tool` and `@with_timeout(N.0)`:
   ```python
   @my_server.tool
   @with_timeout(5.0)
   async def my_tool(
       param: Annotated[str, Field(description="What this param is")]
   ) -> dict:
       """Docstring becomes the tool description in MCP."""
       ...
   ```
3. **All tools must be `async def`** — the `@with_timeout()` decorator uses `asyncio.wait_for()` which only works with coroutines
4. **Return dicts for errors, not exceptions** — this lets AI clients reason about the failure:
   ```python
   return {"error": "Field not found", "suggestion": "Check the field number"}
   ```
5. **Mount in `main.py`** if it's a new sub-server:
   ```python
   from servers.my_domain import my_server
   mcp.mount(my_server, namespace="mydomain")
   ```
6. **Add tests** covering valid input, invalid input, and edge cases
7. **Run**: `uv run ruff check . && uv run pytest tests/ -v`

## Adding Documents to the Knowledge Base

1. Place `.pdf` or `.md` files in `knowledge/sources/`
2. Run `uv run python knowledge/ingest.py`
3. Verify with the MCP Inspector: `uv run fastmcp dev inspector main.py:mcp`
4. Ingestion is **idempotent** — re-running skips existing chunks

The ingest script also picks up markdown from `docs/` automatically.

---

## Testing Guide

### Why we test aggressively

A wrong packager class name costs hours of debugging byte-level parsing errors. A missed PAN in logs is a PCI compliance violation. Our tests are the last line of defense.

### Test categories

Every tool needs tests in three categories:

| Category | Example | Why |
|----------|---------|-----|
| Happy path | Valid field number returns correct spec | Proves the tool works |
| Invalid input | Out-of-range field, malformed XML | Proves errors are structured, not crashes |
| Edge cases | PCI-sensitive fields, boundary lengths, empty collections | Catches subtle bugs |

### Running tests

```bash
# All tests
uv run pytest tests/ -v

# Single file
uv run pytest tests/test_message.py -v

# Single test
uv run pytest tests/test_message.py::test_build_message_real_pan_rejected -v

# With coverage (target: 80%+)
uv run pytest tests/ --cov=servers --cov=core --cov-report=term-missing

# Stop on first failure
uv run pytest tests/ -x

# Show print output (normally captured)
uv run pytest tests/ -s
```

### Mocking ChromaDB in tests

RAG tests should not require a running ChromaDB instance. Use the `mock_chroma_collection` fixture from `conftest.py`:

```python
@pytest.mark.asyncio
async def test_search_with_results(mock_chroma_collection):
    with patch("servers.rag._get_collection", new_callable=AsyncMock, return_value=mock_chroma_collection):
        result = await search_jpos("my query")
    assert len(result) == 2
```

---

## Code Standards

### Must-follow rules

- **`ruff check .` must pass** with zero errors before any PR
- **All tools must be `async def`** with `@with_timeout()` — sync tools can't be cancelled
- **Never use `print()`** — stdout is the JSON-RPC stream on stdio transport. Use `logging.getLogger(__name__)`
- **Never log real PANs** — fields 2, 35, 45, 52, 55, 64 are auto-redacted by `PaymentSafeFormatter`, but don't create new log paths that bypass it
- **Only test PANs in code/tests** — use `4111111111111111` or others from `core.validators.SAFE_TEST_PANS`
- **`fastmcp==3.1.1` stays pinned exactly** — v3 has breaking changes from v2, and we pin to avoid surprises

### Style

- Line length: 100 (configured in `pyproject.toml`)
- Formatter: `black`
- Linter: `ruff`
- Type hints on tool parameters (FastMCP generates JSON Schema from them)

---

## Architecture Decisions

Key decisions are documented in [docs/roadmap-and-architecture.md](docs/roadmap-and-architecture.md). The short version:

- **Python over Java** — FastMCP is the reference MCP implementation, RAG pipelines are simpler in Python, and JVM startup is too slow for stdio transport
- **Sub-server composition** — each domain is independently testable and deployable
- **ChromaDB for V1** — zero infrastructure, embedded, good enough for <50k chunks. Migration to pgvector planned for V3
- **Deterministic tools** — tools read from verified JSON data, never let the LLM guess jPOS class names
