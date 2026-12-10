# Weekly agent health check

Platform-neutral core. Each platform's adapter in `adapters/` maps the steps below to that platform's newest native tools; load the adapter for the platform you run on before you start. If the workspace has its own playbook or project procedure, load it too: its rules and gates win over this routine and the adapter.

## Goal

Make the agent setup in this workspace leaner, cheaper, more accurate and less demanding of the owner's attention each week. The setup means agent instructions, rules, memory, procedures, commands, guards, permission settings, connectors, model choices and any bots that run on them.

## Guardrails

1. **Read-only until the owner picks.** Change nothing, post nothing as a bot, open no issues or pull requests, create or change no schedule. Read-only commands and queries are fine.
2. **Never loosen a gate.** Proposals may remove prompts for safe dev work (local, staging, worktrees, read-only production where the owner granted it). Production writes, deploys, merges, secrets, identity and access, schedules, spend, destructive version-control commands and anything customer-facing keep asking.
3. **Redact.** Strip secrets and customer personal data before analysis. Quote only the shortest excerpt that proves a point, with its date and source.
4. **Respect the stop flag.** If the workspace emergency stop is set, or unreadable, record a skip and end.
5. **Stay in budget.** Honor the turn cap, the per-run cost cap and the monthly limit in `entry.toml`. If a cap would be exceeded, stop collecting, report what you have and say what was cut.
6. **Humans merge.** Every picked change goes through a pull request that is not ready to merge until the workspace's review gates pass, including a clean automated review of the head commit with every finding resolved. No agent merges it.
7. **One session per set of files.** Do not start picked changes while another session edits the same files.

## Step 0. Decide whether to run (no model needed)

A script or a cheap check decides first. Skip, and say so in one line, when any of these hold:

- No new agent activity (commits, pull requests, sessions, bot messages) since the last report.
- The stop flag is set or unreadable.
- The monthly limit is spent.

## Step 1. Snapshot (collect tier)

Session logs are short-lived, so capture the week before judging it. Look back 7 days, or to the last report if it is older. Gather, per source, only counts, identifiers and short redacted excerpts:

| Source | What to collect |
|---|---|
| Last week's report | Its metrics, its proposals and which the owner picked. |
| Code host | Merged and open pull requests, review and review-bot findings, required check results on each head commit, reverts, issues. |
| Build and CI history | Failures, re-runs, slow or flaky jobs, gate scripts that errored. |
| Agent session logs | Corrections, repeated instructions, permission prompts and denials, guard fires, tool errors, loops, redone work, model used per run, starting context size, spend. |
| Bot transcripts | Each bot's wrong or invented answers, punts, rule breaks, users who rephrased or gave up, slow or failed replies, actions that should have needed approval. |
| Workspace files | Instruction and rule files for every agent and bot, memory, procedures, commands, guards, permission settings, connector lists. |
| Checkout state | Branch and freshness of the main checkout, uncommitted or stashed work, leftover worktrees and branches, stale claims and locks, long-running processes. |
| Tracker (if connected) | Drift between the fleet's own ledger and the tracker. |

Fan this out to parallel read-only helpers where the platform has them, so the main context holds only the summaries.

## Step 2. Measure last week's experiments (analyze tier)

For each change the owner picked last week, compare its kill metric against the baseline in last week's report. Verdict: keep, extend the time box, or revert. A revert is a proposal like any other.

## Step 3. Find (analyze tier)

Check each area. Keep only findings worth acting on.

1. **Friction.** A person corrected an agent, repeated an instruction, or kept approving the same kind of step; review findings that kept coming back; agents that looped or redid finished work.
2. **Bot quality.** The bot-transcript patterns above, per bot, with where better instructions, knowledge or tools would fix them.
3. **Permission prompts.** Each prompt and denial this week, how often, and why. Map each to the rule in guardrail 2 and propose matching allow-list and guard changes.
4. **Instructions and memory.** Rules that are stale, contradict or repeat each other, or no longer match the work. Rules present in one agent's or bot's files and missing from another's. Anything explained by hand more than once. Any procedure or extension whose defaults could let an agent skip an approval gate.
5. **Checkout and branch health.** The checkout-state items above. A stale main checkout means sessions load stale rules.
6. **Waste.** Anything loaded into every session or bot turn that rarely earns its cost: oversized instruction files, stale reminders, unused connectors, unused procedures, models heavier than the job needs. Note starting context sizes.
7. **Gate compliance.** Pull requests merged without the required checks on their head commit; gate scripts that fail.
8. **Spend and outcomes.** Spend against the caps, split by tier and main versus helper sessions; runs on a model their tier does not map to; reverts, rework rounds, lead time, owner-wait time.
9. **Gaps.** A repeated multi-step job that should become a procedure, command, guard or script. A finding that recurs across weeks is a candidate rule, lint or guard.
10. **Platform updates.** New native features of this platform, released since the last report, that would remove a finding above. The adapter says where to look.

## Step 4. Frame proposals (design tier)

Escalate to the design tier only when there is at least one proposal. Frame each as a reversible experiment:

- **Evidence:** pull request, issue, file and line, or a dated redacted excerpt.
- **Change:** exactly what file or setting changes, and how.
- **Payoff:** time, cost, accuracy or owner attention saved, estimated.
- **Metric and time box:** what confirms or kills it, and by when.
- **Rollback:** how to undo it.

Be bold in ideas, never in permissions.

## Step 5. Report

Plain words, bottom line first:

1. **Bottom line** in two or three lines.
2. **Scorecard:** this week against last week for spend, prompts, corrections, gate misses, reverts and starting context size, where visible.
3. **Last week's experiments:** keep, extend or revert, with the metric.
4. **Proposals,** numbered across the report so the owner can pick by number, grouped as **Fix**, **Remove**, **Add** and **Needs your call**, each with the fields from step 4.
5. **What you couldn't see,** and why.

If nothing is worth changing, reply only: "No changes proposed this week." Then wait. The owner picks; only picked proposals are applied, the normal way for this workspace.

## First run only

If the workspace has no weekly schedule for this routine yet, propose one from `entry.toml` (day, time, time zone, tiers, budget, connectors) and wait for the owner's approval before creating it.
