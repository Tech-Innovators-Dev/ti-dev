# ti-dev: working rules

**Moved (2026-12-29):** the Hub's schemas, decisions, catalog and adapters are now written in ti-hub (D29). Do not change them here; only the ti-workspace kit still lives in this repo.

Public (MIT) documentation repo: the ti-workspace kit, the AI Hub's design and JSON Schemas, and a catalog of reusable entries. Nothing here runs live. Runtime code lives in the private ti-hub repo.

## Hard rules

- **No business-specific content.** No client, company, product, person or host names, cloud accounts or regulatory context. Use generic examples.
- **Platform-neutral outside adapters.** `tooling/check.sh` bans platform and vendor names in `kit/`, `docs/` (except `docs/architecture/hub/`), `core/`, `catalog/` (except `adapters/` folders), `tests/`, `README.md`, `CHANGELOG.md` and `CONTRIBUTING.md`. Platform detail goes in `adapters/<platform>/` or an entry's `adapters/<platform>.md`. This file and `.claude/` are exempt.
- **Documentation only.** Describe routines, schedules and tools; never set them up live from this repo.
- **Schemas are the contract.** `core/schema/hub/v1alpha1/` is a frozen copy; the source is `schemas/` in ti-hub.

## Before each commit

```sh
tooling/build-bundle.sh
tooling/check.sh        # last line must be "check: all passed"
```

Add a line under `## Unreleased` in `CHANGELOG.md`. Hub checks need `pip install -r tooling/requirements-dev.txt`.

## Where to look

- Hub design and decisions D1 to D22: `docs/architecture/hub/README.md`.
- Model tiers and the latest-model rule: `adapters/claude/README.md`.
- Repo layout decisions: `docs/architecture/adr-*.md`.
