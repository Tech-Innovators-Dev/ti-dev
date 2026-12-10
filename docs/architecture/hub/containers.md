# Level 2: Containers

Every request takes the same path: channel or UI, then the workspace, then middleware, then a plugin adapter, then the company tool. No model enters the tool path.

| Container | Technology | Responsibility | Runs on |
|---|---|---|---|
| Admin frontend | Vue 3 | Sign-up, configuration, traces, approvals queue, signing page; holds no secrets | Hub hosting |
| API server | Fastify (Node) | Authenticates, validates, rate-limits, builds the workspace, owns every model call, runs the agent loop | Hub hosting |
| MCP gateway | MCP server in the API server | Serves the Hub's tools to Slack sessions, coding sessions and people's own AI tools, with identity, policy, approvals and audit | Hub hosting |
| Workflow runtime | Stateless workers on a Postgres-backed durable queue | Runs each workflow step, saves state after it, resumes after waits | Hub hosting |
| Middleware | Server-side | Builds the active tool list, validates calls, enforces data and approval policy, routes to adapters | Hub hosting |
| Plugin adapters | Pure code, lazy-loaded | Run validated calls against company tools, directly or through a vendor MCP server | Hub hosting |
| Channel integrations | Slack, Teams, email, webhooks | Receive messages and events; deliver approvals and notices | Hub hosting |
| Tenant data store | Cloud SQL for PostgreSQL with pgvector, row-level security on `tenant_id` | Hub data: config, workflow state, approvals, memory, audit | Hub hosting |
| Traces and logs | OpenTelemetry Collector to Cloud Trace and Cloud Logging | Spans and logs, 30 days, no prompt content | Hub hosting |
| Transcripts | Cloud Storage, one prefix per tenant | Full agent transcripts, 30 days | Hub hosting |
| Coding connector | Worker running Claude Code through the Agent SDK | One session per task in its own git worktree and sandbox | Client's dev-environment server |
| Web previews | Load balancer with SSO sign-in in front of the dev server | Private preview links for coding tasks | Client's cloud account |
| Business database | The company's own | Business data; the Hub keeps only a connection string | Client's infrastructure |

## Hosting

The platform runs on Google Cloud in one region ([D17](adr/d17-cloud.md)). The prototype is sandbox size: one small VM running the API server and workers, a shared-core Cloud SQL instance ([D18](adr/d18-cloud-sql-edition.md)), Cloud Logging and Cloud Trace, and Vertex AI's managed open-model APIs as the built-in model connection ([D19](adr/d19-built-in-model-connection.md)). It moves to the launch size before any client depends on it day to day.

## Request path

1. A person asks in chat. The API server verifies identity and workspace membership.
2. The session's tool list is built from the tools the person has connected and what each tool's own permissions allow ([D20](adr/d20-user-first-sessions.md)).
3. The model emits a structured call. Middleware resolves the tool, validates it against its schema, checks data and approval policy, and invokes the adapter.
4. The adapter calls the real tool and returns a structured result or an RFC 9457 error.
