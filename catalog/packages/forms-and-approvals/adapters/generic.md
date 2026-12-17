# Generic adapter: Forms and Approvals

Copy to `adapters/<platform>.md` to write one. Load it with [../package.md](../package.md). Shared platform conventions live in the top-level [adapters/](../../../../adapters/README.md) folder.

| Core need | Find on your platform | Fallback |
|---|---|---|
| Tiers per role | The platform's small and mid models | Everything on the mid model |
| Structured output for drafts and summaries | A response schema | Validate the parsed reply against the schema |
| Tool calls through the Hub | The Hub's tool server, connected as a remote tool source | Call the Hub's API from a script step |
