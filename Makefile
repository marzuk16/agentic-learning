.PHONY: install llm db-up db-down db-init run test test-integration lint format typecheck check clean

install:
	uv sync

# Local LLM server (Apple Silicon). Must match LLM_BASE_URL / LLM_MODEL in .env.
llm:
	uv run mlx_lm.server --model mlx-community/Qwen3-8B-4bit --host 127.0.0.1 --port 8080

db-up:
	docker compose up -d

db-down:
	docker compose down

db-init:
	uv run python -m scripts.create_tables

run:
	uv run uvicorn app.main:app --reload

test:
	uv run pytest

# Needs `make db-up db-init` and `make llm`.
test-integration:
	uv run pytest -m integration

lint:
	uv run ruff check .
	uv run ruff format --check .

format:
	uv run ruff check --fix .
	uv run ruff format .

typecheck:
	uv run mypy

check: lint typecheck test

clean:
	rm -rf .pytest_cache .ruff_cache .mypy_cache
	find . -name __pycache__ -type d -not -path "./.venv/*" -prune -exec rm -rf {} +
