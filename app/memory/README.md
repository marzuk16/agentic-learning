# memory/

**Status: placeholder. No code yet.**

## Purpose

What the system remembers between steps and between conversations.

- **Short-term memory**: the state of one workflow run or conversation thread
  (messages so far, intermediate results). In LangGraph this is a
  *checkpointer*. It is also what makes human-in-the-loop possible: the graph
  pauses at an interrupt, the state is saved, and the run resumes after approval.
- **Long-term memory**: facts worth keeping across conversations (user
  preferences, earlier findings), stored in Postgres and retrieved by
  similarity through pgvector.

## Planned layout

```text
memory/
├── short_term.py    # build the LangGraph checkpointer (Postgres or Redis backed)
└── long_term.py     # store / recall memories via infrastructure.database
```

## Integration point (already in place)

`app.workflows.plan_review.build_plan_review_graph(..., checkpointer=None)`
accepts a checkpointer. Building one here and passing it in from
`app.main.lifespan` enables persistence and interrupts without changing the graph.

## Needed before this is built

- A checkpointer package (`langgraph-checkpoint-postgres` or
  `langgraph-checkpoint-redis`) as a new dependency.
- A thread/conversation id in the API so a run can be resumed.
