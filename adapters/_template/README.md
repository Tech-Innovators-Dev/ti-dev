# <Platform> adapter

Copy this folder to `adapters/<platform>/` and fill every row with that platform's newest native feature. Where it has none, write the fallback and say what is lost.

## Tiers

| Tier | Model today | How a run confirms the newest |
|---|---|---|
| small | | |
| mid | | |
| large | | |

## Mechanisms

| Neutral need | Native feature | Fallback |
|---|---|---|
| Routine (scheduled run, fresh session) | | OS scheduler or CI job that starts a headless run |
| Skill | | A prompt file loaded on demand |
| Role with a pinned model | | One session, no helpers |
| Guard before a tool runs | | Version-control hooks |
| Connector kind (code-host, chat, tracker, usage) | | The owner exports the data |
| Permission mode (readOnly, readWrite) | | Documented prompts |
| Report delivery | | A file in the run's output |

## Rules this platform enforces natively

List registry rule ids (`core/rules/registry.toml`) and the native setting that enforces each.
