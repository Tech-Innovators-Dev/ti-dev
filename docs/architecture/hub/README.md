# AI Hub architecture

> **Moved.** The Hub's schemas, decisions, architecture docs and default configuration are now written in the private ti-hub repo. This copy is kept for reference and no longer changes.

The AI Hub is an IT team in a box for companies with no IT staff. It connects to the tools a company already uses, turns plain-language asks into plans that people approve, and runs every action through deterministic, schema-validated code with no model in the tool path. Its main product is an MCP gateway plus a YAML workflow runtime (decision [D20](adr/d20-user-first-sessions.md)).

This folder is the design record in the repository. It is written top down, following the C4 model:

| Read | For |
|---|---|
| [context.md](context.md) | Level 1: who and what the Hub talks to |
| [containers.md](containers.md) | Level 2: the deployable parts and where they run |
| [components.md](components.md) | Level 3: the parts inside the runtime |
| [data-contracts.md](data-contracts.md) | What lives in YAML, what lives in the database, and the gateway's contracts |
| [conventions.md](conventions.md) | Level 4: the standards every file and message follows; the schemas live in [`core/schema/hub/`](../../../core/schema/hub/README.md) |
| [adr/README.md](adr/README.md) | Decisions D1 to D22 |

## How this folder relates to the rest of the repo

| Repo folder | Hub part it seeds |
|---|---|
| `core/schema/hub/` | Middleware: the JSON Schemas every file and call is checked against |
| `catalog/` | The package registry: packages, skills and routines, versioned |
| `adapters/` | AI connections: each role's platform-native mechanism and model |
| `kit/` | The dev-environment server's AI-context generator |
| `tooling/` | Instruction validation: checks on rules, prompts and skills |

The Hub's runtime (API server, queue, middleware, MCP gateway, database) is not in this repository. This repository is documentation only; the runtime lives in a separate private repository that imports these schemas.

## Scope rules

- Neutral and generic: no client, person or company names, and every example uses `hub.example.com`.
- Vendor names are allowed here, because the decisions name them; the neutral-term scan skips this folder.
- Only decided items. Open ideas are marked as drafts.
