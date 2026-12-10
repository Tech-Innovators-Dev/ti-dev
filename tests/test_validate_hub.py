"""Tests for tooling/validate_hub.py. Skipped when the dev dependencies are missing."""
import copy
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

    def test_wrong_file_name(self):
        self.assertHas(self.check_doc(self.wf(), "other.yaml"), "file name must be expense-approval.yaml")


if __name__ == "__main__":
    unittest.main()
