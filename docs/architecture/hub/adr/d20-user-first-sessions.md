# D20: User-first sessions; MCP gateway plus workflow runtime

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

Interactive sessions are user-first: a session's tools come from what the person has connected and what each tool's own permissions allow, checked live. Per-user grants sit in an encrypted store; Enterprise-Managed Authorization replaces per-tool consent where supported. Unattended steps run as a named service identity (`runAs: service`), and each source records `spec.auth.mode: perUser` or `service`. A result fetched with one person's access posts to a shared channel only when every member could see it. Worktrees stay per task; memory and preferences are per user. The Hub's main product is one MCP server holding identity, policy, approvals and audit, plus the YAML workflow runtime.
