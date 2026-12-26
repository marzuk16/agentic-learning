# Architecture conventions

## Where shared things live

Shared code is grouped by kind under `app/common/`.

| Folder | Holds | Rule |
|---|---|---|
| `common/enums/` | Every enum | One file per concern, re-exported from `__init__.py` |
| `common/constants/` | Route paths, limits, messages, header names | Plain `Final` values |
| `common/exceptions/` | `AppError` and its subclasses, plus `handlers.py` | Each error declares its `code` |
| `common/responses/` | The response envelope | Used by every JSON endpoint |
| `common/middleware/` | Trace ID | |
| `api/dto/requests/` | Request bodies | One file per feature |
| `api/dto/responses/` | Response payloads | One file per feature |

Import rules:

- `common/enums/` and `common/constants/` import nothing else from `app`.
- `common/` never imports from a feature (`rag`, `agents`, `llm`, `workflows`, `api`).
- `common/exceptions/__init__.py` does not import `handlers.py`, so code outside
  the API never pulls in FastAPI.

Agent output models (`Plan`, `Review`) stay with their agents. They describe
what the LLM must return, not an API request or response.

## No magic values

A literal with a meaning gets a name.

- A closed set of values that travels as text (JSON, database, config) is a `StrEnum`.
- Any other fixed value is a named constant: shared ones in `common/constants/`,
  ones used by a single module as a private constant at the top of that module.
- HTTP statuses come from `http.HTTPStatus`.
- Route paths come from `Routes`, in routers and in tests.

## Response envelope

```text
success:  {"data": ..., "meta": {"page": null}}
error:    {"meta": {"error": {"code", "message", "fields", "trace_id"}}}
```

- `meta.page` is filled only by paginated list endpoints.
- `fields` appears only for validation failures: `[{"field": "limit", "message": "..."}]`.
- `/chat/stream` returns plain text; a failure before the first token uses the error envelope.

## Errors

| Situation | Status | Code |
|---|---|---|
| Malformed request | 400 | `BAD_REQUEST` |
| Unknown path | 404 | `NOT_FOUND` |
| Wrong method | 405 | `METHOD_NOT_ALLOWED` |
| Input fails validation | 422 | `VALIDATION_FAILED` |
| Anything unexpected | 500 | `INTERNAL_ERROR` |
| PDF with no extractable text | 470 | `EMPTY_DOCUMENT` |
| Database unreachable | 570 | `DATABASE_UNAVAILABLE` |
| Other LLM failure | 571 | `UPSTREAM_FAILED` |
| LLM unreachable | 572 | `LLM_UNAVAILABLE` |
| LLM timed out | 573 | `LLM_TIMEOUT` |
| LLM answered with an error | 574 | `LLM_RESPONSE_INVALID` |
| Agent output could not be parsed | 575 | `AGENT_OUTPUT_INVALID` |

No two codes share a status. Generic failures use the standard HTTP status;
application failures use a number from `CustomStatus` (47x for a request that
cannot be processed as sent, 57x for a failed dependency). A test fails if a
status is reused.

- Code raises a named `AppError` subclass; only `handlers.py` builds error responses.
- The HTTP status belongs to the `ErrorCode` member, so an exception declares only its code.
- An `AppError` message is returned to the caller, so it never carries internal detail.
- An unexpected error returns a generic message; the detail goes to the logs with the trace ID.

## Adding an endpoint

1. Add the path to `Routes` in `common/constants/routes.py`.
2. Add the request and response models under `api/dto/`.
3. Add the handler in `api/routes/`: parse, delegate to a service, return `ok(...)`.
4. For a new failure, add a `CustomStatus` number, an `ErrorCode` member that uses it, and an `AppError` subclass.
5. Test the success case and each failure in `tests/unit/test_api.py`.
