# Data contracts

Every piece of the Hub is infrastructure as code, configuration in YAML, or content in the database ([D22](adr/d22-everything-as-code.md)). Each shape is a JSON Schema in [`core/schema/hub/v1alpha1/`](../../../core/schema/hub/README.md).

## Configuration (YAML in Git)

| Kind | Schema | Says |
|---|---|---|
| Workflow | `workflow.schema.json` | The steps, who each runs as, and who may run, view, approve or edit it |
| Plugin | `plugin.schema.json` | A tool server, its tools, its auth mode and who may call it |
| Source | `source.schema.json` | A connected system and how the Hub reaches it |
| Package, Skill, RuleSet, ApprovalPolicy, Routine, Form | one schema each | Bundles, procedures, rules, approvals, schedules and forms |

## Content (rows in the database)

| Record | Schema | Written when |
|---|---|---|
| Connection | `connection.schema.json` | A person, or the workspace's service identity, signs in to a tool server. Holds a secret reference, never the credential |
| Tool call | `tool-call.schema.json` | Any caller asks the gateway to run a tool |
| Tool result | `tool-result.schema.json` | The gateway answers: output, error or denied. Also the audit record |
| Handoff event | `handoff-event.schema.json` | One agent hands work to another |
| Error | `error.schema.json` | Anything fails, as RFC 9457 problem details |

## How the gateway uses them

1. A tool call arrives with its `caller`: `user:<id>` for a `runAs: requester` step or a person's own AI app, `service` for a `runAs: service` step.
2. The gateway checks the Plugin's `spec.access` for that caller, and for a workflow call the Workflow's `spec.access`.
3. It finds the caller's active Connection for the plugin. None, or expired, returns `denied` with a reconnect link.
4. Middleware checks the arguments against the tool's `inputSchema` and the tool's data policy, then calls the tool server.
5. The gateway stores the Tool result, which is the audit record.
