#!/bin/sh
# Check the kit docs. Run from the repo root. Exits non-zero on any failure.
#   1. banned-term grep (framework, vendor and platform names)
#   2. every relative .md link resolves
#   3. area files have the six headings in order
#   4. dist/ matches a fresh build
#   5. manifest template, rules registry and question bank validate,
#      Hub schemas, examples and catalog entries validate, and the unit tests pass
#      (python3 3.11 or newer; Hub checks need tooling/requirements-dev.txt)
set -u
LC_ALL=C
export LC_ALL

[ -f VERSION ] || { echo "check: run from the repo root (VERSION not found)" >&2; exit 2; }

fail=0
tmpdir=$(mktemp -d "${TMPDIR:-/tmp}/ti-check.XXXXXX") || exit 2
trap 'rm -rf "$tmpdir"' EXIT INT TERM

targets="kit README.md CHANGELOG.md CONTRIBUTING.md docs dist core tests"
# Catalog: every entry is platform-neutral; only adapters/ folders may name a platform.
targets="$targets catalog"

# 1. Banned terms. Scans only the platform-neutral layers listed in $targets.
# Hub folders (docs/architecture/hub, core/schema/hub) record product decisions
# and open standards that name vendors, so they are not scanned; nor is examples/.
# Platform adapters (adapters/, added in a later phase, and catalog adapters/
# folders) are exempt by design, because they must name their platform. tooling/ holds this list, so it is not scanned.
# Root agent instruction files for a platform (its rules file and hidden config folder)
# are not in $targets for the same reason; CONTRIBUTING.md keeps the neutral copy of their rules.
cat > "$tmpdir/banned" <<'EOF'
claude|anthropic|openai|codex|gemini|copilot|cursor|sonnet|opus|haiku|\.claude|SKILL\.md|settings\.json|mcp|PreToolUse|SessionStart|PreCompact|UserPromptSubmit|SendMessage|plugin|marketplace|frontmatter|github|tmux|systemd|cgroup|/proc|terraform|playwright
(^|[^-[:alnum:]])AGENTS\.md
(^|[^[:alnum:]_-])gh([^[:alnum:]_-]|$)
(^|[[:space:]`(])/ti-
(^|[^[:alnum:]_-])(aws|gcloud|azure|gitlab|bitbucket|slack|launchd|cron)([^[:alnum:]_-]|$)
plan mode
swappiness
jira
monday
EOF
# A Hub resource's own field names (such as a package's "plugins:" key) are
# product vocabulary, not a platform name, so a line holding only that key is allowed.
grep -rniEI --exclude-dir=__pycache__ --exclude-dir=adapters --exclude-dir=hub --exclude=test_validate_hub.py -f "$tmpdir/banned" $targets 2>/dev/null \
  | grep -vE '\.yaml:[0-9]+:[[:space:]]*plugins:[[:space:]]*$' > "$tmpdir/hits"
if [ -s "$tmpdir/hits" ]; then
  echo "FAIL banned terms:"
  sed 's/^/  /' "$tmpdir/hits" | cut -c1-160
  fail=1
else
  echo "ok   banned terms: none"
fi

# 2. Relative .md links resolve.
nlinks=0
: > "$tmpdir/missing"
for f in README.md CHANGELOG.md kit/*.md $(find docs -name '*.md' | sort) $(find catalog -name '*.md' 2>/dev/null | sort); do
  dir=$(dirname "$f")
  grep -oE '\]\([^)#: ]+\.md(#[^)]*)?\)' "$f" | sed 's/^](//; s/)$//; s/#.*//' | sort -u > "$tmpdir/links"
  while IFS= read -r l; do
    nlinks=$((nlinks + 1))
    [ -e "$dir/$l" ] || echo "  $f -> $l" >> "$tmpdir/missing"
  done < "$tmpdir/links"
done
if [ -s "$tmpdir/missing" ]; then
  echo "FAIL links:"; cat "$tmpdir/missing"; fail=1
else
  echo "ok   links: $nlinks unique per-file links resolve"
fi

# 3. Area headings.
expected="Intent|Rules|Architecture|Interactions|Adapting it|Pitfalls"
nareas=0
hfail=0
for f in docs/rationale/[0-9][0-9]-*.md; do
  case "$f" in docs/rationale/00-*|docs/rationale/17-*) continue ;; esac
  nareas=$((nareas + 1))
  got=$(sed -n 's/^## //p' "$f" | paste -sd'|' -)
  if [ "$got" != "$expected" ]; then
    echo "FAIL headings: $f has: $got"; hfail=1; fail=1
  fi
done
[ "$hfail" -eq 0 ] && echo "ok   headings: $nareas area files have the six headings in order"

# 4. Bundle freshness.
if sh tooling/build-bundle.sh "$tmpdir/bundle.md" > /dev/null && cmp -s "$tmpdir/bundle.md" dist/ti-workspace-kit.md; then
  echo "ok   bundle: dist/ti-workspace-kit.md is current"
else
  echo "FAIL bundle: dist/ti-workspace-kit.md is missing or stale; run tooling/build-bundle.sh"
  fail=1
fi

# 5. Data shapes and tests. Standard-library Python only (tomllib needs 3.11).
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
  echo "check: python3 3.11 or newer is required (tomllib)" >&2
  exit 2
fi
if python3 tooling/validate.py template > "$tmpdir/out" 2>&1; then
  cat "$tmpdir/out"
else
  cat "$tmpdir/out"; fail=1
fi
if python3 tooling/validate.py registry > "$tmpdir/out" 2>&1; then
  cat "$tmpdir/out"
else
  cat "$tmpdir/out"; fail=1
fi
if python3 tooling/validate.py questions > "$tmpdir/out" 2>&1; then
  cat "$tmpdir/out"
else
  cat "$tmpdir/out"; fail=1
fi
# Hub schemas and resources need the pinned dev packages in tooling/requirements-dev.txt.
if python3 tooling/validate_hub.py > "$tmpdir/out" 2>&1; then
  cat "$tmpdir/out"
else
  cat "$tmpdir/out"; fail=1
fi
if python3 -m unittest discover -s tests -q > "$tmpdir/out" 2>&1; then
  echo "ok   tests: unit tests pass"
else
  echo "FAIL tests:"; sed 's/^/  /' "$tmpdir/out"; fail=1
fi

if [ "$fail" -ne 0 ]; then echo "check: FAILED"; exit 1; fi
echo "check: all passed"
