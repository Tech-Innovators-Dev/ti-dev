# Claude adapter: server monitoring

Load with [../routine.md](../routine.md). Shared conventions: [adapters/claude/README.md](../../../../adapters/claude/README.md).

| Setting | Claude value |
|---|---|
| Where | The checks run as a plain script on the server's own scheduler or the Hub's routine scheduler, not in a model session. Only an alert starts a session. |
| Alert session | `claude -p` on the small tier with the check output as input and a JSON result schema: summary, likely cause, suggested next step. |
| Delivery | Slack connector to the ops channel when granted; otherwise a push notification. |
