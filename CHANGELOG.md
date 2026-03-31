# Changelog

All notable changes to jPOS MCP Server will be documented in this file.

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- Complete production engineering guide (`docs/jpos-mcp-guide.md`) — 1,938-line spec covering ISO 8583, jPOS, MCP protocol, FastMCP v3, RAG pipelines, system architecture, tool designs, data schemas, security framework, deployment, and roadmap
- Roadmap and architecture document (`docs/roadmap-and-architecture.md`) — system diagrams, decision rationale, phased V1/V2/V3 plan with checkboxes, release strategy
- `CLAUDE.md` — Claude Code guidance for build commands, architecture overview, critical constraints

### Planned (V1 — MVP)
- `iso_lookup_field` — ISO 8583 field spec lookup (all 128 fields, BCD + ASCII jPOS classes)
- `iso_decode_mti` — MTI breakdown with expected response and reversal hints
- `jpos_generate_packager` — deterministic GenericPackager XML generation from natural language
- `jpos_validate_descriptor` — Q2 deploy descriptor linting (channel-adaptor, QMUX, txnmgr rules)
- `msg_build_message` — field dict validation with mandatory field checks and Luhn-based PAN detection
- `docs_search_jpos` — RAG semantic search over jPOS Programmer's Guide via ChromaDB
- `core/timeout.py` — `@with_timeout()` async guardrail decorator
- `core/validators.py` — Luhn algorithm, test PAN whitelist, real PAN rejection
- `core/logging.py` — `PaymentSafeFormatter` with field redaction, stderr-only output
- `data/iso_fields.json`, `data/mti_table.json`, `data/mandatory_fields.json` — static lookup tables
- `knowledge/ingest.py` — PDF/HTML ingestion into ChromaDB with idempotent chunking
- Docker deployment (`Dockerfile` + `docker-compose.yml`) with non-root user, healthcheck, persistent volumes
- Claude Desktop stdio integration
- pytest-asyncio test suite targeting 80%+ coverage

---

## [0.1.0] — TBD

First public release. See V1 plan above.
