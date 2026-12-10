# Hub schemas

JSON Schema 2020-12 files for the AI Hub's resources, one per kind, under `v1alpha1/`. They follow the conventions in [docs/architecture/hub/conventions.md](../../../docs/architecture/hub/conventions.md), and the Hub's middleware validates against the same files.

| File | Kind | What it describes |
|---|---|---|
| `common.schema.json` | (shared) | Envelope metadata, names, durations, cron, money, secret references, budgets, `runAs` |
| `workflow.schema.json` | Workflow | A trigger, run budgets and steps of type agent, tool, branch, parallel or humanApproval |
| `source.schema.json` | Source | A connected system: connection, `auth.mode`, usage note, refresh schedule |

Each resource file names its schema on its first line, so editors check it as you type:

```yaml
# yaml-language-server: $schema=../../core/schema/hub/v1alpha1/workflow.schema.json
```

`python3 tooling/validate_hub.py` checks every schema, then every resource in `examples/` and `catalog/`. Beyond the schema it checks that step names are unique and that every jump (`next`, `default`, `onReject`, `onTimeout`, a branch case) names a top-level step. It reads YAML the 1.2 way: only `true` and `false` are booleans. It needs the pinned packages in `tooling/requirements-dev.txt`.

CEL conditions are checked as text only; the runtime compiles them.
