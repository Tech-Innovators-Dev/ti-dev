# D16: Coding connector sign-in

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

An Anthropic API key or the client's own cloud model account is the recommended sign-in. A client may bring its own Claude subscription login; the client supplies and owns that credential, and an admin acknowledges before it goes live that the client is responsible for complying with the provider's terms. Setup warns that shared use of a personal subscription may breach those terms. Legal review of the wording happens before launch.
