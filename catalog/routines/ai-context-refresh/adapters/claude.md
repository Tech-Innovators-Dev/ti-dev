# Claude adapter: AI context refresh

Load with [../routine.md](../routine.md). Shared conventions: [adapters/claude/README.md](../../../../adapters/claude/README.md).

| Setting | Claude value |
|---|---|
| Nightly pass | Claude Code scheduled task in the cloud, one fresh session per firing, in the environment that has the project repos. |
| After a merge | A GitHub Actions workflow on push to the default branch that runs Claude Code headless with this routine and the merge's diff. |
| Files it keeps current | `CLAUDE.md`, `AGENTS.md`, `.claude/skills/`, `.claude/agents/` (with a pinned `model` per subagent), `.claude/rules/`. |
| Output | A draft PR on a `claude/` branch per repo; subscribe to its activity. A human merges. |
