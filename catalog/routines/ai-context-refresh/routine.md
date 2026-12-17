# AI context refresh

Platform-neutral core. Load the adapter for your platform from `adapters/` first.

## Goal

Agents read the same briefing a new engineer would, and it stays true as the code changes.

## Guardrails

1. **Propose, never apply.** Every change is a draft pull request; agents never change their own instructions directly. A human merges.
2. **Small diffs.** Touch only what the code change made stale. No rewrites for style.
3. **Pinned cards.** Each context card names the source revision it describes; drift is reported, not silently fixed.

## Triggers

- **After a merge** to a project repo: refresh only what the merged change touched.
- **Nightly:** a full pass over every project repo.

## Each run

1. List what changed since each card's pinned revision: structure, stack, entry points, commands.
2. For each briefing file, skill and sub-agent definition, check that its paths, commands and key names still exist.
3. Draft updates for what is stale, and a sub-agent for any new area the code gained.
4. Open one draft pull request per repo with a plain-language summary: what was stale and why the change fixes it.
5. If nothing is stale, report that in one line and open nothing.
