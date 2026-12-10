# Claude adapter: Dev Environments

Load with [../package.md](../package.md). Shared conventions, including the tier-to-model map: [adapters/claude/README.md](../../../../adapters/claude/README.md).

## Coding connector

| Setting | Claude value |
|---|---|
| Runtime | Claude Code through the Claude Agent SDK, or `claude -p` with streaming JSON, one session per task in its own git worktree (Hub D14) |
| Sign-in | An Anthropic API key or the company's own cloud model account by default; a company's own Claude subscription only after the admin acknowledges it owns the terms risk (Hub D16) |
| Start | Plan mode; the plan posts to the thread in plain language for approval |
| Policy | An HTTP `PreToolUse` hook asks Hub policy before each tool; permission prompts go to the approver through the SDK's permission callback |
| Finish | A `Stop` hook runs the repo's tests, build and lint; the session keeps working until they pass |
| Result | JSON schema output: summary, files changed, checks run, pull request link |
| Sandbox | The sandbox runtime with a domain allowlist, or a gVisor container; refuse to run without a sandbox |
| Credentials | A proxy injects the model key and the git token; the session never sees them |
| Budgets | A turn limit and a dollar limit per task; cost recorded per client and role |
| Managed settings | Per-company managed settings fix the permission mode and blocked commands |
| Watching | Engineers may attach through tmux to watch a session live |

## Roles as subagents

Ship each role in `package.md` as a file in `.claude/agents/` with its `model` pinned from the tier map: chief-dev and implementer on Sonnet, specialist and reviewer on Opus, explorer on Haiku. Package each company's conventions (skills, hooks, subagents, MCP servers) as a Claude Code plugin generated at onboarding.

## Agent briefing file

Every repo the package creates gets an `AGENTS.md`, and a `CLAUDE.md` that imports it.
