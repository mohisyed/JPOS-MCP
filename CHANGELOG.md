# Changelog

All notable changes to jPOS MCP Server will be documented in this file.

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Planned
- Docker deployment (`Dockerfile` + `docker-compose.yml`) with non-root user, healthcheck, persistent volumes
- `/health` endpoint — version, tool count, ChromaDB chunk count
- Claude Desktop verified stdio config with step-by-step README
- `README.md` — public landing page with demo GIF, 3-step quickstart
- `CONTRIBUTING.md`, `LICENSE` (MIT)
- GitHub release: `v0.1.0`

---

## [0.1.0-alpha] — 2026-03-31

Initial project scaffold with all 6 V1 tools implemented and passing tests.

### Added
- Complete production engineering guide (`docs/jpos-mcp-guide.md`)
- Roadmap and architecture document (`docs/roadmap-and-architecture.md`)
- `CLAUDE.md` — Claude Code project guidance
- `main.py` entry point mounting 4 sub-servers via FastMCP v3.1.1
- `servers/iso.py` — `lookup_field` (all 128 ISO 8583 fields) and `decode_mti` (MTI breakdown with expected response)
- `servers/jpos_tools.py` — `generate_packager` (deterministic GenericPackager XML) and `validate_descriptor` (Q2 deploy descriptor linting)
- `servers/message.py` — `build_message` (field dict validation, mandatory field checks, Luhn-based PAN detection)
- `servers/rag.py` — `search_jpos` (semantic search over jPOS docs via ChromaDB)
- `core/timeout.py` — `@with_timeout()` async guardrail decorator (2s/5s/10s/15s tiers)
- `core/validators.py` — Luhn algorithm, test PAN whitelist, real PAN rejection
- `core/logging.py` — `PaymentSafeFormatter` with sensitive field redaction, stderr-only output
- `data/iso_fields.json` (128 fields with BCD + ASCII jPOS classes), `data/mti_table.json`, `data/mandatory_fields.json`
- `knowledge/ingest.py`, `knowledge/loader.py`, `knowledge/chunker.py` — ChromaDB RAG pipeline
- 20 pytest-asyncio tests (all passing) covering all tools, timeouts, and PAN detection
- `ruff` lint clean
- `.claude/settings.json` — PostToolUse hook to update changelog on push
