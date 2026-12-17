# Hub decision records

One file per decision, D1 to D22. The design doc stays the source of truth until build starts; these records copy only what is decided. A change to a decision lands in the design doc first, then here.

| # | Decision | Status |
|---|---|---|
| [D1](d01-web-admin-ui.md) | Web admin UI in the first release | accepted |
| [D2](d02-first-build-step.md) | First build step | accepted |
| [D3](d03-project-manager-agent.md) | One Project Manager agent | accepted |
| [D4](d04-roles.md) | Five scoped roles | accepted |
| [D5](d05-workspace-unit.md) | The project is the workspace unit for dev work | accepted |
| [D6](d06-hosting-model.md) | Hosted control plane, client-side dev servers | accepted |
| [D7](d07-durable-queue.md) | Postgres-backed durable queue | accepted |
| [D8](d08-tenancy.md) | Shared tables with row-level security; business data stays with the client | accepted |
| [D9](d09-first-slice.md) | First slice: two pilot clients in parallel | accepted |
| [D10](d10-pricing.md) | Pricing | deferred |
| [D11](d11-workflow-format.md) | Our own workflow schema in the shared envelope | accepted |
| [D12](d12-traces-and-logs.md) | Traces and logs stay on the platform cloud | accepted |
| [D13](d13-second-model-connection.md) | No second built-in model router | accepted |
| [D14](d14-coding-runtime.md) | Coding runs as a Claude Code connector | accepted |
| [D15](d15-coding-models.md) | A recommended model per dev agent role | accepted |
| [D16](d16-coding-sign-in.md) | Coding connector sign-in | accepted |
| [D17](d17-cloud.md) | Google Cloud hosts the platform | accepted |
| [D18](d18-cloud-sql-edition.md) | Cloud SQL Enterprise, then Enterprise Plus | accepted |
| [D19](d19-built-in-model-connection.md) | Vertex AI is the built-in model connection for the prototype | accepted |
| [D20](d20-user-first-sessions.md) | User-first sessions; MCP gateway plus workflow runtime | accepted |
| [D21](d21-gateway-built-in.md) | The tool gateway is built into the Hub, on published data contracts | accepted |
| [D22](d22-everything-as-code.md) | Configuration as code, contracts as schemas, content in the database | accepted |
