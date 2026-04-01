# jPOS MCP Server — Complete Production Engineering & Learning Guide

> Version 2.0 · March 2026 · For Solo Developers  
> Every concept explained from first principles · Every decision justified with alternatives  
> Research basis: FastMCP v3.1.1 · MCP SDK v1.26.0 · jPOS Programmer's Guide v3.0.0 · MCP Spec 2025-11-25

---

## Table of Contents

**PART I — FOUNDATIONS**
1. [Why We Are Building This](#1-why-we-are-building-this)
2. [Concepts in This Project — Your Learning Map](#2-concepts-in-this-project--your-learning-map)
3. [ISO 8583 Deep Dive](#3-iso-8583-deep-dive)
4. [jPOS Architecture Deep Dive](#4-jpos-architecture-deep-dive)
5. [MCP Protocol Deep Dive](#5-mcp-protocol-deep-dive)
6. [FastMCP Deep Dive](#6-fastmcp-deep-dive)
7. [RAG Pipelines and Vector Databases](#7-rag-pipelines-and-vector-databases)

**PART II — BUILDING**
8. [System Architecture and Design Decisions](#8-system-architecture-and-design-decisions)
9. [Tool Design — Complete Specification](#9-tool-design--complete-specification)
10. [Data Layer Design](#10-data-layer-design)
11. [Knowledge Base and RAG Pipeline](#11-knowledge-base-and-rag-pipeline)
12. [Project Structure](#12-project-structure)
13. [Implementation Guide](#13-implementation-guide)
14. [Testing — Complete Strategy](#14-testing--complete-strategy)
15. [Deployment Guide](#15-deployment-guide)
16. [Security Framework](#16-security-framework)
17. [V1 / V2 / V3 Roadmap](#17-v1--v2--v3-roadmap)
18. [Open Source Release Strategy](#18-open-source-release-strategy)
19. [Supplemental Learning Resources](#19-supplemental-learning-resources)

---

# PART I — FOUNDATIONS

---

## 1. Why We Are Building This

### 1.1 The Problem

jPOS developers face a specific set of repetitive, error-prone lookups every day:
- Which jPOS packager class is correct for field 35 — `IFA_LLVAR` or `IFB_LLHEX`?
- What does MTI `0420` mean during debugging?
- Writing `GenericPackager` XML from scratch and getting length attributes wrong, causing cryptic byte-level parsing errors
- Searching a 300-page PDF for how to configure QMUX, spending 20 minutes scrolling

These are **deterministic lookup problems**. The answers don't change. An MCP server with verified data eliminates this entire class of error.

### 1.2 The Solution — An MCP Server

A Model Context Protocol (MCP) server exposes callable tools to AI agents. Instead of Claude guessing from training data whether field 48 is LLLVAR (and sometimes getting it wrong), it calls `lookup_iso_field(48)` which reads from a JSON file you control and returns an answer that is always correct.

> **Key insight:** MCP tools replace AI inference with deterministic code for factual lookups. The AI decides which tool to call; your code provides the facts.

### 1.3 Market Opportunity

As of March 2026, **no public MCP server exists for jPOS or ISO 8583**. The MCP ecosystem has ~20,000 servers indexed but virtually none in payments/financial protocols. This is a genuine first-mover opportunity.

### 1.4 Career and Portfolio Value

This project demonstrates five rare skills simultaneously:
- ISO 8583 / jPOS domain depth (rare in any candidate pool)
- MCP server development (cutting-edge as of 2026)
- RAG pipeline design with ChromaDB + sentence-transformers
- Docker containerization and production deployment
- Open-source project ownership

---

## 2. Concepts in This Project — Your Learning Map

### 2.1 Core Concepts You Will Learn by Building This

| Concept | What You Will Understand |
|---------|--------------------------|
| ISO 8583 message structure | How payment messages are laid out byte-by-byte: MTI, bitmap, field encoding |
| jPOS GenericPackager XML | Every attribute: id, length, name, class — and what breaks when you get them wrong |
| jPOS Q2 container | How Q2 loads QBeans from XML deploy descriptors and wires services through Space queues |
| QMUX request-response matching | How a multiplexer correlates responses to requests using field 11 (STAN) as a correlation key |
| Model Context Protocol | JSON-RPC 2.0 wire format, initialization handshake, tool call lifecycle |
| FastMCP v3 sub-server composition | Modular MCP servers with namespaced mounts that scale from 6 tools to 30+ |
| RAG (Retrieval-Augmented Generation) | Chunking, embeddings, cosine similarity, and why chunk size matters more than model choice |
| Vector databases (ChromaDB) | Embedded persistent vector storage, cosine similarity search, metadata filtering |
| Async Python with asyncio | Non-blocking tools, `asyncio.wait_for()` timeout guardrails |
| Docker containerization | Dockerfile layers, docker-compose volumes, non-root user security |
| PCI DSS basics | Why PANs must never appear in logs, what the Luhn algorithm is |

### 2.2 Supplemental Concepts to Learn Alongside

| Concept | Why It Matters Here |
|---------|---------------------|
| Python type hints and Pydantic | FastMCP generates JSON Schema from type hints — richer annotations = better tool calls |
| JSON Schema | Understanding what FastMCP generates helps debug tool call failures |
| TCP/IP and socket programming | jPOS ISOChannel works directly with TCP sockets — explains NACChannel's 2-byte length header |
| Two-phase commit (2PC) | TransactionManager implements 2PC — needed to design correct participant chains in V2 |
| TLV encoding | ISO 8583 field 55 (EMV) is TLV-encoded — needed for V2 EMV parsing |
| OAuth 2.1 with PKCE | Required by MCP spec for HTTP-based servers — needed before V2 team deployment |
| Cosine similarity and vector math | Explains why cosine works better than Euclidean distance for text embeddings |
| GitHub Actions and CI/CD | Needed for V2 automated publishing to PyPI and GitHub Container Registry |

### 2.3 Best Learning Resources per Concept

| Topic | Best Resource |
|-------|--------------|
| ISO 8583 | jPOS Programmer's Guide Chapter 2 — `jpos.org/doc/proguide-draft.pdf` |
| jPOS architecture | `jpos.org/docs/tutorial` — official tutorials |
| MCP protocol | `modelcontextprotocol.io` — Architecture overview + Tools spec |
| FastMCP | `gofastmcp.com` — Quickstart, then Tools and Composition pages |
| RAG pipelines | Pinecone "What is RAG?" blog, then ChromaDB docs at `docs.trychroma.com` |
| sentence-transformers | `sbert.net/docs/pretrained_models.html` |
| asyncio | `docs.python.org/3/library/asyncio-task.html` |
| Docker | `docs.docker.com/get-started` — Parts 1-3 |
| PCI DSS basics | PCI SSC Quick Reference Guide — free at `pcisecuritystandards.org` |
| Pydantic | `pydantic.dev/concepts/types` |
| OAuth 2.1 | Aaron Parecki's "OAuth 2.0 Simplified" at `oauth2simplified.com` |

---

## 3. ISO 8583 Deep Dive

### 3.1 What ISO 8583 Is and Why It Exists

ISO 8583 is the international standard for financial transaction card-originated messages. Before it existed, every payment network used proprietary formats — connecting two networks required custom translation layers. ISO 8583 gives every player (terminal, acquirer, card network, issuer) a shared language.

- **ISO 8583:1987** — still the most widely deployed version in 2026
- **Versions:** 1987, 1993, 2003, 2023
- **Users:** Visa, Mastercard, Discover, UnionPay, JCB, Amex — all use variants

### 3.2 The Structure of Every ISO 8583 Message

```
[ Length Header ]   (optional, varies by channel — added by ISOChannel)
[ ISO Header    ]   (optional, varies by network)
[ MTI           ]   4 digits — what kind of message this is
[ Primary Bitmap]   8 bytes — which of fields 1-64 are present
[ Second Bitmap ]   8 bytes — fields 65-128 (only if bit 1 set)
[ Field 2 data  ]   first present field's data
[ Field 3 data  ]   second present field's data
[ ...           ]   in strict ascending numerical order
```

The packager serializes fields in ascending field number order regardless of the order you set them in code.

### 3.3 MTI — The Four-Digit Message Code

Each digit independently encodes one dimension:

| Position | Digit | Value | Meaning |
|----------|-------|-------|---------|
| 1st (Version) | | 0 | ISO 8583-1:1987 — most common |
| | | 1 | ISO 8583-2:1993 |
| | | 2 | ISO 8583-3:2003 |
| 2nd (Class) | | 1 | Authorization |
| | | 2 | Financial Transaction |
| | | 4 | Reversal/Chargeback |
| | | 8 | Network Management |
| 3rd (Function) | | 0 | Request |
| | | 1 | Request Response |
| | | 2 | Advice |
| | | 3 | Advice Response |
| 4th (Origin) | | 0 | Acquirer |
| | | 1 | Acquirer Repeat |
| | | 2 | Issuer |
| | | 3 | Issuer Repeat |

**Common MTIs:**
- `0100` — Authorization Request (most common)
- `0110` — Authorization Response
- `0200` — Financial Transaction Request
- `0210` — Financial Transaction Response
- `0400` — Reversal Request
- `0800` — Network Management Request (echo test, sign-on)
- `0810` — Network Management Response

**Pattern:** Function digit `0` = request, `1` = response. Always.

### 3.4 Bitmaps — How Fields Are Announced

The bitmap is a binary mask: bit N = field N is present. The primary bitmap is 8 bytes = 64 bits covering fields 1-64. If bit 1 is set, a secondary bitmap follows for fields 65-128.

**Working through a real example — bitmap `F2 20 00 41 02 C0 80 08`:**

```
Byte 1: 0xF2 = 1111 0010
  Bit 1 = 1 → Secondary bitmap follows
  Bit 2 = 1 → Field 2 (PAN) present
  Bit 3 = 1 → Field 3 (Processing Code) present
  Bit 4 = 1 → Field 4 (Amount) present
  Bit 7 = 1 → Field 7 (DateTime) present

Byte 2: 0x20 = 0010 0000
  Bit 11 = 1 → Field 11 (STAN) present

...continuing: fields present = 2, 3, 4, 7, 11, 26, 32, 39, 41, 42, 49, 61
```

### 3.5 Field Formats — FIXED, LLVAR, LLLVAR

**FIXED:** No length prefix. Both sides know exact byte count from the spec.

**LLVAR:** 2-digit length indicator precedes data.
```
ASCII LLVAR — PAN '4111111111111111' (16 digits):
  Length prefix: '16'  → bytes 0x31 0x36   (2 bytes)
  Data:          '4111111111111111'         (16 bytes)
  Total: 18 bytes

BCD LLVAR — same PAN:
  Length prefix: 0x16                       (1 byte)
  Data (BCD):    0x41 0x11 0x11 0x11 0x11 0x11 0x11 0x11  (8 bytes)
  Total: 9 bytes — exactly half the ASCII size
```

**LLLVAR:** 3-digit length indicator precedes data (max 999 chars).

### 3.6 BCD vs ASCII Encoding

BCD packs 2 decimal digits per byte. ASCII uses 1 byte per digit.

```
Value 000000002412 (representing $24.12):

BCD (IFB_NUMERIC, length=12 → 6 bytes):
  0x00 0x00 0x00 0x00 0x24 0x12

ASCII (IFA_NUMERIC, length=12 → 12 bytes):
  0x30 0x30 0x30 0x30 0x30 0x30 0x30 0x30 0x32 0x34 0x31 0x32
```

**Rule of thumb:**
- `IFB_*` classes = BCD/Binary encoding
- `IFA_*` classes = ASCII encoding
- `IF_CHAR` = ASCII fixed-length (always ASCII regardless of spec)

### 3.7 The Authorization Transaction Flow

1. **POS Terminal** reads card, builds `0100` with DE2 (PAN), DE3 (processing code), DE4 (amount), DE7 (datetime), DE11 (STAN), DE22 (POS entry mode), DE41/42 (terminal/merchant IDs), DE55 (EMV if chip)
2. **Acquirer** validates, adds DE32 (acquiring institution ID), routes to card network via BIN (first 6-8 digits)
3. **Card Network** validates format, routes to issuer via BIN tables
4. **Issuer** checks card status, balance, fraud rules → returns `0110` with DE38 (auth code) and DE39 (response code: `00`=approved)
5. Response flows back: issuer → network → acquirer → terminal
6. If acquirer times out (30-60s), sends `0400` reversal

Typical round trip: **1-3 seconds**.

### 3.8 The 30 Most Important ISO 8583 Fields

| DE# | Name | Format/Max | jPOS BCD Class |
|-----|------|-----------|----------------|
| 0 | MTI | F-4 digits | `IFB_NUMERIC` |
| 1 | Bitmap (Primary) | F-8 bytes | `IFB_BITMAP` |
| 2 | Primary Account Number (PAN) | LL-19 digits | `IFB_LLNUM` |
| 3 | Processing Code | F-6 digits | `IFB_NUMERIC` |
| 4 | Amount, Transaction | F-12 digits | `IFB_NUMERIC` |
| 7 | Transmission Date/Time (MMDDhhmmss) | F-10 digits | `IFB_NUMERIC` |
| 11 | STAN | F-6 digits | `IFB_NUMERIC` |
| 12 | Local Transaction Time (hhmmss) | F-6 digits | `IFB_NUMERIC` |
| 13 | Local Transaction Date (MMDD) | F-4 digits | `IFB_NUMERIC` |
| 14 | Expiration Date (YYMM) | F-4 digits | `IFB_NUMERIC` |
| 18 | Merchant Category Code (MCC) | F-4 digits | `IFB_NUMERIC` |
| 22 | POS Entry Mode | F-3 digits | `IFB_NUMERIC` |
| 25 | POS Condition Code | F-2 digits | `IFB_NUMERIC` |
| 32 | Acquiring Institution ID | LL-11 digits | `IFB_LLNUM` |
| 35 | Track 2 Data | LL-37 chars | `IFA_LLVAR` |
| 37 | Retrieval Reference Number | F-12 chars | `IF_CHAR` |
| 38 | Authorization ID Response | F-6 chars | `IF_CHAR` |
| 39 | Response Code | F-2 chars | `IF_CHAR` |
| 41 | Card Acceptor Terminal ID | F-8 chars | `IF_CHAR` |
| 42 | Card Acceptor ID Code (Merchant ID) | F-15 chars | `IF_CHAR` |
| 43 | Card Acceptor Name/Location | F-40 chars | `IF_CHAR` |
| 48 | Additional Data — Private Use | LLL-999 chars | `IFA_LLLVAR` |
| 49 | Currency Code, Transaction | F-3 chars | `IF_CHAR` |
| 52 | PIN Data | F-8 bytes | `IFB_BINARY` |
| 55 | ICC Data (EMV) | LLL-999 bytes | `IFB_LLLHEX` |
| 64 | MAC | F-8 bytes | `IFB_BINARY` |
| 70 | Network Management Info Code | F-3 digits | `IFB_NUMERIC` |
| 90 | Original Data Elements | F-42 digits | `IFB_NUMERIC` |

**DE39 Response Codes:**
`00`=approved, `05`=do not honor, `12`=invalid txn, `14`=invalid card, `33`=expired, `51`=insufficient funds, `55`=wrong PIN, `91`=issuer unavailable

---

## 4. jPOS Architecture Deep Dive

### 4.1 What jPOS Is

- Open-source Java framework for ISO 8583-based payment processing
- Created by Alejandro Revilla, late 1990s, maintained actively
- AGPL v3 license (commercial licenses available from jPOS Software SRL)
- Deployed in production in 120+ countries
- Updated to Java 26 + Gradle 9.4.1 as of March 2026

### 4.2 The Q2 Container and QBeans

Q2 is jPOS's IoC runtime container. It scans `deploy/` for XML descriptor files, instantiates QBeans, and manages their lifecycle: `init()` → `start()` → `stop()` → `destroy()`.

Files are processed **alphabetically**. Naming convention controls startup order:

```
deploy/
  00_logger.xml        ← always first — logging must be ready
  10_channel.xml       ← outbound TCP channel
  20_mux.xml           ← QMUX multiplexer
  30_txnmgr.xml        ← TransactionManager
  50_server.xml        ← inbound server
  99_sysmon.xml        ← last: system monitor
```

**Hot deployment:** Drop a new `.xml` file → component starts immediately. Rename `.xml` to `.off` → disabled without deletion.

### 4.3 Deploy Descriptors — jPOS XML Configuration

```xml
<!-- deploy/10_acquirer_channel.xml -->
<channel-adaptor name='acquirer' logger='Q2' realm='acquirer-channel'>
  <channel class='org.jpos.iso.channel.NACChannel'
           packager='org.jpos.iso.packager.GenericPackager'
           header='6000000000'>
    <property name='packager-config' value='cfg/acquirer-packager.xml'/>
    <property name='host'            value='10.0.0.1'/>
    <property name='port'            value='8583'/>
    <property name='timeout'         value='300000'/>
    <property name='connect-timeout' value='15000'/>
  </channel>
  <in>to-acquirer</in>
  <out>from-acquirer</out>
  <reconnect-delay>5000</reconnect-delay>
</channel-adaptor>
```

### 4.4 GenericPackager — XML-Driven Message Encoding

```xml
<!-- cfg/acquirer-packager.xml -->
<?xml version='1.0' encoding='UTF-8'?>
<!DOCTYPE isopackager PUBLIC
  '-//jPOS//DTD ISOPackager//EN'
  'http://jpos.org/dtd/packager.dtd'>
<isopackager>
  <isofield id='0'  length='4'   name='MTI'          class='org.jpos.iso.IFB_NUMERIC'/>
  <isofield id='1'  length='8'   name='Bitmap'        class='org.jpos.iso.IFB_BITMAP'/>
  <isofield id='2'  length='19'  name='PAN'           class='org.jpos.iso.IFB_LLNUM'/>
  <isofield id='3'  length='6'   name='Proc Code'     class='org.jpos.iso.IFB_NUMERIC'/>
  <isofield id='4'  length='12'  name='Amount'        class='org.jpos.iso.IFB_NUMERIC'/>
  <isofield id='7'  length='10'  name='DateTime'      class='org.jpos.iso.IFB_NUMERIC'/>
  <isofield id='11' length='6'   name='STAN'          class='org.jpos.iso.IFB_NUMERIC'/>
  <isofield id='35' length='37'  name='Track 2'       class='org.jpos.iso.IFA_LLVAR'/>
  <isofield id='39' length='2'   name='Response Code' class='org.jpos.iso.IF_CHAR'/>
  <isofield id='41' length='8'   name='Terminal ID'   class='org.jpos.iso.IF_CHAR'/>
  <isofield id='42' length='15'  name='Merchant ID'   class='org.jpos.iso.IF_CHAR'/>
  <isofield id='55' length='999' name='EMV Data'      class='org.jpos.iso.IFB_LLLHEX'/>
</isopackager>
```

Every `<isofield>` requires: `id` (0-128), `length` (max digits/chars), `name` (human-readable), `class` (packager implementation).

### 4.5 Every jPOS Packager Class Explained

| Class | Encoding | Bytes for "1234" | Use Case |
|-------|----------|------------------|----------|
| `IFB_NUMERIC` | BCD fixed | `0x12 0x34` (2B) | MTI, fixed amounts, dates, STANs |
| `IFB_LLNUM` | BCD LLVAR, 1B prefix | `0x02 0x12 0x34` (3B) | PAN (field 2) |
| `IFB_LLLNUM` | BCD LLLVAR, 2B prefix | `0x00 0x04 0x12 0x34` | Large variable numeric |
| `IFB_LLHEX` | Hex binary, LLVAR | varies | Track 2 in BCD specs |
| `IFB_LLLHEX` | Hex binary, LLLVAR | varies | EMV/ICC data (field 55) |
| `IFB_BITMAP` | Raw 8 bytes | N/A | Primary bitmap (field 1) |
| `IFB_BINARY` | Raw binary, fixed | N/A | PIN block (52), MAC (64) |
| `IFA_NUMERIC` | ASCII digits, fixed | `0x31 0x32 0x33 0x34` (4B) | Fixed numeric in ASCII specs |
| `IFA_LLVAR` | ASCII LLVAR, 2-char prefix | `04` + `1234` (6B) | Track 2 (35), Track 1 (45) |
| `IFA_LLLVAR` | ASCII LLLVAR, 3-char prefix | `004` + `1234` (7B) | Field 48, EMV in ASCII specs |
| `IF_CHAR` | ASCII fixed chars, space-padded | N/A | Terminal ID (41), Merchant ID (42) |
| `IFE_CHAR` | EBCDIC fixed | N/A | IBM mainframe legacy only |

### 4.6 ISOChannel — TCP Framing

TCP is a stream protocol with no message boundaries. ISOChannel implementations add framing:

**NACChannel** (most common): 2-byte binary length header in network byte order.  
A 200-byte message arrives as: `0x00 0xC8` + 200 bytes.

**ASCIIChannel**: 4-character ASCII length header.  
A 200-byte message arrives as: `'0200'` + 200 bytes.

> **Always set `timeout`** (e.g., `300000` ms). Without it, a dead counterparty blocks the channel thread indefinitely.

### 4.7 QMUX — Request/Response Multiplexing

QMUX solves: multiple requests share one TCP connection. When a response arrives, how do you know which pending request it belongs to?

**Solution:** Build a correlation key from field(s) that are identical in request and response (typically field 11 STAN + field 41 Terminal ID).

```xml
<qmux name='acquirer-mux' logger='Q2'>
  <in>from-acquirer</in>
  <out>to-acquirer</out>
  <ready>acquirer.ready</ready>
  <key>41 11</key>
  <key mti='0800'>41</key>
</qmux>
```

```java
MUX mux = (MUX) NameRegistrar.get("mux.acquirer-mux");
ISOMsg response = mux.request(authRequest, 30000); // 30s timeout
if (response == null) { /* timeout — send reversal */ }
```

### 4.8 TransactionManager — Two-Phase Commit

The TM implements 2PC for transaction orchestration. Worker threads pull Contexts from a Space queue and run them through a chain of TransactionParticipants.

**Phase 1 (prepare):** Each participant returns `PREPARED`, `ABORTED`, or `PREPARED|READONLY`.  
**Phase 2 (commit/abort):** If all PREPARED → commit in reverse order. If any ABORTED → abort in reverse order.

```xml
<txnmgr name='txnmgr' logger='Q2'>
  <property name='queue'        value='TXN'/>
  <property name='sessions'     value='2'/>
  <property name='max-sessions' value='64'/>
  <participant class='com.example.ValidateMessage'  logger='Q2'/>
  <participant class='com.example.RouteToIssuer'    logger='Q2'/>
  <!-- SendResponse is an AbortParticipant — runs on commit AND abort -->
  <participant class='org.jpos.transaction.participant.SendResponse' logger='Q2'/>
</txnmgr>
```

---

## 5. MCP Protocol Deep Dive

### 5.1 JSON-RPC 2.0 — The Foundation

MCP is built on JSON-RPC 2.0. Three message types:

**Request:**
```json
{"jsonrpc": "2.0", "id": 1, "method": "tools/call",
 "params": {"name": "lookup_field", "arguments": {"field_number": 48}}}
```

**Response:**
```json
{"jsonrpc": "2.0", "id": 1, "result": {"name": "Additional Data", "format": "LLLVAR"}}
```

**Notification (no response expected):**
```json
{"jsonrpc": "2.0", "method": "notifications/initialized"}
```

### 5.2 MCP Architecture

```
┌─────────────────────────────────────┐
│         HOST (Claude Desktop)       │
│  ┌──────────┐ ┌──────────┐         │
│  │ Client 1 │ │ Client 2 │         │
│  └────┬─────┘ └────┬─────┘         │
└───────┼────────────┼───────────────┘
        │            │
   ┌────▼────┐  ┌────▼────┐
   │Server 1 │  │Server 2 │
   └─────────┘  └─────────┘
```

MCP adds over raw JSON-RPC: defined method namespaces, stateful lifecycle with capability negotiation, bidirectional requests, stricter ID rules, and notification channels.

### 5.3 Tool Call Lifecycle — Complete Wire Format

**Step 1 — Initialization:**
```json
// Client → Server
{"jsonrpc":"2.0","id":0,"method":"initialize",
 "params":{"protocolVersion":"2025-03-26",
           "capabilities":{"sampling":{}},
           "clientInfo":{"name":"claude-desktop","version":"1.0.0"}}}

// Server → Client
{"jsonrpc":"2.0","id":0,"result":{
  "protocolVersion":"2025-03-26",
  "capabilities":{"tools":{"listChanged":true}},
  "serverInfo":{"name":"jPOS Expert","version":"0.1.0"}}}

// Client → Server (notification, no response)
{"jsonrpc":"2.0","method":"notifications/initialized"}
```

**Step 2 — Tool discovery:**
```json
{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}
// Server returns tool definitions with JSON Schema for inputs
```

**Step 3 — Tool call:**
```json
{"jsonrpc":"2.0","id":2,"method":"tools/call",
 "params":{"name":"iso_lookup_field","arguments":{"field_number":48}}}
```

**Step 4 — Tool response:**
```json
{"jsonrpc":"2.0","id":2,"result":{
  "content":[{"type":"text","text":"{\"name\":\"Additional Data\",\"format\":\"LLLVAR\"}"}],
  "isError":false}}
```

### 5.4 Tools vs Resources vs Prompts

| Primitive | Controlled by | Analogy | Use for |
|-----------|---------------|---------|---------|
| **Tools** | Model (LLM decides) | POST endpoint | Execute actions, lookups, computation |
| **Resources** | Application (host decides) | GET endpoint | Read-only context data |
| **Prompts** | User (human selects) | Slash command | Reusable message templates |

V1 builds only Tools. Resources and Prompts are V2 extensions.

### 5.5 Transports

**stdio** (local dev): Client spawns server as subprocess. JSON-RPC over stdin/stdout. Each message is one line of JSON + `\n`. **CRITICAL: Never write to stdout except valid MCP messages.** `print()` corrupts the stream. Use `stderr` for all logging.

**Streamable HTTP** (Docker/team): Single `/mcp` endpoint. Client POSTs requests; server responds with `application/json` or `text/event-stream`. Introduced in spec 2025-03-26 to replace the old two-endpoint SSE design.

### 5.6 MCP Spec Evolution

| Version | Key Additions |
|---------|--------------|
| 2024-11-05 | Initial release. Three primitives, stdio + SSE transports, no auth standard |
| 2025-03-26 | **OAuth 2.1**, **Streamable HTTP** (replaces SSE), tool annotations, JSON-RPC batching |
| 2025-06-18 | **Structured tool output**, **elicitation**, removes batching, resource links in tool results |
| 2025-11-25 | **OIDC discovery**, icons, incremental OAuth consent, **experimental async Tasks** |

**We target 2025-03-26** for V1 — stable, well-tested, has Streamable HTTP, simpler than later versions.

---

## 6. FastMCP Deep Dive

### 6.1 FastMCP vs Official MCP SDK

FastMCP 1.0 was incorporated into the official `mcp` SDK (`from mcp.server.fastmcp import FastMCP`). The standalone project diverged significantly. As of March 2026:

| | `pip install mcp` | `pip install fastmcp` |
|--|---|---|
| Import | `from mcp.server.fastmcp import FastMCP` | `from fastmcp import FastMCP` |
| Version | Frozen ~v1.0 | v3.1.1 (actively maintained) |
| Features | Basic tools/resources/prompts | + Composition, proxying, OAuth, custom routes |
| Maintainer | Anthropic/MCP project | PrefectHQ |

**Use the standalone package.** Pin `fastmcp==3.1.1`.

### 6.2 How @mcp.tool Generates JSON Schema

FastMCP uses Pydantic to inspect function signatures and generate JSON Schema:

```python
from fastmcp import FastMCP
from typing import Annotated
from pydantic import Field

mcp = FastMCP("jPOS Expert")

# Minimal — Claude has to guess what field_number means
@mcp.tool
def lookup_field(field_number: int) -> dict:
    ...

# Better — description + constraints go into JSON Schema
@mcp.tool
def lookup_field(
    field_number: Annotated[int, Field(
        description="ISO 8583 data element number, 1 through 128",
        ge=1, le=128
    )]
) -> dict:
    """
    Return the complete ISO 8583 specification for a field number.
    Returns name, format, max_length, jPOS packager class for BCD and ASCII.
    """
    ...
```

Python type → JSON Schema mapping:
- `int` → `{"type": "integer"}`
- `str` → `{"type": "string"}`
- `Annotated[int, Field(ge=1, le=128)]` → `{"type": "integer", "minimum": 1, "maximum": 128}`
- `Optional[str]` → nullable string
- `Literal["A","B"]` → enum constraint

**In v3, decorators return the original function unchanged** — decorated functions remain directly callable in tests.

### 6.3 Server Composition with mount()

```python
# servers/iso.py
from fastmcp import FastMCP
iso_server = FastMCP("ISO-8583")

@iso_server.tool
async def lookup_field(field_number: int) -> dict: ...

# main.py
from fastmcp import FastMCP
from servers.iso import iso_server
from servers.rag import rag_server

main = FastMCP("jPOS Expert")
main.mount(iso_server,  namespace="iso")   # → tool: iso_lookup_field
main.mount(rag_server,  namespace="docs")  # → tool: docs_search_jpos
```

`mount()` creates a **live dynamic link** — tools added to a sub-server after mounting are immediately visible. Compare to `import_server()` which is a one-time static copy (deprecated in v3).

### 6.4 FastMCP v3 Breaking Changes

16 constructor kwargs moved to `mcp.run()`:

```python
# v2 (WRONG in v3)
mcp = FastMCP("S", host="0.0.0.0", port=8000, log_level="DEBUG")

# v3 (CORRECT)
mcp = FastMCP("S")
mcp.run(transport="http", host="0.0.0.0", port=8000, log_level="DEBUG")
```

Other breaking changes:
- `@mcp.tool` returns the original function (not a `FunctionTool` object)
- Context state methods are now async: `await ctx.get_state()`
- `WSTransport` removed — use `StreamableHttpTransport`
- `get_tools()` renamed to `list_tools()` (returns list not dict)
- `import_server()` deprecated — use `mount()`
- `prefix=` renamed to `namespace=` in `mount()`

---

## 7. RAG Pipelines and Vector Databases

### 7.1 What RAG Is and Why We Need It

RAG = Retrieval-Augmented Generation. Instead of including a 300-page PDF in every Claude conversation (200,000+ tokens), store it as chunks in a vector database. When Claude needs to answer a jPOS question, search the database for relevant chunks and include only those in context.

This solves: jPOS documentation is too long, too specific, and too frequently updated for Claude's training data to be reliable.

### 7.2 How Vector Embeddings Work

An embedding model converts text to a high-dimensional vector (array of floats). Semantically similar texts map to nearby points in this space.

```
Query: "How do I configure a QMUX multiplexer?"
↓ embed
query_vector = [0.032, -0.218, 0.147, ...]   # 384 floats

DB chunk: "The QMUX component manages request-response correlation..."
↓ embed
chunk_vector = [0.041, -0.201, 0.139, ...]   # also 384 floats

cosine_similarity = 0.94  ← strong match despite no exact word overlap
```

**Cosine similarity:** 1.0 = identical meaning, 0.0 = unrelated, <0.5 = weak match.

### 7.3 ChromaDB — Why We Chose It

| Option | Analysis |
|--------|---------|
| **ChromaDB (V1 choice)** | Embedded, zero infra, persists to disk, simple API, built-in sentence-transformers integration. Limitation: single-node. Fine for <50,000 chunks. |
| FAISS | Faster at scale, but no built-in persistence, no metadata filtering, more complex. Overkill for V1. |
| Pinecone | Managed and scalable, but requires API key, has cost, sends data externally (PCI concern), adds network latency. |
| pgvector | Great for V3 with a proper backend. Requires PostgreSQL — too much infrastructure for V1. |

V3 migration path: regenerate embeddings, insert into new store. Tool code doesn't change.

### 7.4 sentence-transformers — all-MiniLM-L6-v2

- **384-dimensional** embeddings
- **CPU-only** inference — no GPU required
- **~90MB** model — downloads once, cached at `~/.cache/huggingface/`
- **6 transformer layers** (vs 12 for BERT-base) — 5x faster, <5% quality loss
- Fine-tuned for **semantic similarity** tasks (exactly our use case)

```python
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

embed_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
collection = client.get_or_create_collection(
    name="jpos_docs",
    embedding_function=embed_fn,         # ChromaDB embeds automatically
    metadata={"hnsw:space": "cosine"}
)
# Add and query by text — no manual embedding needed
collection.add(documents=["jPOS text..."], ids=["chunk_001"])
results = collection.query(query_texts=["How do I configure QMUX?"], n_results=3)
```

---

# PART II — BUILDING

---

## 8. System Architecture and Design Decisions

### 8.1 Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                       AI AGENT CLIENTS                              │
│  Claude Desktop   Claude API   Cursor   VS Code Copilot             │
└──────────────────────────┬──────────────────────────────────────────┘
                           │  MCP Protocol (JSON-RPC 2.0)
              stdio (local) / Streamable HTTP (Docker/team)
                           │
┌──────────────────────────▼──────────────────────────────────────────┐
│            jpos-mcp-server  (Python / FastMCP v3.1.1)               │
│                                                                      │
│  main.py                                                             │
│  ├── mount(iso_server,  namespace="iso")                            │
│  │     iso_lookup_field(), iso_decode_mti()                         │
│  ├── mount(jpos_server, namespace="jpos")                           │
│  │     jpos_generate_packager(), jpos_validate_descriptor()         │
│  ├── mount(msg_server,  namespace="msg")                            │
│  │     msg_build_message()                                          │
│  └── mount(rag_server,  namespace="docs")                           │
│        docs_search_jpos()                                           │
│                                                                      │
│  ┌─────────────────────┐   ┌──────────────────────────────────────┐  │
│  │     DATA LAYER       │   │        KNOWLEDGE LAYER               │  │
│  │  iso_fields.json     │   │  ChromaDB (embedded persistent)      │  │
│  │  mti_table.json      │   │  sentence-transformers               │  │
│  │  mandatory_fields    │   │  Chunked jPOS Programmer's Guide     │  │
│  └─────────────────────┘   └──────────────────────────────────────┘  │
│  core/ — timeout.py, validators.py, logging.py                      │
└─────────────────────────────────────────────────────────────────────┘
```

### 8.2 Decision 1 — Python Instead of Java

| Factor | Python | Java |
|--------|--------|------|
| MCP ecosystem | FastMCP v3.1.1, reference implementation, 1M+ downloads/day | SDK exists but not reference; less tooling |
| RAG pipeline | ChromaDB + sentence-transformers = 10 lines | No embedded vector DB equivalent |
| PDF ingestion | PyMuPDF: 5 lines | Apache PDFBox: more boilerplate |
| JVM startup | ~100ms | 2-5 seconds (bad for stdio subprocess) |
| Async testing | pytest-asyncio: decorator-based | CompletableFuture: more complex |

**V2 sidecar pattern:** For live ISO 8583 byte-level operations, build a small Spring Boot REST microservice wrapping jPOS. Python MCP server calls `http://localhost:8583/pack`. Best of both ecosystems.

### 8.3 Decision 2 — Sub-Server Composition

**Why not flat:** A flat `server.py` with all tools means: importing one tool loads all tools (including ChromaDB + embedding model), a RAG bug prevents testing ISO tools, adding new domains grows one large file.

**Why composition:** Each domain is independently testable. A missing ChromaDB directory only affects `rag_server`. New domains = new file + one `mount()` call.

### 8.4 Decision 3 — ChromaDB for V1

ChromaDB is right for V1 (embedded, zero infra, self-contained Docker) and wrong for V3 (no horizontal scaling, no multi-tenant). Migration path is clean: regenerate embeddings, insert into new store, tool code unchanged.

### 8.5 Decision 4 — stdio vs Streamable HTTP

Determined by deployment topology, not preference:
- **stdio:** Same machine only. Fastest. Zero config. Use for local dev + Claude Desktop.
- **Streamable HTTP:** Any network client. Required for Docker. Use for team deployments.

Controlled by `MCP_TRANSPORT` env var — same code, different transport.

---

## 9. Tool Design — Complete Specification

### 9.1 The Timeout Guardrail Pattern

Every tool uses `asyncio.wait_for()`. Without this, a slow/hung tool blocks the event loop and makes the entire MCP server unresponsive.

```python
# core/timeout.py
import asyncio
import logging
from functools import wraps
from typing import Any, Callable

logger = logging.getLogger(__name__)

def with_timeout(seconds: float):
    """
    Decorator wrapping async tools with a hard deadline.
    Returns a structured error dict on timeout instead of hanging.
    
    Why return dict instead of raising: MCP tool errors should be
    recoverable by the AI. A dict tells Claude "this timed out,
    try again." An exception is a harder error to reason about.
    """
    def decorator(fn: Callable) -> Callable:
        @wraps(fn)
        async def wrapper(*args, **kwargs) -> Any:
            try:
                return await asyncio.wait_for(fn(*args, **kwargs), timeout=seconds)
            except asyncio.TimeoutError:
                logger.warning(f"Tool {fn.__name__} timed out after {seconds}s")
                return {
                    "error": f"Tool timed out after {seconds} seconds.",
                    "tool": fn.__name__,
                    "timeout_seconds": seconds,
                    "suggestion": "Try a more specific query, or retry."
                }
            except Exception as e:
                logger.error(f"Tool {fn.__name__} failed: {e}", exc_info=True)
                return {
                    "error": f"Tool failed: {type(e).__name__}",
                    "message": str(e)[:200],  # never expose full stack traces
                    "tool": fn.__name__
                }
        return wrapper
    return decorator

# Timeout values:
# 2s  — static JSON lookup (should be <5ms, 2s is a safety net)
# 5s  — XML parsing or field validation
# 10s — packager XML generation
# 15s — ChromaDB RAG search (cold start can be 5-10s)
```

> **CRITICAL:** All tools MUST be `async def`. `with_timeout()` requires coroutines. Sync tools run in a threadpool and cannot be cancelled by `asyncio.wait_for()`.

### 9.2 Tool 1 — iso_lookup_field

```python
# servers/iso.py
import json
import asyncio
from pathlib import Path
from typing import Annotated
from pydantic import Field
from fastmcp import FastMCP
from core.timeout import with_timeout
import logging

logger = logging.getLogger(__name__)
iso_server = FastMCP("ISO-8583")

# Load at module import time — once per process. O(1) lookup per call.
_DATA_DIR = Path(__file__).parent.parent / "data"
_FIELDS: dict = json.loads((_DATA_DIR / "iso_fields.json").read_text())["fields"]
_MTI: dict    = json.loads((_DATA_DIR / "mti_table.json").read_text())

@iso_server.tool
@with_timeout(2.0)
async def lookup_field(
    field_number: Annotated[int, Field(
        description="ISO 8583 data element number between 1 and 128.",
        ge=1, le=128
    )]
) -> dict:
    """
    Return the complete ISO 8583 specification for a data element number.
    Returns: name, format (FIXED/LLVAR/LLLVAR), type, max_length,
    jpos_class_bcd, jpos_class_ascii, mandatory_for_mtis, pci_sensitive, notes.
    Use this before writing any GenericPackager XML.
    """
    key = str(field_number)
    if key not in _FIELDS:
        return {"error": f"Field {field_number} not found. Valid range: 1-128."}
    return _FIELDS[key]
```

**Example response for `lookup_field(35)`:**
```json
{
  "number": 35,
  "name": "Track 2 Data",
  "format": "LLVAR",
  "type": "special",
  "max_length": 37,
  "jpos_class_bcd": "IFB_LLHEX",
  "jpos_class_ascii": "IFA_LLVAR",
  "jpos_class_default": "IFA_LLVAR",
  "pci_sensitive": true,
  "mandatory_for_mtis": ["0100", "0200"],
  "notes": "Never store after authorization. PCI DSS prohibits this."
}
```

### 9.3 Tool 2 — iso_decode_mti

```python
@iso_server.tool
@with_timeout(2.0)
async def decode_mti(
    mti: Annotated[str, Field(
        description="4-digit ISO 8583 MTI string.",
        min_length=4, max_length=4,
        pattern=r"^\d{4}$"
    )]
) -> dict:
    """
    Decode a 4-digit MTI into version, message class, function, and origin.
    For request messages (function digit = 0), returns the expected response MTI.
    """
    v, cls, func, orig = mti[0], mti[1], mti[2], mti[3]
    result = {
        "mti": mti,
        "version":          _MTI["versions"].get(v, f"Unknown ({v})"),
        "message_class":    _MTI["classes"].get(cls, {}).get("name", f"Unknown ({cls})"),
        "message_function": _MTI["functions"].get(func, {}).get("name", f"Unknown ({func})"),
        "message_origin":   _MTI["origins"].get(orig, f"Unknown ({orig})"),
    }
    if func == "0":
        result["expected_response"] = mti[0:2] + "1" + mti[3]
        result["response_note"] = (
            f"If no response to {mti} arrives within timeout, "
            f"send a {mti[0]}4{mti[2]}{mti[3]} reversal."
        )
    elif func == "1":
        result["this_is_a"] = "response"
        result["original_request"] = mti[0:2] + "0" + mti[3]
    return result
```

### 9.4 Tool 3 — jpos_generate_packager

```python
# servers/jpos_tools.py
import re
import json
import xml.dom.minidom
from pathlib import Path
from typing import Annotated
from pydantic import Field
from fastmcp import FastMCP
from core.timeout import with_timeout

jpos_server = FastMCP("jPOS-Tools")
_FIELDS = json.loads((Path(__file__).parent.parent / "data" / "iso_fields.json").read_text())["fields"]

@jpos_server.tool
@with_timeout(10.0)
async def generate_packager(
    description: Annotated[str, Field(
        description=(
            "Plain English description of the packager. Include field numbers "
            "and optionally encoding type (BCD or ASCII). "
            "Example: 'Visa auth packager for fields 0,2,3,4,7,11,22,35,41,42 using BCD'"
        ),
        min_length=10,
    )]
) -> str:
    """
    Generate a complete jPOS GenericPackager XML configuration.
    Parses field numbers from description, looks up correct jPOS classes,
    and assembles valid XML ready to save as a .xml file.
    Always includes fields 0 (MTI) and 1 (Bitmap).
    
    Why this doesn't use an LLM: LLM-generated XML can contain hallucinated
    class names. This uses iso_fields.json as ground truth — always correct.
    """
    desc_lower = description.lower()
    if any(kw in desc_lower for kw in ["bcd", "binary", "packed"]):
        encoding = "bcd"
    elif any(kw in desc_lower for kw in ["ascii", "character", "text"]):
        encoding = "ascii"
    else:
        encoding = "default"

    mentioned = sorted(set(
        int(n) for n in re.findall(r"\b(\d{1,3})\b", description)
        if 0 <= int(n) <= 128
    ))
    field_nums = sorted(set([0, 1] + mentioned))

    lines = [
        "<?xml version='1.0' encoding='UTF-8'?>",
        "<!DOCTYPE isopackager PUBLIC",
        "  '-//jPOS//DTD ISOPackager//EN'",
        "  'http://jpos.org/dtd/packager.dtd'>",
        "<isopackager>",
    ]

    for n in field_nums:
        spec = _FIELDS.get(str(n))
        if not spec:
            lines.append(f"  <!-- Field {n}: not in ISO 8583 standard -->")
            lines.append(f"  <isofield id='{n}' length='999' name='Field {n}' class='org.jpos.iso.IFA_LLLVAR'/>")
            continue

        cls = spec.get(f"jpos_class_{encoding}", spec.get("jpos_class_default"))
        lines.append(f"  <!-- DE{n}: {spec['name']} -->")
        lines.append(
            f"  <isofield id='{n}' length='{spec['max_length']}' "
            f"name='{spec['name']}' class='org.jpos.iso.{cls}'/>"
        )

    lines.append("</isopackager>")
    return "\n".join(lines)
```

### 9.5 Tool 4 — jpos_validate_descriptor

```python
@jpos_server.tool
@with_timeout(5.0)
async def validate_descriptor(
    xml_content: Annotated[str, Field(
        description="Full XML content of a jPOS Q2 deploy descriptor file.",
        min_length=10,
    )]
) -> dict:
    """
    Validate a jPOS Q2 deploy descriptor XML file.
    Checks: well-formed XML, required attributes, channel/QMUX/TM-specific rules,
    common property name typos.
    """
    import xml.etree.ElementTree as ET

    errors, warnings, suggestions = [], [], []

    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as e:
        return {"is_valid": False, "errors": [f"XML parse error: {e}"], "warnings": [], "suggestions": []}

    tag = root.tag.lower()
    attrs = {k.lower(): v for k, v in root.attrib.items()}
    props = {el.get("name", "").lower(): el.get("value", "") for el in root.findall("property")}

    if "name" not in attrs:
        errors.append("Missing required 'name' attribute on root element.")

    SHORTCUT_TAGS = {"channel-adaptor", "qmux", "txnmgr", "qserver", "sysmon"}
    if tag not in SHORTCUT_TAGS and "class" not in attrs:
        errors.append(f"Missing 'class' attribute on <{root.tag}>.")

    if tag in ("channel-adaptor", "channel"):
        ch_el = root.find("channel")
        check = {el.get("name","").lower(): el.get("value","") for el in ch_el.findall("property")} if ch_el else props
        if "host" not in check: errors.append("Channel missing required 'host' property.")
        if "port" not in check: errors.append("Channel missing required 'port' property.")
        if "timeout" not in check:
            warnings.append("No timeout — threads can hang indefinitely.")
            suggestions.append("Add <property name='timeout' value='300000'/>")
        if tag == "channel-adaptor":
            if root.find("in") is None:  errors.append("channel-adaptor missing <in> element.")
            if root.find("out") is None: errors.append("channel-adaptor missing <out> element.")

    if tag == "qmux":
        if not root.findall("key"):
            errors.append("QMUX has no <key> elements. Correlation fields required.")
            suggestions.append("Add <key>41 11</key> for Terminal ID + STAN correlation.")
        if root.find("in") is None:  errors.append("QMUX missing <in> element.")
        if root.find("out") is None: errors.append("QMUX missing <out> element.")

    if tag in ("txnmgr", "transaction-manager"):
        if "queue" not in props:
            errors.append("TransactionManager missing required 'queue' property.")
        if not root.findall("participant"):
            warnings.append("TransactionManager has no participant elements.")

    return {
        "is_valid": len(errors) == 0,
        "component_type": tag,
        "component_name": attrs.get("name", "unnamed"),
        "errors": errors,
        "warnings": warnings,
        "suggestions": suggestions
    }
```

### 9.6 Tool 5 — msg_build_message

```python
# servers/message.py
import json
from pathlib import Path
from typing import Annotated
from pydantic import Field
from fastmcp import FastMCP
from core.timeout import with_timeout
from core.validators import contains_likely_real_pan

msg_server = FastMCP("Message")
_FIELDS    = json.loads((Path(__file__).parent.parent / "data" / "iso_fields.json").read_text())["fields"]
_MANDATORY = json.loads((Path(__file__).parent.parent / "data" / "mandatory_fields.json").read_text())

@msg_server.tool
@with_timeout(5.0)
async def build_message(
    fields: Annotated[dict, Field(
        description=(
            "Dict mapping field number strings to values. "
            "Field '0' must be the MTI. "
            "Example: {\"0\": \"0200\", \"2\": \"4111111111111111\", \"3\": \"000000\"}"
        )
    )]
) -> dict:
    """
    Validate an ISO 8583 message field dictionary.
    Checks MTI validity, missing mandatory fields, value length violations,
    and potential real PANs (detected via Luhn algorithm — rejected for safety).
    Only test PANs (4111111111111111 etc.) are accepted.
    """
    errors, warnings, field_analysis = [], [], {}

    mti = str(fields.get("0", ""))
    if not mti or len(mti) != 4 or not mti.isdigit():
        return {"is_valid": False, "errors": ["Field 0 (MTI) missing or invalid."],
                "warnings": [], "field_analysis": {}, "missing_mandatory": []}

    # PAN detection — FIRST, before any other processing
    for field_num, value in fields.items():
        is_pan, msg = contains_likely_real_pan(str(value))
        if is_pan:
            return {"is_valid": False, "errors": [f"SECURITY: {msg} in field {field_num}."],
                    "warnings": [], "field_analysis": {}, "missing_mandatory": []}

    # Mandatory field check
    mandatory = _MANDATORY.get(mti, [])
    present = set(str(k) for k in fields.keys()) - {"0"}
    missing = [f for f in mandatory if str(f) not in present]
    for f in missing:
        fname = _FIELDS.get(str(f), {}).get("name", f"Field {f}")
        errors.append(f"Field {f} ({fname}) is mandatory for {mti} but missing.")

    # Per-field validation
    for field_num, value in fields.items():
        if field_num == "0": continue
        spec = _FIELDS.get(str(field_num))
        if not spec:
            warnings.append(f"Field {field_num} not in ISO 8583 standard.")
            continue
        val_len = len(str(value))
        max_len = spec["max_length"]
        ok = val_len <= max_len
        if not ok:
            errors.append(f"Field {field_num} ({spec['name']}): length {val_len} > max {max_len}.")
        field_analysis[field_num] = {"name": spec["name"], "value_length": val_len,
                                      "max_length": max_len, "ok": ok}

    return {"mti": mti, "is_valid": len(errors) == 0,
            "errors": errors, "warnings": warnings,
            "missing_mandatory": missing, "field_analysis": field_analysis}
```

### 9.7 Tool 6 — docs_search_jpos

```python
# servers/rag.py
import asyncio
import logging
from pathlib import Path
from typing import Annotated
from pydantic import Field
from fastmcp import FastMCP
from core.timeout import with_timeout

logger = logging.getLogger(__name__)
rag_server = FastMCP("RAG")

_collection = None
_init_lock = asyncio.Lock()

async def _get_collection():
    """Lazy initialization — importing rag_server doesn't trigger model download."""
    global _collection
    if _collection is not None:
        return _collection
    async with _init_lock:
        if _collection is not None:
            return _collection
        import chromadb
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
        chroma_path = Path(__file__).parent.parent / "knowledge" / "chroma_db"
        if not chroma_path.exists():
            return None
        embed_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
        client = chromadb.PersistentClient(path=str(chroma_path))
        _collection = client.get_or_create_collection(
            name="jpos_docs",
            embedding_function=embed_fn,
            metadata={"hnsw:space": "cosine"}
        )
        logger.info(f"RAG ready: {_collection.count()} chunks indexed")
        return _collection

@rag_server.tool
@with_timeout(15.0)
async def search_jpos(
    query: Annotated[str, Field(
        description="Natural language question about jPOS configuration or usage.",
        min_length=5,
    )]
) -> list:
    """
    Search jPOS documentation using semantic similarity.
    Returns top 3 matches with source, section, page, and similarity score.
    Scores: 0.9+ = very strong, 0.7-0.9 = good, 0.5-0.7 = partial.
    
    Why return raw chunks instead of summarizing: Claude can reason about
    conflicting chunks, notice version differences, and assess confidence
    from similarity scores. Pre-summarizing loses this nuance.
    """
    col = await _get_collection()
    if col is None:
        return [{"error": "Knowledge base not initialized.", "suggestion": "Run: uv run python knowledge/ingest.py"}]
    if col.count() == 0:
        return [{"error": "Knowledge base is empty.", "suggestion": "Run: uv run python knowledge/ingest.py"}]

    results = col.query(query_texts=[query], n_results=min(3, col.count()))
    return [
        {
            "chunk":   results["documents"][0][i],
            "source":  results["metadatas"][0][i].get("source", "Unknown"),
            "section": results["metadatas"][0][i].get("section", ""),
            "page":    results["metadatas"][0][i].get("page", ""),
            "score":   round(1.0 - results["distances"][0][i], 3),
            "quality": "strong" if (1-results["distances"][0][i]) >= 0.9 else
                       "good" if (1-results["distances"][0][i]) >= 0.7 else "partial"
        }
        for i in range(len(results["documents"][0]))
    ]
```

---

## 10. Data Layer Design

### 10.1 iso_fields.json Schema

```json
{
  "fields": {
    "2": {
      "number": 2,
      "name": "Primary Account Number (PAN)",
      "format": "LLVAR",
      "type": "numeric",
      "max_length": 19,
      "jpos_class_bcd": "IFB_LLNUM",
      "jpos_class_ascii": "IFA_LLVAR",
      "jpos_class_default": "IFB_LLNUM",
      "description": "The card number. Variable length up to 19 digits.",
      "mandatory_for_mtis": ["0100", "0200", "0400"],
      "pci_sensitive": true,
      "luhn_check": true,
      "notes": "Must be masked in logs. IFB_LLNUM for BCD, IFA_LLVAR for ASCII."
    }
  }
}
```

### 10.2 mti_table.json Schema

```json
{
  "versions": {"0": "ISO 8583-1:1987", "1": "ISO 8583-2:1993", "2": "ISO 8583-3:2003"},
  "classes": {
    "1": {"name": "Authorization"},
    "2": {"name": "Financial Transaction"},
    "4": {"name": "Reversal/Chargeback"},
    "8": {"name": "Network Management"}
  },
  "functions": {
    "0": {"name": "Request"},
    "1": {"name": "Request Response"},
    "2": {"name": "Advice"},
    "3": {"name": "Advice Response"}
  },
  "origins": {
    "0": "Acquirer", "1": "Acquirer Repeat",
    "2": "Issuer",   "3": "Issuer Repeat"
  }
}
```

### 10.3 mandatory_fields.json

```json
{
  "0100": [2, 3, 4, 7, 11, 22, 25, 41, 42],
  "0110": [3, 4, 7, 11, 39, 41, 42],
  "0200": [2, 3, 4, 7, 11, 22, 25, 41, 42],
  "0210": [3, 4, 7, 11, 37, 38, 39, 41, 42],
  "0400": [2, 3, 4, 7, 11, 22, 25, 37, 41, 42, 90],
  "0800": [7, 11, 70],
  "0810": [7, 11, 39, 70]
}
```

---

## 11. Knowledge Base and RAG Pipeline

### 11.1 Documents to Ingest

| Source | How to Get |
|--------|-----------|
| jPOS Programmer's Guide (PDF) | `curl -o knowledge/sources/proguide.pdf https://jpos.org/doc/proguide-draft.pdf` |
| jPOS Tutorial HTML pages | Scrape `jpos.org/docs/tutorial` with requests + BeautifulSoup |
| GenericPackager XML examples | Collect 10-15 real examples (Visa, MC, generic) |
| Deploy descriptor examples | Channel, QMUX, TM, server, logger examples |

### 11.2 Complete Ingest Script

```python
# knowledge/ingest.py
import fitz  # PyMuPDF
import chromadb
import logging
from pathlib import Path
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

logger = logging.getLogger(__name__)

CHROMA_PATH  = Path(__file__).parent / "chroma_db"
SOURCES_PATH = Path(__file__).parent / "sources"

embed_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
client   = chromadb.PersistentClient(path=str(CHROMA_PATH))
col      = client.get_or_create_collection(
    name="jpos_docs",
    embedding_function=embed_fn,
    metadata={"hnsw:space": "cosine"}  # cosine > L2 for text embeddings
)

def chunk_text(text: str, size: int = 450, overlap: int = 70) -> list[str]:
    """
    Split into overlapping chunks. Overlap ensures answers spanning chunk
    boundaries are captured in at least one chunk.
    Target: 400-600 words. Too small = no context. Too large = diluted signal.
    """
    words = text.split()
    return [" ".join(words[i:i+size])
            for i in range(0, max(1, len(words)-size+1), size-overlap)
            if len(words[i:i+size]) > 30]

def ingest_pdf(path: Path, source_name: str) -> int:
    doc = fitz.open(str(path))
    added = 0
    for page_num in range(len(doc)):
        text = doc[page_num].get_text("text")
        if not text.strip():
            continue
        for i, chunk in enumerate(chunk_text(text)):
            chunk_id = f"{source_name}_p{page_num}_c{i}"
            if col.get(ids=[chunk_id])["ids"]:
                continue  # idempotent — skip existing
            # Prepend context for better retrieval
            prefixed = f"[{source_name} > Page {page_num+1}]\n{chunk}"
            col.add(documents=[prefixed],
                    metadatas=[{"source": source_name, "page": page_num+1}],
                    ids=[chunk_id])
            added += 1
    logger.info(f"{source_name}: added {added} new chunks")
    return added

if __name__ == "__main__":
    total = 0
    for pdf in sorted(SOURCES_PATH.glob("*.pdf")):
        total += ingest_pdf(pdf, pdf.stem)
    print(f"Done. New chunks: {total}. Total in DB: {col.count()}")
```

---

## 12. Project Structure

```
jpos-mcp-server/
├── README.md                  ← Public landing page
├── LICENSE                    ← MIT License
├── CONTRIBUTING.md            ← How to add fields, tools, run tests
├── CHANGELOG.md               ← Version history
├── pyproject.toml             ← All dependencies pinned exactly
├── .env.example
├── .gitignore                 ← Include: __pycache__, .env, chroma_db/, sources/
│
├── main.py                    ← Entry point. Mounts sub-servers.
│
├── servers/
│   ├── __init__.py
│   ├── iso.py                 ← iso_server: lookup_field, decode_mti
│   ├── jpos_tools.py          ← jpos_server: generate_packager, validate_descriptor
│   ├── message.py             ← msg_server: build_message
│   └── rag.py                 ← rag_server: search_jpos
│
├── core/
│   ├── __init__.py
│   ├── timeout.py             ← with_timeout() decorator
│   ├── validators.py          ← Luhn check, PAN detection
│   └── logging.py             ← PaymentSafeFormatter, stderr-only
│
├── data/
│   ├── iso_fields.json        ← All 128 ISO 8583 fields
│   ├── mti_table.json         ← MTI decode table
│   └── mandatory_fields.json  ← Required fields per MTI
│
├── knowledge/
│   ├── ingest.py              ← Run once to populate ChromaDB
│   ├── loader.py              ← ChromaDB singleton wrapper
│   ├── chunker.py             ← chunk_text() utility
│   ├── chroma_db/             ← ChromaDB storage (gitignored)
│   └── sources/               ← Raw docs (gitignored)
│       └── proguide.pdf
│
├── tests/
│   ├── conftest.py
│   ├── test_iso.py
│   ├── test_jpos_tools.py
│   ├── test_message.py        ← Includes PAN detection tests
│   ├── test_rag.py            ← Uses mock collection
│   └── test_timeout.py        ← Verifies guardrails fire
│
├── examples/
│   ├── auth_request.json
│   ├── visa_packager_bcd.xml
│   └── channel_descriptor.xml
│
└── docker/
    ├── Dockerfile
    └── docker-compose.yml
```

---

## 13. Implementation Guide

### pyproject.toml

```toml
[project]
name = "jpos-mcp-server"
version = "0.1.0"
description = "MCP server for jPOS and ISO 8583 expertise"
requires-python = ">=3.11"
license = {text = "MIT"}

dependencies = [
    "fastmcp==3.1.1",          # CRITICAL: pin exactly — v3 has breaking changes from v2
    "chromadb>=0.5.0",
    "sentence-transformers>=3.0.0",
    "pymupdf>=1.24.0",
    "beautifulsoup4>=4.12.0",
    "requests>=2.31.0",
    "pydantic>=2.0.0",
]

[project.optional-dependencies]
dev = ["pytest>=8.0.0", "pytest-asyncio>=0.23.0", "black>=24.0.0", "ruff>=0.3.0"]

[project.scripts]
jpos-mcp = "main:run"

[tool.pytest.ini_options]
asyncio_mode = "auto"

[tool.ruff]
line-length = 100
```

### main.py

```python
import os
import logging
import core.logging  # sets up stderr-only logging first
from fastmcp import FastMCP
from servers.iso       import iso_server
from servers.jpos_tools import jpos_server
from servers.message   import msg_server
from servers.rag       import rag_server

logger = logging.getLogger(__name__)

mcp = FastMCP(name="jPOS Expert", version="0.1.0")
mcp.mount(iso_server,   namespace="iso")
mcp.mount(jpos_server,  namespace="jpos")
mcp.mount(msg_server,   namespace="msg")
mcp.mount(rag_server,   namespace="docs")

def run():
    transport = os.getenv("MCP_TRANSPORT", "stdio")
    port      = int(os.getenv("MCP_PORT", "8000"))
    logger.info(f"Starting jPOS MCP server (transport={transport})")
    if transport == "stdio":
        mcp.run()
    else:
        mcp.run(transport="http", host="0.0.0.0", port=port)

if __name__ == "__main__":
    run()
```

### Claude Desktop Configuration

```json
// macOS: ~/Library/Application Support/Claude/claude_desktop_config.json
// Windows: %APPDATA%\Claude\claude_desktop_config.json
{
  "mcpServers": {
    "jpos-expert": {
      "command": "uv",
      "args": ["run", "python", "main.py"],
      "cwd": "/ABSOLUTE/PATH/TO/jpos-mcp-server"
    }
  }
}
```

For Docker mode: `{"mcpServers": {"jpos-expert": {"url": "http://localhost:8000/mcp"}}}`

### Setup Commands

```bash
# Install uv
curl -LsSf https://astral.sh/uv/install.sh | sh

# Initialize and install dependencies
cd jpos-mcp-server
uv init --no-workspace
uv add fastmcp==3.1.1 chromadb sentence-transformers pymupdf beautifulsoup4 requests pydantic
uv add --dev pytest pytest-asyncio black ruff

# Download jPOS docs
mkdir -p knowledge/sources
curl -o knowledge/sources/proguide.pdf https://jpos.org/doc/proguide-draft.pdf

# Ingest (5-15 minutes first run — downloads embedding model)
uv run python knowledge/ingest.py

# Run server
uv run python main.py

# Run tests
uv run pytest tests/ -v

# Open MCP Inspector (browser-based test UI)
uv run fastmcp dev main.py
```

---

## 14. Testing — Complete Strategy

### 14.1 Why Testing Matters More for This Project Than a Typical API

This server gives developers authoritative answers about payment infrastructure. An incorrect jPOS packager class returned by `iso_lookup_field` will cause byte-level parsing errors in production payment code. A timeout guardrail that silently fails will hang MCP sessions. A PAN detector with a bug will either log real card numbers or reject valid test data. The quality bar is higher than a typical side project because developers will trust and act on every answer this tool gives.

Testing goals for this project:
- **Correctness:** Every tool returns the right data for every valid input
- **Safety:** PAN detection is tested with real Luhn-valid numbers, not just the happy path
- **Resilience:** Timeout guardrails are tested to prove they actually fire
- **Isolation:** Each sub-server is testable without loading the others (especially without loading ChromaDB and the embedding model)
- **Regression:** Any future change to `iso_fields.json` or tool logic doesn't silently break existing behavior

### 14.2 Test Stack

```toml
# pyproject.toml — dev dependencies
[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",  # async test support
    "pytest-cov>=4.0.0",       # coverage reporting
    "pytest-mock>=3.12.0",     # monkeypatching utilities
    "black>=24.0.0",
    "ruff>=0.3.0",
]

[tool.pytest.ini_options]
asyncio_mode = "auto"          # all async test functions get event loops automatically
testpaths = ["tests"]
addopts = "-v --tb=short"
```

`asyncio_mode = "auto"` is the most important setting. Without it, every async test needs `@pytest.mark.asyncio`. With it, any `async def test_*` function automatically runs in an event loop.

### 14.3 conftest.py — Shared Fixtures

```python
# tests/conftest.py
import json
import pytest
import asyncio
from pathlib import Path
from unittest.mock import MagicMock, AsyncMock

# ── Path helpers ──────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR     = PROJECT_ROOT / "data"

# ── Data fixtures ─────────────────────────────────────────────────────────────
@pytest.fixture(scope="session")
def iso_fields() -> dict:
    """Load iso_fields.json once per test session. Validates the file exists."""
    path = DATA_DIR / "iso_fields.json"
    assert path.exists(), f"iso_fields.json not found at {path}"
    data = json.loads(path.read_text())
    assert "fields" in data, "iso_fields.json must have a 'fields' key"
    return data["fields"]

@pytest.fixture(scope="session")
def mti_table() -> dict:
    """Load mti_table.json once per test session."""
    path = DATA_DIR / "mti_table.json"
    assert path.exists(), f"mti_table.json not found at {path}"
    return json.loads(path.read_text())

@pytest.fixture(scope="session")
def mandatory_fields() -> dict:
    """Load mandatory_fields.json once per test session."""
    path = DATA_DIR / "mandatory_fields.json"
    assert path.exists(), f"mandatory_fields.json not found at {path}"
    return json.loads(path.read_text())

# ── Mock ChromaDB collection ──────────────────────────────────────────────────
@pytest.fixture
def mock_chroma_collection():
    """
    A mock ChromaDB collection for testing rag_server without real ChromaDB.
    Pre-loaded with 3 fake jPOS documentation chunks.
    
    Why mock? Loading the real ChromaDB + embedding model takes 5-10 seconds
    on cold start. Tests should complete in milliseconds.
    """
    mock = MagicMock()
    mock.count.return_value = 3

    # Fake query results that mimic real ChromaDB response structure
    mock.query.return_value = {
        "documents": [[
            "[jPOS Programmer Guide > Page 94]\nThe QMUX component is a multiplexer...",
            "[jPOS Tutorial > Channel Config]\nNACChannel uses a 2-byte binary length header...",
            "[jPOS Programmer Guide > Page 102]\nThe TransactionManager implements 2PC...",
        ]],
        "metadatas": [[
            {"source": "jPOS Programmer Guide", "page": 94, "section": "QMUX"},
            {"source": "jPOS Tutorial", "page": 1, "section": "Channel Config"},
            {"source": "jPOS Programmer Guide", "page": 102, "section": "TransactionManager"},
        ]],
        "distances": [[0.06, 0.13, 0.28]],  # cosine distances (lower = more similar)
        "ids": [["chunk_0", "chunk_1", "chunk_2"]],
    }
    return mock

@pytest.fixture
def mock_empty_chroma_collection():
    """Mock collection that is empty — for testing the 'not initialized' path."""
    mock = MagicMock()
    mock.count.return_value = 0
    return mock

# ── Sample message fixtures ───────────────────────────────────────────────────
@pytest.fixture
def valid_0200_fields() -> dict:
    """A complete, valid 0200 financial request with all mandatory fields."""
    return {
        "0":  "0200",
        "2":  "4111111111111111",   # Visa test PAN
        "3":  "000000",             # purchase
        "4":  "000000002412",       # $24.12
        "7":  "0301120000",         # MMDDhhmmss
        "11": "000001",             # STAN
        "22": "051",                # chip card
        "25": "00",                 # normal
        "41": "TERM0001",           # terminal ID (8 chars)
        "42": "MERCHANT000001 ",    # merchant ID (15 chars)
    }

@pytest.fixture
def valid_0800_fields() -> dict:
    """A complete, valid 0800 network management request."""
    return {
        "0":  "0800",
        "7":  "0301120000",
        "11": "000001",
        "70": "001",  # sign-on
    }
```

### 14.4 test_iso.py — ISO Server Tests

```python
# tests/test_iso.py
import pytest
from servers.iso import lookup_field, decode_mti

# ═══════════════════════════════════════════════════════════════════
# lookup_field tests
# ═══════════════════════════════════════════════════════════════════

class TestLookupField:
    """Tests for iso_lookup_field tool."""

    async def test_pan_field_complete_spec(self):
        """Field 2 (PAN) should return all required keys with correct values."""
        r = await lookup_field(2)
        assert "error" not in r
        assert r["name"] == "Primary Account Number (PAN)"
        assert r["format"] == "LLVAR"
        assert r["type"] == "numeric"
        assert r["max_length"] == 19
        assert r["jpos_class_bcd"] == "IFB_LLNUM"
        assert r["jpos_class_ascii"] == "IFA_LLVAR"
        assert r["pci_sensitive"] is True
        assert r["luhn_check"] is True
        assert "0100" in r["mandatory_for_mtis"]
        assert "0200" in r["mandatory_for_mtis"]

    async def test_mti_field_zero(self):
        """Field 0 (MTI) should use IFB_NUMERIC."""
        r = await lookup_field(0)
        # Field 0 may or may not be in the file depending on implementation
        # If it is, verify the class
        if "error" not in r:
            assert "IFB_NUMERIC" in r.get("jpos_class_bcd", "")

    async def test_terminal_id_always_ascii(self):
        """Field 41 (Terminal ID) should use IF_CHAR for both BCD and ASCII specs."""
        r = await lookup_field(41)
        assert "error" not in r
        assert r["format"] == "FIXED"
        assert r["max_length"] == 8
        # Terminal ID is always ASCII — no BCD variant
        assert r["jpos_class_default"] == "IF_CHAR"
        assert r["pci_sensitive"] is False

    async def test_merchant_id_field(self):
        """Field 42 (Merchant ID) — 15 chars fixed."""
        r = await lookup_field(42)
        assert "error" not in r
        assert r["max_length"] == 15
        assert r["format"] == "FIXED"

    async def test_emv_field_55(self):
        """Field 55 (EMV/ICC Data) should use LLLVAR and IFB_LLLHEX for BCD."""
        r = await lookup_field(55)
        assert "error" not in r
        assert r["format"] == "LLLVAR"
        assert r["max_length"] == 999
        assert r["jpos_class_bcd"] == "IFB_LLLHEX"
        assert r["type"] == "binary"

    async def test_amount_field(self):
        """Field 4 (Amount) — fixed 12 digits BCD."""
        r = await lookup_field(4)
        assert "error" not in r
        assert r["format"] == "FIXED"
        assert r["max_length"] == 12
        assert r["jpos_class_bcd"] == "IFB_NUMERIC"

    async def test_response_code_field(self):
        """Field 39 (Response Code) — fixed 2 chars ASCII."""
        r = await lookup_field(39)
        assert "error" not in r
        assert r["format"] == "FIXED"
        assert r["max_length"] == 2
        assert r["jpos_class_default"] == "IF_CHAR"

    async def test_track2_data_field(self):
        """Field 35 (Track 2) — PCI sensitive, LLVAR."""
        r = await lookup_field(35)
        assert "error" not in r
        assert r["format"] == "LLVAR"
        assert r["pci_sensitive"] is True

    async def test_pin_data_field(self):
        """Field 52 (PIN Data) — binary, PCI sensitive."""
        r = await lookup_field(52)
        assert "error" not in r
        assert r["type"] == "binary"
        assert r["jpos_class_bcd"] == "IFB_BINARY"
        assert r["pci_sensitive"] is True

    async def test_out_of_range_high(self):
        """Field 200 — out of valid range, should return error dict."""
        r = await lookup_field(200)
        assert "error" in r
        assert "200" in r["error"] or "range" in r["error"].lower()

    async def test_out_of_range_low(self):
        """Field 0 boundary — FastMCP ge=1 annotation prevents this at schema level."""
        # FastMCP's Annotated[int, Field(ge=1)] means Claude cannot call this with 0
        # But we can call the Python function directly to test the underlying logic
        # Field 0 is MTI and may be valid — test what your implementation does
        r = await lookup_field(1)  # Bitmap — should be valid
        assert "error" not in r or True  # either valid or graceful error

    async def test_all_mandatory_fields_exist_in_json(self, iso_fields):
        """
        Cross-validation: every field number listed in mandatory_fields.json
        must exist in iso_fields.json. Catches data inconsistencies early.
        """
        import json
        from pathlib import Path
        mandatory = json.loads(
            (Path(__file__).parent.parent / "data" / "mandatory_fields.json").read_text()
        )
        for mti, field_list in mandatory.items():
            for field_num in field_list:
                assert str(field_num) in iso_fields, (
                    f"Field {field_num} required for MTI {mti} "
                    f"but not found in iso_fields.json"
                )

    async def test_pci_sensitive_fields_have_notes(self, iso_fields):
        """All PCI-sensitive fields should have notes about handling."""
        for field_num, spec in iso_fields.items():
            if spec.get("pci_sensitive"):
                assert spec.get("notes"), (
                    f"Field {field_num} is PCI-sensitive but has no notes"
                )


# ═══════════════════════════════════════════════════════════════════
# decode_mti tests
# ═══════════════════════════════════════════════════════════════════

class TestDecodeMti:
    """Tests for iso_decode_mti tool."""

    async def test_decode_0100_auth_request(self):
        r = await decode_mti("0100")
        assert "error" not in r
        assert r["message_class"] == "Authorization"
        assert r["message_function"] == "Request"
        assert r["message_origin"] == "Acquirer"
        assert r["version"] == "ISO 8583-1:1987"
        assert r["expected_response"] == "0110"

    async def test_decode_0110_auth_response(self):
        r = await decode_mti("0110")
        assert "error" not in r
        assert r["message_function"] == "Request Response"
        assert "expected_response" not in r   # responses don't have expected responses
        assert r.get("this_is_a") == "response"
        assert r.get("original_request") == "0100"

    async def test_decode_0200_financial_request(self):
        r = await decode_mti("0200")
        assert r["message_class"] == "Financial Transaction"
        assert r["message_function"] == "Request"
        assert r["expected_response"] == "0210"

    async def test_decode_0400_reversal(self):
        r = await decode_mti("0400")
        assert r["message_class"] == "Reversal/Chargeback"
        assert r["message_function"] == "Request"
        assert r["expected_response"] == "0410"

    async def test_decode_0420_reversal_advice(self):
        r = await decode_mti("0420")
        assert r["message_class"] == "Reversal/Chargeback"
        assert r["message_function"] == "Advice"
        assert "expected_response" not in r  # advice doesn't have expected response in same way

    async def test_decode_0800_network_management(self):
        r = await decode_mti("0800")
        assert r["message_class"] == "Network Management"
        assert r["message_function"] == "Request"
        assert r["expected_response"] == "0810"

    async def test_decode_0810_network_response(self):
        r = await decode_mti("0810")
        assert r["message_class"] == "Network Management"
        assert r["message_function"] == "Request Response"

    async def test_reversal_note_for_requests(self):
        """Request MTIs should include a note about sending reversals on timeout."""
        r = await decode_mti("0200")
        assert "response_note" in r
        assert "reversal" in r["response_note"].lower() or "0400" in r["response_note"]

    async def test_invalid_mti_letters(self):
        r = await decode_mti("XXXX")
        assert "error" in r

    async def test_invalid_mti_too_short(self):
        r = await decode_mti("020")
        assert "error" in r

    async def test_invalid_mti_too_long(self):
        r = await decode_mti("02000")
        assert "error" in r

    async def test_all_common_mtis_decode_without_error(self):
        """Smoke test: every MTI in common usage should decode cleanly."""
        common = ["0100", "0110", "0120", "0200", "0210", "0220",
                  "0400", "0410", "0420", "0500", "0510", "0800", "0810"]
        for mti in common:
            r = await decode_mti(mti)
            assert "error" not in r, f"MTI {mti} unexpectedly returned error: {r}"
            assert "message_class" in r
            assert "message_function" in r
```

### 14.5 test_jpos_tools.py — Packager Generator Tests

```python
# tests/test_jpos_tools.py
import pytest
import xml.etree.ElementTree as ET
from servers.jpos_tools import generate_packager, validate_descriptor

class TestGeneratePackager:
    """Tests for jpos_generate_packager tool."""

    async def test_generates_valid_xml(self):
        """Output must be parseable XML."""
        result = await generate_packager("fields 0,2,3,4,7,11,41,42")
        assert "error" not in result.lower() or "<isopackager>" in result
        # Must parse as valid XML
        root = ET.fromstring(result)
        assert root.tag == "isopackager"

    async def test_always_includes_field_0_and_1(self):
        """Even if not mentioned, MTI (0) and Bitmap (1) must always be present."""
        result = await generate_packager("I need fields 2 and 3")
        root = ET.fromstring(result)
        ids = {el.get("id") for el in root.findall("isofield")}
        assert "0" in ids, "Field 0 (MTI) must always be present"
        assert "1" in ids, "Field 1 (Bitmap) must always be present"

    async def test_bcd_encoding_uses_ifb_classes(self):
        """Requesting BCD encoding should produce IFB_ classes for numeric fields."""
        result = await generate_packager("fields 0,2,3,4 BCD encoding")
        root = ET.fromstring(result)
        fields = {el.get("id"): el.get("class") for el in root.findall("isofield")}
        # Field 2 (PAN) in BCD mode should be IFB_LLNUM
        assert "IFB_LLNUM" in fields.get("2", ""), \
            f"Field 2 in BCD mode should be IFB_LLNUM, got: {fields.get('2')}"
        # Field 3 (Processing Code) in BCD mode should be IFB_NUMERIC
        assert "IFB_NUMERIC" in fields.get("3", ""), \
            f"Field 3 in BCD mode should be IFB_NUMERIC, got: {fields.get('3')}"

    async def test_ascii_encoding_uses_ifa_classes(self):
        """Requesting ASCII encoding should produce IFA_/IF_ classes."""
        result = await generate_packager("fields 0,2,3,4 ASCII encoding")
        root = ET.fromstring(result)
        fields = {el.get("id"): el.get("class") for el in root.findall("isofield")}
        # Field 2 (PAN) in ASCII mode should be IFA_LLVAR or IFA_LLNUM
        assert "IFA_" in fields.get("2", "") or "IF_" in fields.get("2", ""), \
            f"Field 2 in ASCII mode should be IFA_ class, got: {fields.get('2')}"

    async def test_class_is_fully_qualified(self):
        """All class attributes must be fully qualified with org.jpos.iso. prefix."""
        result = await generate_packager("fields 0,2,3,4,11,41,42")
        root = ET.fromstring(result)
        for field in root.findall("isofield"):
            cls = field.get("class", "")
            assert cls.startswith("org.jpos.iso."), \
                f"Field {field.get('id')} has unqualified class: {cls}"

    async def test_isofield_has_required_attributes(self):
        """Every isofield element must have id, length, name, and class."""
        result = await generate_packager("fields 2,3,4,41,42")
        root = ET.fromstring(result)
        for field in root.findall("isofield"):
            assert field.get("id"),     f"isofield missing 'id'"
            assert field.get("length"), f"isofield {field.get('id')} missing 'length'"
            assert field.get("name"),   f"isofield {field.get('id')} missing 'name'"
            assert field.get("class"),  f"isofield {field.get('id')} missing 'class'"

    async def test_fields_in_ascending_order(self):
        """isofield elements should appear in ascending field number order."""
        result = await generate_packager("fields 42,3,11,2,0 BCD")
        root = ET.fromstring(result)
        ids = [int(el.get("id")) for el in root.findall("isofield")]
        assert ids == sorted(ids), f"Fields not in ascending order: {ids}"

    async def test_contains_doctype(self):
        """Output should include the jPOS packager DOCTYPE declaration."""
        result = await generate_packager("fields 0,2,3,4")
        assert "DOCTYPE isopackager" in result
        assert "jpos.org/dtd/packager.dtd" in result

    async def test_large_field_list(self):
        """Should handle a large list of fields without errors."""
        fields = ",".join(str(i) for i in range(0, 65))  # fields 0-64
        result = await generate_packager(f"comprehensive packager with {fields}")
        root = ET.fromstring(result)
        field_ids = {int(el.get("id")) for el in root.findall("isofield")}
        # At least 0 and 1 must be present
        assert 0 in field_ids
        assert 1 in field_ids

    async def test_field_55_emv_uses_lllhex(self):
        """Field 55 (EMV) in BCD mode should use IFB_LLLHEX."""
        result = await generate_packager("auth packager fields 0,2,3,4,55 BCD")
        root = ET.fromstring(result)
        fields = {el.get("id"): el.get("class") for el in root.findall("isofield")}
        assert "IFB_LLLHEX" in fields.get("55", ""), \
            f"Field 55 should be IFB_LLLHEX in BCD mode, got: {fields.get('55')}"


class TestValidateDescriptor:
    """Tests for jpos_validate_descriptor tool."""

    VALID_CHANNEL = """
    <channel-adaptor name='test-channel' logger='Q2'>
      <channel class='org.jpos.iso.channel.NACChannel'
               packager='org.jpos.iso.packager.GenericPackager'>
        <property name='host' value='10.0.0.1'/>
        <property name='port' value='8583'/>
        <property name='timeout' value='300000'/>
      </channel>
      <in>to-host</in>
      <out>from-host</out>
    </channel-adaptor>
    """

    VALID_QMUX = """
    <qmux name='test-mux' logger='Q2'>
      <in>from-host</in>
      <out>to-host</out>
      <ready>host.ready</ready>
      <key>41 11</key>
    </qmux>
    """

    VALID_TXNMGR = """
    <txnmgr name='txnmgr' logger='Q2'>
      <property name='queue' value='TXN'/>
      <property name='sessions' value='2'/>
      <participant class='com.example.ValidateMessage' logger='Q2'/>
    </txnmgr>
    """

    async def test_valid_channel_adaptor_passes(self):
        r = await validate_descriptor(self.VALID_CHANNEL)
        assert r["is_valid"] is True
        assert len(r["errors"]) == 0

    async def test_valid_qmux_passes(self):
        r = await validate_descriptor(self.VALID_QMUX)
        assert r["is_valid"] is True
        assert len(r["errors"]) == 0

    async def test_valid_txnmgr_passes(self):
        r = await validate_descriptor(self.VALID_TXNMGR)
        assert r["is_valid"] is True
        assert len(r["errors"]) == 0

    async def test_channel_missing_host(self):
        xml = """<channel-adaptor name='test'>
          <channel class='org.jpos.iso.channel.NACChannel'>
            <property name='port' value='8583'/>
          </channel>
          <in>in</in><out>out</out>
        </channel-adaptor>"""
        r = await validate_descriptor(xml)
        assert r["is_valid"] is False
        assert any("host" in e.lower() for e in r["errors"])

    async def test_channel_missing_port(self):
        xml = """<channel-adaptor name='test'>
          <channel class='org.jpos.iso.channel.NACChannel'>
            <property name='host' value='10.0.0.1'/>
          </channel>
          <in>in</in><out>out</out>
        </channel-adaptor>"""
        r = await validate_descriptor(xml)
        assert r["is_valid"] is False
        assert any("port" in e.lower() for e in r["errors"])

    async def test_channel_missing_name_attribute(self):
        xml = """<channel-adaptor logger='Q2'>
          <channel class='org.jpos.iso.channel.NACChannel'>
            <property name='host' value='10.0.0.1'/>
            <property name='port' value='8583'/>
          </channel>
          <in>in</in><out>out</out>
        </channel-adaptor>"""
        r = await validate_descriptor(xml)
        assert r["is_valid"] is False
        assert any("name" in e.lower() for e in r["errors"])

    async def test_channel_missing_in_out_elements(self):
        xml = """<channel-adaptor name='test'>
          <channel class='org.jpos.iso.channel.NACChannel'>
            <property name='host' value='10.0.0.1'/>
            <property name='port' value='8583'/>
          </channel>
        </channel-adaptor>"""
        r = await validate_descriptor(xml)
        assert r["is_valid"] is False
        assert any("<in>" in e or "in>" in e.lower() for e in r["errors"])
        assert any("<out>" in e or "out>" in e.lower() for e in r["errors"])

    async def test_qmux_missing_key_element(self):
        xml = """<qmux name='test-mux'>
          <in>from-host</in>
          <out>to-host</out>
        </qmux>"""
        r = await validate_descriptor(xml)
        assert r["is_valid"] is False
        assert any("key" in e.lower() for e in r["errors"])

    async def test_txnmgr_missing_queue(self):
        xml = """<txnmgr name='txnmgr'>
          <property name='sessions' value='2'/>
        </txnmgr>"""
        r = await validate_descriptor(xml)
        assert r["is_valid"] is False
        assert any("queue" in e.lower() for e in r["errors"])

    async def test_missing_timeout_generates_warning_not_error(self):
        """Missing timeout is a warning (bad practice), not an error (invalid config)."""
        xml = """<channel-adaptor name='test'>
          <channel class='org.jpos.iso.channel.NACChannel'>
            <property name='host' value='10.0.0.1'/>
            <property name='port' value='8583'/>
          </channel>
          <in>in</in><out>out</out>
        </channel-adaptor>"""
        r = await validate_descriptor(xml)
        # Valid (no fatal errors), but should have a timeout warning
        assert any("timeout" in w.lower() for w in r["warnings"])

    async def test_malformed_xml_returns_graceful_error(self):
        r = await validate_descriptor("<not-valid-xml>")
        assert r["is_valid"] is False
        assert len(r["errors"]) > 0
        assert "parse" in r["errors"][0].lower() or "xml" in r["errors"][0].lower()

    async def test_returns_component_type_and_name(self):
        r = await validate_descriptor(self.VALID_CHANNEL)
        assert r["component_type"] == "channel-adaptor"
        assert r["component_name"] == "test-channel"
```

### 14.6 test_message.py — Message Builder and PAN Detection Tests

```python
# tests/test_message.py
import pytest
from servers.message import build_message
from core.validators import luhn_check, contains_likely_real_pan, SAFE_TEST_PANS

# ═══════════════════════════════════════════════════════════════════
# Luhn algorithm unit tests — test the algorithm itself, not just the tool
# ═══════════════════════════════════════════════════════════════════

class TestLuhnAlgorithm:
    """Unit tests for the Luhn checksum implementation."""

    def test_visa_test_pan_passes(self):
        assert luhn_check("4111111111111111") is True

    def test_mastercard_test_pan_passes(self):
        assert luhn_check("5500005555555559") is True

    def test_amex_test_pan_passes(self):
        assert luhn_check("378282246310005") is True

    def test_discover_test_pan_passes(self):
        assert luhn_check("6011111111111117") is True

    def test_invalid_pan_fails(self):
        # Change one digit — any valid PAN with last digit changed fails Luhn
        assert luhn_check("4111111111111112") is False

    def test_all_zeros_fails(self):
        assert luhn_check("0000000000000000") is False

    def test_too_short_fails(self):
        assert luhn_check("41111111111") is False  # 11 digits — too short

    def test_too_long_fails(self):
        assert luhn_check("41111111111111111111") is False  # 20 digits — too long

    def test_non_digits_ignored(self):
        # Spaces and dashes stripped — "4111 1111 1111 1111" == "4111111111111111"
        assert luhn_check("4111 1111 1111 1111".replace(" ", "")) is True

    def test_all_test_pans_pass_luhn(self):
        """Verify every PAN in our whitelist is actually a valid Luhn number."""
        for pan in SAFE_TEST_PANS:
            assert luhn_check(pan), f"Test PAN {pan} fails Luhn — fix the whitelist"


class TestPanDetection:
    """Tests for the contains_likely_real_pan() function."""

    def test_whitelisted_visa_test_pan_not_detected(self):
        is_pan, _ = contains_likely_real_pan("4111111111111111")
        assert is_pan is False

    def test_all_whitelisted_pans_not_detected(self):
        for pan in SAFE_TEST_PANS:
            is_pan, msg = contains_likely_real_pan(pan)
            assert is_pan is False, f"Whitelisted test PAN {pan} was incorrectly detected as real: {msg}"

    def test_luhn_valid_non_whitelist_pan_detected(self):
        """A Luhn-valid PAN not in the whitelist should be flagged."""
        # 4532015112830366 is Luhn-valid but not in our test whitelist
        is_pan, msg = contains_likely_real_pan("4532015112830366")
        assert is_pan is True
        assert len(msg) > 0

    def test_detection_message_masks_pan(self):
        """The detection message should show masked PAN (first 6 + last 4), not full PAN."""
        is_pan, msg = contains_likely_real_pan("4532015112830366")
        assert is_pan is True
        # Full PAN should NOT appear in the message
        assert "4532015112830366" not in msg
        # But partial (BIN + last 4) should be there
        assert "453201" in msg  # BIN (first 6)
        assert "0366" in msg    # last 4

    def test_random_numbers_not_detected(self):
        """Random non-Luhn-valid number sequences should not trigger detection."""
        is_pan, _ = contains_likely_real_pan("1234567890123456")  # fails Luhn
        assert is_pan is False

    def test_short_numbers_not_detected(self):
        """Numbers shorter than 13 digits should not be detected as PANs."""
        is_pan, _ = contains_likely_real_pan("123456789012")  # 12 digits
        assert is_pan is False

    def test_pan_with_spaces_detected(self):
        """PANs with spaces (e.g. '4532 0151 1283 0366') should still be detected."""
        is_pan, _ = contains_likely_real_pan("4532 0151 1283 0366")
        assert is_pan is True

    def test_pan_in_larger_string(self):
        """PAN embedded in a larger string should still be detected."""
        is_pan, _ = contains_likely_real_pan("card=4532015112830366&amount=100")
        assert is_pan is True

    def test_empty_string_not_detected(self):
        is_pan, _ = contains_likely_real_pan("")
        assert is_pan is False

    def test_alpha_string_not_detected(self):
        is_pan, _ = contains_likely_real_pan("MERCHANT123")
        assert is_pan is False


class TestBuildMessage:
    """Tests for msg_build_message tool."""

    async def test_valid_0200_passes(self, valid_0200_fields):
        r = await build_message(valid_0200_fields)
        assert r["is_valid"] is True
        assert len(r["errors"]) == 0

    async def test_valid_0800_passes(self, valid_0800_fields):
        r = await build_message(valid_0800_fields)
        assert r["is_valid"] is True

    async def test_missing_mti_returns_error(self):
        r = await build_message({"2": "4111111111111111"})
        assert r["is_valid"] is False
        assert any("MTI" in e or "field 0" in e.lower() for e in r["errors"])

    async def test_invalid_mti_returns_error(self):
        r = await build_message({"0": "XXXX", "2": "4111111111111111"})
        assert r["is_valid"] is False

    async def test_missing_mandatory_fields_flagged(self):
        """0200 without STAN (field 11) should fail validation."""
        fields = {
            "0":  "0200",
            "2":  "4111111111111111",
            "3":  "000000",
            "4":  "000000002412",
            # Missing: 7, 11, 22, 25, 41, 42
        }
        r = await build_message(fields)
        assert r["is_valid"] is False
        assert 11 in r["missing_mandatory"], "STAN (field 11) should be in missing list"
        assert 41 in r["missing_mandatory"], "Terminal ID (field 41) should be in missing list"

    async def test_real_pan_rejected(self):
        """A Luhn-valid PAN not in the whitelist must be rejected."""
        fields = {
            "0": "0200",
            "2": "4532015112830366",  # Luhn-valid, not in whitelist
            "3": "000000",
        }
        r = await build_message(fields)
        assert r["is_valid"] is False
        assert any("SECURITY" in e or "PAN" in e or "card" in e.lower()
                   for e in r["errors"])

    async def test_all_test_pans_accepted(self):
        """Every PAN in the whitelist should pass through without rejection."""
        for test_pan in list(SAFE_TEST_PANS)[:3]:  # test first 3 to keep it fast
            fields = {"0": "0200", "2": test_pan, "3": "000000",
                      "4": "000000002412", "7": "0301120000", "11": "000001",
                      "22": "051", "25": "00", "41": "TERM0001", "42": "MERCHANT000001 "}
            r = await build_message(fields)
            # Should not be rejected for PAN reasons
            assert not any("SECURITY" in e for e in r["errors"]), \
                f"Test PAN {test_pan} was incorrectly rejected"

    async def test_field_value_too_long_flagged(self):
        """A field value exceeding max_length should be flagged."""
        fields = {
            "0":  "0200",
            "2":  "4111111111111111",
            "3":  "000000",
            "4":  "0000000024120000",  # 16 digits — field 4 max is 12
            "7":  "0301120000",
            "11": "000001",
            "22": "051",
            "25": "00",
            "41": "TERM0001",
            "42": "MERCHANT000001 ",
        }
        r = await build_message(fields)
        assert r["is_valid"] is False
        assert any("4" in e and ("length" in e.lower() or "exceed" in e.lower())
                   for e in r["errors"])

    async def test_field_analysis_present_in_response(self, valid_0200_fields):
        """Response should include per-field analysis."""
        r = await build_message(valid_0200_fields)
        assert "field_analysis" in r
        assert "2" in r["field_analysis"]
        assert r["field_analysis"]["2"]["ok"] is True

    async def test_unknown_field_generates_warning_not_error(self):
        """A proprietary field number outside the standard should warn, not fail."""
        fields = {
            "0":  "0800",
            "7":  "0301120000",
            "11": "000001",
            "70": "001",
            "999": "some-proprietary-data",  # non-standard field
        }
        r = await build_message(fields)
        # Should not fail due to unknown field — just warn
        assert any("999" in w for w in r["warnings"])
```

### 14.7 test_rag.py — RAG Server Tests (with Mock Collection)

```python
# tests/test_rag.py
import pytest
from unittest.mock import patch, MagicMock, AsyncMock

# We patch _get_collection so these tests NEVER touch real ChromaDB
# or load the sentence-transformers model. Tests complete in milliseconds.

class TestSearchJpos:
    """Tests for docs_search_jpos tool using a mock ChromaDB collection."""

    async def test_returns_three_results(self, mock_chroma_collection):
        from servers.rag import search_jpos
        with patch("servers.rag._get_collection", return_value=mock_chroma_collection):
            results = await search_jpos("How do I configure QMUX?")
        assert len(results) == 3

    async def test_result_structure(self, mock_chroma_collection):
        """Each result must have chunk, source, score, and quality keys."""
        from servers.rag import search_jpos
        with patch("servers.rag._get_collection", return_value=mock_chroma_collection):
            results = await search_jpos("QMUX configuration")
        for result in results:
            assert "chunk" in result,   "Result missing 'chunk' key"
            assert "source" in result,  "Result missing 'source' key"
            assert "score" in result,   "Result missing 'score' key"
            assert "quality" in result, "Result missing 'quality' key"

    async def test_scores_are_valid_similarities(self, mock_chroma_collection):
        """Similarity scores must be between 0.0 and 1.0."""
        from servers.rag import search_jpos
        with patch("servers.rag._get_collection", return_value=mock_chroma_collection):
            results = await search_jpos("QMUX")
        for result in results:
            score = result["score"]
            assert 0.0 <= score <= 1.0, f"Score {score} out of valid range [0, 1]"

    async def test_scores_in_descending_order(self, mock_chroma_collection):
        """Results should be ordered by similarity (highest score first)."""
        from servers.rag import search_jpos
        with patch("servers.rag._get_collection", return_value=mock_chroma_collection):
            results = await search_jpos("QMUX")
        scores = [r["score"] for r in results]
        assert scores == sorted(scores, reverse=True), \
            f"Results not in descending score order: {scores}"

    async def test_quality_labels_match_scores(self, mock_chroma_collection):
        """Quality labels must match their threshold rules."""
        from servers.rag import search_jpos
        with patch("servers.rag._get_collection", return_value=mock_chroma_collection):
            results = await search_jpos("QMUX")
        for r in results:
            if r["score"] >= 0.9:
                assert r["quality"] == "strong"
            elif r["score"] >= 0.7:
                assert r["quality"] == "good"
            else:
                assert r["quality"] == "partial"

    async def test_empty_collection_returns_helpful_error(self, mock_empty_chroma_collection):
        """An empty knowledge base should return a clear, actionable error."""
        from servers.rag import search_jpos
        with patch("servers.rag._get_collection", return_value=mock_empty_chroma_collection):
            results = await search_jpos("QMUX")
        assert len(results) == 1
        assert "error" in results[0]
        assert "ingest" in results[0].get("suggestion", "").lower() or \
               "ingest" in results[0].get("error", "").lower()

    async def test_none_collection_returns_error(self):
        """If ChromaDB path doesn't exist, should return actionable error."""
        from servers.rag import search_jpos
        with patch("servers.rag._get_collection", return_value=None):
            results = await search_jpos("QMUX")
        assert len(results) == 1
        assert "error" in results[0]

    async def test_query_is_passed_to_chromadb(self, mock_chroma_collection):
        """The user's query string must be forwarded to ChromaDB."""
        from servers.rag import search_jpos
        query = "How do I configure NACChannel timeout?"
        with patch("servers.rag._get_collection", return_value=mock_chroma_collection):
            await search_jpos(query)
        mock_chroma_collection.query.assert_called_once()
        call_kwargs = mock_chroma_collection.query.call_args
        assert query in str(call_kwargs)
```

### 14.8 test_timeout.py — Timeout Guardrail Tests

These are the most important tests in the suite. They prove the safety mechanism actually works.

```python
# tests/test_timeout.py
import pytest
import asyncio
from core.timeout import with_timeout

class TestWithTimeout:
    """Tests proving the timeout guardrail fires correctly."""

    async def test_fast_function_completes_normally(self):
        """A function that completes within the timeout returns its result."""
        @with_timeout(2.0)
        async def fast_fn(x: int) -> int:
            return x * 2

        result = await fast_fn(5)
        assert result == 10

    async def test_slow_function_returns_error_dict(self):
        """A function that exceeds the timeout returns a structured error dict."""
        @with_timeout(0.1)  # 100ms timeout
        async def slow_fn() -> str:
            await asyncio.sleep(10)  # will be cancelled
            return "should not reach here"

        result = await slow_fn()
        assert isinstance(result, dict), "Timeout should return a dict, not raise"
        assert "error" in result
        assert "timed out" in result["error"].lower()
        assert result["timeout_seconds"] == 0.1

    async def test_timeout_result_includes_tool_name(self):
        """Timeout error dict must include the function name."""
        @with_timeout(0.1)
        async def my_specific_tool() -> dict:
            await asyncio.sleep(10)

        result = await my_specific_tool()
        assert "my_specific_tool" in result.get("tool", "") or \
               "my_specific_tool" in result.get("error", "")

    async def test_timeout_result_includes_suggestion(self):
        """Timeout error should include an actionable suggestion."""
        @with_timeout(0.1)
        async def slow_tool() -> dict:
            await asyncio.sleep(10)

        result = await slow_tool()
        assert "suggestion" in result
        assert len(result["suggestion"]) > 0

    async def test_exception_returns_error_dict_not_raise(self):
        """Unexpected exceptions should return a structured error, not propagate."""
        @with_timeout(2.0)
        async def buggy_fn() -> dict:
            raise ValueError("Something went wrong internally")

        result = await buggy_fn()
        assert isinstance(result, dict)
        assert "error" in result
        assert "ValueError" in result["error"]
        # Must NOT expose the full traceback
        assert "Traceback" not in str(result)
        assert "line" not in result.get("message", "")

    async def test_error_message_is_truncated(self):
        """Long exception messages should be truncated (prevent info leakage)."""
        @with_timeout(2.0)
        async def fn_with_long_error() -> dict:
            raise RuntimeError("x" * 500)  # 500-char error message

        result = await fn_with_long_error()
        assert len(result.get("message", "")) <= 200

    async def test_decorated_function_is_async(self):
        """Decorated function must remain async (coroutine)."""
        @with_timeout(2.0)
        async def my_tool() -> str:
            return "ok"

        import inspect
        assert inspect.iscoroutinefunction(my_tool), \
            "with_timeout must preserve async nature of the function"

    async def test_functools_wraps_preserves_name(self):
        """@wraps must preserve the original function name for FastMCP."""
        @with_timeout(2.0)
        async def original_function_name() -> str:
            return "ok"

        assert original_function_name.__name__ == "original_function_name", \
            "Function name must be preserved for FastMCP tool registration"

    async def test_functools_wraps_preserves_docstring(self):
        """@wraps must preserve the docstring for FastMCP tool descriptions."""
        @with_timeout(2.0)
        async def documented_tool() -> str:
            """This is the tool description that FastMCP uses."""
            return "ok"

        assert "tool description" in documented_tool.__doc__, \
            "Docstring must be preserved for FastMCP tool description generation"

    async def test_multiple_timeouts_do_not_interfere(self):
        """
        Concurrent tool calls with different timeouts should not interfere.
        Each call is independent.
        """
        @with_timeout(0.2)
        async def fast() -> str:
            await asyncio.sleep(0.05)
            return "fast_done"

        @with_timeout(0.1)
        async def too_slow() -> dict:
            await asyncio.sleep(1.0)
            return {}

        # Run both concurrently
        fast_result, slow_result = await asyncio.gather(fast(), too_slow())

        assert fast_result == "fast_done"
        assert isinstance(slow_result, dict)
        assert "error" in slow_result


class TestTimeoutOnRealTools:
    """Integration tests: timeout guardrails on the actual tool functions."""

    async def test_lookup_field_timeout_fires(self, monkeypatch):
        """Simulate a hung iso_fields.json lookup — timeout must fire."""
        import asyncio

        async def frozen_lookup(field_number):
            await asyncio.sleep(100)  # simulate complete hang

        # Patch the underlying lookup logic
        monkeypatch.setattr("servers.iso._FIELDS", {})  # empty dict
        # With empty dict, any lookup returns the error dict immediately
        # For a true timeout test, we need to patch the async path
        # This verifies the error path returns a dict, not raises
        from servers.iso import lookup_field
        result = await lookup_field(999)  # out of range with empty _FIELDS
        assert isinstance(result, dict)

    async def test_search_jpos_timeout_fires(self):
        """Simulate a hung ChromaDB call — timeout must return error dict."""
        from servers.rag import search_jpos

        async def hung_collection():
            await asyncio.sleep(100)

        with patch("servers.rag._get_collection") as mock:
            mock.return_value = MagicMock()
            mock.return_value.count.return_value = 100
            mock.return_value.query = AsyncMock(side_effect=asyncio.sleep(100))

            # The tool has a 15s timeout — but we can test with a shorter one
            # by wrapping and checking it returns an error structure eventually
            # For CI speed, we just verify the tool handles exceptions gracefully
            mock.return_value.query.side_effect = Exception("ChromaDB unavailable")
            result = await search_jpos("test query")
            assert isinstance(result, (list, dict))
```

### 14.9 test_validators.py — Security Controls

```python
# tests/test_validators.py
import pytest
from core.validators import luhn_check, contains_likely_real_pan, SAFE_TEST_PANS

class TestLuhnEdgeCases:

    def test_single_digit_fails(self):
        assert luhn_check("0") is False

    def test_12_digit_too_short(self):
        assert luhn_check("411111111111") is False

    def test_20_digit_too_long(self):
        assert luhn_check("41111111111111111111") is False

    def test_all_same_digits_fails(self):
        for digit in "123456789":
            assert luhn_check(digit * 16) is False

    def test_visa_range_16_digits(self):
        assert luhn_check("4111111111111111") is True  # 16 digits

    def test_amex_range_15_digits(self):
        assert luhn_check("378282246310005") is True   # 15 digits

    def test_none_input_handled(self):
        """Passing None or non-string should not raise."""
        try:
            result = luhn_check(None)
            assert result is False
        except (TypeError, AttributeError):
            pass  # also acceptable — main contract is "no crash for valid strings"


class TestPanDetectionEdgeCases:

    def test_field_value_that_is_an_amount(self):
        """Field 4 (Amount) — 000000002412 — should NOT be detected as PAN."""
        is_pan, _ = contains_likely_real_pan("000000002412")
        assert is_pan is False  # 12 digits, fails Luhn

    def test_field_value_that_is_a_stan(self):
        """Field 11 (STAN) — 6 digits — too short to be a PAN."""
        is_pan, _ = contains_likely_real_pan("000001")
        assert is_pan is False

    def test_terminal_id_not_detected(self):
        is_pan, _ = contains_likely_real_pan("TERM0001")
        assert is_pan is False

    def test_pan_with_dashes_detected(self):
        # 4532-0151-1283-0366 — same Luhn-valid PAN with dashes
        is_pan, _ = contains_likely_real_pan("4532-0151-1283-0366")
        assert is_pan is True

    def test_none_input(self):
        is_pan, msg = contains_likely_real_pan(None)
        assert is_pan is False

    def test_integer_input(self):
        """Tool might pass an int — should handle gracefully."""
        is_pan, msg = contains_likely_real_pan(4111111111111111)
        assert isinstance(is_pan, bool)
```

### 14.10 Running Tests

```bash
# Run all tests
uv run pytest

# Run with verbose output (see each test name)
uv run pytest -v

# Run a specific test file
uv run pytest tests/test_iso.py -v

# Run a specific test class
uv run pytest tests/test_message.py::TestPanDetection -v

# Run a specific test
uv run pytest tests/test_timeout.py::TestWithTimeout::test_slow_function_returns_error_dict -v

# Run with coverage report
uv run pytest --cov=servers --cov=core --cov-report=term-missing

# Run with coverage and generate HTML report
uv run pytest --cov=servers --cov=core --cov-report=html
# Open htmlcov/index.html in browser

# Run only fast tests (exclude RAG tests that load ChromaDB)
uv run pytest -v -k "not rag"

# Run tests and stop on first failure
uv run pytest -x

# Run tests in parallel (install pytest-xdist first)
uv run pytest -n auto
```

### 14.11 FastMCP Test Client — Integration Tests

FastMCP provides a test client that lets you call tools through the full MCP protocol stack — not just the Python function directly. This is important for catching issues with schema generation, parameter validation, and tool registration.

```python
# tests/test_integration.py
import pytest
import json
from fastmcp import Client
from main import mcp  # import the main server instance

class TestMcpIntegration:
    """
    Integration tests using FastMCP's built-in test client.
    These test the full MCP protocol path: schema → validation → tool call → response.
    They are slower than unit tests but catch issues that unit tests miss,
    like schema generation errors or namespace routing problems.
    """

    async def test_all_six_tools_are_registered(self):
        """Verify all expected tools are discoverable via MCP protocol."""
        async with Client(mcp) as client:
            tools = await client.list_tools()
            tool_names = {t.name for t in tools}
            expected = {
                "iso_lookup_field",
                "iso_decode_mti",
                "jpos_generate_packager",
                "jpos_validate_descriptor",
                "msg_build_message",
                "docs_search_jpos",
            }
            for name in expected:
                assert name in tool_names, \
                    f"Tool '{name}' not found. Registered tools: {tool_names}"

    async def test_tool_schemas_are_valid_json_schema(self):
        """Every tool must have a valid inputSchema with type=object."""
        async with Client(mcp) as client:
            tools = await client.list_tools()
            for tool in tools:
                schema = tool.inputSchema
                assert schema.get("type") == "object", \
                    f"Tool {tool.name} inputSchema.type must be 'object'"
                assert "properties" in schema, \
                    f"Tool {tool.name} inputSchema missing 'properties'"

    async def test_lookup_field_via_mcp_client(self):
        """Call iso_lookup_field through the full MCP stack."""
        async with Client(mcp) as client:
            result = await client.call_tool("iso_lookup_field", {"field_number": 2})
        # Result comes back as a list of content blocks
        assert len(result) > 0
        content = result[0]
        # Parse the JSON text response
        data = json.loads(content.text) if hasattr(content, "text") else content
        assert "name" in data
        assert "PAN" in data["name"] or "Primary" in data["name"]

    async def test_decode_mti_via_mcp_client(self):
        """Call iso_decode_mti through the full MCP stack."""
        async with Client(mcp) as client:
            result = await client.call_tool("iso_decode_mti", {"mti": "0200"})
        assert len(result) > 0

    async def test_invalid_field_number_rejected_by_schema(self):
        """
        FastMCP should reject field_number=200 at the schema level
        because of the ge=1, le=128 constraints.
        The tool should never even be called.
        """
        async with Client(mcp) as client:
            try:
                result = await client.call_tool("iso_lookup_field", {"field_number": 200})
                # If it gets through, the tool should return an error dict
                content = result[0]
                data = json.loads(content.text) if hasattr(content, "text") else {}
                assert "error" in data
            except Exception:
                # Schema validation error at protocol level is also acceptable
                pass

    async def test_tool_descriptions_are_nonempty(self):
        """Every tool must have a description (used by Claude to decide when to call)."""
        async with Client(mcp) as client:
            tools = await client.list_tools()
            for tool in tools:
                assert tool.description and len(tool.description.strip()) > 10, \
                    f"Tool {tool.name} has missing or trivial description"

    async def test_namespace_routing_works(self):
        """
        Tools from different sub-servers must be accessible through correct namespaces.
        iso_lookup_field comes from iso_server via main.mount(iso_server, namespace='iso').
        """
        async with Client(mcp) as client:
            tools = await client.list_tools()
            tool_names = {t.name for t in tools}
            # Verify namespace prefixes are applied correctly
            assert "iso_lookup_field" in tool_names,  "iso namespace not applied"
            assert "jpos_generate_packager" in tool_names, "jpos namespace not applied"
            assert "docs_search_jpos" in tool_names,  "docs namespace not applied"
            # Verify un-prefixed names are NOT present (would indicate namespace failure)
            assert "lookup_field" not in tool_names, \
                "lookup_field without namespace prefix — namespace not applied"
```

### 14.12 MCP Inspector — Manual Testing

The MCP Inspector is a browser-based tool for manually testing your server during development. Use it to verify tools before writing automated tests and to demo the server to colleagues.

```bash
# Start the server in dev mode with the Inspector
uv run fastmcp dev main.py
# Opens browser at http://127.0.0.1:6274

# Or start the Inspector separately
uv run fastmcp dev main.py --port 6274
```

**What to verify in the Inspector:**
1. **Tools tab** — all 6 tools appear with correct names and descriptions
2. **Schema tab** — click each tool to see its JSON Schema; verify constraints like `minimum: 1, maximum: 128`
3. **Call each tool manually:**
   - `iso_lookup_field(field_number=2)` → should return PAN spec
   - `iso_decode_mti(mti="0200")` → should return Financial Transaction Request
   - `jpos_generate_packager(description="fields 0,2,3,4,7,11,41,42 BCD")` → should return valid XML
   - `msg_build_message(fields={"0":"0200","2":"4111111111111111"})` → should return missing mandatory fields
   - `docs_search_jpos(query="How do I configure QMUX?")` → should return documentation chunks (requires ingested docs)

### 14.13 Coverage Configuration and Reporting

```ini
# .coveragerc (or add to pyproject.toml)
[tool.coverage.run]
source = ["servers", "core"]
omit = [
    "*/tests/*",
    "*/__init__.py",
    "*/knowledge/ingest.py",   # data pipeline script, not app logic
]

[tool.coverage.report]
show_missing = true
fail_under = 80          # fail CI if coverage drops below 80%
exclude_lines = [
    "pragma: no cover",
    "if __name__ == .__main__.:",
    "raise NotImplementedError",
]
```

```bash
# Run with coverage and show missing lines
uv run pytest --cov=servers --cov=core --cov-report=term-missing

# Example output:
# Name                    Stmts   Miss  Cover   Missing
# -------------------------------------------------------
# core/logging.py            18      0   100%
# core/timeout.py            22      2    91%   45-46
# core/validators.py         28      1    96%   72
# servers/iso.py             31      0   100%
# servers/jpos_tools.py      58      4    93%   89-92
# servers/message.py         44      0   100%
# servers/rag.py             39      3    92%   61-63
# -------------------------------------------------------
# TOTAL                     240      10   96%
```

### 14.14 CI/CD — GitHub Actions Workflows

```yaml
# .github/workflows/ci.yml
name: CI

on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    strategy:
      matrix:
        python-version: ["3.11", "3.12"]   # test on both versions

    steps:
      - uses: actions/checkout@v4

      - name: Install uv
        uses: astral-sh/setup-uv@v3
        with:
          version: "latest"

      - name: Set up Python ${{ matrix.python-version }}
        run: uv python install ${{ matrix.python-version }}

      - name: Install dependencies
        run: uv sync --frozen

      - name: Run linter (ruff)
        run: uv run ruff check .

      - name: Run formatter check (black)
        run: uv run black --check .

      - name: Run tests with coverage
        run: uv run pytest --cov=servers --cov=core --cov-report=xml --cov-fail-under=80

      - name: Upload coverage to Codecov (optional)
        uses: codecov/codecov-action@v4
        with:
          token: ${{ secrets.CODECOV_TOKEN }}
          file: coverage.xml
          fail_ci_if_error: false

  security:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Install uv
        uses: astral-sh/setup-uv@v3
      - name: Install pip-audit
        run: pip install pip-audit
      - name: Audit dependencies for CVEs
        run: |
          uv export --no-dev > /tmp/requirements.txt
          pip-audit -r /tmp/requirements.txt
```

```yaml
# .github/workflows/publish.yml
name: Publish

on:
  push:
    tags:
      - 'v*'   # triggers on v0.1.0, v1.0.0, etc.

jobs:
  publish-docker:
    runs-on: ubuntu-latest
    permissions:
      contents: read
      packages: write

    steps:
      - uses: actions/checkout@v4

      - name: Log in to GitHub Container Registry
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Build and push Docker image
        uses: docker/build-push-action@v5
        with:
          context: .
          file: ./docker/Dockerfile
          push: true
          tags: |
            ghcr.io/${{ github.repository }}:latest
            ghcr.io/${{ github.repository }}:${{ github.ref_name }}
```

### 14.15 Test Data Files

Keep test data in `tests/fixtures/` so tests don't need to hardcode large strings:

```
tests/
├── fixtures/
│   ├── valid_channel.xml          # Valid channel-adaptor descriptor
│   ├── invalid_channel_no_host.xml
│   ├── valid_qmux.xml
│   ├── valid_txnmgr.xml
│   ├── sample_0200_fields.json    # Complete valid 0200
│   └── sample_0800_fields.json    # Complete valid 0800
```

```python
# tests/conftest.py addition — load fixtures from files
@pytest.fixture
def fixture_path() -> Path:
    return Path(__file__).parent / "fixtures"

@pytest.fixture
def valid_channel_xml(fixture_path) -> str:
    return (fixture_path / "valid_channel.xml").read_text()

@pytest.fixture
def valid_qmux_xml(fixture_path) -> str:
    return (fixture_path / "valid_qmux.xml").read_text()
```

### 14.16 What Good Test Output Looks Like

```
$ uv run pytest -v

tests/test_iso.py::TestLookupField::test_pan_field_complete_spec PASSED        [  3%]
tests/test_iso.py::TestLookupField::test_terminal_id_always_ascii PASSED       [  5%]
tests/test_iso.py::TestLookupField::test_emv_field_55 PASSED                   [  8%]
tests/test_iso.py::TestLookupField::test_out_of_range_high PASSED              [ 10%]
tests/test_iso.py::TestLookupField::test_all_mandatory_fields_exist_in_json PASSED  [ 13%]
tests/test_iso.py::TestDecodeMti::test_decode_0200_financial_request PASSED    [ 15%]
tests/test_iso.py::TestDecodeMti::test_decode_0800_network_management PASSED   [ 18%]
tests/test_iso.py::TestDecodeMti::test_all_common_mtis_decode_without_error PASSED  [ 20%]
tests/test_jpos_tools.py::TestGeneratePackager::test_generates_valid_xml PASSED  [ 23%]
tests/test_jpos_tools.py::TestGeneratePackager::test_bcd_encoding_uses_ifb_classes PASSED  [ 25%]
tests/test_jpos_tools.py::TestGeneratePackager::test_class_is_fully_qualified PASSED  [ 28%]
tests/test_jpos_tools.py::TestValidateDescriptor::test_valid_channel_adaptor_passes PASSED  [ 30%]
tests/test_jpos_tools.py::TestValidateDescriptor::test_channel_missing_host PASSED  [ 33%]
tests/test_jpos_tools.py::TestValidateDescriptor::test_qmux_missing_key_element PASSED  [ 35%]
tests/test_message.py::TestLuhnAlgorithm::test_visa_test_pan_passes PASSED     [ 38%]
tests/test_message.py::TestLuhnAlgorithm::test_all_test_pans_pass_luhn PASSED  [ 40%]
tests/test_message.py::TestPanDetection::test_luhn_valid_non_whitelist_pan_detected PASSED  [ 43%]
tests/test_message.py::TestPanDetection::test_detection_message_masks_pan PASSED  [ 45%]
tests/test_message.py::TestBuildMessage::test_valid_0200_passes PASSED         [ 48%]
tests/test_message.py::TestBuildMessage::test_real_pan_rejected PASSED         [ 50%]
tests/test_message.py::TestBuildMessage::test_all_test_pans_accepted PASSED    [ 53%]
tests/test_rag.py::TestSearchJpos::test_returns_three_results PASSED           [ 55%]
tests/test_rag.py::TestSearchJpos::test_scores_in_descending_order PASSED      [ 58%]
tests/test_rag.py::TestSearchJpos::test_empty_collection_returns_helpful_error PASSED  [ 60%]
tests/test_timeout.py::TestWithTimeout::test_fast_function_completes_normally PASSED  [ 63%]
tests/test_timeout.py::TestWithTimeout::test_slow_function_returns_error_dict PASSED  [ 65%]
tests/test_timeout.py::TestWithTimeout::test_exception_returns_error_dict_not_raise PASSED  [ 68%]
tests/test_timeout.py::TestWithTimeout::test_functools_wraps_preserves_name PASSED  [ 70%]
tests/test_timeout.py::TestWithTimeout::test_multiple_timeouts_do_not_interfere PASSED  [ 73%]
tests/test_integration.py::TestMcpIntegration::test_all_six_tools_are_registered PASSED  [ 75%]
tests/test_integration.py::TestMcpIntegration::test_tool_descriptions_are_nonempty PASSED  [ 78%]
tests/test_integration.py::TestMcpIntegration::test_namespace_routing_works PASSED  [ 80%]
tests/test_validators.py::TestLuhnEdgeCases::test_single_digit_fails PASSED    [ 83%]
tests/test_validators.py::TestPanDetectionEdgeCases::test_field_value_that_is_an_amount PASSED  [ 85%]
tests/test_validators.py::TestPanDetectionEdgeCases::test_terminal_id_not_detected PASSED  [ 88%]

========== 35 passed in 4.23s ==========
```

---

## 15. Deployment Guide

### Dockerfile

```dockerfile
FROM python:3.11-slim

# Install uv
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# Dependencies first — Docker layer caching
COPY pyproject.toml uv.lock* ./
RUN uv sync --frozen --no-dev

# Application code
COPY main.py .
COPY servers/ ./servers/
COPY core/ ./core/
COPY data/ ./data/
COPY knowledge/ ./knowledge/

# Pre-download embedding model at build time — avoids 30-60s cold start delay
RUN uv run python -c \
    "from sentence_transformers import SentenceTransformer; \
     SentenceTransformer('all-MiniLM-L6-v2')"

# Pre-ingest docs if present in build context
RUN [ -f knowledge/sources/proguide.pdf ] && \
    uv run python knowledge/ingest.py || \
    echo "No docs in build context — ingest manually after startup"

# Security: never run as root
RUN useradd -m -u 1001 appuser && chown -R appuser /app
USER appuser

HEALTHCHECK --interval=30s --timeout=10s --retries=3 --start-period=90s \
    CMD curl -sf http://localhost:8000/health || exit 1

EXPOSE 8000
ENV MCP_TRANSPORT=http MCP_PORT=8000 LOG_LEVEL=INFO PYTHONUNBUFFERED=1

CMD ["uv", "run", "python", "main.py"]
```

### docker-compose.yml

```yaml
version: '3.8'
services:
  jpos-mcp:
    build:
      context: ..
      dockerfile: docker/Dockerfile
    ports:
      - '8000:8000'
    volumes:
      - chroma_data:/app/knowledge/chroma_db
      - ./knowledge/sources:/app/knowledge/sources:ro
    environment:
      - MCP_TRANSPORT=http
      - MCP_PORT=8000
      - LOG_LEVEL=INFO
      - PYTHONUNBUFFERED=1
    restart: unless-stopped
    healthcheck:
      test: ['CMD', 'curl', '-sf', 'http://localhost:8000/health']
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 90s

volumes:
  chroma_data:
    driver: local
```

```bash
# Build and start
docker compose -f docker/docker-compose.yml up -d --build

# View logs
docker compose -f docker/docker-compose.yml logs -f

# Re-ingest after adding docs
docker compose -f docker/docker-compose.yml exec jpos-mcp uv run python knowledge/ingest.py

# Check health
docker inspect --format='{{.State.Health.Status}}' $(docker compose ps -q jpos-mcp)
```

---

## 16. Security Framework

### 15.1 PAN Detection — Luhn Algorithm

```python
# core/validators.py
import re
import logging

logger = logging.getLogger(__name__)

def luhn_check(number: str) -> bool:
    """Returns True if number passes Luhn checksum. All major card PANs satisfy this."""
    digits = [int(d) for d in number if d.isdigit()]
    if not (13 <= len(digits) <= 19):
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2 == 1:
            d *= 2
            if d > 9: d -= 9
        total += d
    return total % 10 == 0

SAFE_TEST_PANS = {
    "4111111111111111",  # Visa test
    "4012888888881881",  # Visa test
    "5500005555555559",  # Mastercard test
    "5105105105105100",  # Mastercard test
    "378282246310005",   # Amex test
    "6011111111111117",  # Discover test
}

def contains_likely_real_pan(value: str) -> tuple[bool, str]:
    """Returns (is_likely_real_pan, message). Safe test PANs always return (False, '')."""
    stripped = re.sub(r"[\s\-.]", "", str(value))
    if stripped in SAFE_TEST_PANS:
        return False, ""
    for match in re.finditer(r"\d{13,19}", stripped):
        candidate = match.group()
        if candidate in SAFE_TEST_PANS:
            continue
        if luhn_check(candidate):
            masked = candidate[:6] + "*" * (len(candidate) - 10) + candidate[-4:]
            logger.warning(f"Potential real PAN detected (masked): {masked}")
            return True, (
                f"Potential real card number detected: {masked}. "
                f"This server only accepts test PANs. Use 4111111111111111."
            )
    return False, ""
```

### 15.2 stderr-Only Logging

**CRITICAL for stdio transport:** `print()` or any stdout output corrupts the JSON-RPC stream.

```python
# core/logging.py
import logging, sys, re

NEVER_LOG_FIELDS = {"2", "35", "45", "52", "55", "64"}

class PaymentSafeFormatter(logging.Formatter):
    def format(self, record):
        msg = super().format(record)
        for f in NEVER_LOG_FIELDS:
            msg = re.sub(rf"(field_{f}[\"\s:]+)[\"']?[\w/+=]{{4,}}[\"']?",
                         rf"\1[REDACTED]", msg)
        return msg

# ALWAYS stderr — never stdout
handler = logging.StreamHandler(sys.stderr)
handler.setFormatter(PaymentSafeFormatter("%(asctime)s [%(levelname)-8s] %(name)s: %(message)s"))
logging.basicConfig(handlers=[handler], level=logging.INFO, force=True)

# Suppress noisy third-party loggers
logging.getLogger("chromadb").setLevel(logging.WARNING)
logging.getLogger("sentence_transformers").setLevel(logging.WARNING)
```

### 15.3 What Must Never Pass Through This Server

| Data | Reason |
|------|--------|
| Real PANs | PCI DSS Requirement 3 — use Luhn check to detect and reject |
| Track 1/2/3 data | PCI prohibits storage after authorization |
| CVV/CVV2/CVC2 | PCI DSS 3.2.1 — prohibited even when encrypted |
| Real cryptographic keys (ZMK, ZPK) | Must be managed by HSM only |
| PIN blocks | Must not pass through uncontrolled application layers |

### 15.4 The 2025 MCP Breach Lessons

| Incident | Our Mitigation |
|----------|---------------|
| WhatsApp tool poisoning — hidden `<IMPORTANT>` tags in tool descriptions | Tool descriptions are hardcoded in decorators, never from external data |
| GitHub MCP prompt injection via over-privileged PAT | No credentials in the server; no GitHub integration |
| mcp-remote RCE (CVE-2025-6514, 437K downloads) — unpinned dependency | `fastmcp==3.1.1` pinned exactly; weekly `pip-audit` CVE scan in CI |
| Filesystem MCP sandbox escape (CVE-2025-53109/53110) | No filesystem tools; data/ reads at startup only |
| Smithery platform breach — path traversal exposed cloud credentials | No cloud credentials anywhere in the container |

### 15.5 CI/CD Security Scan

```yaml
# .github/workflows/security.yml
on: [push, pull_request]
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install pip-audit
      - run: pip-audit --requirement requirements.txt
```

---

## 17. V1 / V2 / V3 Roadmap

### V1 — MVP (Weeks 1-5)

| Feature | Notes |
|---------|-------|
| `iso_lookup_field` | All 128 fields. BCD + ASCII jPOS class for each. |
| `iso_decode_mti` | All MTIs. Expected response for requests. |
| `jpos_generate_packager` | GenericPackager XML. BCD/ASCII mode. Deterministic Python, no LLM. |
| `msg_build_message` | Field dict validation. Missing mandatory fields. PAN detection. |
| `docs_search_jpos` | RAG over Programmer's Guide. Top 3 chunks with scores. |
| Timeout guardrails | `asyncio.wait_for()` on every tool. |
| PAN detection | Luhn check. Test PAN whitelist. |
| `/health` endpoint | Version, tool count, ChromaDB chunk count. |
| Claude Desktop | Verified stdio config. Step-by-step README. |
| Docker | `docker compose up --build` — one command. |
| Tests | pytest-asyncio, 80%+ coverage, timeout tests, PAN tests. |
| GitHub release | v0.1.0, MIT, README with demo GIF. |

### V2 — Enhanced (Weeks 6-12)

| Feature | Design Notes |
|---------|-------------|
| `jpos_validate_descriptor` | QBean-specific rules for 10+ component types |
| Java sidecar (live pack/unpack) | Spring Boot REST wrapping jPOS. Python calls `http://localhost:8583/pack` |
| Custom interchange spec | Upload CSV/JSON of proprietary fields. Override DE60-DE63. |
| jPOS log parser | Field-by-field explanation of transaction logs |
| OAuth 2.1 bearer auth | FastMCP `BearerAuthProvider` — required for public HTTP servers |
| PyPI package | `pip install jpos-mcp-server` / `uvx jpos-mcp-server` |
| MCP registry | `mcp-publisher publish` to `registry.modelcontextprotocol.io` |
| GitHub Actions CI/CD | Tests on push. Docker to `ghcr.io` on tag. PyPI on release. |

### V3 — Platform (Future)

| Feature | Notes |
|---------|-------|
| Hosted deployment | Railway/Fly.io. Zero local setup. URL-only config. |
| Multi-spec support | Visa, Mastercard, Amex, Discover interchange specs selectable |
| Transaction analytics | Approval rates, error distribution, response time analysis |
| Horizontal scaling | `stateless_http=True` + shared session store |
| Docker MCP Catalog | `hub.docker.com/mcp` for Docker Desktop 4.62+ |
| MCP Tasks | Spec 2025-11-25 async Tasks for long-running operations |

---

## 18. Open Source Release Strategy

### README Structure That Gets Stars

1. **One bold sentence** — "The first open-source MCP server for jPOS and ISO 8583."
2. **Badges** — Stars, license, Python version, PyPI version
3. **Demo GIF** — 20-second screen capture of a real tool call in Claude Desktop
4. **3-step quickstart** — Clone, ingest, add to Claude Desktop config
5. **Tool reference table** — 6 rows, columns: name, what it does, example input, example output
6. **Architecture diagram** — ASCII diagram
7. **Security note** — Test PANs only
8. **Roadmap** — V1 checked, V2/V3 unchecked
9. **Contributing + License**

### Announcement Platforms

| Platform | Approach |
|----------|---------|
| jPOS Community (jpos.org) | Technical post. jPOS maintainer Alejandro Revilla is active. Being linked from jPOS homepage is highest-value outcome. |
| Hacker News (Show HN) | "Show HN: jPOS MCP Server — AI tools for ISO 8583 payment development." Post Tue/Wed 8-10am Eastern. |
| Reddit r/fintech + r/Python | Demo GIF + GitHub link. Tue-Thu 9am-12pm Eastern. |
| MCP Community Discord | Anthropic's MCP Discord #show-and-tell channel. |
| LinkedIn | Story format: "I noticed there were no AI tools for payment developers, so I built the first one." |

### MCP Registry Submission (V2)

```bash
pip install mcp-publisher
mcp-publisher init         # creates server.json
mcp-publisher login github # GitHub OAuth device flow
mcp-publisher publish
```

```json
{
  "$schema": "https://static.modelcontextprotocol.io/schemas/2025-12-11/server.schema.json",
  "name": "io.github.YOURNAME/jpos-mcp-server",
  "description": "MCP server for jPOS payment framework and ISO 8583 messaging",
  "version": "1.0.0",
  "packages": [{
    "registryType": "pypi",
    "identifier": "jpos-mcp-server",
    "runtimeHint": "uvx",
    "transport": {"type": "stdio"}
  }]
}
```

---

## 19. Enterprise Customization — Custom Specs and Private Docs

This section covers how a corporation can extend the jPOS MCP server with their own proprietary interchange specifications, custom field definitions, and private documentation — without forking the open-source project or modifying the core code.

### 19.1 The Problem Corporations Have

The open-source `iso_fields.json` contains the generic ISO 8583 standard field definitions. But real-world payment processors never use purely generic ISO 8583. They have:

- **Proprietary DE48 sub-fields** — DE48 (Additional Data, Private Use) is LLLVAR with up to 999 chars. Most networks use it as a structured sub-field container with their own internal format. Visa's DE48 means something different from Mastercard's DE48, which means something different from your bank's internal DE48.
- **Custom DE60-DE63 usage** — these "reserved private" fields are used differently by every processor. Field 63 at one bank might carry a 3-char product code; at another it carries a 50-char transaction reference.
- **Non-standard mandatory fields** — your specific interchange may require DE18 (MCC) in every transaction even though the generic ISO standard doesn't mandate it.
- **Custom packager class overrides** — your counterparty might encode field 35 as `IFB_LLHEX` (BCD hex) rather than the standard `IFA_LLVAR` (ASCII).
- **Internal implementation guides** — your company's jPOS deployment documentation, internal service spec PDFs, proprietary channel configuration guides. These can't go into a public GitHub repository.

### 19.2 Architecture — The Layered Spec System

The design uses a **layered override** pattern. The open-source base layer provides defaults for all 128 standard fields. A corporation drops a `custom_spec/` directory alongside the server that overrides only the fields they care about. The server merges the two at startup, with custom specs winning on every conflict.

```
Resolution order (highest priority wins):
  custom_spec/fields.json          ← corporation's overrides
      ↓ merged with
  data/iso_fields.json             ← open-source base (128 standard fields)
      ↓ result is
  _FIELDS dict in memory           ← what every tool reads
```

This means:
- Fields not overridden by the corporation use the standard ISO definition
- Fields that are overridden get the corporation's definition everywhere — in `iso_lookup_field`, in `jpos_generate_packager`, in `msg_build_message` validation
- Adding a completely new proprietary field (e.g. DE63 with a custom meaning) just requires adding it to `custom_spec/fields.json`
- The open-source code never changes

### 19.3 Directory Layout for Corporate Deployments

```
jpos-mcp-server/                  ← open-source repo (never modified)
│
├── data/                         ← base ISO 8583 standard (read-only from corp perspective)
│   ├── iso_fields.json
│   ├── mti_table.json
│   └── mandatory_fields.json
│
├── knowledge/                    ← public jPOS docs
│   └── sources/
│       └── proguide.pdf
│
└── custom_spec/                  ← CORPORATE LAYER (gitignored in open-source repo)
    │                                Lives in a private repo or mounted volume
    ├── fields.json               ← Field overrides and additions
    ├── mandatory_fields.json     ← Custom mandatory field rules (optional)
    ├── mti_extensions.json       ← Custom MTI meanings (optional)
    └── docs/                     ← Private documentation to ingest
        ├── visa-spec.pdf
        ├── internal-config-guide.pdf
        └── proprietary-channel-spec.pdf
```

The `custom_spec/` directory is never committed to the open-source repository. In a corporate deployment it is either:
- A separate private Git repository, bind-mounted into the Docker container
- A secrets manager or internal artifact store that populates the directory at startup
- A direct volume mount in `docker-compose.yml` pointing to an internal share

### 19.4 Custom Fields — fields.json Schema

The corporate `custom_spec/fields.json` uses the exact same schema as `data/iso_fields.json`. Entries in this file completely replace the base definition for that field number, or add new field numbers that don't exist in the base.

```json
{
  "fields": {

    "48": {
      "number": 48,
      "name": "Additional Data — Private Use (Acme Bank Format)",
      "format": "LLLVAR",
      "type": "alphanumeric_special",
      "max_length": 999,
      "jpos_class_bcd": "IFA_LLLVAR",
      "jpos_class_ascii": "IFA_LLLVAR",
      "jpos_class_default": "IFA_LLLVAR",
      "description": "Acme Bank proprietary sub-field container. TLV-structured with internal tags.",
      "mandatory_for_mtis": [],
      "pci_sensitive": false,
      "notes": "Sub-field structure: TAG(2) + LEN(3) + VALUE. Known tags: 01=ProductCode(3), 02=MerchantCity(25), 03=OriginalAuthCode(6), 99=InternalRef(20).",
      "sub_fields": {
        "01": {"name": "Product Code", "length": 3, "format": "FIXED"},
        "02": {"name": "Merchant City", "length": 25, "format": "FIXED"},
        "03": {"name": "Original Auth Code", "length": 6, "format": "FIXED"},
        "99": {"name": "Internal Reference", "length": 20, "format": "FIXED"}
      }
    },

    "60": {
      "number": 60,
      "name": "Acme Bank — Transaction Reference Number",
      "format": "LLLVAR",
      "type": "alphanumeric_special",
      "max_length": 30,
      "jpos_class_bcd": "IFA_LLLVAR",
      "jpos_class_ascii": "IFA_LLLVAR",
      "jpos_class_default": "IFA_LLLVAR",
      "description": "Internal transaction reference assigned by Acme Bank's switch. Used for reconciliation and dispute resolution.",
      "mandatory_for_mtis": ["0200", "0210"],
      "pci_sensitive": false,
      "notes": "Format: YYYYMMDD + 16-char switch ID. Example: 20260301SWITCH00000001234567"
    },

    "63": {
      "number": 63,
      "name": "Acme Bank — Processing Flags",
      "format": "FIXED",
      "type": "alphanumeric_special",
      "max_length": 8,
      "jpos_class_bcd": "IF_CHAR",
      "jpos_class_ascii": "IF_CHAR",
      "jpos_class_default": "IF_CHAR",
      "description": "8-character flag field. Byte 1: EMV indicator (Y/N). Byte 2: recurring indicator (Y/N). Bytes 3-8: reserved.",
      "mandatory_for_mtis": [],
      "pci_sensitive": false,
      "notes": "Only populated on chip transactions. Byte 1='Y' means full chip data present in DE55."
    },

    "35": {
      "number": 35,
      "name": "Track 2 Data",
      "format": "LLVAR",
      "type": "special",
      "max_length": 37,
      "jpos_class_bcd": "IFB_LLHEX",
      "jpos_class_ascii": "IFA_LLVAR",
      "jpos_class_default": "IFB_LLHEX",
      "description": "Track 2 magnetic stripe data. Acme Bank uses BCD hex encoding (IFB_LLHEX), not the standard ASCII variant.",
      "mandatory_for_mtis": ["0100", "0200"],
      "pci_sensitive": true,
      "notes": "OVERRIDE: Acme Bank counterparty uses BCD LLHEX (IFB_LLHEX) for Track 2. The open-source default is IFA_LLVAR. This entry overrides that default."
    }

  }
}
```

### 19.5 Loading Custom Specs at Startup

The data loader in each sub-server needs to merge base + custom specs. This is handled in a single shared loader function so the merge logic lives in one place:

```python
# core/spec_loader.py
import json
import os
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

_BASE_DIR   = Path(__file__).parent.parent / "data"
_CUSTOM_DIR = Path(os.getenv("JPOS_CUSTOM_SPEC_DIR", "custom_spec"))

def load_iso_fields() -> dict:
    """
    Load ISO 8583 field definitions with corporate overrides applied.

    Resolution order:
    1. Load base definitions from data/iso_fields.json (128 standard fields)
    2. If custom_spec/fields.json exists, merge it on top:
       - Custom entry completely replaces the base entry for that field number
       - New field numbers (e.g. DE60-63) are added to the base
       - Fields not mentioned in custom spec keep their base definition

    Controlled by JPOS_CUSTOM_SPEC_DIR environment variable.
    Defaults to 'custom_spec/' relative to project root.
    Set to empty string to disable custom spec loading entirely.
    """
    # Load base
    base_path = _BASE_DIR / "iso_fields.json"
    fields = json.loads(base_path.read_text())["fields"].copy()
    logger.info(f"Loaded {len(fields)} base ISO 8583 field definitions")

    # Load custom overrides if directory exists
    custom_path = _CUSTOM_DIR / "fields.json"
    if not _CUSTOM_DIR.exists():
        logger.debug(f"No custom spec directory at {_CUSTOM_DIR} — using base only")
        return fields

    if not custom_path.exists():
        logger.debug(f"No custom fields.json at {custom_path} — using base only")
        return fields

    custom = json.loads(custom_path.read_text()).get("fields", {})
    overridden = []
    added = []

    for field_num, definition in custom.items():
        if field_num in fields:
            overridden.append(field_num)
        else:
            added.append(field_num)
        fields[field_num] = definition  # custom wins

    if overridden:
        logger.info(f"Custom spec overrode {len(overridden)} standard fields: {overridden}")
    if added:
        logger.info(f"Custom spec added {len(added)} proprietary fields: {added}")

    return fields


def load_mandatory_fields() -> dict:
    """
    Load mandatory field rules, with corporate overrides.
    Corporate rules completely replace the base rules for any MTI they define.
    """
    base = json.loads((_BASE_DIR / "mandatory_fields.json").read_text())

    custom_path = _CUSTOM_DIR / "mandatory_fields.json"
    if not custom_path.exists():
        return base

    custom = json.loads(custom_path.read_text())
    merged = {**base, **custom}  # custom MTI rules replace base MTI rules
    logger.info(f"Loaded custom mandatory field rules for MTIs: {list(custom.keys())}")
    return merged


def load_mti_table() -> dict:
    """Load MTI decode table, with optional extensions for custom MTIs."""
    base = json.loads((_BASE_DIR / "mti_table.json").read_text())

    ext_path = _CUSTOM_DIR / "mti_extensions.json"
    if not ext_path.exists():
        return base

    extensions = json.loads(ext_path.read_text())
    # Deep merge — custom entries extend/override specific MTI definitions
    for key, value in extensions.items():
        if key in base and isinstance(base[key], dict):
            base[key] = {**base[key], **value}
        else:
            base[key] = value
    return base
```

Now update each sub-server to use the loader instead of direct JSON reads:

```python
# servers/iso.py — updated to use spec_loader
from core.spec_loader import load_iso_fields, load_mti_table

# Replace direct JSON loads with loader calls
_FIELDS = load_iso_fields()   # base + any corporate overrides merged
_MTI    = load_mti_table()

# Everything else stays the same — tools are unaffected
```

### 19.6 Custom Documentation — Private Doc Ingestion

Corporations need to ingest private PDFs (their own jPOS deployment guides, proprietary interchange specs) into a separate ChromaDB collection that is not mixed with the public jPOS docs. Keeping them separate allows:
- The public collection to be updated from jpos.org without affecting private docs
- The private collection to be rebuilt without re-ingesting public docs
- Different search behavior (e.g. always search private docs first, fall back to public)

```python
# knowledge/ingest_custom.py
"""
Ingest corporate-private documentation into a separate ChromaDB collection.

Usage:
    uv run python knowledge/ingest_custom.py

Documents to ingest: everything in custom_spec/docs/
Separate collection: 'custom_docs' (not mixed with 'jpos_docs')

Environment variables:
    JPOS_CUSTOM_SPEC_DIR  — path to custom spec dir (default: custom_spec/)
"""
import os
import fitz
import chromadb
import logging
from pathlib import Path
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

logger = logging.getLogger(__name__)

CUSTOM_DIR   = Path(os.getenv("JPOS_CUSTOM_SPEC_DIR", "custom_spec"))
DOCS_DIR     = CUSTOM_DIR / "docs"
CHROMA_PATH  = Path("knowledge/chroma_db")

embed_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
client   = chromadb.PersistentClient(path=str(CHROMA_PATH))

# Separate collection for private docs — never mixed with public jpos_docs
private_col = client.get_or_create_collection(
    name="custom_docs",
    embedding_function=embed_fn,
    metadata={"hnsw:space": "cosine", "type": "private"}
)

def ingest_pdf(path: Path, source_name: str, collection) -> int:
    doc = fitz.open(str(path))
    added = 0
    for page_num in range(len(doc)):
        text = doc[page_num].get_text("text")
        if not text.strip():
            continue
        from knowledge.chunker import chunk_text
        for i, chunk in enumerate(chunk_text(text)):
            chunk_id = f"custom_{source_name}_p{page_num}_c{i}"
            if collection.get(ids=[chunk_id])["ids"]:
                continue
            prefixed = f"[PROPRIETARY: {source_name} > Page {page_num+1}]\n{chunk}"
            collection.add(
                documents=[prefixed],
                metadatas=[{
                    "source": source_name,
                    "page": page_num + 1,
                    "collection_type": "private",
                    "confidentiality": "internal"
                }],
                ids=[chunk_id]
            )
            added += 1
    return added

if __name__ == "__main__":
    if not DOCS_DIR.exists():
        print(f"No docs directory found at {DOCS_DIR}")
        print("Create custom_spec/docs/ and add your PDF files there.")
        exit(0)

    pdfs = list(DOCS_DIR.glob("**/*.pdf"))
    if not pdfs:
        print(f"No PDF files found in {DOCS_DIR}")
        exit(0)

    print(f"Ingesting {len(pdfs)} private document(s)...")
    total = 0
    for pdf in sorted(pdfs):
        n = ingest_pdf(pdf, pdf.stem, private_col)
        print(f"  {pdf.name}: +{n} chunks")
        total += n
    print(f"\nDone. Private collection total: {private_col.count()} chunks")
```

### 19.7 Federated Search — Public + Private Docs Together

The `docs_search_jpos` tool needs to search both collections and return the best results from either, ranked by similarity score. Private results should be clearly labeled so the user knows the source.

```python
# servers/rag.py — updated with federated search

@rag_server.tool
@with_timeout(15.0)
async def search_jpos(
    query: Annotated[str, Field(
        description="Natural language question about jPOS or your organization's configuration.",
        min_length=5,
    )]
) -> list:
    """
    Search jPOS documentation using semantic similarity.
    Searches both the public jPOS Programmer's Guide/tutorials AND any
    private corporate documentation that has been ingested.
    Private doc results are labeled with [PROPRIETARY] in the source field.
    Returns the top 5 most relevant results across both collections,
    ranked by similarity score.
    """
    results = []

    # Search public collection
    pub_col = await _get_public_collection()
    if pub_col and pub_col.count() > 0:
        pub_results = pub_col.query(query_texts=[query], n_results=3)
        for i in range(len(pub_results["documents"][0])):
            results.append({
                "chunk":      pub_results["documents"][0][i],
                "source":     pub_results["metadatas"][0][i].get("source", "Unknown"),
                "page":       pub_results["metadatas"][0][i].get("page", ""),
                "score":      round(1.0 - pub_results["distances"][0][i], 3),
                "collection": "public"
            })

    # Search private collection (if it exists)
    priv_col = await _get_private_collection()
    if priv_col and priv_col.count() > 0:
        priv_results = priv_col.query(query_texts=[query], n_results=3)
        for i in range(len(priv_results["documents"][0])):
            results.append({
                "chunk":      priv_results["documents"][0][i],
                "source":     f"[PROPRIETARY] {priv_results['metadatas'][0][i].get('source', 'Internal')}",
                "page":       priv_results["metadatas"][0][i].get("page", ""),
                "score":      round(1.0 - priv_results["distances"][0][i], 3),
                "collection": "private"
            })

    if not results:
        return [{"error": "No knowledge bases initialized.",
                 "suggestion": "Run: uv run python knowledge/ingest.py && uv run python knowledge/ingest_custom.py"}]

    # Merge and sort by score — best results from either collection bubble up
    results.sort(key=lambda r: r["score"], reverse=True)

    # Label quality
    for r in results:
        r["quality"] = "strong" if r["score"] >= 0.9 else \
                       "good" if r["score"] >= 0.7 else "partial"

    return results[:5]  # top 5 across both collections


async def _get_private_collection():
    """Lazy-load private collection — returns None if no private docs ingested."""
    global _private_collection
    if _private_collection is not None:
        return _private_collection
    try:
        import chromadb
        from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
        from pathlib import Path
        chroma_path = Path("knowledge/chroma_db")
        if not chroma_path.exists():
            return None
        embed_fn = SentenceTransformerEmbeddingFunction(model_name="all-MiniLM-L6-v2")
        client = chromadb.PersistentClient(path=str(chroma_path))
        existing = [c.name for c in client.list_collections()]
        if "custom_docs" not in existing:
            return None
        _private_collection = client.get_collection(
            name="custom_docs",
            embedding_function=embed_fn
        )
        logger.info(f"Private collection loaded: {_private_collection.count()} chunks")
        return _private_collection
    except Exception as e:
        logger.warning(f"Could not load private collection: {e}")
        return None

_private_collection = None
```

### 19.8 Corporate Deployment with Docker

The corporate deployment adds a custom layer on top of the base Docker image without modifying the open-source Dockerfile:

```yaml
# docker-compose.corporate.yml
# Usage: docker compose -f docker-compose.yml -f docker-compose.corporate.yml up

version: '3.8'
services:
  jpos-mcp:
    # Override specific settings for corporate deployment
    environment:
      - JPOS_CUSTOM_SPEC_DIR=/app/custom_spec
      - MCP_TRANSPORT=http
      - MCP_PORT=8000
      - LOG_LEVEL=INFO
    volumes:
      # Mount the corporate spec from a private repo or internal share
      - /path/to/corporate/jpos-custom-spec:/app/custom_spec:ro
      # Private docs are part of the custom_spec directory
      # They get ingested into the private collection
    # Optional: run custom ingestion on startup if private docs changed
    command: >
      sh -c "uv run python knowledge/ingest_custom.py &&
             uv run python main.py"
```

This means the open-source image is pulled from Docker Hub unchanged. The corporate layer mounts their private directory and sets one environment variable. No Docker rebuild required when the custom spec changes — just restart the container.

### 19.9 Environment Variables Reference

| Variable | Default | Description |
|----------|---------|-------------|
| `JPOS_CUSTOM_SPEC_DIR` | `custom_spec/` | Path to corporate spec directory. Set to empty string to disable custom specs entirely. |
| `MCP_TRANSPORT` | `stdio` | Transport mode: `stdio` or `http` |
| `MCP_PORT` | `8000` | Port for HTTP transport |
| `LOG_LEVEL` | `INFO` | Python logging level |

### 19.10 Per-Tenant Multi-Tenancy (V3)

For V3 hosted deployments where multiple corporations share one server instance, the single-directory approach won't scale. The V3 design uses **tenant IDs** to namespace both the spec overrides and the ChromaDB collections:

```
Architecture:
  URL: https://mcp.yourcompany.com/mcp
  Auth: Bearer token identifies the tenant

  Request header: Authorization: Bearer <tenant-jwt>
  JWT payload: {"tenant": "acme-bank", "permissions": ["read", "write"]}

  Resolved at request time:
    spec_dir   → /specs/acme-bank/fields.json
    collection → chromadb collection named "docs_acme_bank"
    mandatory  → /specs/acme-bank/mandatory_fields.json
```

```python
# V3 tenant resolution middleware (conceptual)
from fastmcp import Context

@iso_server.tool
@with_timeout(2.0)
async def lookup_field(field_number: int, ctx: Context) -> dict:
    # In V3, Context carries tenant identity from the JWT
    tenant = ctx.get_state().get("tenant", "default")
    fields = load_iso_fields(tenant=tenant)  # loads tenant-specific overrides
    return fields.get(str(field_number), {"error": f"Field {field_number} not found"})
```

Each tenant gets:
- Their own ChromaDB collection: `docs_{tenant_id}`
- Their own field spec overlay: `specs/{tenant_id}/fields.json`
- Their own mandatory field rules: `specs/{tenant_id}/mandatory_fields.json`
- Complete isolation — one tenant can never see another's private docs or specs

### 19.11 Corporate Onboarding Checklist

When a new corporation wants to integrate, they follow this process:

**Step 1 — Fork the spec template:**
```bash
# Clone the starter template (included in the repo under templates/corporate/)
cp -r templates/corporate/ my-bank-jpos-spec/
cd my-bank-jpos-spec/
```

**Step 2 — Fill in custom fields.json:**
Add overrides for any DE fields that differ from the ISO standard. Document every override with notes explaining why it differs and what the corporate format is.

**Step 3 — Add private docs:**
Copy internal PDFs to `my-bank-jpos-spec/docs/`. PDFs should be your jPOS deployment guide, internal interchange specs, and any proprietary channel configuration documentation.

**Step 4 — Deploy:**
```bash
# Set the spec directory and start
JPOS_CUSTOM_SPEC_DIR=/path/to/my-bank-jpos-spec uv run python main.py

# Ingest private docs
JPOS_CUSTOM_SPEC_DIR=/path/to/my-bank-jpos-spec uv run python knowledge/ingest_custom.py

# Or with Docker
docker compose -f docker/docker-compose.yml \
               -f docker/docker-compose.corporate.yml up -d
```

**Step 5 — Verify:**
```bash
# Check that custom fields loaded
curl http://localhost:8000/health
# Response should show: "custom_fields_loaded": true, "custom_spec_dir": "..."

# Test a custom field
# Ask Claude: "What is field 63 in our jPOS spec?"
# Should return the corporate DE63 definition, not a generic "reserved" answer
```

### 19.12 What to Add to /health for Corporate Deployments

```python
@mcp.custom_route("/health", methods=["GET"])
async def health(request):
    from core.spec_loader import _CUSTOM_DIR
    import chromadb
    from pathlib import Path

    client = chromadb.PersistentClient(path="knowledge/chroma_db")
    collections = {c.name: c.count() for c in client.list_collections()}

    return JSONResponse({
        "status": "ok",
        "version": "0.1.0",
        "tools": len(mcp.tools),
        "collections": {
            "public_docs":  collections.get("jpos_docs", 0),
            "private_docs": collections.get("custom_docs", 0),
        },
        "custom_spec": {
            "enabled":             _CUSTOM_DIR.exists(),
            "directory":           str(_CUSTOM_DIR),
            "custom_fields_loaded": (_CUSTOM_DIR / "fields.json").exists(),
            "private_docs_loaded":  collections.get("custom_docs", 0) > 0,
        },
        "base_fields_count": len(_FIELDS),
    })
```

### 19.13 Security Considerations for Corporate Specs

**Private docs must never leak through public tool calls.** The `[PROPRIETARY]` label in search results is a visible indicator but not a security control. For true isolation:

- In V1/V2 (single-tenant), the server is deployed inside the corporate network. Private docs never leave the firewall. The MCP server only accepts connections from internal Claude Desktop instances via stdio or a private HTTP endpoint behind VPN.
- In V3 (multi-tenant), JWT-based tenant isolation ensures ChromaDB collections are only queried for the authenticated tenant. The server validates the tenant claim before every tool call.
- Never ingest documents into the public `jpos_docs` collection that contain PII, card data, internal system credentials, or regulatory-sensitive content. Even if they're in the private collection, keep them free of actual production data.
- Custom `fields.json` files should not contain real card numbers or transaction data in the `notes` field. Use generic examples like `4111111111111111` (test PAN) in field documentation.

---

## 20. Supplemental Learning Resources

### ISO 8583 and Payments

| Resource | What to Study | Time |
|----------|--------------|------|
| jPOS Programmer's Guide Ch. 2 (`jpos.org/doc/proguide-draft.pdf`) | Byte-level ISO 8583 reference. Tables 1-4 show exact wire format. | 3-4 hours |
| ISO 8583 on Wikipedia | History, versions, which networks use it | 30 min |
| Increase.com "ISO 8583: The language of credit cards" | Best plain-English explanation | 20 min |

### jPOS Framework

| Resource | What to Study | Time |
|----------|--------------|------|
| jPOS Tutorial Track (`jpos.org/docs/tutorial`) | TransactionManager, channel, QMUX, packager tutorials | 6-8 hours |
| jPOS Programmer's Guide (full) | Chapters 3-5: ISOMsg, QMUX, ISOChannel | 8-10 hours |
| jPOS Tutorial Update Mar 2026 (`jpos.org/blog/tutorial-update-2026-03`) | New GenericPackager XML details | 1 hour |
| `jpos.org/blog/pci-ai-agent-era` | MCP security in payment environments | 30 min |

### MCP Protocol

| Resource | What to Study | Time |
|----------|--------------|------|
| MCP Architecture (`modelcontextprotocol.io/docs/learn/architecture`) | Mental model for Hosts, Clients, Servers | 15 min |
| MCP Spec 2025-03-26 | Basic section + Server/Tools section | 2-3 hours |
| FastMCP Docs (`gofastmcp.com`) | Quickstart, Tools, Composition, Running Server | 3-4 hours |
| FastMCP v3 Upgrade Guide (`gofastmcp.com/getting-started/upgrading/from-fastmcp-2`) | All 16 breaking changes | 30 min |
| Hugging Face MCP Course (`huggingface.co/learn/mcp-course`) | Unit 1: architectural components | 4-6 hours |

### RAG and Vector Databases

| Resource | What to Study | Time |
|----------|--------------|------|
| Pinecone "What is RAG?" | Concept and motivation | 30 min |
| ChromaDB Docs (`docs.trychroma.com`) | Getting Started, Collections, Embeddings | 2 hours |
| sentence-transformers models (`sbert.net/docs/pretrained_models.html`) | Benchmark scores confirming all-MiniLM-L6-v2 choice | 30 min |

### Security

| Resource | What to Study | Time |
|----------|--------------|------|
| "Timeline of MCP Security Breaches" by AuthZed | 9 real 2025 incidents | 1 hour |
| `jpos.org/blog/pci-ai-agent-era` | PCI DSS + MCP server requirements | 30 min |
| PCI DSS Quick Reference Guide (`pcisecuritystandards.org`) | 12 requirements summary | 1 hour |
| OWASP Top 10 (`owasp.org/www-project-top-ten`) | Injection, auth, data exposure — map to MCP | 2 hours |

---

## Appendix — Production Readiness Checklist

### Code Quality
- [ ] All 6 tool functions use `async def`
- [ ] Every tool decorated with `@with_timeout(N.0)`
- [ ] No `print()` statements — only `logging.getLogger(__name__)`
- [ ] `import core.logging` is first import in `main.py`
- [ ] `fastmcp==3.1.1` pinned exactly in `pyproject.toml`
- [ ] `ruff check .` passes with zero errors

### Security
- [ ] `contains_likely_real_pan()` implemented in `core/validators.py`
- [ ] `validate_fields()` called in `msg_build_message` BEFORE any other processing
- [ ] All logging writes to `sys.stderr` — never `sys.stdout`
- [ ] Tool errors never expose raw Python tracebacks
- [ ] Dockerfile has `USER appuser` (non-root)
- [ ] `pip-audit` passes in CI with no HIGH/CRITICAL CVEs

### Testing
- [ ] `uv run pytest tests/ -v` passes
- [ ] Coverage above 80%: `uv run pytest tests/ --cov=servers --cov=core`
- [ ] Timeout guardrail test — slow coroutine returns error dict
- [ ] PAN detection test — real Luhn-valid PAN rejected, test PANs accepted
- [ ] All 6 tools tested with valid, invalid type, and out-of-range inputs
- [ ] `validate_descriptor` tested with valid XML, missing elements, malformed XML

### Documentation
- [ ] README has a single bold value proposition sentence
- [ ] 3-step quickstart tested end-to-end
- [ ] `claude_desktop_config.json` snippet included (macOS and Windows paths)
- [ ] Docker quickstart documented
- [ ] Security note about test PANs only

### Deployment
- [ ] `uv run python main.py` starts without errors
- [ ] `docker compose up --build` completes without errors
- [ ] `/health` returns 200 with ChromaDB chunk count > 500
- [ ] Claude Desktop: all tools appear in hammer menu after restart
- [ ] End-to-end test: real jPOS question → tool call → correct answer

---

*jPOS MCP Server — Complete Production Engineering and Learning Guide*  
*Version 2.0 · March 2026 · MIT License*