# mcp/

**Status: placeholder. No code yet.**

## Purpose

Model Context Protocol integration, in both directions:

- **Servers** expose this project's tools (`app/tools`) to external MCP clients
  such as an IDE or a desktop assistant.
- **Clients** connect to third-party MCP servers and surface their tools to our
  agents as ordinary `app/tools` tool objects.

## Planned layout

```text
mcp/
├── servers/
│   ├── filesystem_server.py   # wraps tools/filesystem
│   └── git_server.py          # wraps tools/git
└── client.py                  # connect to an MCP server, list tools, adapt them
```

## Rules

- This package is a transport adapter only. The logic lives in `app/tools`;
  an MCP server here should be a few lines of registration per tool.
- Agents never talk MCP directly; they only see tools.

## Needed before this is built

- `app/tools` must exist first.
- Adds the `mcp` Python SDK as a dependency.
