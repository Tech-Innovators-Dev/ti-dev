"""Tests for tooling/validate_hub.py. Skipped when the dev dependencies are missing."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tooling"))

try:
    import yaml  # noqa: F401
    import jsonschema  # noqa: F401
    HAVE_DEPS = True
except ImportError:
    HAVE_DEPS = False

if HAVE_DEPS:
    import validate_hub as vh

WORKFLOW = ROOT / "examples/workflows/expense-approval.yaml"
SOURCE = ROOT / "examples/sources/cloud-production.yaml"


@unittest.skipUnless(HAVE_DEPS, "pip install -r tooling/requirements-dev.txt")
class HubTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.registry, cls.kinds, errors = vh.load_schemas(ROOT / vh.SCHEMA_DIR)
        assert not errors, errors

    def check_doc(self, doc, name="x.yaml", schema="workflow.schema.json"):
        with tempfile.TemporaryDirectory() as tmp:
            # Place the file where the schema path in its first line resolves.
            d = Path(tmp) / "examples" / "kind"
            d.mkdir(parents=True)
            p = d / name
            line = f"# yaml-language-server: $schema={(ROOT / vh.SCHEMA_DIR / schema)}"
            p.write_text(line + "\n" + yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
            return vh.check_file(p, self.registry, self.kinds)

    def wf(self):
        return vh.load_yaml(WORKFLOW)

    def assertHas(self, errors, fragment):
        self.assertTrue(any(fragment in e for e in errors), f"{fragment!r} not in {errors}")

    def test_examples_pass(self):
        for p in (WORKFLOW, SOURCE):
            self.assertEqual(vh.check_file(p, self.registry, self.kinds), [], p)

    def test_known_kinds(self):
        self.assertIn("Workflow", self.kinds)
        self.assertIn("Source", self.kinds)

    def test_yaml12_booleans(self):
        with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False) as fh:
            fh.write("a: yes\nb: true\nc: off\n")
        self.assertEqual(vh.load_yaml(fh.name), {"a": "yes", "b": True, "c": "off"})

    def test_bad_workflows(self):
        cases = []
        d = self.wf(); d["spec"]["steps"][1]["cases"][0]["next"] = "nowhere"
        cases.append((d, "target 'nowhere' is not a top-level step"))
        d = self.wf(); d["spec"]["steps"][2]["name"] = "route"
        cases.append((d, "used twice"))
        d = self.wf(); d["spec"]["steps"][2]["approver"] = "manager"
        cases.append((d, "does not match"))
        d = self.wf(); d["spec"]["steps"][0]["branches"][0]["runAs"] = "admin"
        cases.append((d, "spec/steps/0"))
        d = self.wf(); d["spec"]["trigger"] = {"type": "schedule"}
        cases.append((d, "'schedule' is a required property"))
        d = self.wf(); d["spec"]["budgets"]["maxCost"]["amount"] = 0.5
        cases.append((d, "maxCost/amount"))
        d = self.wf(); d["apiVersion"] = "hub.example.com/v1"
        cases.append((d, "apiVersion must be"))
        d = self.wf(); d["metadata"]["name"] = "Expense_Approval"
        cases.append((d, "metadata/name"))
        d = self.wf(); d["spec"]["steps"][4]["next"] = "notify-submitter"
        cases.append((d, "jumps to itself"))
        d = self.wf(); d["spec"]["steps"][0]["branches"] = d["spec"]["steps"][0]["branches"][:1]
        cases.append((d, "spec/steps/0"))
        for doc, fragment in cases:
            with self.subTest(fragment=fragment):
                self.assertHas(self.check_doc(doc, "expense-approval.yaml"), fragment)

    def test_bad_sources(self):
        good = vh.load_yaml(SOURCE)
        cases = []
        d = copy.deepcopy(good); d["spec"]["auth"]["mode"] = "shared"
        cases.append((d, "spec/auth/mode"))
        d = copy.deepcopy(good); d["spec"]["connection"]["secretRef"] = {"store": "secrets", "key": "k", "value": "hunter2"}
        cases.append((d, "spec/connection/secretRef"))
        d = copy.deepcopy(good); d["spec"]["refresh"]["schedule"] = "nightly"
        cases.append((d, "spec/refresh/schedule"))
        d = copy.deepcopy(good); del d["spec"]["usageNote"]
        cases.append((d, "'usageNote' is a required property"))
        for doc, fragment in cases:
            with self.subTest(fragment=fragment):
                self.assertHas(self.check_doc(doc, "cloud-production.yaml", "source.schema.json"), fragment)

    def test_missing_schema_line_and_unknown_kind(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "thing.yaml"
            p.write_text("apiVersion: hub.example.com/v1alpha1\nkind: Gadget\nmetadata: {name: thing}\n", encoding="utf-8")
            self.assertHas(vh.check_file(p, self.registry, self.kinds), "unknown kind 'Gadget'")
            p.write_text(WORKFLOW.read_text(encoding="utf-8").split("\n", 1)[1], encoding="utf-8")
            self.assertHas(vh.check_file(p, self.registry, self.kinds), "first line must name its schema")

    def test_phase3_examples_pass(self):
        files = vh.resource_files(ROOT) + vh.message_files(ROOT)
        self.assertGreaterEqual(len(files), 10)
        for p in files:
            check = vh.check_message(p, self.registry, ROOT / vh.SCHEMA_DIR) if p.suffix == ".json" \
                else vh.check_file(p, self.registry, self.kinds)
            self.assertEqual(check, [], p)

    def test_bad_plugin_and_routine(self):
        plugin = vh.load_yaml(ROOT / "examples/plugins/ticket-tracker.yaml")
        d = copy.deepcopy(plugin); del d["spec"]["tools"][0]["_meta"]["com.example.hub/dataPolicy"]
        self.assertHas(self.check_doc(d, "ticket-tracker.yaml", "plugin.schema.json"), "spec/tools/0/_meta")
        d = copy.deepcopy(plugin); d["spec"]["server"] = {"mode": "vendorHosted"}
        self.assertHas(self.check_doc(d, "ticket-tracker.yaml", "plugin.schema.json"), "'url' is a required property")
        routine = vh.load_yaml(ROOT / "examples/routines/server-health-check.yaml")
        d = copy.deepcopy(routine); del d["spec"]["workflow"]
        self.assertHas(self.check_doc(d, "server-health-check.yaml", "routine.schema.json"), "spec")

    def test_skill_needs_skill_md(self):
        skill = vh.load_yaml(ROOT / "catalog/skills/plain-language-plan/entry.yaml")
        self.assertHas(self.check_doc(skill, "plain-language-plan.yaml", "skill.schema.json"), "SKILL.md")

    def test_bad_handoff(self):
        msg = json.loads((ROOT / "examples/messages/handoff-event.json").read_text(encoding="utf-8"))
        msg["data"]["task"] = "Line one.\nLine two."
        msg["data"]["next"]["action"] = "improvise"
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "handoff-event-bad.json"
            p.write_text(json.dumps(msg), encoding="utf-8")
            errors = vh.check_message(p, self.registry, ROOT / vh.SCHEMA_DIR)
        self.assertHas(errors, "data/task")
        self.assertHas(errors, "data/next/action")

    def check_msg(self, name, msg):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / name
            p.write_text(json.dumps(msg), encoding="utf-8")
            return vh.check_message(p, self.registry, ROOT / vh.SCHEMA_DIR)

    def msg(self, name):
        return json.loads((ROOT / "examples/messages" / name).read_text(encoding="utf-8"))

    def test_gateway_contracts(self):
        for name in ("connection.json", "tool-call.json", "tool-result.json"):
            self.assertEqual(self.check_msg(name, self.msg(name)), [], name)
        plugin = vh.load_yaml(ROOT / "examples/plugins/ticket-tracker.yaml")
        d = copy.deepcopy(plugin); del d["spec"]["access"]
        self.assertHas(self.check_doc(d, "ticket-tracker.yaml", "plugin.schema.json"), "'access' is a required property")
        d = copy.deepcopy(plugin); d["spec"]["access"] = {"service": True}
        self.assertHas(self.check_doc(d, "ticket-tracker.yaml", "plugin.schema.json"), "'users' is a required property")
        c = self.msg("connection.json"); c["authMode"] = "service"
        self.assertHas(self.check_msg("connection-bad.json", c), "caller")
        c = self.msg("connection.json"); c["credential"] = "token-in-plain-text"
        self.assertHas(self.check_msg("connection-bad.json", c), "credential")
        r = self.msg("tool-result.json"); r["status"] = "denied"
        self.assertHas(self.check_msg("tool-result-bad.json", r), "'error' is a required property")
        call = self.msg("tool-call.json"); del call["runId"]
        self.assertHas(self.check_msg("tool-call-bad.json", call), "runId")

    def test_catalog_entry_rules(self):
        import shutil
        src = ROOT / "catalog/routines/weekly-health-check"
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            for rel in ("core", "docs"):
                shutil.copytree(ROOT / rel, root / rel)
            entry = root / "catalog/routines/weekly-health-check"
            shutil.copytree(src, entry)
            path = entry / "entry.yaml"
            self.assertEqual(vh.check_catalog_entry(path, vh.load_yaml(path), root), [])
            doc = vh.load_yaml(path)
            doc["spec"]["rules"].append("no-such-rule")
            doc["spec"]["rationale"].append("docs/rationale/99-missing.md")
            doc["metadata"]["name"] = "other-name"
            errors = vh.check_catalog_entry(path, doc, root)
            self.assertHas(errors, "'no-such-rule' is not in")
            self.assertHas(errors, "99-missing.md")
            self.assertHas(errors, "must match folder")
            (entry / "adapters/generic.md").unlink()
            self.assertHas(vh.check_catalog_entry(path, vh.load_yaml(path), root), "adapters/generic.md is required")
            moved = root / "catalog/widgets/weekly-health-check"
            shutil.copytree(entry, moved)
            self.assertHas(vh.check_catalog_entry(moved / "entry.yaml", doc, root), "parent folder must be one of")
            self.assertHas(vh.catalog_layout_errors(root), "unknown catalog folder")

    def test_form_fields_need_policy_and_place(self):
        form = vh.load_yaml(ROOT / "catalog/packages/forms-and-approvals/forms/expense-report.yaml")
        self.assertEqual(vh.check_form(form, None), [])
        d = copy.deepcopy(form)
        name = next(iter(d["spec"]["fieldPolicies"]))
        del d["spec"]["fieldPolicies"][name]
        self.assertHas(vh.check_form(d, None), f"field {name!r} has no data policy")
        d = copy.deepcopy(form)
        d["spec"]["layout"]["sections"][0]["fields"].append("ghost")
        self.assertHas(vh.check_form(d, None), "layout names unknown field 'ghost'")

    def test_workflow_access(self):
        d = self.wf(); del d["spec"]["access"]
        self.assertHas(self.check_doc(d, "expense-approval.yaml"), "'access' is a required property")
        d = self.wf(); d["spec"]["access"]["run"] = ["everyone"]
        self.assertHas(self.check_doc(d, "expense-approval.yaml"), "spec/access/run/0")
        d = self.wf(); d["spec"]["access"]["approve"] = ["group:finance"]
        self.assertHas(self.check_doc(d, "expense-approval.yaml"), "approver 'role:manager' is not in spec.access.approve")
        d = self.wf(); d["spec"]["access"]["approve"] = ["group:finance"]
        for step in d["spec"]["steps"]:
            if step.get("type") == "humanApproval":
                step["approver"] = "rule:requester-supervisor"
        self.assertEqual(self.check_doc(d, "expense-approval.yaml"), [])

    def test_wrong_file_name(self):
        self.assertHas(self.check_doc(self.wf(), "other.yaml"), "file name must be expense-approval.yaml")


if __name__ == "__main__":
    unittest.main()
