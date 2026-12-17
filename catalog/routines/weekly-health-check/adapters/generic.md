# Generic adapter: weekly agent health check

Use this for any platform that has no adapter yet, and copy it to `adapters/<platform>.md` to write one. Shared conventions for a platform go in the top-level [adapters/](../../../../adapters/README.md) folder. Load it with [../routine.md](../routine.md). Fill each row with that platform's newest native feature; if it has none, use the fallback and record the gap in the report under "What you couldn't see".

| Core need | Find on your platform | Fallback |
|---|---|---|
| Scheduler, fresh session per run | Cloud or desktop scheduled agent runs | OS scheduler or CI scheduled job that starts a headless run |
| Tier map (small, mid, large) | The platform's small, mid and large models | Run everything on the mid model |
| Pinned model on helpers | Per-helper model setting | One session, no helpers |
| Parallel read-only helpers | Subagents, background agents, workflows | Sequential collection in one session |
| Code host history | Native integration or CLI, read-only | Exported pull request and CI data |
| Session logs | Where the platform stores transcripts and usage | The owner exports them |
| Bot transcripts | Chat connector, read-only | The owner exports them |
| Permission config | Allow, ask and deny rules; trust settings | Document the prompts seen; propose rules in prose |
| Guards | Pre-action hooks or checks | Version-control hooks |
| Instruction and memory files | Every file the platform loads at session start | List what loads, from the platform docs |
| Automated review gate | Review bot or review command | Human review checklist |
| Report delivery | Run output, push or in-app notification | A file in the run's output only |
| Platform updates (step 3.10) | Official changelog and docs index | Release notes page |

Keep the core's guardrails unchanged: read-only until the owner picks, never loosen a gate, redact, and humans merge.
