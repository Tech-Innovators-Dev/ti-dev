# Platform adapters

> **Moved.** The Hub's schemas, decisions, architecture docs and default configuration are now written in the private ti-hub repo. This copy is kept for reference and no longer changes.

One folder per AI platform. Each holds the conventions every catalog entry shares on that platform, so an entry's own `adapters/<platform>.md` keeps only what is specific to that entry.

| Folder | Platform |
|---|---|
| [_template/](_template/README.md) | Copy it to add a platform |
| [claude/](claude/README.md) | Claude (Claude Code, the Agent SDK, Claude apps) |

How "latest and greatest" works without going stale:

1. **Entries name needs, not products.** Tiers (`small`, `mid`, `large`) and connector kinds never name a model, vendor or product.
2. **Platform folders hold the mapping.** Each maps every tier, connector kind and mechanism to that platform's native feature, and tells a run to confirm the newest model in each tier from the platform's current docs when it starts.
3. **Entry adapters hold only what is entry-specific:** the run prompt and native settings. An optional `tested-with` line records the model last verified, for provenance only.
4. **New platforms add, never edit.** A platform adds a folder here and one file per entry; neutral cores do not change.

Adapters may name their platform's products, so the neutral-term scan skips every `adapters/` folder.
