## What does this PR do?
Brief summary of the change.

## Why is this change needed?
What problem does it solve or feature does it add?

## Type of change
- [ ] Bug fix (non-breaking change that fixes an issue)
- [ ] New feature (non-breaking change that adds functionality)
- [ ] Breaking change (fix or feature that would cause existing behavior to change)
- [ ] Documentation update
- [ ] Test improvement
- [ ] Refactoring
- [ ] Data correction (e.g., `iso_fields.json` fixes)

## Checklist
- [ ] `uv run ruff check .` passes with zero errors
- [ ] `uv run pytest tests/ -v` passes (currently 114 tests)
- [ ] Coverage stays above 80%
- [ ] All new tools are `async def` with `@with_timeout()`
- [ ] All logging uses `logging.getLogger(__name__)` (no `print()`)
- [ ] No real PANs anywhere in code, tests, or examples
- [ ] CHANGELOG.md updated under `[Unreleased]` if user-visible
- [ ] Documentation updated if behavior changed

## Testing
How did you verify this works?
- Tested via MCP Inspector with input: `...`
- Added unit test: `test_...`
- Manual test against Claude Desktop: `...`

## Related issues
Closes #
