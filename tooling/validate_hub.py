#!/usr/bin/env python3
"""Validate AI Hub resources against the JSON Schemas in core/schema/hub/.

Usage (from the repo root):
  python3 tooling/validate_hub.py              # schemas, examples/ and catalog/
  python3 tooling/validate_hub.py PATH [...]   # only these files (.yaml resources, .json messages)

Needs the pinned packages in tooling/requirements-dev.txt. The kit's own
validator (tooling/validate.py) stays standard-library only.

Exit status: 0 ok, 1 validation failed, 2 usage error or missing dependency.
"""
import json
import re
import sys
from pathlib import Path

try:
    import yaml
    from jsonschema import Draft202012Validator, FormatChecker
    from referencing import Registry, Resource
except ImportError as exc:  # pragma: no cover - exercised by check.sh
    print(f"validate_hub: missing dependency ({exc.name}); run: pip install -r tooling/requirements-dev.txt", file=sys.stderr)
    sys.exit(2)

API_VERSION = "hub.example.com/v1alpha1"
SCHEMA_DIR = Path("core/schema/hub/v1alpha1")
SCAN_DIRS = (Path("examples"), Path("catalog"))
SCHEMA_LINE = re.compile(r"^# yaml-language-server: \$schema=(\S+)$")


def kebab(kind):
    return re.sub(r"(?<!^)(?=[A-Z])", "-", kind).lower()


class Yaml12Loader(yaml.SafeLoader):
    """SafeLoader that reads only true and false as booleans, as YAML 1.2 does.

    PyYAML follows YAML 1.1, where yes, no, on and off are booleans too.
    """


Yaml12Loader.yaml_implicit_resolvers = {
    ch: [(tag, rx) for tag, rx in resolvers if tag != "tag:yaml.org,2002:bool"]
    for ch, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
Yaml12Loader.add_implicit_resolver(
    "tag:yaml.org,2002:bool", re.compile(r"^(?:true|false)$"), list("tf")
)


def load_yaml(path):
    with open(path, encoding="utf-8") as fh:
        return yaml.load(fh, Loader=Yaml12Loader)


def load_schemas(schema_dir=SCHEMA_DIR):
    """Return (registry, {kind: (schema, path)}, errors).

    Message shapes (handoff event, error) and the tool definition have no kind;
    they are in the registry for references and for check_message.
    """
    errors, kinds, resources = [], {}, []
    files = sorted(schema_dir.glob("*.schema.json"))
    if not files:
        return None, {}, [f"{schema_dir}: no *.schema.json files"]
    for f in files:
        try:
            schema = json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"{f}: not valid JSON: {exc}")
            continue
        try:
            Draft202012Validator.check_schema(schema)
        except Exception as exc:  # SchemaError
            errors.append(f"{f}: not a valid 2020-12 schema: {exc.message}")
            continue
        expected_id = f"https://hub.example.com/schemas/v1alpha1/{f.name}"
        if schema.get("$id") != expected_id:
            errors.append(f"{f}: $id must be {expected_id}")
        resources.append((schema["$id"], Resource.from_contents(schema)))
        kind = schema.get("properties", {}).get("kind", {}).get("const")
        if kind:
            if kebab(kind) + ".schema.json" != f.name:
                errors.append(f"{f}: kind {kind} belongs in {kebab(kind)}.schema.json")
            kinds[kind] = (schema, f)
    return Registry().with_resources(resources), kinds, errors


def _steps(steps):
    for step in steps or []:
        if isinstance(step, dict):
            yield step
            if step.get("type") == "parallel":
                yield from _steps(step.get("branches"))


def check_workflow(doc):
    """Checks a schema cannot express: unique step names, jump targets and approvers granted access."""
    errors = []
    top = [s for s in doc.get("spec", {}).get("steps", []) if isinstance(s, dict)]
    names = [s.get("name") for s in _steps(top)]
    seen = set()
    for n in names:
        if n in seen:
            errors.append(f"step name {n!r} is used twice")
        seen.add(n)
    targets = {s.get("name") for s in top}
    for step in _steps(top):
        jumps = [step.get(k) for k in ("next", "default", "onReject", "onTimeout")]
        jumps += [c.get("next") for c in step.get("cases", []) if isinstance(c, dict)]
        for j in jumps:
            if j is not None and j not in targets:
                errors.append(f"step {step.get('name')!r}: target {j!r} is not a top-level step")
            if j is not None and j == step.get("name"):
                errors.append(f"step {step.get('name')!r} jumps to itself")
    errors += _check_access(doc.get("spec", {}), top)
    return errors


def _check_access(spec, top):
    """Each humanApproval approver is granted approve in spec.access, unless it is a rule: resolved at run time."""
    access = spec.get("access") or {}
    granted = set(access.get("approve", []))
    errors = []
    for step in _steps(top):
        if step.get("type") != "humanApproval":
            continue
        who = step.get("approver", "")
        if isinstance(who, str) and not who.startswith("rule:") and who not in granted:
            errors.append(f"step {step.get('name')!r}: approver {who!r} is not in spec.access.approve")
    return errors


def check_skill(doc, path):
    """The skill folder holds a SKILL.md whose front matter names the skill."""
    folder = path.parent / doc["spec"]["path"]
    skill_md = folder / "SKILL.md"
    if not skill_md.is_file():
        return [f"spec.path: {skill_md} not found"]
    text = skill_md.read_text(encoding="utf-8")
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        return [f"{skill_md}: needs a front matter block"]
    try:
        front = yaml.load(m.group(1), Loader=Yaml12Loader) or {}
    except yaml.YAMLError as exc:
        return [f"{skill_md}: front matter is not valid YAML: {exc}"]
    errors = []
    if front.get("name") != doc["metadata"]["name"]:
        errors.append(f"{skill_md}: front matter name must be {doc['metadata']['name']!r}")
    if not isinstance(front.get("description"), str) or not front["description"].strip():
        errors.append(f"{skill_md}: front matter needs a description")
    return errors


def check_form(doc, path):
    """Layout and field policies name only declared fields; every field has a policy and a place."""
    spec = doc["spec"]
    fields = set(spec["fields"]["properties"])
    placed = [f for sec in spec["layout"]["sections"] for f in sec["fields"]]
    errors = [f"layout names unknown field {f!r}" for f in placed if f not in fields]
    errors += [f"fieldPolicies names unknown field {f!r}" for f in spec["fieldPolicies"] if f not in fields]
    errors += [f"field {f!r} has no data policy" for f in sorted(fields - set(spec["fieldPolicies"]))]
    errors += [f"field {f!r} is not in the layout" for f in sorted(fields - set(placed))]
    return errors


SEMANTIC = {"Workflow": lambda doc, path: check_workflow(doc), "Skill": check_skill, "Form": check_form}


def check_file(path, registry, kinds, root=Path(".")):
    errors = []
    label = str(path)
    first = path.read_text(encoding="utf-8").split("\n", 1)[0]
    try:
        doc = load_yaml(path)
    except yaml.YAMLError as exc:
        return [f"{label}: not valid YAML: {exc}"]
    if not isinstance(doc, dict):
        return [f"{label}: a resource file holds one mapping"]
    kind = doc.get("kind")
    if doc.get("apiVersion") != API_VERSION:
        errors.append(f"{label}: apiVersion must be {API_VERSION}")
    if kind not in kinds:
        return errors + [f"{label}: unknown kind {kind!r}; known: {', '.join(sorted(kinds))}"]
    schema, schema_path = kinds[kind]
    m = SCHEMA_LINE.match(first)
    if not m:
        errors.append(f"{label}: first line must name its schema: # yaml-language-server: $schema=<path>")
    elif (path.parent / m.group(1)).resolve() != schema_path.resolve():
        errors.append(f"{label}: first line names {m.group(1)}, expected the {schema_path.name} file")
    validator = Draft202012Validator(schema, registry=registry, format_checker=FormatChecker())
    for err in sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path)):
        where = "/".join(str(p) for p in err.absolute_path) or "(root)"
        errors.append(f"{label}: {where}: {err.message}")
    if not errors and kind in SEMANTIC:
        errors += [f"{label}: {e}" for e in SEMANTIC[kind](doc, path)]
    if "catalog" in path.parts and path.name == "entry.yaml" and not errors:
        errors += check_catalog_entry(path, doc, root)
    name = doc.get("metadata", {}).get("name") if isinstance(doc.get("metadata"), dict) else None
    if path.name != "entry.yaml" and name and path.stem != name and path.stem != kebab(kind):
        errors.append(f"{label}: file name must be {name}.yaml or {kebab(kind)}.yaml")
    return errors


def check_message(path, registry, schema_dir=SCHEMA_DIR):
    """A message example is JSON named after its schema: error.json, handoff-event-retry.json."""
    label = str(path)
    stems = sorted((f.name[: -len(".schema.json")] for f in schema_dir.glob("*.schema.json")), key=len, reverse=True)
    stem = next((s for s in stems if path.stem == s or path.stem.startswith(s + "-")), None)
    if stem is None:
        return [f"{label}: name it after its schema, such as error.json"]
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"{label}: not valid JSON: {exc}"]
    schema = json.loads((schema_dir / f"{stem}.schema.json").read_text(encoding="utf-8"))
    validator = Draft202012Validator(schema, registry=registry, format_checker=FormatChecker())
    return [
        f"{label}: {'/'.join(str(p) for p in e.absolute_path) or '(root)'}: {e.message}"
        for e in sorted(validator.iter_errors(doc), key=lambda e: list(e.absolute_path))
    ]


def message_files(root=Path(".")):
    base = root / "examples" / "messages"
    return sorted(base.glob("*.json")) if base.is_dir() else []


CATALOG_FOLDERS = {"routines": "Routine", "skills": "Skill", "packages": "Package", "tools": "Plugin"}
REGISTRY_PATH = Path("core/rules/registry.toml")


def check_catalog_entry(path, doc, root=Path(".")):
    """Catalog rules on top of the schema: layout, rule ids, rationale, core file, adapters."""
    errors = []
    folder = path.parent
    want = CATALOG_FOLDERS.get(folder.parent.name)
    if want is None:
        return [f"{folder}: parent folder must be one of {sorted(CATALOG_FOLDERS)}"]
    if doc.get("kind") != want:
        errors.append(f"{path}: kind must be {want} in {folder.parent.name}/")
    name = doc.get("metadata", {}).get("name")
    if name != folder.name:
        errors.append(f"{path}: metadata.name {name!r} must match folder {folder.name!r}")
    spec = doc.get("spec", {})
    try:
        import tomllib
        registry = tomllib.loads((root / REGISTRY_PATH).read_text(encoding="utf-8"))
        rule_ids = {r.get("id") for r in registry.get("rule", [])}
    except (OSError, ValueError) as exc:
        return errors + [f"{REGISTRY_PATH}: unreadable ({exc})"]
    for rid in spec.get("rules", []):
        if rid not in rule_ids:
            errors.append(f"{path}: rule {rid!r} is not in {REGISTRY_PATH}")
    for r in spec.get("rationale", []):
        if not (root / r).is_file():
            errors.append(f"{path}: rationale {r!r} not found")
    for key in ("instructionsRef",):
        if key in spec and not (folder / spec[key]).is_file():
            errors.append(f"{path}: {key} {spec[key]!r} not found")
    adapters = folder / "adapters"
    if not (adapters / "generic.md").is_file():
        errors.append(f"{folder}: adapters/generic.md is required (the template for platforms without an adapter)")
    elif adapters.is_dir():
        for a in sorted(adapters.iterdir()):
            if a.suffix != ".md" or not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.stem):
                errors.append(f"{folder}: adapter {a.name!r} must be <platform>.md in kebab-case")
    return errors


def catalog_layout_errors(root=Path(".")):
    base = root / "catalog"
    errors = []
    if not base.is_dir():
        return errors
    for kind_dir in sorted(p for p in base.iterdir() if p.is_dir()):
        if kind_dir.name not in CATALOG_FOLDERS:
            errors.append(f"{kind_dir}: unknown catalog folder (expected {sorted(CATALOG_FOLDERS)})")
            continue
        for entry_dir in sorted(p for p in kind_dir.iterdir() if p.is_dir()):
            if not (entry_dir / "entry.yaml").is_file():
                errors.append(f"{entry_dir}: missing entry.yaml")
    return errors


def resource_files(root=Path(".")):
    files = []
    for d in SCAN_DIRS:
        base = root / d
        if base.is_dir():
            files += [
                p for p in sorted(base.rglob("*.yaml"))
                if "adapters" not in p.parts
            ]
    return files


def main(argv):
    registry, kinds, errors = load_schemas()
    if registry is None:
        print("FAIL hub schemas:\n  " + "\n  ".join(errors))
        return 1
    if not argv:
        errors += catalog_layout_errors()
    paths = [Path(a) for a in argv] if argv else resource_files() + message_files()
    for p in paths:
        if not p.is_file():
            print(f"validate_hub: no such file: {p}", file=sys.stderr)
            return 2
        errors += check_message(p, registry) if p.suffix == ".json" else check_file(p, registry, kinds)
    if errors:
        print("FAIL hub resources:")
        for e in errors:
            print(f"  {e}")
        return 1
    nschemas = len(list(SCHEMA_DIR.glob("*.schema.json")))
    print(f"ok   hub: {nschemas} schemas ({len(kinds)} kinds), {len(paths)} files validate (examples and catalog)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
