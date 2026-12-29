# Contributing

> **Moved.** Hub schemas, decisions, catalog entries and adapters are now changed in the private ti-hub repo, not here. Only the ti-workspace kit still changes in this repo.

This repo is documentation: entries, schemas and decision records. Changes land by pull request; nothing here is installed or scheduled live.

## Hard rules

- No business-specific content: no client, company, product, person or host names, cloud accounts or regulatory context.
- Platform-neutral outside adapters: platform detail goes in `adapters/<platform>/` or an entry's `adapters/<platform>.md`. `tooling/check.sh` enforces this.
- Documentation only: describe routines, schedules and tools; never set them up live from this repo.
- The Hub schemas are a contract that the runtime repo copies. A schema change needs a follow-up sync there.

Platform-specific agent instruction files at the root repeat these rules in that platform's own format.

## Set up

```sh
python3 -m pip install -r tooling/requirements-dev.txt   # jsonschema and PyYAML, pinned
```

Python 3.11 or later. The kit's own validator (`tooling/validate.py`) stays standard-library only.

## Add a catalog entry

1. Make `catalog/<kind-folder>/<name>/`, where the folder is `routines`, `skills`, `packages` or `tools` and `<name>` matches `metadata.name`.
2. Write `entry.yaml` in the Hub envelope. Its first line names its schema in `core/schema/hub/v1alpha1/`. Fill `spec.version`, `tiers`, `permissions`, `connectors`, `rules` and `rationale` (see [catalog/README.md](catalog/README.md)).
3. Write the neutral core (for a routine, the file named by `spec.instructionsRef`). Use generic words only: no product, vendor, company or person names.
4. Add `adapters/generic.md` and one `adapters/<platform>.md` per platform you support. Shared platform conventions go in the top-level [adapters/](adapters/README.md) folder, not in each entry.
5. Add a row to the entries table in [catalog/README.md](catalog/README.md).

## Change a schema or a decision

- Schemas: edit `core/schema/hub/v1alpha1/`, add or update an example in `examples/`, and add a test in `tests/test_validate_hub.py` for any new semantic check.
- Repo layout decisions: add an ADR in `docs/architecture/`. Hub design decisions live in `docs/architecture/hub/adr/`.

## Before each commit

```sh
tooling/build-bundle.sh
tooling/check.sh          # must end with "check: all passed"
```

Then add a line under `## Unreleased` in [CHANGELOG.md](CHANGELOG.md).

## Versioning

`VERSION` tracks the kit and the Hub schemas. Each catalog entry carries its own semantic `spec.version`; bump it when the entry's behavior changes.
