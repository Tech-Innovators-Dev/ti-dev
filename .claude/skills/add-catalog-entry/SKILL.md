---
name: add-catalog-entry
description: Add or change a catalog entry (routine, skill, package or tool server) in ti-dev so it validates and stays platform-neutral.
---

# Add a catalog entry

1. Pick the folder by kind: `catalog/routines/`, `catalog/skills/`, `catalog/packages/` or `catalog/tools/`. Name the folder exactly as `metadata.name`.
2. Copy the closest existing entry as a start (`catalog/routines/weekly-health-check/` for a routine, `catalog/packages/dev-environments/` for a package).
3. Write `entry.yaml`. Its first line is `# yaml-language-server: $schema=../../../core/schema/hub/v1alpha1/<kind>.schema.json`. Fill `spec.version` (semver), `tiers` (small, mid, large), `permissions`, `connectors` (generic kinds only), `rules` (ids from `core/rules/registry.toml`) and `rationale`.
4. Write the neutral core (for a routine, the file named by `spec.instructionsRef`). Use generic words only: no vendor, product, company or person names.
5. Add `adapters/generic.md` (required) and `adapters/claude.md`. The Claude adapter maps tiers through `adapters/claude/README.md` and names native mechanisms (skills, subagents, hooks, scheduled runs). Do not hard-code model ids.
6. Add a row to the entries table in `catalog/README.md` and a CHANGELOG Unreleased line.
7. Run `python3 tooling/validate_hub.py`, then `tooling/build-bundle.sh` and `tooling/check.sh`. Fix every failure before committing.
