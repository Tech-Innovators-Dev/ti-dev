# D15: A recommended model per dev agent role

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

Each dev agent role has a recommended model rather than one coding model: chief dev agent and implementer on Claude Sonnet, specialist and reviewer on Claude Opus, explorer on Claude Haiku. Admins change the model per role for a client, and a person can ask for a model inline for one task. Open-weight models join a role only after passing the coding evals on that client's repositories.
