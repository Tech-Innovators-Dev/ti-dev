# D11: Our own workflow schema in the shared envelope

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

Workflow files keep the Hub's own step schema inside the shared Kubernetes-style envelope, with CEL for conditions and ISO 8601 durations, and step names close to the CNCF Open Workflow Specification where they mean the same thing. An exporter to that specification is built only when a client needs another engine.
