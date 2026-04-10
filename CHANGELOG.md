# Changelog

All notable changes to jPOS MCP Server will be documented in this file.

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- **Query expansion** in `servers/rag.py` (`_expand_query`) — automatically adds context to short or jargon-heavy queries before embedding (jPOS class names, ISO acronyms, field numbers). Queries over 15 words are passed through unchanged.
- 5 new tests for query expansion behavior

### Changed
- **RAG quality benchmark: 0.576 → 0.615 average top score** across 14 representative queries
- **86% strong queries** (was 60%) — 12/14 strong, 2/14 good, 0 partial
- **Query "field 35 Track 2"**: 0.436 → 0.580 (PARTIAL → STRONG)
- **Query "IFA_LLVAR vs IFB_LLHEX"**: 0.450 → 0.568 (PARTIAL → STRONG)
- **Query "How do I configure field 39"**: 0.55 → 0.656
- **Chunker** (`knowledge/chunker.py`) — production-grade quality filtering:
  - Strips PDF boilerplate (copyright, IHS license, ISO page headers)
  - Removes TOC dot-leader lines (`. . . . .` table of contents)
  - Rejects chunks with <25 real words
  - Letter-ratio threshold relaxed for tables/code (0.35) vs prose (0.55)
  - Reduced chunk count from 621 → 546 (filtered 75 junk chunks)

### Planned
- GitHub release: `v0.1.0`
- Demo GIF for README
- PyPI publishing
- GitHub Actions CI/CD
- Implement Section 19 enterprise customization (`core/spec_loader.py`, `custom_spec/` layered overrides)

### Added
- `tests/test_mcp_integration.py` — 9 MCP protocol integration tests via FastMCP Client (tool registration, namespace mounting, JSON Schema generation, end-to-end calls, PAN safety through protocol)
- `knowledge/ingest.py` — markdown ingestion with section-aware chunking (splits on `##` headings), auto-ingests `docs/*.md` alongside PDFs
- `docs/iso8583-wikipedia-reference.md` — Wikipedia ISO 8583 field table reference for cross-validation
- `docs/jpos-packager-classes.md` — dedicated jPOS packager class reference (IFA_/IFB_ classes, common mistakes, quick reference table for all critical fields)
- `_meta` block in `data/iso_fields.json` documenting spec version (ISO 8583-1:1987) and pointing to `custom_spec/` for overrides
- ISO 8583-1:2003 spec PDF ingested into RAG (203 chunks)
- README.md comprehensive rewrite: table of contents, detailed testing section, RAG setup guide, MCP Inspector instructions, Claude Desktop setup (macOS + Windows), troubleshooting, security details
- CONTRIBUTING.md expanded: project layout, development workflow, testing guide, code standards, architecture decisions
- `docs/jpos-mcp-guide.md` — updated to 4,039 lines: new Section 14 (complete testing strategy), new Section 19 (enterprise customization)

### Changed
- **RAG embedding model upgraded** from `all-MiniLM-L6-v2` (384d) to `all-mpnet-base-v2` (768d) for higher quality semantic search
- **Chunk size** reduced from 450 → 200 words with overlap 70 → 40 for more focused embeddings
- **Quality thresholds** recalibrated for mpnet: strong ≥0.55, good ≥0.40, partial ≥0.25 (chunks below 0.25 filtered as noise)
- **PDF chunks no longer pollute embeddings** with verbose filename prefixes — metadata stored separately
- **Cross-referenced `iso_fields.json`** against ISO 8583:1987 spec + Wikipedia: 17 field corrections (DE28-31, DE34, DE36, DE41-43, DE49-51, DE55)
- `CLAUDE.md` — updated status to V1 complete, fixed MCP Inspector command
- RAG knowledge base: **621 chunks** (was 193) covering jPOS Programmer Guide + ISO 8583-1:2003 spec + Wikipedia reference + project docs + jPOS packager class reference

### Fixed
- `knowledge/ingest.py` — import path works both as script (`uv run python knowledge/ingest.py`) and as module
- `knowledge/chunker.py` — strips PDF boilerplate (copyright headers, IHS license notices) before chunking
- `servers/jpos_tools.py` — `validate_descriptor` uses `is not None` check instead of truthy element check (fixes `DeprecationWarning`)
- DE2 missing `luhn_check: true`
- DE35 wrong type (`alphanumeric` → `special`), missing `mandatory_for_mtis`
- DE37/38/39/41/42/43 wrong jPOS class (`IFB_ALPHA`/`IFA_ALPHA` → `IF_CHAR`)
- DE55 wrong BCD class (`IFB_LLLBINARY` → `IFB_LLLHEX`)

### Production Audit (2026-04-10)
Comprehensive audit completed across 6 phases — **all PASS**:
1. **Code quality** — ruff clean, 54/54 tests, 91% coverage
2. **Server startup** — stdio + HTTP transports both verified
3. **End-to-end MCP** — 38/38 tool calls succeed via Client (12 fields, 10 MTIs, 2 packagers, 5 descriptors, 6 messages, 2 RAG, 1 health)
4. **Data integrity** — 129 fields, no broken refs, PCI fields have notes, schema complete, valid jPOS class names
5. **Security** — 6 real PANs caught, separator variants handled, all test PANs allowed, PCI field redaction working, zero `print()` statements
6. **Performance** — tool latency 1-10 microseconds, timeout fires within 1ms of deadline, exceptions return structured errors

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
