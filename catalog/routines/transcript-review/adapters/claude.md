# Claude adapter: transcript review

Load with [../routine.md](../routine.md). Shared conventions: [adapters/claude/README.md](../../../../adapters/claude/README.md).

| Setting | Claude value |
|---|---|
| Where | Claude Code scheduled task in the cloud, nightly, fresh session. |
| Sources | Local transcripts under `~/.claude/projects/` (JSONL) and cloud sessions via `list_sessions` and `get_session`, read-only. |
| Redaction | A deterministic script first; the small tier only for what the script flags as uncertain. |
| Weekly summary | The session's final message, plus a push notification; the weekly health check reads it as input. |
