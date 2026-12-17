# D19: Vertex AI is the built-in model connection for the prototype

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

Vertex AI's managed open-model APIs are the built-in default connection for the prototype. Before client data flows: the cache is off, the abuse-monitoring logging exception is granted, the provider confirms its retention terms for open models in writing, and each model's quota is checked. Bring-your-own-key stays; Baseten becomes an optional add.
