Weekly agent health check (generic, any workspace)

Goal: make the agent setup in this workspace leaner and more reliable each week. The setup means the agent instructions, rules, memory, skills, commands, hooks, permission settings, connectors, and any bots that run on them. Run this from a session that can read this workspace's repo, history and bot transcripts. If this workspace has its own playbook or project skill, load it too. Its rules and gates win over this prompt.

Scope
Look back over the past 7 days of agent work, using every record you can reach: PRs, issues, review and Bugbot comments, commits, CI/build history, agent session history (Claude Code, Cursor, others), and bot transcripts (chat logs from Slack or other channels where the workspace's bots talk to people). Find what would make next week's sessions faster, cheaper, more accurate, or need less of the owner's attention.

What to check
1. Friction. Spots where a person corrected an agent, repeated an instruction, or kept approving the same kind of step. Also review or Bugbot findings that kept coming back, and agents that went in circles or redid finished work.
2. Bot transcripts. For each bot (dev bots and product bots alike): wrong or made-up answers, questions it should have answered but punted on, answers that ignored its own rules, users who rephrased or gave up, slow or failed replies, tool errors, and anything it said or did that should have needed approval. Quote short snippets with date and channel as evidence. Note where better instructions, knowledge or tools would fix the pattern.
3. Permission prompts. List the prompts and denials sessions hit this week, how often, and why. Rule: work in staging, local or a worktree, and read-only access to production, should run without prompts. Production writes, deploys, merges, secrets, IAM, scheduler or cost changes, destructive git, and anything customer-facing keep asking. Propose allow-list and guard changes that match.
4. Instructions and memory. Rules that are stale, contradict each other, repeat each other, or no longer match how the work is done. Rules in one agent's files that are missing from another's (Claude, Cursor, bot system prompts). Anything explained by hand more than once that should be written down. Any plugin or skill whose defaults could let an agent skip an approval gate.
5. Checkout and branch health. Whether the main checkout is on the default branch and current, so sessions load the latest rules. Uncommitted or stashed work, leftover worktrees and branches from merged or closed PRs, stale agent claims, and long-running processes nobody needs.
6. Waste. Anything loaded into every session or bot turn that rarely earns its cost: oversized instruction files, stale reminders, unneeded connectors, models heavier than the job needs (lightweight models for checks and pass-throughs, stronger models only for hard work). Note starting token counts where visible.
7. Gate compliance. PRs merged this week without the workspace's required checks (for example a clean Bugbot review on the head commit, or Verify). Scripts or tools behind those gates that fail.
8. Gaps. A repeated multi-step job that should become a skill, command or script.

Rules for this session
- Until the owner picks, this is analysis only. Change nothing, post nothing as a bot, and open no issues or PRs. Read-only commands and queries are fine.
- Proposals may streamline approvals for safe dev work, but never loosen production, data, customer-facing or approval gates.
- Keep transcript evidence minimal: quote only what proves the point, and leave out customer personal data and secrets.
- Any change the owner picks goes through a PR that isn't ready to merge until the workspace's review gates pass. Where Bugbot is used, Bugbot must have reviewed the latest commit and every finding, of any severity, must be resolved.
- One session per set of files: don't start picked changes while another session is editing the same files.

Report (plain words, bottom line first)
1. A two- or three-line bottom line.
2. Each proposal with its evidence (PR, issue, file, transcript snippet or date), what would change, and the payoff. Group them as Fix, Remove, Add and Needs your call, and number them so the owner can pick by number.
3. What you couldn't see, and why.
Leave out anything not worth acting on. If nothing is worth changing this week, reply only "No changes proposed this week." Then wait: the owner picks which proposals to apply, and only those get done, the normal way for this workspace.

Setup (first run only)
If this workspace has no weekly trigger for this check yet, propose one (for example Monday morning, on the lightest model that can show the prompt) and wait for approval before creating it.
