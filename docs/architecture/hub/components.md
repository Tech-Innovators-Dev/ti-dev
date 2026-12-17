# Level 3: Components

Inside the runtime, a Project Manager agent plans, the workflow runtime runs steps, middleware enforces every rule, and packages decide which tools exist.

## Orchestration

- **Project Manager agent.** Receives every event (chat, webhook, routine), triages, answers read-only questions, and delegates every change. It never changes anything itself. Customers can rename it; traces use a stable role ID.
- **Specialized agents.** Each gets a scoped prompt, only the tools permitted for that user and task, the memory slices it needs, and for coding an isolated worktree.
- **Structured handoffs.** Agents talk only through a schema-validated handoff object carried as a CloudEvent.

## Agent loop

A thin loop inside the API server on a provider-neutral SDK: build the context, call the role's model, send each tool call through middleware, save the turn, repeat until the output passes the step's schema or a budget runs out. Budgets cover turns, tokens, cost and time per step. Writes carry idempotency keys. Coding steps are the exception: they run Claude Code through the coding connector ([D14](adr/d14-coding-runtime.md)).

## Workflow runtime

Every client workflow is versioned YAML, not code ([D11](adr/d11-workflow-format.md)).

- Step types: `agent`, `tool`, `branch`, `parallel`, `humanApproval`.
- Each step names whose identity it uses: `runAs: requester` or `runAs: service`. Steps a person starts default to requester; webhooks, routines and monitoring default to service.
- An edit makes a new revision; a run finishes on the revision it started with.
- Lifecycle: draft, validated, active, retired. An admin approves before a workflow goes active.
- People see numbered plain-language steps; the YAML is for admins, developers and the AI.

## Tool gateway

Built into the API server ([D21](adr/d21-gateway-built-in.md)). It serves the Hub's tools over MCP to workflow steps and to people's own AI apps, checks who may call each tool server, picks the caller's stored connection, and records every call. Its shapes are in [data-contracts.md](data-contracts.md).

## Middleware

The control boundary. For each call: resolve the tool in the workspace, validate against its schema, check data and approval policy, invoke the adapter. It rejects any call that fails the schema before the adapter runs.

## Plugins, packages and workspaces

| Part | Contains | Key rule |
|---|---|---|
| Plugin | MCP tool definitions, an adapter or vendor MCP server, a data policy | Loaded only when enabled; versioned on its own |
| Package | Plugins, Agent Skills, default steps, rules | Curated; uses only plugins that passed the test harness |
| Workspace | The enabled tools for a team, workflow or channel | Only enabled tools are present |

## Approvals

Every change is sorted into a risk tier before anyone is asked: routine (applies under a pre-approved policy with Undo), standard (one click on a plain-language summary), high risk (full plan, named approver, signature where a preset requires one). An approval records a hash of the exact content it approved; any change voids it. Only a person's own verified approval authorizes a gated action; a relayed answer never does, and silence is never consent.

## Identity and memory

User-first sessions, per-user tool grants in an encrypted store, a service identity for unattended work, and per-user memory and preferences ([D20](adr/d20-user-first-sessions.md)). Company memory is tenant-scoped RAG in Postgres with pgvector ([D8](adr/d08-tenancy.md)). Nothing is saved to memory until the person confirms.

## Routines

Each routine wakes the Project Manager under the same rules as chat. Three ship by default:

| Routine | Default |
|---|---|
| Server monitoring | Health check every 5 minutes, alert after 2 failures in a row; a tool step with no model call |
| AI context | Refresh after each merge, plus nightly |
| Transcript | Nightly: redact, analyze, keep 30 days, weekly summary |

## Instruction validation

A rule set checks agent prompts, skills and rules against best practice and each tool's own guidance. It runs on every new or changed instruction, blocks a change that fails a required check, and sweeps weekly. This repository's `tooling/` and weekly health check routine are its first form.

## Coding connector

A worker on the client's dev-environment server runs Claude Code through the Agent SDK, one session per task in its own worktree and sandbox. Hooks ask Hub policy before each tool, permission prompts go to the approver in chat, a Stop hook runs tests, build and lint before the session may finish, and the session returns a structured result. Each dev agent role has its own recommended model ([D15](adr/d15-coding-models.md)).
