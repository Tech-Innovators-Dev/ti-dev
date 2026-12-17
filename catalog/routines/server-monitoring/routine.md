# Server monitoring

Platform-neutral core. Load the adapter for your platform from `adapters/` first.

## Goal

Know within minutes when a server the workspace runs needs attention, without spending model calls while everything is healthy.

## Guardrails

1. **Read-only.** Check and report; never restart, scale or change anything. A fix is a separate, approved change.
2. **No model while healthy.** Every check is a deterministic tool step. A model runs only after an alert fires, to explain the failure in plain words from the check output.
3. **Redact.** Strip secrets and personal data from log excerpts before any model sees them.

## Each run

1. For each server in the workspace's list: call its health endpoint, read service status, and check disk, memory and certificate expiry against the thresholds the workspace set.
2. Record one line per server: ok, degraded or failed, with the failing check.
3. Keep a count of consecutive failures per server. At 2, raise an alert.

## Alert

One message to the workspace's ops channel or owner: the server, what failed, since when, and the last good check. Then a plain-language explanation from the small tier, with the next step the owner can approve. Repeat at most once an hour while the failure lasts, and post once when it recovers.
