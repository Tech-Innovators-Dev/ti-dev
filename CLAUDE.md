# ti-dev: working rules

Public (MIT) documentation repo: the ti-workspace kit, the AI Hub's design and JSON Schemas, and a catalog of reusable entries. Nothing here runs live. Runtime code lives in the private ti-hub repo.

## Hard rules

- **No business-specific content.** No client, company, product, person or host names, cloud accounts or regulatory context. Use generic examples.
- **Platform-neutral outside adapters.** `tooling/check.sh` bans platform and vendor names in `kit/`, `docs/` (except `docs/architecture/hub/`), `core/`, `catalog/` (except `adapters/` folders), `tests/`, `README.md`, `CHANGELOG.md` and `CONTRIBUTING.md`. Platform detail goes in `adapters/<platform>/` or an entry's `adapters/<platform>.md`. This file and `.claude/` are exempt.
- **Documentation only.** Describe routines, schedules and tools; never set them up live from this repo.
- **Schemas are the contract.** `core/schema/hub/v1alpha1/` is the source of truth that ti-hub copies. Changing a schema means a follow-up sync in ti-hub (skill `sync-hub-schemas`).

## Before each commit

```sh
tooling/build-bundle.sh
tooling/check.sh        # last line must be "check: all passed"
```

Add a line under `## Unreleased` in `CHANGELOG.md`. Hub checks need `pip install -r tooling/requirements-dev.txt`.

## Where to look

- Adding or changing a catalog entry: skill `add-catalog-entry`, then `catalog/README.md`.
- Hub design and decisions D1 to D20: `docs/architecture/hub/README.md`.
- Model tiers and the latest-model rule: `adapters/claude/README.md`.
- Repo layout decisions: `docs/architecture/adr-*.md`.
