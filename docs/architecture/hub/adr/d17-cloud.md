# D17: Google Cloud hosts the platform

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

The Hub platform runs on Google Cloud, matching the company's own infrastructure: Compute Engine for the app, Cloud SQL for PostgreSQL with pgvector and row-level security, Cloud Logging and Cloud Trace, Cloud Storage and Secret Manager. Each client's own pieces stay wherever that client runs.
