# Claude adapter

Conventions every catalog entry shares on Claude. An entry's `adapters/claude.md` adds only its own run prompt and settings. Model and feature names were current in December 2026; a run confirms them (below) before it starts.

## Tiers

| Tier | Model today | Use |
|---|---|---|
| small | Claude Haiku 5.5 (`claude-haiku-5-5`) | Collection, extraction, read-only exploring; never edits code |
| mid | Claude Sonnet 5.5 (`claude-sonnet-5-5`) | Default for analysis, implementation and chief roles |
| large | Claude Opus 5.5 (`claude-opus-5-5`) | Design, architecture, security-sensitive changes, reviews |

**Latest-model rule.** At the start of a run, check the models overview in the current Claude docs. If a newer model exists in a tier, use it and say so in the report. Pin the model on every subagent launch; a subagent never inherits its parent's model (rule `pin-model-tier-on-every-launch`).

## Dev agent roles (Hub decision D15)

| Role | Tier | Model today |
|---|---|---|
| Chief dev agent: plans, splits work, checks results | mid | Sonnet 5.5 |
| Implementer: routine features, fixes, tests | mid | Sonnet 5.5 |
| Specialist: architecture, security, migrations, stubborn bugs | large | Opus 5.5 |
| Reviewer: fresh-context review before the QA stamp | large | Opus 5.5 |
| Explorer: search, read docs, summarize | small | Haiku 5.5 |

These ship as subagent definitions with a pinned `model`. Admins change a role's model per workspace; a person can ask for a model inline for one task.

## Mechanisms

| Neutral need | Claude feature |
|---|---|
| Routine | Claude Code scheduled task in the cloud, one fresh session per firing; the owner approves it before it is created |
| Skill | Agent Skill (`SKILL.md` folder), project or account scope, or inside a plugin |
| Role with a pinned model | Subagent definition with `model` set |
| Guard before a tool runs | `PreToolUse` hook; HTTP hooks for Hub policy |
| Finish only when checks pass | `Stop` hook that runs tests, build and lint |
| Connector kinds | code-host: GitHub access on the environment, `gh api`; chat: Slack connector; tracker and usage: their connectors, read-only unless granted |
| Permission mode | `readOnly`: plan or default mode, allow rules for read tools only; never skip permissions |
| Many reads in parallel | `Explore` subagents on the small tier; dynamic workflows for larger fan-outs |
| Headless run with a result schema | `claude -p` with JSON output, or the Agent SDK |
| Report delivery | The session's final message, plus a push notification |

## Working rules for Claude sessions

The neutral rules live in the registry. These name Claude-side tools, so they live here:

- Install the pstack plugins: the `pstack-claude` port in Claude Code and other harnesses.
- Use the unslop skill when writing documentation.
- Start in poteto-mode when the task fits it: bugs, planning, features, refactoring, performance, PRs and shipping.
- Follow the registry rules `docs-layered-for-the-reader`, `decisions-in-sbar` and `confirm-before-saving-memory`.
