# D8: Shared tables with row-level security; business data stays with the client

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

The Hub's own data (workflow state, approvals, memory, embeddings, config) sits in shared tables with a `tenant_id` column and row-level security, forced on for the app role and set with `SET LOCAL` per transaction. It passes a pooler load test before the first paying client. A company's business data stays in its own database; the Hub keeps only the connection string, as a secret.
