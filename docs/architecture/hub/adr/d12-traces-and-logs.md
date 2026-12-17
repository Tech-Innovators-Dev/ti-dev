# D12: Traces and logs stay on the platform cloud

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

Cloud Trace for spans, Cloud Logging for logs and Cloud Monitoring for platform metrics, fed by the OpenTelemetry Collector, 30 days for every tenant, no prompt content or personal data in spans. A second export to Cloud Storage, queried with BigQuery, only for a client that needs longer retention. Revisit if spans pass 1 TB a month or a trace view takes longer than 5 seconds.
