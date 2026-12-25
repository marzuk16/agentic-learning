# tools/

**Status: placeholder. No code yet.**

## Purpose

Capabilities an agent can invoke to act on the world: read a file, run `git log`,
query the Kubernetes API. A tool is a plain typed Python function with a name, a
description and a pydantic input schema, so the same function can be called
directly in a test, bound to an LLM for tool calling, or exposed over MCP.

## Planned layout

```text
tools/
├── base.py          # Tool definition: name, description, input schema, callable
├── filesystem/      # read_file, list_directory, search_text (read-only first)
├── git/             # log, diff, blame, show
└── kubernetes/      # get/describe resources, read manifests, fetch pod logs
```

## Rules

- Tools do not import agents or workflows. Agents receive the tools they may use
  through their constructor.
- Start read-only. Anything that writes, deletes or runs commands must go
  through a human-approval step in the workflow.
- Every tool validates and confines its inputs (e.g. filesystem tools are
  restricted to an allowed root directory).

## Needed before this is built

Tool calling requires the LLM layer to send tool schemas and parse tool calls.
`app.llm.base.LLMClient` does not support that yet: either extend it with a
`tools=` parameter or add a LangChain chat-model adapter (`langchain-openai`).
