# D22: Configuration as code, contracts as schemas, content in the database

- Status: accepted
- Recorded: 2026-12-17, decided by the owner

## Decision

Everything in the Hub is one of three things, and each has one home:

| What | Home | Examples |
|---|---|---|
| Infrastructure | Infrastructure as code (Terraform or OpenTofu), one state per environment | Cloud SQL instance, VM, buckets, secrets, DNS |
| Configuration | Versioned YAML resources in Git, each checked against its schema | Workflow, Source, Plugin, Package, ApprovalPolicy, Routine, RuleSet, Skill, Form |
| Content | Rows in the database (Postgres with row-level security), each row shape published as a data contract | Runs and step state, approvals, connections, tool calls and results, form submissions, memory, audit |

Every boundary between parts of the Hub is a data contract: a JSON Schema in `core/schema/hub/`. Nothing is configured by hand in a console or stored in an undocumented shape.

## Why

- Every change to infrastructure or configuration is reviewed, versioned and can be rolled back.
- Content stays queryable, isolated per tenant (D8) and out of Git.
- Contracts let the runtime, the validators and the AI read the same shapes.

## Consequences

- Admin screens that change configuration write YAML revisions, not hidden settings.
- A new kind of content needs a data contract before a table.
