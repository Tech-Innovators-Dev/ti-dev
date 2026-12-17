# Level 1: System context

The Hub sits between the people and business systems that ask for work and the company tools that do it, and it keeps models, secrets and identity behind its own server.

| Actor or system | Kind | How it relates to the Hub |
|---|---|---|
| Platform admin | Person | Owns the deployment, connectors, global skills catalog, upgrades and billing |
| Workspace admin | Person | Configures one workspace: packages, workflows, users, approvals, data rules |
| End user | Person | Asks in chat, email, the web, or their own AI tool through the Hub's MCP server |
| Approver | Person | A user, group or fallback admin who approves gated steps |
| Domain owner | Person | Takes over one IT area from the Hub as technical staff join |
| Chat (Slack first, Teams before general release) | External system | Primary interface; a channel maps to a workspace |
| Email | External system | Inbound requests, outbound confirmations and approvals |
| Business applications | External system | Send events through webhooks; receive results back |
| Company tools | External system | What plugins act on: code hosts, clouds, ticket systems, databases |
| Identity providers | External system | Google or Microsoft SSO (OIDC), or email login |
| AI models | External system | Any tool-calling model; the server makes every call |
| Coding environment | External system | Claude Code on the client's dev server, through the coding connector |
| Secrets manager | External system | Holds every credential; the Hub stores references only |
| Observability | External system | OpenTelemetry traces and logs |

## Principles

1. Admin-configured: customization only at fixed points.
2. Thin adapters: plugins wrap tools, never rebuild them.
3. Model-agnostic: swapping a model never changes a workflow.
4. Deterministic runtime: schema validation plus code adapters; no model in the tool path.
5. Customer-controlled data: retention and approval rules apply before anything is stored.
6. Curated packages first: tested bundles before custom builds.

Every client runs on the same core. A client's use case is configuration (packages, presets, connectors, roles, rules) kept in the client's own Git organization, never a fork of the core.
