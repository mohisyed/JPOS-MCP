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
14. [Deployment Guide](#14-deployment-guide)
15. [Security Framework](#15-security-framework)
16. [V1 / V2 / V3 Roadmap](#16-v1--v2--v3-roadmap)
17. [Open Source Release Strategy](#17-open-source-release-strategy)
18. [Supplemental Learning Resources](#18-supplemental-learning-resources)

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

## 14. Deployment Guide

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

## 15. Security Framework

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

## 16. V1 / V2 / V3 Roadmap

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

## 17. Open Source Release Strategy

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

## 18. Supplemental Learning Resources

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
