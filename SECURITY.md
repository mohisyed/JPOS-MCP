# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in jpos-mcp-server, please report it privately by emailing the maintainer or opening a GitHub Security Advisory:

https://github.com/mohisyed/JPOS-MCP/security/advisories/new

**Do not file public issues for security vulnerabilities.**

We will acknowledge your report within 72 hours and provide a more detailed response within 7 days indicating the next steps.

## What to Include

- Description of the vulnerability
- Steps to reproduce
- Affected version(s)
- Potential impact
- Suggested fix (if you have one)

## Scope

In scope:
- Code execution vulnerabilities
- Authentication / authorization bypass
- Sensitive data exposure (PANs, PINs, keys, logs)
- Denial of service in tool execution
- Supply chain issues with pinned dependencies
- MCP protocol injection attacks

Out of scope:
- Vulnerabilities in upstream dependencies (report to those projects)
- Issues that require physical access to the host machine
- Self-XSS in MCP Inspector (Anthropic-maintained tool)

## PCI DSS and Payment Data Handling

This server is designed to never accept or process real payment card data:

- **Real PANs are rejected** by `core/validators.py` using the Luhn algorithm. Only the test PANs in `SAFE_TEST_PANS` are allowed.
- **Sensitive ISO 8583 fields** (DE2, DE35, DE45, DE52, DE55, DE64) are automatically redacted from all log output by `core/logging.py`.
- **stdout is reserved** for the JSON-RPC stream. The codebase contains zero `print()` statements; all output goes to stderr via the standard `logging` module.
- **No cryptographic keys** are stored in the project, environment, or container.
- **Non-root container** — the Dockerfile creates and uses `appuser:1001`, never running as root.

If you find any code path that bypasses PAN detection, leaks sensitive data to logs, writes to stdout, or otherwise compromises PCI safety, please report it as a security issue.

## Reporting Test PAN Issues

If you find a real card number that the Luhn detector misses, or a test PAN that gets blocked incorrectly, please open a regular bug report (not a security advisory) with the **masked** number:

```
First 6 + ****** + last 4
Example: 453201******0366
```

Never include the full card number in any issue, comment, or pull request.

## Supply Chain Security

- `fastmcp==3.1.1` is pinned exactly. We do not auto-update.
- `pip-audit` runs weekly via GitHub Actions and on every PR.
- Dependabot security alerts are monitored.
- We follow the [2025 MCP breach lessons](https://docs.example.com) and never load tool descriptions from external sources.
