# Level 4: Conventions

Every file, message and interface follows a published standard, so people, the AI and off-the-shelf tools read the same shapes. The JSON Schemas are in [`core/schema/hub/`](../../../core/schema/hub/README.md).

| Area | Convention |
|---|---|
| Where things live | Infrastructure as code, configuration as YAML in Git, content as database rows; every shape is a JSON Schema ([D22](adr/d22-everything-as-code.md), [data contracts](data-contracts.md)) |
| Config files | Kubernetes resource envelope: `apiVersion`, `kind`, `metadata`, `spec`, `status`. Kinds: Workflow, Source, Plugin, Package, ApprovalPolicy, Routine, RuleSet, Skill, Form |
| YAML | YAML 1.2.2, `.yaml` extension, two-space indent, `true` and `false` only, quoted times, cron strings and versions |
| Validation | JSON Schema 2020-12, one schema per kind and `apiVersion` |
| Keys and names | camelCase keys and enum values; kebab-case names (RFC 1123 labels); UPPER_SNAKE_CASE error codes |
| Versions | SemVer 2.0.0 for plugins, packages, skills and the API; `v1alpha1`, `v1beta1`, `v1` for file schemas; an integer revision set by the Hub for client config |
| Time | RFC 3339 timestamps in UTC; ISO 8601 durations such as `PT24H`; IANA time zone names |
| IDs | UUIDv7 for runs, events and errors |
| Schedules | Five-field cron plus a `timeZone` field |
| Conditions | CEL expressions |
| Money | ISO 4217 code with the amount as a decimal string |
| Secrets | References only: store, key and optional property |
| HTTP API | OpenAPI 3.2 generated from route schemas |
| Errors | RFC 9457 problem details |
| Events and webhooks | CloudEvents 1.0.2; Standard Webhooks signatures |
| Tracing | OpenTelemetry GenAI semantic conventions, version pinned; W3C Trace Context |
| Workflow access | `spec.access` on every Workflow: `run`, `view`, `approve` and `edit`, each a list of `user:`, `group:` or `role:` references. Anything not granted is denied. The Hub enforces it; the tool gateway governs only tool access |
| Identity | OpenID Connect; OAuth 2.1 profile; SCIM 2.0; Token Exchange (RFC 8693); WebAuthn passkeys |
| Tools and agents | MCP 2026-07-28, Agent Skills, AGENTS.md, A2A 1.0 |
| Infrastructure as code | Terraform or OpenTofu, one state per environment |
| Commits | Conventional Commits 1.0.0 for every commit the Hub writes |

Examples use `hub.example.com` as the API group and `com.example.hub` as the reverse-DNS prefix until the product has its own domain.

## Tool-call trace record

Every tool call is an OpenTelemetry span with `gen_ai.operation.name` set to `execute_tool` and the standard `gen_ai` attributes for the tool and model. Hub fields sit under the `com.example.hub.` attribute namespace:

| Attribute | Holds |
|---|---|
| `com.example.hub.workspace` | Workspace name |
| `com.example.hub.workflow_id`, `com.example.hub.step` | Run and step |
| `com.example.hub.role` | Stable role ID |
| `com.example.hub.data_decision` | The data policy applied: none, optIn or always |
| `com.example.hub.approval_decision` | Not needed, approved, rejected or waiting |
| `com.example.hub.error_code` | The error code, when the call failed |

Tool arguments and results are recorded only where the workspace data policy allows. Spans never carry prompt content or personal data.
