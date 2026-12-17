# D18: Cloud SQL Enterprise, then Enterprise Plus

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

The prototype runs on a shared-core Cloud SQL instance with 7 days of point-in-time recovery and daily backups kept 35 days, outside the SLA. It moves to dedicated Enterprise with PgBouncer before a client depends on it day to day, then to Enterprise Plus at the next scale-up or when a compliance preset needs more than 7 days of recovery.
