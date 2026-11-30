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
RULE_FIELDS = ("path", "type", "source", "default", "optional", "choices", "note")
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# A rule reference in rationale prose: rule `some-id` (or Rule `some-id`).
RULE_REF = re.compile(r"\b[Rr]ule `([^`\n]+)`")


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


def _entries(data, name):
    """Return the tables of the array-of-tables `name`, ignoring a malformed value."""
    value = data.get(name, [])
    return [e for e in value if isinstance(e, dict)] if isinstance(value, list) else []


def _array_error(data, name, label):
    value = data.get(name, [])
    if not isinstance(value, list) or not all(isinstance(e, dict) for e in value):
        return [f"{label}: [[{name}]] must be an array of tables"]
    return []


def _keyed(rules):
    """Rule entries whose path is a string; others are reported by the shape check."""
    return [r for r in _entries(rules, "key") if isinstance(r.get("path"), str)]


def _rule_map(rules):
    return {r["path"]: r for r in _keyed(rules)}


def manifest_modules(rules):
    """Return the module names declared as modules.<name> keys in the rules."""
    return {r["path"].split(".", 1)[1] for r in _keyed(rules) if r["path"].startswith("modules.")}


def template_leaves(manifest, rules):
    """Return {dotted_path: value}. Lists and declared-opaque tables are leaves."""
    opaque = {r["path"] for r in _keyed(rules) if r.get("type") in ("list", "table")}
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
    errors = _array_error(rules, "key", "rules")
    if rules.get("schema") != 1:
        errors.append("rules: schema must be 1")
    entries = _entries(rules, "key")
    counts = Counter(r["path"] for r in _keyed(rules))
    for path, n in counts.items():
        if n > 1:
            errors.append(f"rules: duplicate rule path {path!r}")
    for i, r in enumerate(entries):
        path = r.get("path")
        if not isinstance(path, str) or not path:
            errors.append(f"rules: entry #{i + 1} has no path")
            path = f"entry #{i + 1}"
        for field in sorted(r.keys() - set(RULE_FIELDS)):
            errors.append(f"rules: {path}: unknown field {field!r}")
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
        if source == "default" and not filled:
            if value != rule.get("default") or type(value) is not type(rule.get("default")):
                errors.append(f"{path}: value {value!r} differs from default {rule.get('default')!r}")
                continue
        elif empty and (not filled or rule.get("optional")):
            continue
        elif empty:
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


def _rationale_refs(repo_root):
    """Yield (relative path, line number, rule id) for each rule reference in the rationale.

    Lines inside fenced code blocks are skipped.
    """
    root = Path(repo_root)
    for path in sorted((root / "docs" / "rationale").glob("*.md")):
        rel = path.relative_to(root).as_posix()
        fenced = False
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.lstrip().startswith("```"):
                fenced = not fenced
                continue
            if fenced:
                continue
            for m in RULE_REF.finditer(line):
                yield rel, n, m.group(1)


def check_registry(registry, repo_root, rules=None):
    """Check the registry against the manifest rules and the rationale files.

    rules defaults to the manifest rules under repo_root.
    """
    if rules is None:
        rules = load_toml(Path(repo_root) / RULES_PATH)
    modules = manifest_modules(rules)
    refs = list(_rationale_refs(repo_root))
    errors = []
    if registry.get("schema") != 1:
        errors.append("registry: schema must be 1")
    errors += _array_error(registry, "rule", "registry")
    entries = _entries(registry, "rule")
    if not entries:
        errors.append("registry: no rules")
    counts = Counter(e["id"] for e in entries if isinstance(e.get("id"), str))
    for rule_id, n in counts.items():
        if n > 1:
            errors.append(f"registry: duplicate id {rule_id!r}")
    for i, e in enumerate(entries):
        label = e.get("id") or f"rule #{i + 1}"
        for field in REGISTRY_FIELDS:
            if not isinstance(e.get(field), str) or not e[field].strip():
                errors.append(f"{label}: {field} is missing or empty")
        for field in sorted(e.keys() - set(REGISTRY_FIELDS)):
            errors.append(f"{label}: unknown field {field!r}")
        rule_id = e.get("id")
        if isinstance(rule_id, str) and rule_id and not KEBAB.match(rule_id):
            errors.append(f"{label}: id is not kebab-case")
        if e.get("kind") and e["kind"] not in KINDS:
            errors.append(f"{label}: kind {e['kind']!r} not in {list(KINDS)}")
        module = e.get("module")
        if isinstance(module, str) and module.strip() and module != "core" and module not in modules:
            errors.append(f"{label}: module {module!r} is not core or a modules.<name> key in {RULES_PATH}")
        rationale = e.get("rationale")
        if isinstance(rationale, str) and rationale:
            allowed = (Path(repo_root) / "docs" / "rationale").resolve()
            target = (Path(repo_root) / rationale).resolve()
            if not target.is_relative_to(allowed) or not target.is_file():
                errors.append(f"{label}: rationale file {rationale!r} not found under docs/rationale/")
            elif isinstance(rule_id, str) and not any(
                rid == rule_id and Path(repo_root, rel).resolve() == target for rel, _, rid in refs
            ):
                errors.append(f"{label}: owning file {rationale} has no rule `{rule_id}` marker")
    ids = {e["id"] for e in entries if isinstance(e.get("id"), str)}
    for rel, n, rid in refs:
        if rid not in ids:
            errors.append(f"{rel}:{n}: rule `{rid}` is not a registry id")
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
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        print(f"validate: {exc}", file=sys.stderr)
        return 2
    print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
