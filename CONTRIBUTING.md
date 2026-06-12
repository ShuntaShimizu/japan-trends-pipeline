# Contributing

Contributions are welcome — this project is developed with [Claude Code](https://docs.anthropic.com/en/docs/claude-code) and PRs are appreciated.

## Dev setup

```bash
pip install -r requirements.txt pytest
```

No other dependencies are required for local development.  
`ANTHROPIC_API_KEY` is optional — without it `generate_post.py` falls back to built-in templates.

## Running tests

```bash
pytest tests/ -v
```

All tests are offline and deterministic — no network access, no API keys needed.

## Commit conventions

- English, verb-first: `add`, `update`, `fix`, `remove`, `refactor`
- Examples: `add parser health workflow`, `fix encoding in analyze_trends`
- See [`skills/git_workflow.md`](skills/git_workflow.md) for the full convention

Commits in this repo are co-authored with Claude:

```
Co-Authored-By: Claude Sonnet 4.6 <noreply@anthropic.com>
```

## Project structure

See [`CLAUDE.md`](CLAUDE.md) for a map of all files and the skills docs they reference.

## Submitting a PR

1. Fork the repo and create a branch from `main`.
2. Make your changes; ensure `pytest tests/ -v` is green.
3. Open a pull request using the template — fill in the "How tested" checklist.
