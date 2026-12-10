# Dev Environments

Platform-neutral core of the Hub's first package. Load the adapter for your platform from `adapters/` first. It gives a startup a professional engineering setup on day one, and everything it builds lives as code in the company's own version-control organization, ready for the first engineering hire.

## What it sets up

| Area | Result |
|---|---|
| Repos | Created from templates with a protected main branch, required reviews and checks, code owners and a pull request template |
| Dev environments | A dev container per repo, an agent briefing file and skills, so a new laptop or any coding agent is ready in one step |
| CI and cloud | CI templates, secret scanning and dependency updates; separate dev, staging and production accounts; deploys with short-lived credentials |
| Developers | One approval grants code-host access, a working dev environment and the right boards; one approval removes it all and rotates what the person could read |
| Tickets | Branches and pull requests carry the tracker key from day one |

## Onboarding, step by step

1. **Sign-up.** Web form, single sign-on with a second factor enforced; one question sets plain-language or technical mode.
2. **Intake.** A short chat form: regulated status, health data, other personal data, team size, approvers, planned hires, stack, cloud, code host, trackers. "Not sure" takes the stricter setting.
3. **Chat and projects.** One channel per project plus a private admin channel. A project is one channel, one project repo holding the AI context and a list of member repos, and every repo the product needs. Requests start with a dev command and run in a tracked thread.
4. **Code host and tracker.** An app installed on selected repos, acting as the requesting user where the host allows; the tracker connected read-only as the business record. People are matched across tools by verified email, and the admin confirms.
5. **Cloud and the dev-environment server.** A one-time bootstrap creates a read-only role for the Hub, a deploy role only the company's infrastructure repo can use from CI, and encrypted state storage. The dev-environment server goes on a new cloud server, an existing server, or a single developer's machine.
6. **Discovery.** Read-only, in an isolated sandbox on the company's server: code, history, settings, cloud accounts, databases. The output is an inventory and a gap report against the [dev-baseline](rule-sets/dev-baseline.yaml) rule set. A live secret raises a private alert at once.
7. **Plan and approval.** Every fix drafted as code, grouped into one company-wide plan and one plan per project, each opening with four plain lines and the exact diff one click away. Unapproved plans expire after 7 days.
8. **Apply and verify.** Re-check the plan against the current state, apply in dependency order, stop at the first failure, read every setting back, run a smoke test per project. Afterwards a daily drift check proposes adopting or reverting hand changes.
9. **Developers.** Access in one approval; dev environments managed by the server; AI context and sub-agents generated per project.
10. **Summary and handover.** A summary in chat, an engineering handbook in the infrastructure repo, a weekly digest, and a validation record for regulated companies.

The default workflow for steps 1 to 8 is [workflows/environment-setup.yaml](workflows/environment-setup.yaml).

## Dev agent roles

Each role names a tier; the platform adapter maps the tier to a model and ships the role as a pinned sub-agent definition.

| Role | Does | Tier |
|---|---|---|
| chief-dev | Plans, splits the work, checks results, talks to the person | mid |
| implementer | Routine features, fixes and tests | mid |
| specialist | Architecture, security-sensitive changes, data migrations, bugs the implementer could not fix | large |
| reviewer | Fresh-context review before the QA stamp | large |
| explorer | Searches the codebase, reads docs, summarizes; never edits code | small |

Admins change a role's tier or model per workspace, and a person can ask for a model inline for one task.

## Review pipeline

Every change, from a person or an agent, passes this pipeline before a human sees it.

1. **Checks.** Build, tests, lint, secret scan, dependency scan.
2. **QA agents.** Tests and code quality, security, one area agent per area the change touches, and a docs-and-context agent. Privacy and traceability agents join for health-data and regulated projects.
3. **Fix loop.** Findings go back to the author, up to three rounds; after that the change goes to a human with the open findings marked.
4. **Stamps.** Each QA result is a typed stamp on one commit: MATCH or MISMATCH for visuals; VERIFIED, NOT VERIFIED or INCONCLUSIVE for behaviour; and a docs stamp. A new commit needs fresh stamps unless its diff misses the stamped files. A skipped check is recorded as N/A with a reason. The kit's [ship bar](../../../docs/rationale/05-ship-bar-and-stamps.md) holds the full rules.
5. **Human review.** Two or more developers: one approving human review plus passing checks. One developer: checks plus an AI review, author may merge with a logged override. Regulated projects: always a human second reviewer.

## Coding sessions

Code changes run through a coding connector on the company's dev-environment server: one session per task, in its own worktree and sandbox, with credentials injected by a proxy. Before each tool runs, the session asks Hub policy; reading secrets, pushing to main and production commands are blocked, and anything above the task's risk tier becomes an approval. A session may finish only after tests, build and lint pass, and it returns a structured result: summary, files changed, checks run, pull request link.

## Default rules

- Nothing changes without an approved plan, or a routine-tier policy an admin approved once.
- No long-lived cloud keys; CI deploys with short-lived credentials.
- Everything the package creates lives as code in the company's own organization.

## How it relates to the kit

The [ti-workspace kit](../../../kit/BOOTSTRAP.md) stays a standalone product. This package uses it as the generator of each project's AI context in step 9.
