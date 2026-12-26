# agents/repository/

**Status: placeholder. No code yet.**

## Purpose

The Repository Agent analyses source code repositories: structure,
architecture, where something is implemented, what a change touched.

## Example requests

- "Where is authentication handled in this repo?"
- "Summarise the architecture of this service."
- "What changed in the last five commits and why?"

## Planned layout (same shape as `agents/planner`)

```text
repository/
├── agent.py      # RepositoryAgent
├── prompts.py    # system prompt and templates
└── schemas.py    # input / output models (e.g. findings with file references)
```

## Needs

- `app/tools/filesystem` and `app/tools/git` (read-only).
- Tool calling in the LLM layer (see `app/tools/README.md`).
- Optionally code-aware RAG: ingest a repository into pgvector with a
  code chunker alongside the existing PDF pipeline in `app/rag`.
