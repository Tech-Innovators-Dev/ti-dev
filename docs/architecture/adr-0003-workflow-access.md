# ADR-0003: Workflows declare who may use them

- Status: accepted
- Date: 2026-12-17

## Context

The Hub decides who may use each workflow: who may start it, who may see its runs, who may decide its approval steps and who may change it. A tool gateway decides only which tools a person or service identity may reach. The Workflow schema had no place to record the first of these, so a workflow file said what it did but not who could use it.

## Decision

- Every Workflow carries `spec.access` with four grants: `run`, `view`, `approve` and `edit`. `run` and `edit` are required.
- Each grant is a list of subject references: `user:<id>`, `group:<name>` or `role:<name>`. Anything not granted is denied.
- People who may run a workflow see their own runs; `view` grants every run.
- An approval step's `approver` must be listed in `approve`, unless it is a `rule:` approver resolved at run time, such as the requester's supervisor.
- The Hub checks access before starting a run and before accepting an approval decision. A step runs only if both the workflow's access and the gateway's tool access allow it.

## Consequences

- Workflow files are self-describing for audit: who can do what is in the file, under version control.
- Group and role names are resolved against the client's identity provider at run time; the file holds names only.
- A schema change; the runtime repo syncs it and enforces it.
