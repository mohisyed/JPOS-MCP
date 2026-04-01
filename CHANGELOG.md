# Changelog

All notable changes to jPOS MCP Server will be documented in this file.

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Planned
- GitHub release: `v0.1.0`
- Demo GIF for README
- Align tests with Section 14 class-based patterns from updated guide
- Implement Section 19 enterprise customization (`core/spec_loader.py`, `custom_spec/` layered overrides)

### Added
- `knowledge/ingest.py` — markdown ingestion with section-aware chunking (splits on `##` headings), auto-ingests `docs/*.md` alongside PDFs
- `tests/test_mcp_integration.py` — 9 MCP protocol integration tests via FastMCP Client (tool registration, namespace mounting, JSON Schema generation, end-to-end calls, PAN safety through protocol)
- `README.md` — comprehensive rewrite: table of contents, detailed testing section (why/how/structure), RAG setup guide, MCP Inspector instructions, Claude Desktop setup (macOS + Windows), troubleshooting, security details
- `CONTRIBUTING.md` — expanded: project layout, development workflow, testing guide (categories, mocking, pytest flags), code standards, architecture decisions
- `docs/jpos-mcp-guide.md` — updated to 4,039 lines: new Section 14 (complete testing strategy with class-based tests, data cross-validation, MCP integration), new Section 19 (enterprise customization with layered spec overrides, custom fields, private doc ingestion)
- 54 total tests (45 unit + 9 integration), all passing, ruff clean
- RAG knowledge base: 193 chunks (164 from jPOS PDF + 29 from project docs)

### Changed
- `CLAUDE.md` — updated status to V1 complete, fixed MCP Inspector command

### Fixed
- `knowledge/ingest.py` — import path works both as script (`uv run python knowledge/ingest.py`) and as module

---

## [0.1.0] — 2026-03-31

V1 MVP complete. All 6 tools implemented, tested (91% coverage), documented, and Docker-ready.

### Added
- `main.py` entry point mounting 4 sub-servers via FastMCP v3.1.1
- `/health` tool — returns server version, tool count, ChromaDB chunk count
- `servers/iso.py` — `lookup_field` (all 128 ISO 8583 fields) and `decode_mti` (MTI breakdown with expected response)
- `servers/jpos_tools.py` — `generate_packager` (deterministic GenericPackager XML) and `validate_descriptor` (Q2 deploy descriptor linting)
- `servers/message.py` — `build_message` (field dict validation, mandatory field checks, Luhn-based PAN detection)
- `servers/rag.py` — `search_jpos` (semantic search over jPOS docs via ChromaDB)
- `core/timeout.py` — `@with_timeout()` async guardrail decorator (2s/5s/10s/15s tiers)
- `core/validators.py` — Luhn algorithm, test PAN whitelist, real PAN rejection
- `core/logging.py` — `PaymentSafeFormatter` with sensitive field redaction, stderr-only output
- `data/iso_fields.json` (128 fields with BCD + ASCII jPOS classes), `data/mti_table.json`, `data/mandatory_fields.json`
- `knowledge/ingest.py`, `knowledge/loader.py`, `knowledge/chunker.py` — ChromaDB RAG pipeline
- `docker/Dockerfile` — python:3.11-slim, pre-downloads embedding model, non-root user
- `docker/docker-compose.yml` — persistent ChromaDB volume, healthcheck, read-only sources mount
- `README.md` — quickstart, tool reference table, architecture diagram, Docker instructions
- `CONTRIBUTING.md` — setup instructions, how to add fields/tools/docs
- `LICENSE` — MIT
- `examples/` — `auth_request.json`, `visa_packager_bcd.xml`, `channel_descriptor.xml`
- 45 pytest-asyncio tests, 91% coverage, `ruff` lint clean
- `.claude/settings.json` — PostToolUse hook to update changelog on push
- Complete production engineering guide (`docs/jpos-mcp-guide.md`)
- Roadmap and architecture document (`docs/roadmap-and-architecture.md`)
- `CLAUDE.md` — Claude Code project guidance
