# Claude adapter: Chat with data

Load with [../package.md](../package.md). Shared conventions: [adapters/claude/README.md](../../../../adapters/claude/README.md).

| Setting | Claude value |
|---|---|
| Query writing | The mid tier with structured outputs: query, models used, filters, a one-line explanation |
| Data access | Only through the app connector's tools on the Hub's MCP server, as the signed-in user; no direct database connection |
| People's own AI tool | Claude apps can use the same MCP server, under the same identity and permissions (Hub D20) |
