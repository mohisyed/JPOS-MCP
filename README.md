# jPOS MCP Server

**The first open-source MCP server for jPOS and ISO 8583.**

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Tests](https://img.shields.io/badge/tests-45%20passed-brightgreen.svg)]()
[![Coverage](https://img.shields.io/badge/coverage-91%25-brightgreen.svg)]()

An MCP server that gives AI agents (Claude, Cursor, VS Code Copilot) deterministic, verified access to ISO 8583 field specs, MTI decoding, jPOS packager XML generation, deploy descriptor validation, message building, and jPOS documentation search.

No more guessing packager class names. No more scrolling a 300-page PDF. Call a tool, get the right answer.

---

## Quickstart

```bash
# 1. Clone and install
git clone https://github.com/mohisyed/JPOS-MCP.git
cd JPOS-MCP
uv sync

# 2. (Optional) Ingest jPOS docs for semantic search
mkdir -p knowledge/sources
curl -o knowledge/sources/proguide.pdf https://jpos.org/doc/proguide-draft.pdf
uv run python knowledge/ingest.py

# 3. Add to Claude Desktop
# macOS: ~/Library/Application Support/Claude/claude_desktop_config.json
# Windows: %APPDATA%\Claude\claude_desktop_config.json
```

```json
{
  "mcpServers": {
    "jpos-expert": {
      "command": "uv",
      "args": ["run", "python", "main.py"],
      "cwd": "/ABSOLUTE/PATH/TO/JPOS-MCP"
    }
  }
}
```

Restart Claude Desktop. All 6 tools appear in the hammer menu.

---

## Tools

| Tool | Namespace | What It Does | Example Input |
|------|-----------|-------------|---------------|
| `lookup_field` | `iso` | Return full ISO 8583 field spec (name, format, jPOS class, max length) | `field_number: 35` |
| `decode_mti` | `iso` | Decode MTI into version, class, function, origin + expected response | `mti: "0200"` |
| `generate_packager` | `jpos` | Generate complete GenericPackager XML from plain English | `"Visa auth fields 2,3,4,7,11,35,41,42 BCD"` |
| `validate_descriptor` | `jpos` | Lint a Q2 deploy descriptor (channel, QMUX, TM rules) | `xml_content: "<qmux>..."` |
| `build_message` | `msg` | Validate ISO 8583 field dict (mandatory fields, lengths, PAN safety) | `{"0":"0200", "2":"4111..."}` |
| `search_jpos` | `docs` | Semantic search over jPOS Programmer's Guide (RAG) | `"How to configure QMUX"` |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      AI AGENT CLIENTS                           │
│  Claude Desktop  ·  Claude API  ·  Cursor  ·  VS Code Copilot  │
└──────────────────────────┬──────────────────────────────────────┘
                           │  MCP Protocol (JSON-RPC 2.0)
              stdio (local) / Streamable HTTP (Docker)
                           │
┌──────────────────────────▼──────────────────────────────────────┐
│           jpos-mcp-server  (Python / FastMCP v3.1.1)            │
│                                                                  │
│  main.py                                                         │
│  ├── iso_server    [iso]   lookup_field, decode_mti              │
│  ├── jpos_server   [jpos]  generate_packager, validate_descriptor│
│  ├── msg_server    [msg]   build_message                         │
│  └── rag_server    [docs]  search_jpos                           │
│                                                                  │
│  ┌──────────────┐   ┌─────────────────────────────────────────┐  │
│  │  DATA LAYER   │   │  KNOWLEDGE LAYER                        │  │
│  │  iso_fields   │   │  ChromaDB + sentence-transformers       │  │
│  │  mti_table    │   │  Chunked jPOS Programmer's Guide        │  │
│  │  mandatory    │   │                                         │  │
│  └──────────────┘   └─────────────────────────────────────────┘  │
│  core/ — timeout guardrails, PAN detection, safe logging         │
└──────────────────────────────────────────────────────────────────┘
```

## Docker

```bash
# Build and start (HTTP transport)
docker compose -f docker/docker-compose.yml up -d --build

# Claude Desktop config for Docker
# {"mcpServers": {"jpos-expert": {"url": "http://localhost:8000/mcp"}}}
```

## Security

This server is designed with PCI DSS awareness:

- **Real PANs are rejected** — Luhn algorithm detects real card numbers; only test PANs (`4111111111111111`, etc.) are accepted
- **Sensitive fields redacted from logs** — fields 2, 35, 45, 52, 55, 64 are never logged
- **stderr-only logging** — stdout is reserved for JSON-RPC (stdio transport)
- **Non-root Docker** — runs as `appuser:1001`
- **No credentials** — the server stores no keys, tokens, or secrets

## Development

```bash
uv sync --dev
uv run pytest tests/ -v                          # 45 tests
uv run pytest tests/ --cov=servers --cov=core     # 91% coverage
uv run ruff check .                               # lint
uv run fastmcp dev main.py                        # MCP Inspector UI
```

## Roadmap

- [x] **V1 — MVP** — 6 tools, Claude Desktop, Docker, 91% test coverage
- [ ] **V2 — Enhanced** — Java sidecar (live pack/unpack), custom interchange specs, jPOS log parser, OAuth 2.1, PyPI package, MCP registry, CI/CD
- [ ] **V3 — Platform** — Hosted deployment, multi-spec (Visa/MC/Amex/Discover), horizontal scaling, transaction analytics

See [docs/roadmap-and-architecture.md](docs/roadmap-and-architecture.md) for full details.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup instructions and guidelines.

## License

[MIT](LICENSE)
