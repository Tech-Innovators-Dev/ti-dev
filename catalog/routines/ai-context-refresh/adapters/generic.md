# Generic adapter: AI context refresh

Use this for any platform without its own adapter; copy it to `adapters/<platform>.md` to write one. Load it with [../routine.md](../routine.md). Shared platform conventions live in the top-level [adapters/](../../../../adapters/README.md) folder.

| Core need | Find on your platform | Fallback |
|---|---|---|
| Schedule from `entry.yaml` | Scheduled agent runs or a workflow scheduler | OS scheduler or CI scheduled job |
| Tiers per step | The platform's small and mid models | Everything on the mid model |
| Connectors in `entry.yaml` | Native connectors, read-only unless the entry allows writes | The owner exports the data |
| Report delivery | Run output or notification | A file in the run's output |
