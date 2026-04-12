# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

jPOS MCP Server — a Model Context Protocol server that provides deterministic ISO 8583 and jPOS framework lookups to AI agents. Tools replace AI inference with verified data from JSON files and a ChromaDB-backed RAG pipeline over jPOS documentation.

**Status:** V1 MVP complete. 6 tools implemented, 114 tests (91% coverage), Docker-ready, RAG pipeline with ~786 chunks indexed and cross-encoder reranking.

## Build & Run Commands

```bash
# Install dependencies
uv sync --dev

# Run server (stdio transport, for Claude Desktop)
uv run python main.py

# Run server (HTTP transport, for Docker/team)
MCP_TRANSPORT=http MCP_PORT=8000 uv run python main.py

# Open MCP Inspector (browser-based test UI)
uv run fastmcp dev inspector main.py:mcp

# Run all tests
uv run pytest tests/ -v

# Run a single test file
uv run pytest tests/test_iso.py -v

# Run a single test function
uv run pytest tests/test_iso.py::test_lookup_field_valid -v

# Coverage
uv run pytest tests/ --cov=servers --cov=core

# Lint
ruff check .

# Format
black .

# Ingest docs into ChromaDB (PDFs from knowledge/sources/, markdown from docs/)
# First run downloads ~90MB embedding model
uv run python knowledge/ingest.py

# Docker
docker compose -f docker/docker-compose.yml up -d --build
```

## Architecture

The server uses **FastMCP v3.1.1** with sub-server composition. `main.py` mounts four domain-specific servers under namespaces:

- `servers/iso.py` → namespace `iso` — `lookup_field`, `decode_mti` (static JSON lookups from `data/`)
- `servers/jpos_tools.py` → namespace `jpos` — `generate_packager`, `validate_descriptor` (XML generation/validation)
- `servers/message.py` → namespace `msg` — `build_message` (field dict validation with PAN detection)
- `servers/rag.py` → namespace `docs` — `search_jpos` (ChromaDB semantic search over jPOS Programmer's Guide)

Each sub-server is independently testable. A bug in RAG doesn't affect ISO tools.

### Data flow

Tools in `servers/iso.py`, `servers/jpos_tools.py`, and `servers/message.py` read from `data/*.json` files loaded once at module import time. The RAG tool in `servers/rag.py` lazily initializes a ChromaDB collection with a double-checked lock pattern (`_get_collection()`).

### Shared utilities (`core/`)

- `timeout.py` — `@with_timeout(seconds)` decorator wrapping every tool with `asyncio.wait_for()`. Returns structured error dicts on timeout, not exceptions. Timeout tiers: 2s (JSON lookup), 5s (XML parsing), 10s (packager generation), 15s (RAG search).
- `validators.py` — Luhn algorithm PAN detection. Rejects real PANs, allows a whitelist of test PANs (e.g., `4111111111111111`). Must be called before any other processing in `build_message`.
- `logging.py` — `PaymentSafeFormatter` that redacts sensitive ISO fields (2, 35, 45, 52, 55, 64). All logging to stderr only — stdout corrupts the JSON-RPC stream on stdio transport.

## Critical Constraints

- **FastMCP v3.1.1 must be pinned exactly** — v3 has 16 breaking changes from v2 (different `mount()` API, removed `@mcp.prompt`, changed `Context` import path). Do not use `~=` or `>=`.
- **All tools must be `async def`** — the `@with_timeout()` decorator uses `asyncio.wait_for()` which requires coroutines. Sync functions run in a threadpool and cannot be cancelled.
- **Never write to stdout** — stdio transport uses stdout for JSON-RPC. Use `logging.getLogger(__name__)` with stderr handler. No `print()` statements.
- **PAN safety** — `contains_likely_real_pan()` must run before any field processing in `build_message`. Only test PANs from the whitelist are accepted.
- **Tool errors return dicts, not exceptions** — allows AI clients to reason about failures and retry.

## Testing Conventions

- pytest with `asyncio_mode = "auto"` (configured in `pyproject.toml`)
- Current coverage: **91%** (target 80%+)
- RAG tests use mock collections (no ChromaDB dependency in CI)
- Every tool needs tests for: valid input, invalid type, out-of-range values
- Timeout guardrail tests verify slow coroutines return error dicts
- PAN detection tests verify real Luhn-valid PANs are rejected and test PANs are accepted

### Test files

| File | Covers |
|------|--------|
| `tests/test_iso.py` | `lookup_field`, `decode_mti` — valid/invalid fields, request/response/network MTIs |
| `tests/test_jpos_tools.py` | `generate_packager` (BCD/ASCII/default), `validate_descriptor` (QMUX, channel-adaptor, txnmgr, malformed XML) |
| `tests/test_message.py` | `build_message` — valid messages, missing MTI/mandatory fields, length violations, PAN rejection, nonstandard fields |
| `tests/test_rag.py` | `search_jpos` — no collection, empty collection, populated results with mock |
| `tests/test_timeout.py` | `@with_timeout` — timeout fires, fast passes, exceptions caught |
| `tests/test_validators.py` | `luhn_check`, `contains_likely_real_pan` — valid/invalid/short/long, test PAN whitelist, separators |
| `tests/test_logging.py` | `PaymentSafeFormatter` redaction, stderr handler configured |

## Transport Modes

Controlled by `MCP_TRANSPORT` env var:
- `stdio` (default) — local only, for Claude Desktop
- `http` — networked, for Docker/team deployment on `MCP_PORT` (default 8000)
