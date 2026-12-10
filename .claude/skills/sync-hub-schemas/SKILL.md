---
name: sync-hub-schemas
description: After a change to core/schema/hub/ in ti-dev merges, copy the schemas into the private ti-hub runtime repo and prove its tests still pass.
---

# Sync Hub schemas to ti-hub

ti-hub never edits its copy of the schemas; it syncs them from ti-dev.

1. Make the schema change here first: edit `core/schema/hub/v1alpha1/`, add or update an example in `examples/`, add a test in `tests/test_validate_hub.py` for any new rule, and pass `tooling/check.sh`.
2. Once that change is on ti-dev's `main`, check out ti-hub on a new branch.
3. In ti-hub, run `npm run sync-schemas -- <path to this ti-dev checkout>`. It rewrites `schemas/hub/` and records the ti-dev commit in `schemas/SOURCE`.
4. If an example used in ti-hub's `test/fixtures/` changed, copy it there too.
5. Run `npm run typecheck` and `npm test` in ti-hub with `DATABASE_URL` set to a throwaway database. Fix any code that relied on the old shape.
6. Open a ti-hub PR that names the ti-dev commit.
