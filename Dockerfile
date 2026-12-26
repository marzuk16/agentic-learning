# API image. The LLM is not part of it: MLX needs Apple Silicon, so the model
# server runs on the host and the container reaches it through LLM_BASE_URL
# (e.g. http://host.docker.internal:8080/v1).
FROM python:3.14-slim

COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

WORKDIR /srv

# Dependencies first, so this layer is cached until the lock file changes.
# Only runtime dependencies: no dev tools, no MLX.
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-default-groups

COPY app ./app
COPY scripts ./scripts

RUN useradd --create-home appuser
USER appuser
ENV PATH="/srv/.venv/bin:$PATH" \
    HF_HOME=/home/appuser/.cache/huggingface

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
