---
name: New tool suggestion
about: Propose a new MCP tool for the jpos-mcp-server
title: "[TOOL] "
labels: enhancement, new-tool
assignees: ""
---

## Tool name
`namespace_tool_name` (e.g., `iso_validate_track2`)

## What problem does it solve?
What lookup or operation do payment developers do repeatedly today that this would automate?

## Tool signature
```python
@server.tool
@with_timeout(N.0)
async def tool_name(
    param1: Annotated[str, Field(description="...")],
    param2: Annotated[int, Field(description="...", ge=1, le=128)] = 1,
) -> dict:
    """One-line description for the AI agent."""
    ...
```

## Expected output
```json
{
  "key": "value"
}
```

## Source of truth
Where does the data come from? Is it deterministic (JSON lookup) or computed (XML generation, validation)?

- [ ] Static JSON file (like `iso_fields.json`)
- [ ] Computed from input
- [ ] External API call
- [ ] RAG over documentation

## Should this tool work without LLM inference?
The project's design philosophy is that tools provide *facts*, not guesses. If your tool requires LLM reasoning (e.g., "explain this transaction"), explain why it can't be deterministic.

## Examples
Provide 2-3 example calls and expected responses.
