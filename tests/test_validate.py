import copy
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import validate  # noqa: E402


def load(rel):
    return validate.load_toml(ROOT / rel)


class Base(unittest.TestCase):
    def setUp(self):
        self.rules = load("core/schema/manifest-rules.toml")
        self.template = load("templates/manifest.template.toml")
        self.filled = load("tests/fixtures/manifest.filled.toml")
        self.registry = load("core/rules/registry.toml")

    def assertHas(self, errors, fragment):
        self.assertTrue(any(fragment in e for e in errors), f"{fragment!r} not in {errors}")

    def rule(self, rules, path):
        return next(r for r in rules["key"] if r["path"] == path)


class ShippedFiles(Base):
    def test_template_passes(self):
        self.assertEqual(validate.check_template(self.template, self.rules), [])

    def test_registry_passes(self):
        self.assertEqual(validate.check_registry(self.registry, ROOT), [])

    def test_filled_manifest_passes(self):
        self.assertEqual(validate.check_manifest(self.filled, self.rules), [])

    def test_registry_seeds_seven_core_rules(self):
        self.assertEqual(len(self.registry["rule"]), 7)
        self.assertEqual({r["module"] for r in self.registry["rule"]}, {"core"})

    def test_leaves_stop_at_lists_and_declared_tables(self):
        leaves = validate.template_leaves(self.template, self.rules)
        self.assertIn("humans", leaves)
        self.assertIn("capacity.thresholds", leaves)
        self.assertIn("capability_map.secret_store.native", leaves)
        self.assertIn("models.roles.archetype.ui", leaves)


class TemplateChecks(Base):
    def test_failures(self):
        def drop_rule(t, r):
            r["key"] = [k for k in r["key"] if k["path"] != "owner.name"]

        def stray_key(t, r):
            t["owner"]["nickname"] = "x"

        def rule_without_key(t, r):
            del t["owner"]["title"]

        def wrong_type(t, r):
            t["board"]["max_lines"] = "150"

        def default_mismatch(t, r):
            t["board"]["max_lines"] = 151

        def bad_choice(t, r):
            t["environments"]["production"]["access"] = "write"

        def duplicate_rule(t, r):
            r["key"].append(copy.deepcopy(self.rule(r, "owner.name")))

        def changed_fallback(t, r):
            t["capability_map"]["secret_store"]["fallback"] = "something else"

        def default_without_value(t, r):
            del self.rule(r, "board.max_lines")["default"]

        def wrong_type_for_non_empty_ask(t, r):
            t["peers"]["max_sessions"] = "four"

        cases = [
            ("missing rule", drop_rule, "owner.name: no rule"),
            ("stray template key", stray_key, "owner.nickname: no rule"),
            ("rule without key", rule_without_key, "owner.title: rule has no key"),
            ("wrong type", wrong_type, "board.max_lines: value"),
            ("default mismatch", default_mismatch, "differs from default"),
            ("bad choice", bad_choice, "not in ['none', 'read-only']"),
            ("duplicate rule path", duplicate_rule, "duplicate rule path 'owner.name'"),
            ("changed fallback string", changed_fallback, "capability_map.secret_store.fallback: value"),
            ("default without value", default_without_value, "needs a default value"),
            ("typed ask value", wrong_type_for_non_empty_ask, "peers.max_sessions: expected integer"),
        ]
        for name, mutate, fragment in cases:
            with self.subTest(name):
                template, rules = copy.deepcopy(self.template), copy.deepcopy(self.rules)
                mutate(template, rules)
                self.assertHas(validate.check_template(template, rules), fragment)

    def test_empty_ask_value_of_any_type_is_allowed(self):
        self.assertEqual(self.template["capacity"]["thresholds"], "")
        self.assertEqual(validate.check_template(self.template, self.rules), [])


class ManifestChecks(Base):
    def test_failures(self):
        def empty_required(m):
            m["owner"]["name"] = ""

        def empty_required_list(m):
            m["humans"] = []

        def wrong_type(m):
            m["peers"]["max_sessions"] = "four"

        def bad_choice(m):
            m["environments"]["production"]["access"] = "write"

        def stray_key(m):
            m["owner"]["nickname"] = "x"

        cases = [
            ("empty required value", empty_required, "owner.name: required ask value is empty"),
            ("empty required list", empty_required_list, "humans: required ask value is empty"),
            ("wrong type", wrong_type, "peers.max_sessions: expected integer"),
            ("bad choice", bad_choice, "environments.production.access"),
            ("stray key", stray_key, "owner.nickname: no rule"),
        ]
        for name, mutate, fragment in cases:
            with self.subTest(name):
                manifest = copy.deepcopy(self.filled)
                mutate(manifest)
                self.assertHas(validate.check_manifest(manifest, self.rules), fragment)

    def test_optional_value_may_stay_empty(self):
        self.assertEqual(self.filled["project"]["codename"], "")
        self.assertEqual(validate.check_manifest(self.filled, self.rules), [])

    def test_default_may_be_overridden(self):
        manifest = copy.deepcopy(self.filled)
        manifest["board"]["max_lines"] = 200
        self.assertEqual(validate.check_manifest(manifest, self.rules), [])

    def test_template_is_not_a_filled_manifest(self):
        errors = validate.check_manifest(self.template, self.rules)
        self.assertHas(errors, "owner.name: required ask value is empty")


class RegistryChecks(Base):
    def test_failures(self):
        def duplicate_id(r):
            r["rule"].append(copy.deepcopy(r["rule"][0]))

        def non_kebab(r):
            r["rule"][0]["id"] = "Leave_It_Clean"

        def bad_kind(r):
            r["rule"][0]["kind"] = "hook"

        def missing_rationale(r):
            r["rule"][0]["rationale"] = "docs/rationale/99-nothing.md"

        def outside_rationale(r):
            r["rule"][0]["rationale"] = "README.md"

        def empty_text(r):
            r["rule"][0]["text"] = " "

        def no_schema(r):
            del r["schema"]

        cases = [
            ("duplicate id", duplicate_id, "duplicate id 'leave-it-clean'"),
            ("non-kebab id", non_kebab, "id is not kebab-case"),
            ("bad kind", bad_kind, "kind 'hook'"),
            ("missing rationale file", missing_rationale, "not found under docs/rationale/"),
            ("rationale outside docs/rationale", outside_rationale, "not found under docs/rationale/"),
            ("empty required field", empty_text, "text is missing or empty"),
            ("no schema", no_schema, "schema must be 1"),
        ]
        for name, mutate, fragment in cases:
            with self.subTest(name):
                registry = copy.deepcopy(self.registry)
                mutate(registry)
                self.assertHas(validate.check_registry(registry, ROOT), fragment)


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "tools" / "validate.py"), *args],
            cwd=ROOT, capture_output=True, text=True,
        )

    def test_exit_codes(self):
        for args, code, prefix in [
            (("template",), 0, "ok   "),
            (("registry",), 0, "ok   "),
            (("manifest", "tests/fixtures/manifest.filled.toml"), 0, "ok   "),
            (("manifest", "templates/manifest.template.toml"), 1, "FAIL "),
            (("manifest", "tests/fixtures/missing.toml"), 2, ""),
            (("bogus",), 2, ""),
        ]:
            with self.subTest(args=args):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertTrue(result.stdout.startswith(prefix))


if __name__ == "__main__":
    unittest.main()
