# infrastructure/cache/

**Status: placeholder. No code yet.**

Redis is already provisioned (`docker-compose.yml`), configured (`REDIS_URL`
in `app.core.config.Settings`) and installed (`redis` package), but nothing
connects to it, so there is no client code here yet.

## Purpose

The Redis connection and the small helpers built on it.

## Candidate uses, in likely order

1. **LangGraph checkpoints** for short-term memory (see `app/memory/README.md`).
2. **Embedding cache**: skip re-embedding identical query text.
3. **LLM response cache** for deterministic (temperature 0) calls during development.
4. **Rate limiting** on the API.

## Planned layout

```text
cache/
└── redis.py    # build_redis(settings) -> Redis, plus a ping for /health/ready
```

## Rules

- Mirror `infrastructure/database/session.py`: a `build_*` function called once
  from `app.main.lifespan`, no module-level connection.
- A cache must be optional: if Redis is down the app should degrade, not fail.
