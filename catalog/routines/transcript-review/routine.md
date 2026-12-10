# Transcript review

Platform-neutral core. Load the adapter for your platform from `adapters/` first.

## Goal

Transcripts stay safe to keep and short-lived, and what they show about agent behaviour reaches the owner once a week.

## Guardrails

1. **Redact first.** Remove secrets and personal data before any analysis. Health data never enters a transcript; if found, it is deleted and reported.
2. **Retention.** Delete transcripts older than the workspace's retention (default 30 days).
3. **Report, don't change.** Findings feed the weekly summary and the weekly health check; this routine changes no instructions.

## Each night

1. Redact the day's new transcripts in place.
2. Delete transcripts past retention, and count them.
3. Tag patterns: repeated permission prompts, tool errors, refusals, loops, user corrections, spend far above a role's usual.

## Weekly summary

Once a week, post the counts and the top patterns, each with one short redacted excerpt and its date, to the owner. Link the weekly health check report when one exists.
