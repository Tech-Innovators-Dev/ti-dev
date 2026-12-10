# Claude adapter: weekly agent health check

Load this with [../routine.md](../routine.md). The core says *what*; this says *how* on Claude. Shared Claude conventions (tiers, the latest-model rule, mechanisms) are in [adapters/claude/README.md](../../../../adapters/claude/README.md); this file adds only what is specific to this routine. Where this adapter and the workspace's own playbook differ, the playbook wins. Feature names below were current in December 2026; step 3.10 keeps them current.

## Run setup

| Setting | Claude value |
|---|---|
| Where | Claude Code scheduled task in the cloud, one fresh session per firing, in the environment that has the workspace repo. |
| Schedule | `CRON_TZ=America/New_York 37 8 * * 1` (Mondays 8:37 AM New York). The owner approves it before it is created. |
| Main model | The mid tier (Sonnet 5.5 today). Tiers per step are in `entry.yaml`. |
| Notify | Push notification on finish. Email only if the owner asks. |
| Connectors | Only those in `entry.yaml`: the code host (GitHub access on the environment), plus Slack, the tracker or usage connectors if the owner grants them to the scheduled task. |
| Skills | Load the workspace's project skill if present, then the account skill `weekly-agent-health-check` if present. Both defer to the workspace playbook. |
| Permissions | Read-only. Plan or default permission mode; no `--dangerously-skip-permissions`. Allow only read tools, `gh api` GET calls and read-only shell. |

## Step mapping

**Step 0, decide.** Use `gh api` to count commits and PRs since the last report, and `list_sessions` (or the local transcript folder) for new sessions. Read the stop flag file the workspace names. Skip in one line if nothing is new.

**Step 1, snapshot.** Fan out with parallel `Explore` subagents on Haiku, one per source, each returning counts, ids and short redacted excerpts only. For larger audits, a dynamic workflow (`/workflows`) runs the fan-out as a rerunnable script. Sources:

- **Code host:** `gh api` REST only. PRs, reviews, review comments, check runs per head SHA, Claude Code Review findings and Bugbot findings, Claude Approvals and PR Steward runs. Page with `per_page=100&page=N`.
- **Session logs:** local transcripts under `~/.claude/projects/` (JSONL), cloud and Projects sessions via `list_sessions` and `get_session`. Look for permission prompts and denials, hook blocks, tool errors, user corrections, and the model per message.
- **Spend:** `/cost` and `/context` output in transcripts, the analytics dashboard, OpenTelemetry exports, and gateway spend limits where set.
- **Bot transcripts:** the Slack connector (`slack_search_public_and_private`, `slack_read_channel`, `slack_read_thread`), read-only.
- **Workspace files:** `CLAUDE.md`, `AGENTS.md`, `.claude/rules/`, auto memory, `.claude/skills/`, `.claude/agents/`, `.claude/commands/`, `settings.json` and `settings.local.json` (allow, ask, deny), managed settings, auto mode trust rules, hooks, `.mcp.json`, installed plugins and mods, `REVIEW.md`, Claude Approvals policy files, and bot system prompts. Compare these with other agents' files (`.cursor/rules`, Codex and Copilot instructions) for rules missing on one side.
- **Checkout:** `git status`, `git stash list`, `git worktree list`, merged or closed branches via `gh api`, and long-running processes started by agents.

**Step 2 to 3, measure and find.** Run on the main Sonnet session over the subagent summaries. Keep raw transcripts out of the main context.

**Step 3.10, platform updates.** Read the Claude Code changelog and the docs index (`https://code.claude.com/docs/llms.txt`, "What's new" pages) for anything released since last week's report. Propose adopting a feature only where it removes a finding: for example a hook or auto mode rule that replaces repeated prompts, a skill or subagent for a repeated job, `/goal` for loops that never finish, the advisor tool instead of running a whole session on Opus, `/code-review` or ultrareview as a gate, PR Steward for CI fixes, or worktree isolation for colliding sessions.

**Step 4, design.** Launch one subagent pinned to Opus 5.5, or use the advisor tool, with the findings only. Express each change in Claude-native form: a `settings.json` permission rule, an auto mode allow or block rule, a hook (for example a `PreToolUse` guard), a skill, a subagent with a pinned model, a `CLAUDE.md` or rule edit, a connector removal, or a Claude Approvals policy change.

**Step 5, report.** The session's final message is the report, in the core's format. In a Claude Project thread, post it in the thread; otherwise it arrives with the push notification. Do not post to Slack or GitHub.

## After the owner picks

Apply picked items on a `claude/` branch in a worktree, open a draft PR, and subscribe to its activity. It is ready only when CI is green, Code Review or Bugbot has reviewed the head commit with every finding resolved, and Claude Approvals passes where used. A human merges.
