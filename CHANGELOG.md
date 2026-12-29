# Changelog

All notable changes to the ti-workspace kit. The kit uses semantic versioning.

## Unreleased

### Hub content moved
- The Hub's schemas, decisions, architecture docs, catalog and adapters are now written in the private ti-hub repo. The copies here are frozen for reference; the kit stays.

### Gateway data contracts
- The tool gateway is built into the Hub on published contracts instead of an adopted gateway product (Hub decision D21). Tool server resources now declare `spec.access` (which people may call them with their own sign-in, and whether service steps may). New schemas: Connection (a stored sign-in with a secret reference), Tool call and Tool result, each with an example in `examples/messages/`.
- Hub decision D22: infrastructure as code, configuration as YAML in Git, content as database rows, every shape a JSON Schema. `docs/architecture/hub/data-contracts.md` maps each shape to its home and walks through a gateway call.

### Workflow access
- Every Workflow now declares `spec.access`: who may run it, view all its runs, decide its approval steps and edit it, as `user:`, `group:` or `role:` references; anything not granted is denied. `tooling/validate_hub.py` checks that each approval step's approver is granted `approve`, unless it is a `rule:` resolved at run time. The example and the three package workflows declare access. See [ADR-0003](docs/architecture/adr-0003-workflow-access.md).

### Agent context for this repo
- Added root agent instruction files for the first platform: working rules, two procedures (adding a catalog entry, syncing schemas to the runtime repo), allowed check commands and a hook that runs `tooling/check.sh` before an agent finishes. They are exempt from the neutral scan; `CONTRIBUTING.md` now holds the neutral copy of the hard rules and is scanned.

### Front door
- The README opens with an index of the repo's parts (catalog, kit, Hub design, Hub schemas). Added `CONTRIBUTING.md`: setup, adding an entry, changing a schema, checks before commit and the version scheme (`VERSION` for the kit and schemas, `spec.version` per entry). The builder brief's phase line is current.

### Catalog: Forms and Approvals and chat-with-data packages
- Added the Form schema (`form.schema.json`) and `tooling/validate_hub.py` checks that every form field has a data policy and a place in the layout, and that both name only declared fields.
- Added `catalog/packages/forms-and-approvals/` (an expense report form and its approval workflow) and `catalog/packages/chat-with-data/` (a question-answering workflow over governed data), each with a neutral core and generic and platform adapters.

### Catalog: Dev Environments package
- Added `catalog/packages/dev-environments/`: the package resource, its neutral core (what it sets up, the ten onboarding steps, dev agent roles by tier, the review pipeline and stamps, default rules), the default setup workflow, the dev baseline rule set, and generic and platform adapters for the coding connector.
- The plain-language plan skill moved from `examples/` into `catalog/skills/`. Catalog folders may hold further Hub resources (workflows, rule sets) beside `entry.yaml`; all of them validate.
- `tooling/check.sh` allows a YAML line that holds only a Hub resource's own field name for its tool servers, which is product vocabulary.

### Catalog: entries are AI Hub resources
- Catalog entries are now `entry.yaml` in the Hub envelope (a routine, skill, package or tool server) and validate against `core/schema/hub/`. The weekly health check moved from `entry.toml`, gained a `rules` list and the Hub tiers small, mid and large. `tooling/validate.py catalog` is gone; `tooling/validate_hub.py` checks entries, rule ids, rationale, core files and the generic adapter. See [ADR-0002](docs/architecture/adr-0002-catalog-entries-are-hub-resources.md).
- Added top-level `adapters/` with a template and the first platform's conventions: tier-to-model map, the latest-model rule, dev agent roles and native mechanisms. The health check's platform adapter keeps only what is specific to it.
- New routines: server monitoring, AI context refresh and transcript review, each with a neutral core, a generic adapter and a platform adapter.
- The registry gains three rules, `docs-layered-for-the-reader`, `decisions-in-sbar` and `confirm-before-saving-memory`, owned by rationale 04 and 13.

### AI Hub contracts: the rest of Level 4
- Added schemas for the remaining resource kinds (tool servers, packages, approval policies, routines, rule sets and skills), the tool definition with Hub `_meta` fields, the handoff object as a CloudEvents event, and the RFC 9457 error object. Each has a generic example; message examples live in `examples/messages/`.
- `tooling/validate_hub.py` also checks message examples against their schema and that a Skill's folder holds a skill file whose front matter names it. The trace attribute list is in `docs/architecture/hub/conventions.md`.

### AI Hub contracts: Workflow and Source
- Added JSON Schema 2020-12 files in [core/schema/hub/v1alpha1/](core/schema/hub/README.md): shared definitions, Workflow (trigger, budgets, `runAs`, steps of type agent, tool, branch, parallel and humanApproval) and Source (connection, `auth.mode`, usage note, refresh).
- Added generic examples in `examples/` and `tooling/validate_hub.py`, which validates schemas and resources, checks step names and jump targets, and reads YAML with 1.2 booleans. `tooling/check.sh` runs it. It needs `jsonschema` and `PyYAML`, pinned in `tooling/requirements-dev.txt`; the kit's own validator stays standard-library only.

### AI Hub architecture record
- Added [docs/architecture/hub/](docs/architecture/hub/README.md): the AI Hub's C4 context, containers and components, the Level 4 conventions, and one decision record per decision D1 to D20 (D10 deferred). Client and person names are left out; the folder names vendors, so the neutral-term scan skips it.

### Layout: kit and tooling folders
- Moved `BOOTSTRAP.md`, `HANDOFF.md` and `templates/` into `kit/`, and `tools/validate.py`, `scripts/check.sh` and `scripts/build-bundle.sh` into `tooling/`. Paths in the README, the kit, the validator, tests, core comments and the catalog follow the move. The bundle keeps the same content.
- Added [docs/architecture/adr-0001-catalog-plus-kit.md](docs/architecture/adr-0001-catalog-plus-kit.md), the decision record for the repository layout.

### Repackaging phase 1: cut
- Moved `guidelines/` to `docs/rationale/`. The files are now maintainer rationale; the package's rules registry, schema and adapters arrive in later phases. Paths in the README, HANDOFF, BOOTSTRAP, manifest template and scripts follow the move.
- Manifest template: role tiers are keyed by archetype (`archetype.ui`, `archetype.data`, ...) instead of fixed lane names, and each lane gains an optional `tier` that overrides its archetype default.
- `scripts/check.sh` documents that the banned-term scan covers only the platform-neutral layers; platform adapters will be exempt.
- No version bump: versioning resumes when the project goes public.

### Repackaging phase 2: data shape
- The manifest template is now TOML (`templates/manifest.template.toml`). Keys, defaults and comments are unchanged; an unfilled value is an empty string.
- `core/schema/manifest-rules.toml` declares each manifest key's type, source (ask, detect or default), default, optional flag and closed value set. It replaces the `[detect]`, `[ask]` and `[default]` comment markers.
- `core/rules/registry.toml` holds the first seven core rules, each pointing at the rationale file that owns it.
- `tools/validate.py` checks the template, a filled manifest and the registry using only the Python 3.11 standard library; `tests/` covers it.
- `scripts/check.sh` runs the validators and unit tests in place of the board-key grep, and scans `core`, `tools` and `tests` for banned terms. The bundle carries the TOML template.
- Rationale 12 and 17 now say lanes get their archetype's default tier, which a lane's own optional `tier` overrides.

### Repackaging phase 3: registry content
- The registry grows from 7 to 19 rules. Rules that the rationale restated in several files now live once in the registry: environment access, the stop flag, guard fail modes, the approval log, model tier pinning, closeout, the tracker write policy and field ownership, fleet-proposal merges, fleet experiments, and where the fleet analyst and designer belong. Each rule has one canonical text and one owning rationale file.
- The owning rationale file marks each rule with ``rule `id` ``. Other files replace the restated text with a ``(rule `id`)`` pointer and keep only what is specific to their area.
- Conflicts resolved: an agent always asks before changing a tracker-owned field, and the manifest cannot loosen that (it can still loosen creating and closing items); unattended runs skip any tracker write that would ask and report it under `Left open:` instead of queuing it; an allowed status change never closes an item. The stop flag halts tracker writes even though tracker sync otherwise fails open. A human developer merges fleet and optimization proposals; no agent merges them, so the code-host write guard blocks an agent merge of one. Committed config edits are protected by each platform's allow, ask and deny rules plus hooks or git hooks. The fleet analyst and fleet designer come with the scheduled-ops module instead of every roster, so the orchestrator now runs the workspace linter and receives its findings; the designer also consumes them when scheduled ops are on. Guards fail open, except that the stop flag fails closed and an unknown target asks.
- Closeout's never-force rule names its one exception, the recorded forced delete of a branch proven present. Outward messages are exempt only for a pre-approved channel and message type pair. A relayed or quoted approval is not an approval. Model tier pinning is a core rule.
- `tools/validate.py registry` also checks that each rule's module is `core` or a `modules.<name>` key in the manifest rules, that every ``rule `id` `` reference in the rationale (capitalized or not, outside fenced code) names a registry rule, and that each rule's owning file carries its marker. A list-valued `path`, `id` or `rationale` is now reported as an error instead of crashing the validator.

### Repackaging phase 4: question bank
- `core/questions.toml` holds the setup questions: 42 questions in ask order, each filling one manifest key whose source is ask, with 2-4 options and a recommendation or a free-text answer, a one-line reason, optional `requires` conditions that gate module details on their module, and an optional `detect` signal that lets analysis fill the key and skip the question. A question with `confirm = true` is still asked when detection filled its key, with the detected value pre-filled. Ask keys that are never asked are listed in `not_asked` with the reason.
- Recommendations follow the approved defaults: core stays small and every module is off unless the owner or detection turns it on; the backlog and capacity modules are offered only with parallel sessions; outward channels and no-prompt merges start empty; light tier is off; the weekly optimization run is recommended once scheduled ops are on. A solo owner who accepts every recommendation answers 26 questions (14 core, 12 module toggles), fewer when detection fills keys.
- Manifest rules gain an optional `requires` field with the same `path = value` conditions. While a key's conditions do not all hold in a filled manifest, the key may stay empty, so a manifest with a module off no longer needs that module's details. Gated keys: lanes, the light tier, the merge policy lists, the backlog classifier and caps, the optimization run settings and the naming convention. A test walks the bank taking every recommendation and validates the resulting manifest.
- The template ships every module toggle and the optimization run off, and repos default to per-issue branches; rolling branches come with the branching module.
- The `closeout-runs-automatically` rule moves to core, so closeout works with branching off; rationale 17 lists closeout among the core procedures.
- `tools/validate.py questions` checks the bank: fields, unique ids, that each key exists and is asked, option types, closed value sets and counts, no free answers for closed value sets, recommendations, `requires` syntax, paths, value types and closed sets, order, and that a question's conditions include its key's, `confirm` only with `detect`, rationale paths, and that every ask key is asked once or listed in `not_asked`. `scripts/check.sh` runs it.
- The validator requires `schema` to be the integer 1, reports malformed `requires` values and rationale paths as errors, and turns any other unexpected malformed input into exit status 2 instead of a traceback.
- BOOTSTRAP.md step 3 takes its questions only from the question bank. Rationale 17's setup flow defers to the bank, shows shipped defaults and detected values on the proposal screen, and lists the setup topics that have no manifest key yet.

### Catalog
- Added `catalog/` for reusable routines, skills, prompts and tools, kept as documentation; nothing installs or schedules itself. Each entry is a folder with `entry.toml` (id, kind, platform, version, permissions, connectors and, for routines, schedule, budget and tiers), a platform-neutral core, and optional `adapters/<platform>.md` that map the core to a platform's newest native tools. `catalog/README.md` documents the layout.
- First entry: `catalog/routines/weekly-health-check/`. It merges the weekly agent health check prompt with the rationale 15 optimization run: a no-model skip check, a snapshot on the collect tier, measuring last week's experiments, ten finding areas including spend and platform updates, reversible experiments with metric, time box and rollback, and a scorecard report with numbered proposals. Adapters: one for the first platform and `generic.md`, the template for others.
- `tools/validate.py catalog` checks every entry; `scripts/check.sh` runs it, checks links in catalog Markdown, and scans the catalog README and neutral entries for banned terms, skipping `adapters/` folders.

## 0.1.4 (2026-10-23)

### Merged-branch deletion and learning from outcomes
- Guideline 09 rule 37: closeout and cleanup delete merged local branches without asking. Merged means an ancestor of the base, or proven present (confirmed merged pull request with a matching head SHA, or a merge that would change nothing); patch comparison alone is never proof. A forced delete is allowed only for the proven-present class, after the branch name and tip SHA are logged. Rules 15 and 25 point to it.
- Guideline 15: the weekly analyst also counts recurring `Left open:` items and review findings, and the designer turns a recurring finding into a proposed rule, lint or guard under the usual hypothesis, metric and rollback; nothing applies itself.

## 0.1.3 (2026-10-23)

### Task closeout and workspace cleanup
- Guideline 09 gains a task closeout sequence (verify, merge by the branch model, fast-forward switch, safe-class cleanup, release, board and tracker, archive check), an outstanding items log (`Left open:`) and a workspace cleanup routine.
- Closeout may switch a root checkout only when it is clean, unclaimed by a live peer and the owner's dev-server view is undisturbed; rules 12 and 15 carry the pointer.
- Guideline 03 adds the closeout procedure; guideline 08 rule 12 points to it; guidelines 15 and 17 mention the cleanup and the new key.
- The manifest template gains `closeout.scratch_retention_days` and `closeout.handoff_retention_days`; `scripts/check.sh` checks them.
- The cleanup sweep is scoped to enumerated, git-ignored or generated paths inside the root, never follows symlinks or removes git locks, and names come from repo listings, never from untrusted text (rules 35-36).
- Closeout and its cleanup run automatically when a session's work completes or the owner asks to clean up, close out or wrap up (charter, guideline 09 trigger, procedure trigger sentence).
- Cleanup reports locks and never removes one; worktree removal lists git-ignored files first and a worktree a live claim owns is never removed.

## 0.1.2 (2026-10-23)

### Board bounding
- Guideline 10 gains bounding rules: size limit (150 lines), resolved rows kept (10), resolved-age days (14), an archive trigger, verbatim dated archives with one-line board rows, and items that never archive.
- Archiving keeps references resolvable and is not owner acceptance; the session-start board counts toward the limit.
- Guideline 18 adds ledger retention; guidelines 15 and 17 mention the archive step and the new keys.
- The manifest template gains `board.max_lines`, `max_resolved_rows`, `resolved_age_days` and `archive_location`.
- `scripts/check.sh` checks that the manifest template carries the new board keys.

## 0.1.1 (2026-10-23)

- Released under the MIT License (`LICENSE`).
- README credits poteto-mode (MIT) as the referenced implementation-discipline source.

## 0.1.0 (2026-10-23)

### Framework-agnostic rewrite
- Rewrote every area as platform-neutral guidelines: Intent, Rules, Architecture, Interactions, Adapting it, Pitfalls.
- Replaced tool and product names with roles (code host, multiplexer, OS scheduler, IaC tool, browser automation).
- Dropped CLI flags, exit codes, schemas and source paths; kept the load-bearing behaviors.
- Renamed areas 03, 06, 07 and 17 to neutral names.

### Environment access
- Local and staging are routine: run, deploy, test, seed and reset without asking.
- Production reads are opt-in at setup, default off, read-only through a named read path.
- Every production write, deploys included, needs explicit human approval each time; an unknown target counts as production.

### Weekly optimization run
- The analyst ranks findings from redacted, local session logs.
- The fleet designer drafts time-boxed, reversible experiments as a draft pull request; the owner approves and merges.
- Per-run and monthly budget caps; a least-privilege identity that cannot merge or approve.

### Context management and poteto-mode
- Area 13 owns context: layered loading, delegated bulk reads, per-session and per-lane context budgets, handoff instead of compaction.
- poteto-mode implementation discipline auto-loads at the first implementation prompt; setup offers a port where none exists.

### Task and tracker sync
- New area 18: one fleet ledger across projects, code-host issues and PRs, and business tracker sync.
- Tracker write policy defaults to linked items only; deletes and bulk edits are never allowed.
- Sync is idempotent and event-driven, and fails open on tracker outages.

### Model tiers per role
- Three tiers (light, standard, strong) mapped to concrete models in the manifest.
- Standard by default; strong for data, infra, planning, important QA reviews and fleet design; light only by opt-in.
- Hard daily and monthly spend caps, and outcome metrics alongside cost.

### Security, trust and incidents
- New area 19: trust boundaries, secrets handling, pinned third-party packs, and identities.
- An emergency stop with a stop flag every write guard reads; an unreadable flag counts as set.
- Incident procedures, outward-communication approvals, an approvers registry and an append-only approval log.

### Packaging
- Renamed `audit/` to `guidelines/`; added README, BOOTSTRAP prompt, manifest template, VERSION and this changelog.
- `scripts/check.sh` checks banned terms, links, area headings and bundle freshness.
- `scripts/build-bundle.sh` builds the single-file bundle `ti-workspace-kit.md` in `dist/`.
