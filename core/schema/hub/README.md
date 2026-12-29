# Hub schemas

> **Moved.** The Hub's schemas, decisions, architecture docs and default configuration are now written in the private ti-hub repo. This copy is kept for reference and no longer changes.

JSON Schema 2020-12 files for the AI Hub's resources, one per kind, under `v1alpha1/`. They follow the conventions in [docs/architecture/hub/conventions.md](../../../docs/architecture/hub/conventions.md), and the Hub's middleware validates against the same files.

| File | Kind | What it describes |
|---|---|---|
| `common.schema.json` | (shared) | Envelope metadata, names, durations, cron, money, secret references, budgets, `runAs` |
| `workflow.schema.json` | Workflow | A trigger, run budgets and steps of type agent, tool, branch, parallel or humanApproval |
| `source.schema.json` | Source | A connected system: connection, `auth.mode`, usage note, refresh schedule |
| `plugin.schema.json` | Plugin | An MCP server plus a Hub manifest: server mode, auth mode, who may call it, tools, egress allowlist, circuit breaker |
| `package.schema.json` | Package | A curated bundle: plugin version ranges, skills, workflows, rule sets, approval policy, onboarding text |
| `approval-policy.schema.json` | ApprovalPolicy | Default approvers, the routine tier as CEL conditions, promotion after unchanged approvals, blast-radius caps |
| `routine.schema.json` | Routine | A scheduled run: cron, time zone, a workflow or instructions, `runAs`, alerting |
| `rule-set.schema.json` | RuleSet | Instruction validation rules with severity and what they apply to |
| `form.schema.json` | Form | A typed form: JSON Schema fields, a layout, a data policy per field, and the workflow a submission starts |
| `skill.schema.json` | Skill | An Agent Skill folder (`SKILL.md`) with version and surfaces |
| `tool.schema.json` | (inside Plugin) | An MCP tool definition with Hub fields in `_meta`: data policy, timeout, retryable codes, idempotency, risk tier |
| `connection.schema.json` | (record) | One caller's sign-in to one tool server: status, scopes, a secret reference to the credential |
| `tool-call.schema.json` | (message) | A call to the gateway: who it runs as, the tool, its arguments, the run and step |
| `tool-result.schema.json` | (message) | The gateway's answer: output, error or denied; also the audit record |
| `handoff-event.schema.json` | (message) | The agent handoff as a CloudEvents 1.0.2 event |
| `error.schema.json` | (message) | RFC 9457 problem details with Hub extensions |

Each resource file names its schema on its first line, so editors check it as you type:

```yaml
# yaml-language-server: $schema=../../core/schema/hub/v1alpha1/workflow.schema.json
```

`python3 tooling/validate_hub.py` checks every schema, then every resource in `examples/` and `catalog/`, and every message example in `examples/messages/`. Beyond the schema it checks that step names are unique and that every jump (`next`, `default`, `onReject`, `onTimeout`, a branch case) names a top-level step, and that a Skill's folder holds a `SKILL.md` whose front matter names it. It reads YAML the 1.2 way: only `true` and `false` are booleans. It needs the pinned packages in `tooling/requirements-dev.txt`.

CEL conditions are checked as text only; the runtime compiles them.
