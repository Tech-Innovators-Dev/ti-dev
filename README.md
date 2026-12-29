# ti-dev

> **Moved.** The Hub's schemas, decisions, architecture docs and default configuration are now written in the private ti-hub repo. The `catalog/`, `adapters/`, `core/schema/hub/`, `examples/` and `docs/architecture/hub/` folders here are kept for reference and no longer change. The ti-workspace kit still lives here. This repo will be archived once the move is checked.

Platform-neutral building blocks for AI agent work, kept as documentation. Nothing here runs or is scheduled by being in the repo.

| Start here | If you want to |
|---|---|
| [catalog/](catalog/README.md) | Reuse a routine, skill, package or tool server, each with a neutral core and per-platform adapters |
| [kit/](kit/BOOTSTRAP.md) | Set up the `ti-workspace` agent-fleet workspace in a project (below) |
| [docs/architecture/hub/](docs/architecture/hub/README.md) | Read the AI Hub design: C4 views and decisions D1 to D22 |
| [core/schema/hub/](core/schema/hub/README.md) | Validate a Hub resource against its JSON Schema |
| [CONTRIBUTING.md](CONTRIBUTING.md) | Add or change an entry, schema or doc |

## The ti-workspace kit

`ti-workspace` sets up an AI agent-fleet workspace in any project, on any AI framework. It gives one orchestrating session and a roster of specialist lanes a charter, standing rules, pre-action guards, a ship bar of verdict stamps, task tracking, spend control and a weekly self-improvement loop. The kit is a set of platform-neutral guidelines plus a setup prompt. Your agent reads them, analyzes your project, asks what it cannot detect, and generates a native configuration for your framework.

### Who it's for

- Teams and solo developers who run AI agents on real codebases and want them to work autonomously without touching production unsupervised.
- Builders porting the fleet to a new agent framework. Start with [kit/HANDOFF.md](kit/HANDOFF.md).

### Quick start (any AI framework)

1. **Add the kit.** Copy this folder into your project, or keep it alongside and point your agent at it.
2. **Bootstrap.** Paste the prompt in [kit/BOOTSTRAP.md](kit/BOOTSTRAP.md) into your agent. It reads the guidelines and runs setup read-only first.
3. **Answer, review, verify.** Answer the setup questions, review the generated config and the filled manifest, then run the verify step it generates.

If your framework lacks a mechanism (session events, pre-action checks, scheduled runs), setup records the fallback in the platform capability map.

## Contents

| Path | What it holds |
|---|---|
| `docs/rationale/` | One file per area (01–19). Start at [docs/rationale/00-overview.md](docs/rationale/00-overview.md); the build plan is [docs/rationale/17-adoption-map.md](docs/rationale/17-adoption-map.md). |
| `core/` | `schema/hub/` (the AI Hub's JSON Schemas, see [core/schema/hub/README.md](core/schema/hub/README.md)), `schema/manifest-rules.toml` (source, type, default and choices for every manifest key) and `rules/registry.toml` (the canonical core rules). |
| `tooling/` | `validate.py` checks the manifest template, a filled manifest, the rules registry and the question bank. Python 3.11+, standard library only. `validate_hub.py` checks Hub resources and needs `requirements-dev.txt`. `check.sh` checks the docs; `build-bundle.sh` builds the single-file bundle. |
| `examples/` | Generic AI Hub resources that validate against `core/schema/hub/`. See [examples/README.md](examples/README.md). |
| `tests/` | Unit tests for the validator and a filled manifest fixture. |
| `dist/` | `ti-workspace-kit.md`, everything in one file for agents that take a single document. |
| `catalog/` | Reusable routines, skills, packages and tools, each an AI Hub resource (`entry.yaml`) with a platform-neutral core and per-platform adapters. See [catalog/README.md](catalog/README.md). |
| `adapters/` | Conventions each platform shares across catalog entries: tier-to-model mapping and native mechanisms. See [adapters/README.md](adapters/README.md). |
| `kit/` | The kit itself: [BOOTSTRAP.md](kit/BOOTSTRAP.md) (the copy-paste setup prompt), [HANDOFF.md](kit/HANDOFF.md) (the builder brief) and `templates/manifest.template.toml` (the commented per-project manifest with every key and default). |
| `docs/architecture/` | Decision records for the repo ([adr-0001](docs/architecture/adr-0001-catalog-plus-kit.md), [adr-0002](docs/architecture/adr-0002-catalog-entries-are-hub-resources.md), [adr-0003](docs/architecture/adr-0003-workflow-access.md)) and the AI Hub's C4 views and decisions D1 to D22 ([hub/](docs/architecture/hub/README.md)). |

## Key defaults

- **Environment access.** Local and staging: the agent runs, deploys, tests, seeds and resets freely. Production reads: off unless granted at setup, then read-only through a named read path. Production writes, deploys included: explicit human approval every time. An unknown target counts as production ([19](docs/rationale/19-security-trust-and-incidents.md), [04](docs/rationale/04-rules.md)).
- **Model tiers.** Every role has a tier. Standard (a mid-size model) by default; strong for data, infra, planning, important QA reviews and fleet design; light only by opt-in ([12](docs/rationale/12-model-policy-and-spend.md)).
- **Tracker write policy.** Linked items only: status, links and progress comments go through; creating, closing and field changes ask; deletes and bulk edits are never allowed ([18](docs/rationale/18-task-management-and-tracker-sync.md)).
- **Weekly optimization run.** The analyst ranks findings from the week's redacted session logs; the fleet designer drafts reversible config experiments as a draft pull request; the owner approves, and a human developer merges it under the code host's merge rights; no agent merges a proposal ([15](docs/rationale/15-scheduled-ops-and-governance.md)).
- **Emergency stop.** One command pauses every session and scheduled run and freezes merges, deploys and tracker writes. Every write guard reads the stop flag, and an unreadable flag counts as set ([19](docs/rationale/19-security-trust-and-incidents.md)).

## Checking and building

Run from the repo root:

```sh
tooling/build-bundle.sh   # rebuild the bundle in dist/ from the sources
tooling/check.sh          # banned terms, links, area headings, bundle freshness, data shapes, tests
```

`check.sh` exits non-zero on any failure. Rebuild the bundle before committing doc changes.

## Versioning

The repo uses semantic versioning. `VERSION` tracks the kit and the Hub schemas (`core/schema/hub/v1alpha1/` changes only by adding a new API version). Each catalog entry carries its own `spec.version`. Changes are listed in [CHANGELOG.md](CHANGELOG.md). The manifest records the kit and schema versions; a setup re-run migrates the manifest and shows the diff before writing.

## Ownership

Copyright (c) 2026 Tech Innovators. Released under the [MIT License](LICENSE).

The implementation-discipline guidance references poteto-mode by Lauren Tan (MIT License); the kit names it and summarizes its principles but does not include its text.
