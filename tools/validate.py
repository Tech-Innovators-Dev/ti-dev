#!/usr/bin/env python3
"""Validate the manifest template, a filled manifest and the rules registry.

Usage (from the repo root):
  python3 tools/validate.py template
  python3 tools/validate.py manifest PATH
  python3 tools/validate.py registry

Exit status: 0 ok, 1 validation failed, 2 usage error or unreadable TOML.
"""
import re
import sys
import tomllib
from collections import Counter
from pathlib import Path

RULES_PATH = Path("core/schema/manifest-rules.toml")
TEMPLATE_PATH = Path("templates/manifest.template.toml")
REGISTRY_PATH = Path("core/rules/registry.toml")

TYPES = ("string", "integer", "float", "boolean", "list", "table")
SOURCES = ("ask", "detect", "default")
KINDS = ("prompt", "skill", "tool", "config", "docs")
REGISTRY_FIELDS = ("id", "title", "text", "kind", "module", "rationale")
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def load_toml(path):
    with open(path, "rb") as f:
        return tomllib.load(f)


def _type_ok(value, type_name):
    # bool is an int subclass, so test it first.
    if type_name == "boolean":
        return isinstance(value, bool)
    if type_name == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if type_name == "float":
        return isinstance(value, float)
    if type_name == "string":
        return isinstance(value, str)
    if type_name == "list":
        return isinstance(value, list)
    if type_name == "table":
        return isinstance(value, dict)
    return False


def _is_empty(value):
    return value == "" or value == [] or value == {}


def _rule_map(rules):
    return {r["path"]: r for r in rules.get("key", []) if "path" in r}


def template_leaves(manifest, rules):
    """Return {dotted_path: value}. Lists and declared-opaque tables are leaves."""
    opaque = {r["path"] for r in rules.get("key", []) if r.get("type") in ("list", "table")}
    leaves = {}

    def walk(table, prefix):
        for key, value in table.items():
            path = f"{prefix}.{key}" if prefix else key
            if isinstance(value, dict) and path not in opaque and value:
                walk(value, path)
            else:
                leaves[path] = value

    walk(manifest, "")
    return leaves


def _check_rules_shape(rules):
    errors = []
    if rules.get("schema") != 1:
        errors.append("rules: schema must be 1")
    counts = Counter(r.get("path") for r in rules.get("key", []))
    for path, n in counts.items():
        if n > 1:
            errors.append(f"rules: duplicate rule path {path!r}")
    for r in rules.get("key", []):
        path = r.get("path", "<missing path>")
        if r.get("type") not in TYPES:
            errors.append(f"rules: {path}: bad type {r.get('type')!r}")
        if r.get("source") not in SOURCES:
            errors.append(f"rules: {path}: bad source {r.get('source')!r}")
        if r.get("source") == "default" and "default" not in r:
            errors.append(f"rules: {path}: source default needs a default value")
    return errors


def _check_values(values, rules, filled):
    errors = _check_rules_shape(rules)
    by_path = _rule_map(rules)
    for path in sorted(values.keys() - by_path.keys()):
        errors.append(f"{path}: no rule")
    for path in sorted(by_path.keys() - values.keys()):
        errors.append(f"{path}: rule has no key in the manifest")
    for path in sorted(values.keys() & by_path.keys()):
        rule, value = by_path[path], values[path]
        source = rule.get("source")
        empty = _is_empty(value)
        # A filled manifest may override a shipped default; the template may not.
        if source == "default" and not filled and (
            value != rule.get("default") or type(value) is not type(rule.get("default"))
        ):
            errors.append(f"{path}: value {value!r} differs from default {rule.get('default')!r}")
            continue
        if source != "default" and empty and (not filled or rule.get("optional")):
            continue
        if source != "default" and empty:
            errors.append(f"{path}: required {source} value is empty")
            continue
        if not _type_ok(value, rule.get("type")):
            errors.append(f"{path}: expected {rule.get('type')}, got {type(value).__name__}")
        elif "choices" in rule and value not in rule["choices"]:
            errors.append(f"{path}: {value!r} not in {rule['choices']}")
    return errors


def check_template(template, rules):
    return _check_values(template_leaves(template, rules), rules, filled=False)


def check_manifest(manifest, rules):
    return _check_values(template_leaves(manifest, rules), rules, filled=True)


def check_registry(registry, repo_root):
    errors = []
    if registry.get("schema") != 1:
        errors.append("registry: schema must be 1")
    entries = registry.get("rule", [])
    if not entries:
        errors.append("registry: no rules")
    counts = Counter(e.get("id") for e in entries)
    for rule_id, n in counts.items():
        if n > 1:
            errors.append(f"registry: duplicate id {rule_id!r}")
    for i, e in enumerate(entries):
        label = e.get("id") or f"rule #{i + 1}"
        for field in REGISTRY_FIELDS:
            if not isinstance(e.get(field), str) or not e[field].strip():
                errors.append(f"{label}: {field} is missing or empty")
        rule_id = e.get("id")
        if isinstance(rule_id, str) and rule_id and not KEBAB.match(rule_id):
            errors.append(f"{label}: id is not kebab-case")
        if e.get("kind") and e["kind"] not in KINDS:
            errors.append(f"{label}: kind {e['kind']!r} not in {list(KINDS)}")
        rationale = e.get("rationale")
        if isinstance(rationale, str) and rationale:
            if not rationale.startswith("docs/rationale/") or not (Path(repo_root) / rationale).is_file():
                errors.append(f"{label}: rationale file {rationale!r} not found under docs/rationale/")
    return errors


def _report(what, errors):
    if errors:
        print(f"FAIL {what}:")
        for e in errors:
            print(f"  {e}")
        return 1
    print(f"ok   {what}")
    return 0


def main(argv):
    args = argv[1:]
    try:
        if args == ["template"]:
            errors = check_template(load_toml(TEMPLATE_PATH), load_toml(RULES_PATH))
            return _report(f"{TEMPLATE_PATH} matches {RULES_PATH}", errors)
        if len(args) == 2 and args[0] == "manifest":
            errors = check_manifest(load_toml(args[1]), load_toml(RULES_PATH))
            return _report(f"manifest {args[1]}", errors)
        if args == ["registry"]:
            errors = check_registry(load_toml(REGISTRY_PATH), ".")
            return _report(str(REGISTRY_PATH), errors)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print(f"validate: {exc}", file=sys.stderr)
        return 2
    print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
