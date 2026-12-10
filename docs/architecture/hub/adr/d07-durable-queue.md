# D7: Postgres-backed durable queue

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

Workflow state is saved after every step in a Postgres-backed durable queue, reusing the database the Hub already runs, behind a narrow interface so the runtime can move to Temporal if load demands it.
