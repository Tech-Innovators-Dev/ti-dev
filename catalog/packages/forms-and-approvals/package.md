# Forms and Approvals

Platform-neutral core. Load the adapter for your platform from `adapters/` first. Staff fill in custom forms on a phone or in chat, approvals go to the right people by rules read from the org graph, and the approved result lands back in the company's system of record. Every part is general: no company-specific code.

## What it adds to the core

| Need | Core part | New or reused |
|---|---|---|
| User list from an existing system | Directory sync with that system as the system of record | New: directory sync |
| Supervisors, site supervisors, sites | Org graph: people, sites, regions, reporting lines, roles | New core service |
| Custom forms | [Form](../../../core/schema/hub/README.md) resources built in the web admin UI, or drafted from a plain-language description | New |
| Approvals to supervisors | Workflow engine, with approvers given as routing rules | New: routing rules |
| Notifications and approval buttons | Chat, email and the web approvals queue | Reused |
| Record of who approved what | Audit trail, and electronic signatures where a form needs them | Reused |
| Results back in the source system | Connector write-back | Reused pattern |
| Starting settings for many sites | The multi-site operations preset | New preset |

## Directory sync

Two modes. **System of record:** an existing system owns the user list, and the Hub syncs people and their attributes one way. **Candidate:** the Hub gathers people from connected tools and an admin picks who joins. Only approved form results are written back.

## Forms

Each form is a versioned schema (the same JSON Schema the Hub uses for tools) plus a layout, and every field carries a data policy: none, optIn or always. A new version publishes only after approval. Example: [forms/expense-report.yaml](forms/expense-report.yaml).

## Routing rules

An approval step names its approver as a rule read from the org graph, such as `rule:requester-supervisor`, `rule:site-supervisor`, a role at the form's site, or a named group. Steps run in sequence or in parallel, can depend on field values, escalate after a timeout, and pass to a delegate when someone is away. Routing is deterministic code: AI drafts forms and summarizes submissions, but never decides who approves. Example: [workflows/form-approval.yaml](workflows/form-approval.yaml).

## How a submission moves

1. A staff member fills in the form in a phone browser from a link or QR code, or in chat.
2. The Hub saves the submission and validates it against the form's schema.
3. Routing rules resolve the first approver from the org graph.
4. The approver approves, rejects or returns it for changes in chat, email or the web queue.
5. The next approver is resolved, and the chain continues until every step is done.
6. A step that waits too long escalates to the next level or a delegate.
7. The approved result is written back through the connector, and every decision is kept in the audit trail.

## Open until a company's details arrive

The source system's name and how it shares data; user fields; sites and regions; today's forms and chains; where results land; staff devices; retention, signature and audit needs.
