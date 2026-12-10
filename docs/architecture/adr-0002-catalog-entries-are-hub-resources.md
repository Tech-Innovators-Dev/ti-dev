# ADR-0002: Catalog entries are AI Hub resources

- Status: accepted (2026-12-10)
- Supersedes: the `entry.toml` format and the planned `core/schema/entry-rules.toml`

## Context

Catalog entries were TOML files with a field list documented in the catalog README. The AI Hub decided that every file it reads uses a Kubernetes-style envelope in YAML, validated by JSON Schema 2020-12 ([Hub D11](hub/adr/d11-workflow-format.md)). The layout plan had proposed moving the entry fields into `core/schema/entry-rules.toml`.

## Decision

- Each entry is `entry.yaml`: a routine, skill, package or tool-server resource, checked against `core/schema/hub/v1alpha1/` by `tooling/validate_hub.py`. The schemas are the field list, so no separate `entry-rules.toml` is needed.
- Entries carry a `rules` list of registry rule ids and use the Hub tiers `small`, `mid` and `large`.
- Shared per-platform conventions move to the top-level `adapters/<platform>/README.md`; each entry's adapter keeps only what is specific to it.
- Prompts are Agent Skills, so `catalog/prompts/` is dropped. `catalog/packages/` is added.
- The kit manifest stays TOML and the kit validator stays standard-library only; the Hub validator needs the pinned packages in `tooling/requirements-dev.txt`.

## Consequences

- The catalog is the Hub's seed content with no conversion step.
- Converting the one existing entry was cheap; later entries start in the final format.
- Contributors need `pip install -r tooling/requirements-dev.txt` to run every check.
