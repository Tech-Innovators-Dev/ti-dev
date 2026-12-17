# D21: The tool gateway is built into the Hub, on published data contracts

- Status: accepted
- Recorded: 2026-12-17, decided by the owner

## Decision

The Hub's MCP gateway is part of the Hub's own API server, not an adopted gateway product. Adopting an open-source gateway (Obot) and a hosted sign-in service (Arcade) were considered and dropped. The gateway is defined by three simple data contracts in `core/schema/hub/`: who may call each tool server (`spec.access` on a Plugin), the stored sign-in for each caller (Connection), and the call and its result (Tool call, Tool result). Where a vendor hosts its own MCP server, the gateway uses the MCP specification's own sign-in. Other gateways' designs may be studied; their code is not a dependency.

## Why

- One permission model: workflow access (ADR-0003) and tool access are checked in one place, with one audit trail.
- Calling a tool as a specific person from a workflow step (D20, `runAs`) is designed in, not worked around.
- No extra cluster: the gateway runs inside the API server on the prototype's single VM.
- Fully vendor-neutral, matching the platform's core principle.

## Consequences

- The Hub owns the sign-in flows, the encrypted credential store and token refresh, and keeps up with MCP specification changes.
- Credentials are content in the database; files and contracts hold only secret references.
