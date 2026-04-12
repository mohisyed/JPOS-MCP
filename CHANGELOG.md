# Changelog

All notable changes to jPOS MCP Server will be documented in this file.

Format based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/). This project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [Unreleased]

### Added
- **`server.json`** — MCP Registry manifest for `mcp-publisher publish` (PyPI package, stdio transport, repository metadata)
- **44 jPOS tutorial markdown files committed to `knowledge/sources/jpos-tutorial/`** (336KB) — public docs scraped from `jpos.org/docs/tutorial/*` and converted to markdown. Allows CI to build the RAG knowledge base reproducibly.
- **CI builds knowledge base from committed markdown sources** — `.github/workflows/test.yml` now runs `uv run python knowledge/ingest.py` before tests, with HuggingFace model cache and ChromaDB index cache (keyed by source file hashes). E2E tests now verify real RAG quality on every push.
- **`html2text`** added as dev dependency for HTML→markdown conversion
- **`knowledge/ingest.py`** now uses `rglob` to recursively find docs in subdirectories
- **`.gitignore`** updated to allow `knowledge/sources/jpos-tutorial/**` while keeping all PDFs ignored (the ISO 8583-1:2003 spec is paywalled and must never be committed)

### Changed
- **Knowledge base: 546 → 779 chunks** (+233 from jPOS tutorial pages)
- **RAG benchmark: 0.886 → 0.903 average** across an expanded 28-query test set
- **100% strong queries (28/28)** — including LogonManager, MUXPool, and Space concepts that were previously not in the knowledge base

- **Two-stage cross-encoder reranking** in `servers/rag.py` — `cross-encoder/ms-marco-MiniLM-L-6-v2` reranks the top 25 candidates from cosine retrieval. The cross-encoder attends across `(query, chunk)` pairs simultaneously, dramatically more accurate than bi-encoder cosine alone. Falls back to keyword overlap if the model can't load (offline environments).
- **Rank-aware display score** — top reranked result gets +0.10 boost, #2 +0.07, #3 +0.05 to surface the cross-encoder's confidence
- **Query expansion** (`_expand_query`) — short or jargon-heavy queries get domain context (jPOS class names normalized for `_`/`-`, ISO acronyms, field numbers)
- **`tests/test_e2e.py`** — 21 end-to-end workflow tests across 7 realistic user scenarios:
  - Visa auth packager build (lookup → generate → validate → message)
  - Reversal debugging (decode MTIs → look up DE39 → search docs → build reversal)
  - Q2 deploy descriptor validation (channel + QMUX + txnmgr)
  - Security boundary (real PANs through MCP layer for Visa/MC/Amex/separators)
  - RAG quality through MCP protocol
  - System health and tool discoverability
  - Error handling (Pydantic schema rejections + structured error dicts)
- **GitHub Actions CI** (`.github/workflows/test.yml`) — ruff lint + pytest on every push/PR for Python 3.11 and 3.12
- **GitHub Actions security** (`.github/workflows/security.yml`) — `pip-audit` CVE scan on push, PR, and weekly cron
- **Issue templates** (`.github/ISSUE_TEMPLATE/`) — bug report, feature request, tool suggestion (with PCI safety reminders)
- **PR template** (`.github/pull_request_template.md`) — checklist enforcing async tools, ruff, no real PANs, changelog updates
- **`SECURITY.md`** — vulnerability reporting policy with PCI-aware data handling section
- **PyPI packaging** — `pyproject.toml` now has `[build-system]` with hatchling, classifiers, keywords, project URLs, and explicit wheel/sdist file lists

### Changed
- **RAG quality benchmark: 0.602 → 0.886 average top score** across 25 representative queries (7 categories)
- **100% strong queries** (was 76%) — 25/25 strong across config, ISO concepts, fields, packagers, troubleshooting
- **Per-category improvements**:
  - config: 0.628 → **1.000** (5/5 strong)
  - iso_concepts: 0.645 → **0.948** (5/5 strong)
  - packagers: 0.546 → **1.000** (5/5 strong)
  - troubleshooting: 0.592 → **0.836** (5/5 strong)
  - fields: 0.599 → **0.644** (5/5 strong, was 4/5)
- **Production audit updated**: 80/80 tests, 91% coverage, ruff clean
- **Domain expansions broadened** — added `ifb_lllhex`, `channel adaptor`, `secondary bitmap`, `transactionmanager`, `genericpackager`, `nameregistrar`, `nacchannel`, `parse error`, `timeout`, `reversal`, etc.
- **Candidate set widened** from top 5 → top 25 to give the cross-encoder more chunks to choose from
- **README.md** updated: 80 tests, mpnet + cross-encoder pipeline, 546 chunks, recalibrated quality thresholds, 9-file test structure table
- **CLAUDE.md** updated: 80 tests, 546 chunks, cross-encoder reranking
- **Roadmap** marks V1 publish prep complete (CI/CD, security templates, PyPI config)

### Removed
- **Stale documentation references** to "45 tests", "59 tests", "193 chunks", "all-MiniLM-L6-v2", "top 3 chunks" — replaced with current state

### Planned
- Ingest jPOS tutorial pages (LogonManager, MUXPool, TransactionManager, ISO-8583 packing) from github.com/jpos/tutorial
- MCP Registry `server.json` for `mcp-publisher publish`
- GitHub release tag `v0.1.0`
- Demo GIF for README
- PyPI publishing (`uv publish`)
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

### Production Audit (2026-04-11)
Comprehensive audit completed across 6 phases — **all PASS**:
1. **Code quality** — ruff clean, 114/114 tests (unit + MCP integration + E2E workflows + message-type patterns + container field coverage), 91% coverage
2. **Server startup** — stdio + HTTP transports both verified
3. **End-to-end MCP** — 21 E2E workflow tests pass through real FastMCP Client
4. **Data integrity** — 129 fields, no broken refs, PCI fields have notes, schema complete, valid jPOS class names
5. **Security** — 6 real PANs caught, separator variants handled, all test PANs allowed, PCI field redaction working, zero `print()` statements
6. **Performance** — tool latency 1-10 microseconds, timeout fires within 1ms of deadline, exceptions return structured errors
7. **RAG quality** — 25/25 strong queries (100%), 0.886 average top score, cross-encoder reranking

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
