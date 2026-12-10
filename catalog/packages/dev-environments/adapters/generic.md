# Generic adapter: Dev Environments

Copy to `adapters/<platform>.md` to write one. Load it with [../package.md](../package.md). Shared platform conventions live in the top-level [adapters/](../../../../adapters/README.md) folder.

| Core need | Find on your platform | Fallback |
|---|---|---|
| Dev agent roles with pinned models | Sub-agent definitions with a model setting | One session on the mid tier |
| Ask policy before each tool | Pre-tool hooks or a permission callback | Run with a fixed allowlist and approve every write |
| Finish only when checks pass | A stop or completion hook | The review pipeline's checks step catches it later |
| Structured session result | Headless mode with a result schema | Parse the final message |
| Sandbox and network allowlist | The platform's sandbox runtime | A container with an egress allowlist |
| Agent briefing file | The file the platform reads at session start | A README section agents are told to read |
