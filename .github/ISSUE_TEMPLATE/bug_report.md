---
name: Bug report
about: Something isn't working as expected
title: "[BUG] "
labels: bug
assignees: ""
---

## Describe the bug
A clear description of what's broken.

## To reproduce
Steps to trigger the bug:
1. Call tool `...`
2. With input `...`
3. See error `...`

## Expected behavior
What should have happened?

## Actual behavior
What actually happened? Include the full error message and any relevant log output.

## Environment
- jpos-mcp-server version:
- Python version: (`python --version`)
- OS: (macOS / Linux / Windows)
- Transport: (stdio / http)
- Client: (Claude Desktop / Cursor / MCP Inspector / other)

## Reproduction code
```python
# Minimal code that triggers the bug
```

## Tool input (if applicable)
```json
{}
```

## IMPORTANT — PCI safety
**Do NOT include real card numbers, PINs, Track 1/2 data, or cryptographic keys in this issue.**
Use test PANs only: `4111111111111111`, `5500005555555559`, `378282246310005`.
