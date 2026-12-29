# Catalog

> **Moved.** The Hub's schemas, decisions, architecture docs and default configuration are now written in the private ti-hub repo. This copy is kept for reference and no longer changes.

Reusable, versioned building blocks, kept as documentation. Every entry is an AI Hub resource, so the catalog is also the Hub's seed content. Nothing here is installed or scheduled by being in the repo; an owner installs an entry on purpose.

## Layout

```
catalog/
  routines/<name>/   Routine: scheduled, recurring runs
  skills/<name>/     Skill: reusable procedures and prompts an agent loads on demand
  packages/<name>/   Package: a curated bundle of tools, skills, workflows and rules
  tools/<name>/      Tool server: a server and the tools it offers
```

Each entry is one folder named by its `metadata.name`, holding:

- `entry.yaml`: the resource, in the Hub's shared envelope (`apiVersion`, `kind`, `metadata`, `spec`). Its first line names its schema in [core/schema/hub/](../core/schema/hub/README.md).
- The platform-neutral core: `routine.md` for a routine (named by `spec.instructionsRef`), the skill's own folder for a skill.
- `adapters/generic.md`: required, the template for platforms without their own adapter.
- `adapters/<platform>.md`: one per platform. It adds only what is specific to the entry; shared platform conventions live in the top-level [adapters/](../adapters/README.md) folder.

## Entry fields shared across kinds

| Field | Meaning |
|---|---|
| `spec.version` | Semantic version of the entry |
| `spec.tiers` | Model tier per step: `small`, `mid` or `large`. Each platform adapter maps tiers to that platform's newest models. The kit's light, standard and strong tiers map to these in order. |
| `spec.permissions` | `mode` (`readOnly` or `readWrite`) and `allow` and `deny` lists in plain words |
| `spec.connectors` | `required` and `optional` generic connector kinds, never products |
| `spec.rules` | Ids of rules in [core/rules/registry.toml](../core/rules/registry.toml) the entry obeys |
| `spec.rationale` | Rationale files the entry follows |

Owner-specific values such as a schedule's time zone are defaults; the installer overrides them per workspace.

## Checks

`python3 tooling/validate_hub.py` validates every entry against its schema, then checks the layout: the folder matches the kind and `metadata.name`, every rule id is in the registry, rationale and core files exist, and `adapters/generic.md` is present. `tooling/check.sh` runs it and scans every entry, except `adapters/` folders, for platform names.

## Entries

| Entry | Kind | What it does |
|---|---|---|
| [weekly-health-check](routines/weekly-health-check/routine.md) | Routine | Weekly read-only review of the agent setup with numbered proposals |
| [server-monitoring](routines/server-monitoring/routine.md) | Routine | Health checks every 5 minutes, alert after two failures |
| [ai-context-refresh](routines/ai-context-refresh/routine.md) | Routine | Keeps agent briefing files and skills in step with the code |
| [transcript-review](routines/transcript-review/routine.md) | Routine | Nightly redaction and retention, weekly pattern summary |
| [plain-language-plan](skills/plain-language-plan/entry.yaml) | Skill | Four plain lines before any approval: what changes, who it affects, cost, undo |
| [dev-environments](packages/dev-environments/package.md) | Package | The Hub's first package: repos, dev environments, CI and cloud as code, with plans and approvals |
| [forms-and-approvals](packages/forms-and-approvals/package.md) | Package | Typed forms whose submissions start an approval workflow |
| [chat-with-data](packages/chat-with-data/package.md) | Package | Plain-language questions answered from governed data, with the query and sources shown |
