# Catalog

Reusable skills, routines, prompts and tools, kept as documentation. Nothing here is installed or scheduled by being in the repo; an owner installs an entry on purpose.

## Layout

```
catalog/
  routines/<id>/    scheduled, recurring runs
  skills/<id>/      reusable procedures an agent loads on demand
  prompts/<id>/     standalone prompts
  tools/<id>/       scripts and helpers
```

Each entry is one folder named by its `id`, holding:

- `entry.toml`: metadata (below).
- The platform-neutral core file that `entry.toml` names in `core`.
- `adapters/<platform>.md`: optional, one per platform. An adapter maps the core to that platform's newest native tools and may name the platform's products. `adapters/generic.md` is the template for platforms without their own adapter.

The core stays platform-neutral and is scanned for platform names by `tooling/check.sh`; adapters are exempt.

## entry.toml

| Key | Type | Meaning |
|---|---|---|
| `schema` | integer | Always `1`. |
| `id` | string | Kebab-case; equals the folder name. |
| `kind` | string | `routine`, `skill`, `prompt` or `tool`; matches the parent folder (plural). |
| `platform` | string | `neutral` for a neutral core with adapters. |
| `version` | string | Semantic version of the entry. |
| `title`, `summary` | string | Display name and one-line purpose. |
| `core` | string | The core file, relative to the entry folder. |
| `rationale` | list | Rationale files the entry follows. |
| `permissions` | table | `mode` (`read-only` or `read-write`), `allow` and `deny` lists in plain words. |
| `connectors` | table | `required` and `optional` lists of generic connector kinds. |
| `schedule`, `budget`, `tiers` | table | Routines only: when it runs, its caps, and the rationale 12 tier for each step. |

`python3 tooling/validate.py catalog` checks every entry; `tooling/check.sh` runs it.
