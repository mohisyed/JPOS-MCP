# jPOS MCP Server — Roadmap & Architecture

> Derived from `docs/jpos-mcp-guide.md` v2.0, March 2026

---

## System Architecture

### High-Level View

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          AI AGENT CLIENTS                               │
│   Claude Desktop  ·  Claude API  ·  Cursor  ·  VS Code Copilot         │
└────────────────────────────┬────────────────────────────────────────────┘
                             │
                   MCP Protocol (JSON-RPC 2.0)
              stdio (local) / Streamable HTTP (Docker)
                             │
┌────────────────────────────▼────────────────────────────────────────────┐
│              jpos-mcp-server  (Python 3.11+ / FastMCP v3.1.1)           │
│                                                                         │
│   main.py ── entry point, mounts 4 sub-servers                          │
│   │                                                                     │
│   ├── iso_server    [namespace: iso]                                    │
│   │   ├── lookup_field()         ← ISO 8583 field spec by number        │
│   │   └── decode_mti()           ← MTI breakdown + expected response    │
│   │                                                                     │
│   ├── jpos_server   [namespace: jpos]                                   │
│   │   ├── generate_packager()    ← GenericPackager XML from description  │
│   │   └── validate_descriptor()  ← Q2 deploy descriptor lint            │
│   │                                                                     │
│   ├── msg_server    [namespace: msg]                                    │
│   │   └── build_message()        ← field dict validation + PAN check    │
│   │                                                                     │
│   └── rag_server    [namespace: docs]                                   │
│       └── search_jpos()          ← semantic search over jPOS docs       │
│                                                                         │
│   ┌───────────────────────┐   ┌───────────────────────────────────────┐ │
│   │      DATA LAYER        │   │         KNOWLEDGE LAYER               │ │
│   │  data/iso_fields.json  │   │  ChromaDB (embedded, persistent)     │ │
│   │  data/mti_table.json   │   │  Stage 1: all-mpnet-base-v2 (768D)   │ │
│   │  data/mandatory_fields │   │  Stage 2: cross-encoder reranker     │ │
│   │       .json            │   │    ms-marco-MiniLM-L-6-v2            │ │
│   └───────────────────────┘   └───────────────────────────────────────┘ │
│                                                                         │
│   core/timeout.py ── @with_timeout() async guardrails                   │
│   core/validators.py ── Luhn PAN detection, test PAN whitelist          │
│   core/logging.py ── PaymentSafeFormatter, stderr-only, field redaction │
└─────────────────────────────────────────────────────────────────────────┘
```

### Key Architectural Decisions

| Decision | Choice | Why |
|----------|--------|-----|
| Language | Python 3.11+ | FastMCP reference impl, RAG pipeline simplicity (ChromaDB + sentence-transformers = 10 lines), ~100ms startup vs 2-5s JVM |
| MCP framework | FastMCP v3.1.1 (exact pin) | Reference implementation, 1M+ downloads/day, sub-server composition via `mount()`. v3 has 16 breaking changes from v2 — never use `>=` |
| Server structure | Sub-server composition | Each domain independently testable, isolated failure (broken RAG doesn't block ISO tools), new domains = new file + one `mount()` call |
| Vector DB | ChromaDB (embedded) | Zero infrastructure, persists to disk, self-contained in Docker. Migration to pgvector/Pinecone planned for V3 |
| Embeddings | all-mpnet-base-v2 | 768D, CPU-only, ~80MB. Higher quality than MiniLM at the cost of slightly more memory |
| Reranker | cross-encoder/ms-marco-MiniLM-L-6-v2 | Two-stage retrieval — bi-encoder fetches top 25 candidates, cross-encoder reranks by attending across (query, chunk) pairs |
| Tool design | Deterministic code, not LLM | `generate_packager` reads `iso_fields.json` as ground truth — never hallucinates jPOS class names |
| Error handling | Structured error dicts | Returned from tools (not exceptions) so AI clients can reason about failures and retry |
| Transport | stdio / HTTP via env var | Same code, `MCP_TRANSPORT` switches. stdio for local Claude Desktop, HTTP for Docker/team |

### Data Flow

```
Tool call arrives (JSON-RPC)
       │
       ▼
  @with_timeout(N.0)  ── hard deadline, returns error dict if exceeded
       │
       ▼
  ┌─ iso/jpos/msg tools ─────────────────────────────┐
  │  Read from data/*.json (loaded once at import)    │
  │  PAN check via core/validators (build_message)    │
  │  XML generation/parsing (jpos_tools)              │
  └───────────────────────────────────────────────────┘
       │
  ┌─ docs tool ───────────────────────────────────────┐
  │  Lazy-init ChromaDB + cross-encoder reranker      │
  │  Double-checked lock (asyncio.Lock)               │
  │  Stage 1: cosine retrieval (top 25 candidates)    │
  │  Stage 2: cross-encoder rerank (top 5 returned)   │
  └───────────────────────────────────────────────────┘
       │
       ▼
  Structured dict/list response → JSON-RPC → client
  (all logging → stderr, never stdout)
```

### Timeout Tiers

| Tier | Timeout | Tools | Rationale |
|------|---------|-------|-----------|
| Fast | 2s | `lookup_field`, `decode_mti` | Static JSON lookup, should be <5ms |
| Medium | 5s | `build_message`, `validate_descriptor` | Field iteration, XML parsing |
| Slow | 10s | `generate_packager` | Multi-field XML assembly |
| RAG | 15s | `search_jpos` | ChromaDB cold start can be 5-10s |

### Security Layer

| Concern | Mitigation |
|---------|------------|
| Real PANs in tool input | Luhn algorithm detection + test PAN whitelist. Checked FIRST in `build_message` before any processing |
| Sensitive data in logs | `PaymentSafeFormatter` redacts fields 2, 35, 45, 52, 55, 64. All logging to stderr only |
| stdout corruption | Zero `print()` — stdio transport uses stdout for JSON-RPC wire protocol |
| Container security | Non-root user (`appuser:1001`), no credentials in container, no filesystem tools |
| Supply chain | `fastmcp==3.1.1` exact pin, `pip-audit` CVE scan in CI |
| Tool description injection | All descriptions hardcoded in decorators, never loaded from external data |

---

## Roadmap

### V1 — MVP (Weeks 1-5)

**Goal:** Ship a working MCP server with 6 tools, Claude Desktop integration, Docker deployment, and open-source release.

#### Phase 1: Core Infrastructure (Week 1) -- DONE

- [x] Project scaffold: `pyproject.toml`, directory structure, `.gitignore`
- [x] `core/timeout.py` — `@with_timeout()` decorator with `asyncio.wait_for()`
- [x] `core/validators.py` — `luhn_check()`, `SAFE_TEST_PANS`, `contains_likely_real_pan()`
- [x] `core/logging.py` — `PaymentSafeFormatter`, stderr handler, field redaction
- [x] `main.py` — FastMCP root server with 4 sub-server mounts
- [x] `data/iso_fields.json` — all 128 ISO 8583 fields with BCD + ASCII jPOS classes
- [x] `data/mti_table.json` — versions, classes, functions, origins
- [x] `data/mandatory_fields.json` — required fields per MTI (0100, 0110, 0200, 0210, 0400, 0800, 0810)

#### Phase 2: Tool Implementation (Weeks 2-3) -- DONE

- [x] `servers/iso.py` — `lookup_field()` and `decode_mti()`
  - JSON loaded once at module import, O(1) lookup
  - `decode_mti` returns expected response MTI for requests, reversal hint on timeout
- [x] `servers/jpos_tools.py` — `generate_packager()` and `validate_descriptor()`
  - Packager: parse field numbers from natural language description, detect BCD/ASCII/default encoding, assemble valid XML with correct `org.jpos.iso.*` classes
  - Validator: well-formed XML check, required attributes, component-specific rules (channel-adaptor, QMUX, txnmgr)
- [x] `servers/message.py` — `build_message()`
  - PAN detection runs FIRST, before any field processing
  - Mandatory field check against `mandatory_fields.json`
  - Per-field length validation against `iso_fields.json`
- [x] `servers/rag.py` — `search_jpos()`
  - Lazy ChromaDB init with double-checked async lock
  - Returns top 3 chunks with source, section, page, similarity score, quality tier

#### Phase 3: Knowledge Base (Week 3) -- DONE

- [x] `knowledge/chunker.py` — `chunk_text(size=450, overlap=70)` word-based splitter
- [x] `knowledge/loader.py` — ChromaDB singleton wrapper
- [x] `knowledge/ingest.py` — PDF ingestion with PyMuPDF, idempotent chunk IDs, context-prefixed chunks
- [ ] Download and ingest jPOS Programmer's Guide PDF
- [ ] Scrape jPOS tutorial HTML pages via requests + BeautifulSoup
- [ ] Collect GenericPackager XML examples (Visa, MC, generic)

#### Phase 4: Testing (Week 4) -- DONE

- [x] `tests/conftest.py` — shared fixtures
- [x] `tests/test_iso.py` — valid field, out-of-range, all 128 fields present
- [x] `tests/test_jpos_tools.py` — packager XML validity, BCD vs ASCII class selection, descriptor validation (valid/invalid/malformed XML)
- [x] `tests/test_message.py` — valid message, missing mandatory fields, length violations, real PAN rejection, test PAN acceptance
- [x] `tests/test_rag.py` — mock ChromaDB collection, empty collection handling, uninitialized collection
- [x] `tests/test_timeout.py` — slow coroutine returns error dict within deadline
- [x] Coverage gate: 91% (target 80%+)

#### Phase 5: Deployment & Release (Week 5) -- DONE

- [x] `docker/Dockerfile` — python:3.11-slim, pre-download embedding model at build, non-root user
- [x] `docker/docker-compose.yml` — persistent ChromaDB volume, healthcheck, read-only sources mount
- [x] `/health` endpoint — version, tool count, ChromaDB chunk count
- [x] Claude Desktop config documented (macOS + Windows paths in README)
- [x] `README.md` — bold value prop, 3-step quickstart, tool reference table, architecture diagram
- [x] `CONTRIBUTING.md`, `LICENSE` (MIT), `SECURITY.md`
- [x] GitHub Actions CI (`test.yml` + `security.yml` with pip-audit)
- [x] Issue templates (bug, feature, tool suggestion) and PR template
- [x] PyPI packaging — `pyproject.toml` with `[build-system]`, classifiers, project URLs
- [ ] GitHub release: `v0.1.0` (manual step)
- [x] `examples/` — `auth_request.json`, `visa_packager_bcd.xml`, `channel_descriptor.xml`

#### V1 Production Readiness Checklist

- [x] All 6 tools are `async def` with `@with_timeout()`
- [x] Zero `print()` statements, all logging via `logging.getLogger(__name__)`
- [x] `import core.logging` is first import in `main.py`
- [x] `fastmcp==3.1.1` pinned exactly
- [x] `ruff check .` passes clean
- [x] `uv run python main.py` starts without errors (stdio + HTTP both verified)
- [x] `docker compose up --build` build config in place
- [x] `/health` returns healthy with chunk count 546
- [x] Claude Desktop config documented for macOS and Windows
- [x] End-to-end: 21 E2E workflow tests covering real jPOS scenarios
- [x] **114/114 tests passing, 91% coverage, RAG benchmark 0.903 avg / 100% strong**

---

### V2 — Enhanced (Weeks 6-12)

**Goal:** Deeper jPOS coverage, live Java integration, public distribution.

| Feature | Details |
|---------|---------|
| `jpos_validate_descriptor` expansion | QBean-specific rules for 10+ component types (server, sysmon, logger, space, etc.) |
| Java sidecar (live pack/unpack) | Spring Boot REST microservice wrapping jPOS. Python MCP calls `http://localhost:8583/pack`. Docker Compose orchestration. |
| Custom interchange specs | Upload CSV/JSON of proprietary fields (e.g., private use DE60-DE63). Overrides base `iso_fields.json` at runtime. |
| jPOS log parser tool | Parse raw jPOS transaction logs, explain field-by-field, flag anomalies |
| OAuth 2.1 bearer auth | FastMCP `BearerAuthProvider` — required before exposing HTTP transport publicly |
| PyPI publish | `pip install jpos-mcp-server` / `uvx jpos-mcp-server` — actually run `uv publish` |
| MCP registry submission | `mcp-publisher publish` to `registry.modelcontextprotocol.io` |
| Docker image to ghcr.io | Extend GitHub Actions to build and publish container images on tag |
| Ingest jPOS tutorial pages | Clone github.com/jpos/tutorial markdown sources, ingest LogonManager, MUXPool, TransactionManager, ISO-8583 packing sections |

### V2 Architecture Addition — Java Sidecar

```
┌─────────────────────┐       HTTP        ┌───────────────────────────┐
│  jpos-mcp-server    │ ───────────────── │  jPOS Sidecar             │
│  (Python/FastMCP)   │  localhost:8583   │  (Spring Boot + jPOS)     │
│                     │                   │                           │
│  new tool:          │   POST /pack      │  Real ISOMsg.pack()       │
│  jpos_live_pack()   │ ◄──────────────── │  Real ISOMsg.unpack()     │
│                     │   POST /unpack    │  Real GenericPackager      │
└─────────────────────┘                   └───────────────────────────┘
```

---

### V3 — Platform (Future)

**Goal:** Hosted multi-tenant service, network-specific specs, horizontal scaling.

| Feature | Details |
|---------|---------|
| Hosted deployment | Railway/Fly.io. Zero local setup. URL-only Claude Desktop config. |
| Multi-spec support | Visa, Mastercard, Amex, Discover interchange specs — selectable per tool call |
| Transaction analytics | Approval rate analysis, error distribution, response time trends |
| Horizontal scaling | `stateless_http=True` + shared session store (Redis). Migrate ChromaDB to pgvector/Pinecone. |
| Docker MCP Catalog | Publish to `hub.docker.com/mcp` for Docker Desktop 4.62+ native MCP support |
| MCP Tasks (async) | Spec 2025-11-25 async Tasks for long-running operations (bulk validation, large ingestion) |

### V3 Architecture Evolution

```
                        Load Balancer
                             │
              ┌──────────────┼──────────────┐
              ▼              ▼              ▼
        ┌──────────┐  ┌──────────┐  ┌──────────┐
        │ Instance │  │ Instance │  │ Instance │   Stateless Python
        │    1     │  │    2     │  │    N     │   (FastMCP HTTP)
        └────┬─────┘  └────┬─────┘  └────┬─────┘
             │              │              │
             └──────────────┼──────────────┘
                            │
              ┌─────────────┼─────────────┐
              ▼                           ▼
     ┌─────────────────┐       ┌────────────────────┐
     │  pgvector /      │       │  Redis              │
     │  Pinecone        │       │  (session store)    │
     │  (vector search) │       │                     │
     └─────────────────┘       └────────────────────┘
```

---

## Open-Source Release Strategy

### Announcement Plan

| Platform | Timing | Approach |
|----------|--------|---------|
| jPOS Community (jpos.org) | V1 release | Technical post. Alejandro Revilla (jPOS maintainer) is active. Homepage link = highest value. |
| Hacker News | V1 release | "Show HN: jPOS MCP Server — AI tools for ISO 8583 payment development." Tue/Wed 8-10am ET. |
| Reddit r/fintech + r/Python | V1 release | Demo GIF + GitHub link. Tue-Thu 9am-12pm ET. |
| MCP Community Discord | V1 release | Anthropic's #show-and-tell channel |
| LinkedIn | V1 release | Story format: "I noticed there were no AI tools for payment developers, so I built the first one." |
| MCP Registry | V2 release | `mcp-publisher publish` after OAuth 2.1 is implemented |
| PyPI | V2 release | `pip install jpos-mcp-server` / `uvx jpos-mcp-server` |

### README Structure

1. One bold sentence: "The first open-source MCP server for jPOS and ISO 8583."
2. Badges: stars, license, Python version, PyPI version
3. Demo GIF: 20-second Claude Desktop tool call
4. 3-step quickstart: clone, ingest, add to Claude Desktop config
5. Tool reference table: 6 rows (name, description, example input, example output)
6. Architecture diagram (ASCII)
7. Security note: test PANs only
8. Roadmap: V1 checked, V2/V3 unchecked
9. Contributing + License (MIT)
