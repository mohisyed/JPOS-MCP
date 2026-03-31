# Contributing to jPOS MCP Server

Thanks for your interest in contributing!

## Getting Started

```bash
git clone https://github.com/mohisyed/JPOS-MCP.git
cd JPOS-MCP
uv sync --dev
uv run pytest tests/ -v
```

## Adding a New ISO 8583 Field

1. Edit `data/iso_fields.json` — add the field entry following the existing schema
2. If the field is mandatory for any MTI, update `data/mandatory_fields.json`
3. Add a test in `tests/test_iso.py` verifying the field loads correctly

## Adding a New Tool

1. Create or extend a server file in `servers/`
2. Decorate with `@server.tool` and `@with_timeout(N.0)` — all tools must be `async def`
3. Mount in `main.py` if it's a new sub-server
4. Add tests covering valid input, invalid input, and edge cases
5. Run `uv run ruff check .` and `uv run pytest tests/ -v`

## Adding Documents to the Knowledge Base

1. Place PDFs in `knowledge/sources/`
2. Run `uv run python knowledge/ingest.py`
3. Verify with a search query via the `docs_search_jpos` tool

## Code Standards

- `ruff check .` must pass with zero errors
- `uv run pytest tests/ -v` must pass with 80%+ coverage
- All logging to stderr via `logging.getLogger(__name__)` — never `print()`
- No real PANs anywhere in code, tests, or examples — use test PANs only

## Pull Requests

- Branch from `dev`, PR into `dev`
- Keep PRs focused — one feature or fix per PR
- Include tests for new functionality
