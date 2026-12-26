# agentic-learning

A personal learning project for building production-style agentic AI systems,
running entirely against a local LLM on Apple Silicon.

What works today:

- **RAG over PDFs**: upload a PDF, search it by similarity, and chat with it (streamed).
- **A two-agent workflow**: a Planner drafts a plan, a Reviewer judges it, and a
  rejected plan is sent back for revision (LangGraph).
- **A provider-independent LLM layer** wired to a local MLX server.

## Technology stack

| Concern | Choice |
|---|---|
| Language / packaging | Python 3.12+ (developed on 3.14), [uv](https://docs.astral.sh/uv/) |
| API | FastAPI |
| Orchestration | LangGraph |
| LLM | Qwen3-8B-4bit served by `mlx_lm.server` (OpenAI-compatible API) |
| Embeddings | sentence-transformers (`BAAI/bge-small-en-v1.5`, 384 dimensions) |
| Database | PostgreSQL 16 + pgvector, SQLAlchemy 2 |
| Cache | Redis (provisioned, not used yet) |
| Quality | pytest, Ruff, mypy |

## Architecture

```text
            api ──────────────► workflows ──► agents ──┐
             │                                         ▼
             ├──► rag.services ──────────────────────► llm (interface)
             │         │                                ▲
             │         ▼                                │
             └──► infrastructure.database     llm.openai_compatible
                          │                             │
                          └────────► core ◄─────────────┘
                                       │
                                       ▼
                                    common
```

- **`common`** is shared by everything and imports nothing else from the app:
  enums, constants, exceptions, the response envelope and the trace-ID middleware.
- **`core`** depends only on `common`: settings and logging.
- **`llm`** defines the `LLMClient` interface. Agents and services depend on the
  interface only; `llm/factory.py` picks the provider from `LLM_PROVIDER`.
- **`agents`** are a system prompt, an output schema and a `run` method. They do
  not know about each other or about LangGraph.
- **`workflows`** wire agents into a graph with shared state, conditional
  routing, a revision limit and an execution trace.
- **`rag`** holds the pipeline (load, chunk, embed) and its use-case services.
- **`infrastructure`** holds everything that talks to an external system.
- **`api`** is HTTP only. `api/dependencies.py` is the composition root:
  long-lived objects are built once at startup in `app/main.py`, services are
  assembled per request, and routes receive them ready to use.

Errors derive from `AppError`. Each one declares an error code, which carries
its HTTP status, and they are turned into responses in one place
(`app/common/exceptions/handlers.py`): invalid input is the standard 422, and
application failures use their own statuses, such as 470 for a PDF with no
text and 572 for an unreachable LLM.

The layout rules and the response envelope are described in
[docs/architecture.md](docs/architecture.md).

## Project structure

```text
app/
├── main.py                    # app factory, lifespan
├── common/
│   ├── enums/                 # every enum, one file per concern
│   ├── constants/             # routes.py, limits.py, messages.py, http.py, units.py
│   ├── exceptions/            # base.py, llm.py, rag.py, agents.py, database.py, handlers.py
│   ├── responses/             # envelope.py
│   └── middleware/            # trace_id.py
├── core/                      # config.py, logging.py
├── llm/                       # base.py (interface), openai_compatible.py, factory.py
├── rag/                       # models, loaders, chunking, embeddings, prompts, services
├── agents/
│   ├── base.py                # structured-output agent base
│   ├── planner/               # agent.py, prompts.py, schemas.py
│   ├── reviewer/              # agent.py, prompts.py, schemas.py
│   ├── repository/            # planned (README only)
│   ├── kubernetes/            # planned (README only)
│   └── documentation/         # planned (README only)
├── workflows/                 # state.py, plan_review.py
├── infrastructure/
│   ├── database/              # session.py, models.py, repositories.py
│   └── cache/                 # planned (README only)
├── tools/                     # planned (README only)
├── mcp/                       # planned (README only)
├── memory/                    # planned (README only)
└── api/                       # dependencies.py, dto/requests, dto/responses, routes/
scripts/create_tables.py
tests/unit/                    # no network, database or model needed
tests/integration/             # real Postgres and MLX server
```

Each "planned" folder contains a `README.md` describing its purpose, intended
layout and what has to exist before it is built.

## Prerequisites

- macOS on Apple Silicon (for MLX)
- [uv](https://docs.astral.sh/uv/)
- Docker (for PostgreSQL and Redis)

## Local setup

```bash
make install            # uv sync: creates .venv and installs everything
cp .env.example .env    # then adjust if needed
make db-up              # start PostgreSQL (pgvector) and Redis
make db-init            # create the vector extension and tables
```

## Configuration

All configuration is environment-based and typed in `app/core/config.py`.
Values come from environment variables or `.env`; see `.env.example` for every
key. Unknown keys in `.env` are rejected at startup, so a typo fails loudly
instead of silently falling back to a default.

| Key | Purpose |
|---|---|
| `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL`, `LLM_API_KEY` | Which LLM endpoint and model to use |
| `LLM_TEMPERATURE`, `LLM_TIMEOUT_SECONDS`, `LLM_MAX_TOKENS` | Generation defaults |
| `LLM_NO_THINK_DIRECTIVE` | Text that switches off reasoning for structured agent output (`/no_think` for Qwen3) |
| `DATABASE_URL` | PostgreSQL connection (required) |
| `EMBEDDING_MODEL`, `EMBEDDING_DIM` | Embedding model and its vector width |
| `CHUNK_SIZE`, `CHUNK_OVERLAP`, `TOP_K` | RAG tuning |
| `WORKFLOW_MAX_REVISIONS` | How often a rejected plan may be redrafted |

`EMBEDDING_DIM` sets the width of the `chunks.embedding` column when the table
is created. Changing the embedding model means recreating that table.

## Connecting the local MLX server

```bash
make llm
# same as:
# uv run mlx_lm.server --model mlx-community/Qwen3-8B-4bit --host 127.0.0.1 --port 8080
```

The app talks to it through the OpenAI-compatible API at
`LLM_BASE_URL=http://127.0.0.1:8080/v1`. To point at another OpenAI-compatible
endpoint, change `LLM_PROVIDER`, `LLM_BASE_URL`, `LLM_MODEL` and `LLM_API_KEY`
in `.env`; no code changes are needed.

## Running

```bash
make run                # http://127.0.0.1:8000, interactive docs at /docs
```

| Method and path | Purpose |
|---|---|
| `GET /health` | Liveness |
| `GET /health/ready` | Database reachable |
| `POST /documents/upload` | Ingest a PDF (multipart field `file`) |
| `POST /search` | Similarity search: `{"query": "...", "limit": 5}` |
| `POST /chat/stream` | Answer from ingested documents, streamed: `{"question": "..."}` |
| `POST /workflows/plan-review` | Plan and review: `{"request": "..."}` |

Every JSON endpoint answers in one envelope; `/chat/stream` is plain text.

```text
success:  {"data": ..., "meta": {"page": null}}
error:    {"meta": {"error": {"code": "EMPTY_DOCUMENT", "message": "...", "trace_id": "..."}}}
```

The trace ID is also returned in the `X-Trace-Id` header and written on every
log line of that request.

```bash
curl -F "file=@paper.pdf" localhost:8000/documents/upload
curl -N -H 'content-type: application/json' \
     -d '{"question": "What is the paper about?"}' localhost:8000/chat/stream
curl -H 'content-type: application/json' \
     -d '{"request": "Add a /metrics endpoint to a FastAPI service"}' \
     localhost:8000/workflows/plan-review
```

## Tests and code quality

```bash
make test               # unit tests: no services required
make test-integration   # needs `make db-up db-init` and `make llm`
make lint               # ruff check + format check
make typecheck          # mypy
make check              # lint + typecheck + test
```

Unit tests replace the LLM with a scripted fake (`tests/fakes.py`) and never
read your `.env`.

## Docker

`Dockerfile` builds the API only. MLX needs Apple Silicon, so the model server
stays on the host:

```bash
docker build -t agentic-learning .
docker run --rm -p 8000:8000 \
  -e DATABASE_URL=postgresql+psycopg://agentic_user:agentic_password@host.docker.internal:5432/agentic_db \
  -e LLM_BASE_URL=http://host.docker.internal:8080/v1 \
  agentic-learning
```

## Roadmap

1. **Tool calling** in the LLM layer, then `app/tools` (filesystem, git; read-only first).
2. **Documentation agent** on top of the existing retrieval, with source citations.
3. **Repository agent** using the filesystem and git tools.
4. **Memory**: a LangGraph checkpointer for resumable runs and human approval.
5. **MCP** servers exposing the tools, and a client for external servers.
6. **Kubernetes agent** with read-only cluster tools.
7. **Alembic** migrations in place of `scripts/create_tables.py`.
8. Observability: request ids, tracing, evaluation of agent output.

The learning plan this project follows is in `docs/roadmap.md`.
