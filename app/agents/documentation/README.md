# agents/documentation/

**Status: placeholder. No code yet.**

## Purpose

The Documentation Agent searches existing technical documentation and writes
new documentation grounded in it.

## Example requests

- "How do I configure retries according to our docs?"
- "Write a README section explaining the ingestion pipeline."
- "Summarise what the docs say about deployment."

## Planned layout (same shape as `agents/planner`)

```text
documentation/
├── agent.py      # DocumentationAgent
├── prompts.py
└── schemas.py    # e.g. Answer(text, sources)
```

## Needs

- Retrieval already exists: `app.rag.services.SearchService`. This agent is the
  natural next one to build, since it can start as a thin layer over RAG with
  source citations.
- More loaders in `app/rag/loaders.py` (Markdown, HTML) to ingest real docs.
