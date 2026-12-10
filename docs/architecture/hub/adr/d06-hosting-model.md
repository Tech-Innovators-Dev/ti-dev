# D6: Hosted control plane, client-side dev servers

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

The control plane is hosted and multi-tenant. Each client's dev-environment server runs in the client's cloud account or on a server it already runs, so code stays in its environment, with a local option for single developers on projects without health data.
