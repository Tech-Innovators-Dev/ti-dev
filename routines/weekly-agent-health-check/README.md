# Weekly agent health check

A scheduled, read-only review of a workspace's agent setup (instructions, rules, memory, skills, commands, hooks, permissions, connectors and bots). It finds friction, stale rules, waste and gaps from the past 7 days and proposes numbered fixes. It changes nothing until the owner picks.

**Status:** documented only. No live schedule is installed from this repo.

## Files

| File | What it holds |
|---|---|
| [prompt.md](prompt.md) | The run prompt, verbatim. Paste it as the scheduled task's prompt. |
| `README.md` | This file: schedule, model and install notes. |

## Recommended schedule

| Setting | Value | Why |
|---|---|---|
| When | Mondays, 8:37 AM | Start of the week; reviews the prior 7 days. |
| Time zone | `America/New_York` | Owner's working hours. |
| Cron | `CRON_TZ=America/New_York 37 8 * * 1` | Off the top of the hour, where scheduled runs often queue. |
| Model | Claude Sonnet 5.5 (`claude-sonnet-5-5`) | Lightest model that handles cross-source analysis reliably. Matches the standard tier in [rationale 12](../../docs/rationale/12-model-policy-and-spend.md). Haiku is cheaper but weaker at this. |
| Session | Fresh session per run | Each week starts clean; no carry-over context. |
| Notify | Push on finish | The owner reviews and picks proposals by number. |

## Access the run needs (read-only)

- The workspace repo: PRs, issues, review comments, commits and CI history.
- Agent session history, where the platform exposes it.
- Bot transcripts (for example Slack), only if that connector is granted to the scheduled task. Without it, the report lists transcripts under "What you couldn't see".

## Install (when ready)

1. Create a recurring scheduled task with the settings above, pointed at the target workspace repo.
2. Use [prompt.md](prompt.md) as the prompt. Where the account has the `weekly-agent-health-check` skill, the run may load it; the workspace's own playbook still wins.
3. Grant only the connectors listed under "Access the run needs".

## Governance

Follows [rationale 15](../../docs/rationale/15-scheduled-ops-and-governance.md): scheduled runs produce findings and proposals, never applied changes. Picked proposals go through a normal PR and the workspace's review gates.
