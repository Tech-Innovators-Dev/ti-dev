# D14: Coding runs as a Claude Code connector

- Status: accepted
- Recorded: 2026-12-10, from the AI Hub design doc v0.1

## Decision

Coding runs as a connector: a worker on each client's dev-environment server that runs Claude Code through the Agent SDK, one session per task, wired to the Hub through hooks and the Hub's MCP server. The Hub's own agent loop stays for everything that is not code. tmux stays available for engineers who want to watch a session live.
