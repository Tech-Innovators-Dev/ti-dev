# ADR-0001: One documentation monorepo for the catalog and the kit

- Status: accepted (2026-12-10)
- Scope: the layout of this repository

## Context

The repository started as the ti-workspace kit only. The catalog added the first reusable entry, a weekly health check routine. The kit files sat at the root beside repository files, and the folder `tools/` held the kit's validator, which blocked a catalog of tools.

## Decision

Keep one repository with one job per top-level folder:

| Folder | Holds |
|---|---|
| `core/` | Shared neutral policy and schemas: the rules registry, the manifest rules, the setup questions |
| `kit/` | The ti-workspace kit: setup prompt, builder brief, manifest template |
| `catalog/` | Reusable, versioned entries: routines, skills, prompts, tools |
| `adapters/` | Conventions shared by every entry on one platform |
| `docs/` | Architecture records and the kit rationale |
| `tooling/` | The validator, the doc checks and the bundle builder |
| `tests/` | Validator tests and fixtures |
| `dist/` | Generated bundles; never edited by hand |

`core/` stays at the root because catalog entries obey the same rules and permission tiers as the kit. Entries are platform-neutral, with one adapter per platform that drives that platform's newest native tools.

## Consequences

- Repository files and kit files no longer mix at the root.
- `catalog/tools/` is free for a tools catalog.
- Paths in scripts, tests and the rationale moved once; `tooling/check.sh` fails on any broken link.
