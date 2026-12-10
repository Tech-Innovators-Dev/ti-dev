#!/usr/bin/env python3
"""Validate the manifest template, a filled manifest, the rules registry and the question bank.

Usage (from the repo root):
  python3 tooling/validate.py template
  python3 tooling/validate.py manifest PATH
  python3 tooling/validate.py registry
  python3 tooling/validate.py questions
  python3 tooling/validate.py catalog

Exit status: 0 ok, 1 validation failed, 2 usage error or unreadable TOML.
"""
import re
import sys
import tomllib
from collections import Counter
from pathlib import Path

RULES_PATH = Path("core/schema/manifest-rules.toml")
TEMPLATE_PATH = Path("kit/templates/manifest.template.toml")
REGISTRY_PATH = Path("core/rules/registry.toml")
QUESTIONS_PATH = Path("core/questions.toml")
CATALOG_PATH = Path("catalog")

TYPES = ("string", "integer", "float", "boolean", "list", "table")
SOURCES = ("ask", "detect", "default")
KINDS = ("prompt", "skill", "tool", "config", "docs")
REGISTRY_FIELDS = ("id", "title", "text", "kind", "module", "rationale")
RULE_FIELDS = ("path", "type", "source", "default", "optional", "choices", "note", "requires")
QUESTION_FIELDS = (
    "id", "key", "prompt", "options", "free", "recommended", "why", "requires", "detect", "confirm", "rationale",
)
QUESTION_TEXT_FIELDS = ("id", "key", "prompt", "why", "rationale")
QUESTIONS_TOP = ("schema", "question", "not_asked")
# A requires condition: "path = value", value in TOML literal form, on one line.
CONDITION = re.compile(r"[ \t]*([A-Za-z0-9_.-]+)[ \t]*=[ \t]*([^\s#][^\n\r#]*?)[ \t]*")
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
# A rule reference in rationale prose: rule `some-id` (or Rule `some-id`).
RULE_REF = re.compile(r"\b[Rr]ule `([^`\n]+)`")


def _schema_ok(data):
    # The integer 1 only: not true, not 1.0.
    return type(data.get("schema")) is int and data["schema"] == 1


def _parse_condition(cond):
    """Return (path, value) for a "path = value" condition, or None if it does not parse."""
    m = CONDITION.fullmatch(cond) if isinstance(cond, str) else None
    if not m:
        return None
    path, literal = m.groups()
    try:
        parsed = tomllib.loads(f"v = {literal}")
    except (tomllib.TOMLDecodeError, RecursionError):
        return None
    return path, parsed["v"]


def _check_conditions(label, conds, by_path, own_path):
    """Check a requires array. Return (errors, [(path, value), ...] for the valid ones)."""
    if not isinstance(conds, list):
        return [f"{label}: requires must be an array of strings"], []
    errors, parsed = [], []
    for cond in conds:
        pv = _parse_condition(cond)
        if pv is None:
            errors.append(f"{label}: requires {cond!r} is not 'path = value' with a readable value")
            continue
        path, value = pv
        rule = by_path.get(path)
        if rule is None:
            errors.append(f"{label}: requires path {path!r} is not a manifest key")
            continue
        if path == own_path:
            errors.append(f"{label}: requires its own key {path!r}")
        if not _type_ok(value, rule.get("type")):
            errors.append(f"{label}: requires {cond!r}: value is not a {rule.get('type')}")
        elif "choices" in rule and value not in rule["choices"]:
            errors.append(f"{label}: requires {cond!r}: value not in {rule['choices']}")
        parsed.append((path, value))
    return errors, parsed


def _holds(conds, values):
    """True when every parsable condition holds in values (strict equality)."""
    for cond in conds if isinstance(conds, list) else []:
        pv = _parse_condition(cond)
        if pv is not None and not (pv[0] in values and _same_value(values[pv[0]], pv[1])):
            return False
    return True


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
    by_path = _rule_map(rules)
    if not _schema_ok(rules):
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
        if "requires" in r:
            errors += _check_conditions(f"rules: {path}", r["requires"], by_path, r.get("path"))[0]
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
        elif empty and (not filled or rule.get("optional") or not _holds(rule.get("requires", []), values)):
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


def _rationale_target(repo_root, rationale):
    """Return the resolved rationale file, or None if it is not a file under docs/rationale/."""
    try:
        allowed = (Path(repo_root) / "docs" / "rationale").resolve()
        target = (Path(repo_root) / rationale).resolve()
        return target if target.is_relative_to(allowed) and target.is_file() else None
    except (ValueError, OSError):  # an embedded null byte, an unusable path
        return None


def _same_value(a, b):
    # Strict: True does not equal 1, and 1 does not equal 1.0.
    return type(a) is type(b) and a == b


def check_registry(registry, repo_root, rules=None):
    """Check the registry against the manifest rules and the rationale files.

    rules defaults to the manifest rules under repo_root.
    """
    if rules is None:
        rules = load_toml(Path(repo_root) / RULES_PATH)
    modules = manifest_modules(rules)
    refs = list(_rationale_refs(repo_root))
    errors = []
    if not _schema_ok(registry):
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
            target = _rationale_target(repo_root, rationale)
            if target is None:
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


def _check_options(label, q, rule):
    errors = []
    options = q["options"]
    if not isinstance(options, list) or not all(isinstance(o, dict) for o in options):
        return [f"{label}: options must be an array of tables"]
    if not 2 <= len(options) <= 4:
        errors.append(f"{label}: options must have 2-4 entries, got {len(options)}")
    values = []
    for n, o in enumerate(options, 1):
        for field in sorted(o.keys() - {"value", "label"}):
            errors.append(f"{label}: option {n}: unknown field {field!r}")
        if not isinstance(o.get("label"), str) or not o["label"].strip():
            errors.append(f"{label}: option {n}: label is missing or empty")
        if "value" not in o:
            errors.append(f"{label}: option {n}: value is missing")
            continue
        value = o["value"]
        if any(_same_value(value, v) for v in values):
            errors.append(f"{label}: option {n}: duplicate value {value!r}")
        values.append(value)
        if rule is None:
            continue
        if not _type_ok(value, rule.get("type")):
            errors.append(f"{label}: option {n}: value {value!r} is not a {rule.get('type')}")
        elif "choices" in rule and value not in rule["choices"]:
            errors.append(f"{label}: option {n}: value {value!r} not in {rule['choices']}")
    if rule is not None and rule.get("type") == "boolean" and not (
        any(v is True for v in values) and any(v is False for v in values)
    ):
        errors.append(f"{label}: a boolean question needs yes and no options")
    if "recommended" not in q:
        errors.append(f"{label}: recommended is required with options")
    elif not any(_same_value(q["recommended"], v) for v in values):
        errors.append(f"{label}: recommended {q['recommended']!r} is not an option value")
    return errors


def _check_requires(label, requires, by_path, position, index, key_rule):
    errors, parsed = _check_conditions(label, requires, by_path, None)
    for path, _ in parsed:
        if path in position and position[path] >= index:
            errors.append(f"{label}: requires {path!r}, which is not asked earlier")
    if key_rule is not None and isinstance(key_rule.get("requires"), list):
        mine = {(p, type(v), repr(v)) for p, v in parsed}
        for cond in key_rule["requires"]:
            pv = _parse_condition(cond)
            if pv is not None and (pv[0], type(pv[1]), repr(pv[1])) not in mine:
                errors.append(f"{label}: requires lacks {cond!r} from its key's rule")
    return errors


def check_questions(bank, rules, repo_root):
    """Check the question bank against the manifest rules and the rationale files."""
    errors = _array_error(bank, "question", "questions")
    if not _schema_ok(bank):
        errors.append("questions: schema must be 1")
    for field in sorted(bank.keys() - set(QUESTIONS_TOP)):
        errors.append(f"questions: unknown top-level field {field!r}")
    entries = _entries(bank, "question")
    if not entries:
        errors.append("questions: no questions")
    by_path = _rule_map(rules)
    ask_keys = {p for p, r in by_path.items() if r.get("source") == "ask"}

    ids = Counter(q["id"] for q in entries if isinstance(q.get("id"), str))
    for qid, n in ids.items():
        if n > 1:
            errors.append(f"questions: duplicate id {qid!r}")
    position = {}
    for i, q in enumerate(entries):
        if isinstance(q.get("key"), str):
            position.setdefault(q["key"], i)

    for i, q in enumerate(entries):
        qid = q.get("id")
        label = qid if isinstance(qid, str) and qid else f"question #{i + 1}"
        for field in QUESTION_TEXT_FIELDS:
            if not isinstance(q.get(field), str) or not q[field].strip():
                errors.append(f"{label}: {field} is missing or empty")
        for field in sorted(q.keys() - set(QUESTION_FIELDS)):
            errors.append(f"{label}: unknown field {field!r}")
        if isinstance(qid, str) and qid and not KEBAB.match(qid):
            errors.append(f"{label}: id is not kebab-case")
        key = q.get("key")
        rule = by_path.get(key) if isinstance(key, str) else None
        if isinstance(key, str) and key:
            if rule is None:
                errors.append(f"{label}: key {key!r} is not a manifest key")
            elif rule.get("source") != "ask":
                errors.append(f"{label}: key {key!r} has source {rule.get('source')!r}, not ask")
                rule = None
        if "free" in q and q["free"] is not True:
            errors.append(f"{label}: free must be true when present")
        has_options, free = "options" in q, q.get("free") is True
        if has_options == free:
            errors.append(f"{label}: set exactly one of options or free = true")
        if has_options:
            errors += _check_options(label, q, rule)
        if free and rule is not None and (rule.get("type") == "boolean" or "choices" in rule):
            errors.append(f"{label}: key {key!r} has a closed value set; give options, not free")
        elif free and "recommended" in q and rule is not None and not _type_ok(q["recommended"], rule.get("type")):
            errors.append(f"{label}: recommended {q['recommended']!r} is not a {rule.get('type')}")
        if "requires" in q or (rule is not None and "requires" in rule):
            errors += _check_requires(label, q.get("requires", []), by_path, position, i, rule)
        if "detect" in q and (not isinstance(q["detect"], str) or not q["detect"].strip()):
            errors.append(f"{label}: detect must be a non-empty string")
        if "confirm" in q:
            if q["confirm"] is not True:
                errors.append(f"{label}: confirm must be true when present")
            if "detect" not in q:
                errors.append(f"{label}: confirm needs detect")
        rationale = q.get("rationale")
        if isinstance(rationale, str) and rationale and _rationale_target(repo_root, rationale) is None:
            errors.append(f"{label}: rationale file {rationale!r} not found under docs/rationale/")

    asked = Counter(q["key"] for q in entries if isinstance(q.get("key"), str))
    for key, n in asked.items():
        if n > 1:
            errors.append(f"questions: key {key!r} is asked by {n} questions")
    not_asked = bank.get("not_asked", [])
    if not isinstance(not_asked, list) or not all(isinstance(k, str) for k in not_asked):
        errors.append("questions: not_asked must be an array of strings")
        not_asked = []
    for key, n in Counter(not_asked).items():
        if n > 1:
            errors.append(f"questions: not_asked lists {key!r} {n} times")
        if key not in ask_keys:
            errors.append(f"questions: not_asked {key!r} is not an ask key")
        if key in asked:
            errors.append(f"questions: {key!r} is both asked and in not_asked")
    for key in sorted(ask_keys - asked.keys() - set(not_asked)):
        errors.append(f"questions: ask key {key!r} has no question and is not in not_asked")
    return errors


CATALOG_KINDS = {"routines": "routine", "skills": "skill", "prompts": "prompt", "tools": "tool"}
CATALOG_STRINGS = ("id", "kind", "platform", "version", "title", "summary", "core")
CATALOG_ROUTINE_TABLES = ("schedule", "budget", "tiers")
SEMVER = re.compile(r"^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$")
TIERS = ("light", "standard", "strong")


def _str_list(value):
    return isinstance(value, list) and all(isinstance(v, str) and v for v in value)


def check_catalog_entry(entry, folder, repo_root):
    """Check one catalog entry.toml. folder is the entry's folder path."""
    folder = Path(folder)
    label = str(folder)
    errors = []
    if not _schema_ok(entry):
        errors.append(f"{label}: schema must be the integer 1")
    for key in CATALOG_STRINGS:
        if not isinstance(entry.get(key), str) or not entry.get(key):
            errors.append(f"{label}: {key} must be a non-empty string")
    if errors:
        return errors
    if not KEBAB.match(entry["id"]):
        errors.append(f"{label}: id {entry['id']!r} is not kebab-case")
    if entry["id"] != folder.name:
        errors.append(f"{label}: id {entry['id']!r} does not match folder {folder.name!r}")
    want = CATALOG_KINDS.get(folder.parent.name)
    if want is None:
        errors.append(f"{label}: parent folder must be one of {sorted(CATALOG_KINDS)}")
    elif entry["kind"] != want:
        errors.append(f"{label}: kind {entry['kind']!r} must be {want!r} in {folder.parent.name}/")
    if not SEMVER.match(entry["version"]):
        errors.append(f"{label}: version {entry['version']!r} is not semantic (x.y.z)")
    core = folder / entry["core"]
    if not core.is_file():
        errors.append(f"{label}: core file {entry['core']!r} not found")
    rationale = entry.get("rationale", [])
    if not _str_list(rationale):
        errors.append(f"{label}: rationale must be a list of paths")
    else:
        for r in rationale:
            if not (Path(repo_root) / r).is_file():
                errors.append(f"{label}: rationale {r!r} not found")
    perms = entry.get("permissions")
    if not isinstance(perms, dict):
        errors.append(f"{label}: permissions table is required")
    else:
        if perms.get("mode") not in ("read-only", "read-write"):
            errors.append(f"{label}: permissions.mode must be 'read-only' or 'read-write'")
        for k in ("allow", "deny"):
            if not _str_list(perms.get(k, [])):
                errors.append(f"{label}: permissions.{k} must be a list of strings")
    conns = entry.get("connectors")
    if not isinstance(conns, dict):
        errors.append(f"{label}: connectors table is required")
    else:
        for k in ("required", "optional"):
            if not _str_list(conns.get(k, [])):
                errors.append(f"{label}: connectors.{k} must be a list of strings")
    if entry["kind"] == "routine":
        for t in CATALOG_ROUTINE_TABLES:
            if not isinstance(entry.get(t), dict):
                errors.append(f"{label}: routines need a [{t}] table")
        tiers = entry.get("tiers") if isinstance(entry.get("tiers"), dict) else {}
        for step, tier in tiers.items():
            if tier not in TIERS:
                errors.append(f"{label}: tiers.{step} {tier!r} must be one of {TIERS}")
    adapters = folder / "adapters"
    if entry["platform"] == "neutral" and adapters.is_dir():
        for a in sorted(adapters.iterdir()):
            if a.suffix != ".md" or not KEBAB.match(a.stem):
                errors.append(f"{label}: adapter {a.name!r} must be <platform>.md in kebab-case")
    return errors


def check_catalog(catalog_root, repo_root):
    catalog_root = Path(catalog_root)
    errors = []
    entries = sorted(catalog_root.glob("*/*/entry.toml"))
    for kind_dir in sorted(p for p in catalog_root.iterdir() if p.is_dir()):
        if kind_dir.name not in CATALOG_KINDS:
            errors.append(f"{kind_dir}: unknown catalog folder (expected {sorted(CATALOG_KINDS)})")
            continue
        for entry_dir in sorted(p for p in kind_dir.iterdir() if p.is_dir()):
            if not (entry_dir / "entry.toml").is_file():
                errors.append(f"{entry_dir}: missing entry.toml")
    for path in entries:
        errors.extend(check_catalog_entry(load_toml(path), path.parent, repo_root))
    return errors, len(entries)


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
        if args == ["questions"]:
            errors = check_questions(load_toml(QUESTIONS_PATH), load_toml(RULES_PATH), ".")
            return _report(f"{QUESTIONS_PATH} matches {RULES_PATH}", errors)
        if args == ["catalog"]:
            errors, n = check_catalog(CATALOG_PATH, ".")
            return _report(f"{CATALOG_PATH}: {n} entries", errors)
    except (OSError, tomllib.TOMLDecodeError, UnicodeDecodeError) as exc:
        print(f"validate: {exc}", file=sys.stderr)
        return 2
    except Exception as exc:  # malformed input the checks did not anticipate; never a traceback
        print(f"validate: malformed input ({type(exc).__name__}: {exc})", file=sys.stderr)
        return 2
    print(__doc__.strip().split("\n\n")[1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
