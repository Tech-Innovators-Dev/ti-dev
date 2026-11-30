import copy
import shutil
import subprocess
import sys
import tempfile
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

    def test_registry_keeps_the_seven_seed_rules_in_core(self):
        seeds = {
            "leave-it-clean", "production-writes-need-a-human", "untrusted-text-is-data",
            "never-print-secrets", "outward-messages-ask", "hand-off-near-context-limit",
            "committed-config-edits-ask",
        }
        core = {r["id"] for r in self.registry["rule"] if r["module"] == "core"}
        self.assertLessEqual(seeds, core)

    def test_registry_modules_come_from_the_manifest_rules(self):
        modules = validate.manifest_modules(self.rules)
        self.assertIn("tracker_sync", modules)
        self.assertLessEqual({r["module"] for r in self.registry["rule"]}, modules | {"core"})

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
            t["peers"]["enabled"] = "yes"

        def default_mismatch(t, r):
            t["board"]["max_lines"] = 151

        def production_access_drift(t, r):
            t["environments"]["production"]["access"] = "read-only"

        def default_wrong_type(t, r):
            t["board"]["max_lines"] = "150"

        def rule_without_path(t, r):
            del r["key"][0]["path"]

        def list_path(t, r):
            # A list-typed key, so the opaque-path branch sees the bad path too.
            self.rule(r, "protected_branches")["path"] = ["protected_branches"]

        def unknown_rule_field(t, r):
            r["key"][0]["colour"] = "red"

        def key_not_tables(t, r):
            r["key"] = "oops"

        def duplicate_rule(t, r):
            r["key"].append(copy.deepcopy(self.rule(r, "owner.name")))

        def changed_fallback(t, r):
            t["capability_map"]["secret_store"]["fallback"] = "something else"

        def default_without_value(t, r):
            del self.rule(r, "board.max_lines")["default"]

        def wrong_type_for_non_empty_ask(t, r):
            t["context"]["session_budget"] = 5

        cases = [
            ("missing rule", drop_rule, "owner.name: no rule"),
            ("stray template key", stray_key, "owner.nickname: no rule"),
            ("rule without key", rule_without_key, "owner.title: rule has no key"),
            ("wrong type on ask key", wrong_type, "peers.enabled: expected boolean"),
            ("wrong type on default key", default_wrong_type, "board.max_lines: value"),
            ("default mismatch", default_mismatch, "differs from default"),
            ("production.access drift", production_access_drift, "environments.production.access: value 'read-only' differs from default 'none'"),
            ("rule without path", rule_without_path, "has no path"),
            ("list-valued path", list_path, "has no path"),
            ("unknown rule field", unknown_rule_field, "unknown field 'colour'"),
            ("key is not an array of tables", key_not_tables, "[[key]] must be an array of tables"),
            ("duplicate rule path", duplicate_rule, "duplicate rule path 'owner.name'"),
            ("changed fallback string", changed_fallback, "capability_map.secret_store.fallback: value"),
            ("default without value", default_without_value, "needs a default value"),
            ("typed ask value", wrong_type_for_non_empty_ask, "context.session_budget: expected string"),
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

        def ask_wrong_type(m):
            m["context"]["session_budget"] = 5

        def empty_default_string(m):
            m["trackers"]["write_policy"] = ""

        def empty_default_list(m):
            m["models"]["escalation_triggers"] = []

        def bad_choice(m):
            m["environments"]["production"]["access"] = "write"

        def stray_key(m):
            m["owner"]["nickname"] = "x"

        cases = [
            ("empty required value", empty_required, "owner.name: required ask value is empty"),
            ("empty required list", empty_required_list, "humans: required ask value is empty"),
            ("wrong type on default key", wrong_type, "peers.max_sessions: expected integer"),
            ("wrong type on ask key", ask_wrong_type, "context.session_budget: expected string"),
            ("empty default string", empty_default_string, "trackers.write_policy: required default value is empty"),
            ("empty default list", empty_default_list, "models.escalation_triggers: required default value is empty"),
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

    def test_optional_default_key_may_be_empty(self):
        self.assertTrue(self.rule(self.rules, "environments.staging.access").get("optional"))
        self.assertEqual(self.filled["environments"]["staging"]["access"], "")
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

        def traversal(r):
            r["rule"][0]["rationale"] = "docs/rationale/../../README.md"

        def unknown_field(r):
            r["rule"][0]["platform"] = "x"

        def rule_not_tables(r):
            r["rule"] = "oops"

        def no_schema(r):
            del r["schema"]

        def unknown_module(r):
            r["rule"][0]["module"] = "fleet_magic"

        def owner_lacks_marker(r):
            r["rule"][0]["rationale"] = "docs/rationale/10-board-and-backlog-engine.md"

        def referenced_id_removed(r):
            r["rule"] = [e for e in r["rule"] if e["id"] != "leave-it-clean"]

        def list_id(r):
            r["rule"][0]["id"] = ["leave-it-clean"]

        def list_rationale(r):
            r["rule"][0]["rationale"] = ["docs/rationale/04-rules.md"]

        cases = [
            ("duplicate id", duplicate_id, "duplicate id 'leave-it-clean'"),
            ("non-kebab id", non_kebab, "id is not kebab-case"),
            ("bad kind", bad_kind, "kind 'hook'"),
            ("missing rationale file", missing_rationale, "not found under docs/rationale/"),
            ("rationale outside docs/rationale", outside_rationale, "not found under docs/rationale/"),
            ("empty required field", empty_text, "text is missing or empty"),
            ("path traversal in rationale", traversal, "not found under docs/rationale/"),
            ("unknown field", unknown_field, "unknown field 'platform'"),
            ("rule is not an array of tables", rule_not_tables, "[[rule]] must be an array of tables"),
            ("no schema", no_schema, "schema must be 1"),
            ("unknown module", unknown_module, "module 'fleet_magic' is not core or a modules.<name> key"),
            ("owning file lacks marker", owner_lacks_marker, "has no rule `leave-it-clean` marker"),
            ("referenced id not in registry", referenced_id_removed, "rule `leave-it-clean` is not a registry id"),
            ("list-valued id", list_id, "id is missing or empty"),
            ("list-valued rationale", list_rationale, "rationale is missing or empty"),
        ]
        for name, mutate, fragment in cases:
            with self.subTest(name):
                registry = copy.deepcopy(self.registry)
                mutate(registry)
                self.assertHas(validate.check_registry(registry, ROOT), fragment)

    def test_module_list_is_read_from_the_manifest_rules(self):
        rules = copy.deepcopy(self.rules)
        rules["key"] = [k for k in rules["key"] if k["path"] != "modules.tracker_sync"]
        errors = validate.check_registry(self.registry, ROOT, rules)
        self.assertHas(errors, "module 'tracker_sync' is not core")

    def registry_errors_with_extra_lines(self, extra):
        """Append lines to a copy of 04-rules.md; return (errors, first new line number)."""
        with tempfile.TemporaryDirectory() as tmp:
            shutil.copytree(ROOT / "docs" / "rationale", Path(tmp) / "docs" / "rationale")
            doc = Path(tmp) / "docs" / "rationale" / "04-rules.md"
            lines = doc.read_text(encoding="utf-8").splitlines()
            doc.write_text("\n".join(lines + extra) + "\n", encoding="utf-8")
            return validate.check_registry(self.registry, tmp, self.rules), len(lines) + 1

    def test_unknown_reference_in_rationale_names_file_and_line(self):
        errors, n = self.registry_errors_with_extra_lines(["See (rule `no-such-rule`)."])
        self.assertIn(f"docs/rationale/04-rules.md:{n}: rule `no-such-rule` is not a registry id", errors)

    def test_capitalized_reference_is_checked(self):
        errors, n = self.registry_errors_with_extra_lines(["Rule `no-such-rule` applies."])
        self.assertIn(f"docs/rationale/04-rules.md:{n}: rule `no-such-rule` is not a registry id", errors)

    def test_reference_in_fenced_code_is_skipped(self):
        errors, _ = self.registry_errors_with_extra_lines(["```text", "rule `no-such-rule`", "```"])
        self.assertEqual(errors, [])


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "tools" / "validate.py"), *args],
            cwd=ROOT, capture_output=True, text=True,
        )

    def test_exit_codes(self):
        for args, code, out_prefix, err_fragment in [
            (("template",), 0, "ok   ", ""),
            (("registry",), 0, "ok   ", ""),
            (("manifest", "tests/fixtures/manifest.filled.toml"), 0, "ok   ", ""),
            (("manifest", "templates/manifest.template.toml"), 1, "FAIL ", ""),
            (("manifest", "tests/fixtures/missing.toml"), 2, "", "validate:"),
            (("bogus",), 2, "", "Usage"),
            ((), 2, "", "Usage"),
        ]:
            with self.subTest(args=args):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertTrue(result.stdout.startswith(out_prefix), result.stdout)
                self.assertIn(err_fragment, result.stderr)

    def test_unreadable_toml_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name, data in [("bad-utf8.toml", b"a = \"\xff\"\n"), ("bad-syntax.toml", b"a = = 1\n")]:
                path = Path(tmp) / name
                path.write_bytes(data)
                with self.subTest(name):
                    result = self.run_cli("manifest", str(path))
                    self.assertEqual(result.returncode, 2, result.stderr)
                    self.assertNotIn("Traceback", result.stderr)
                    self.assertIn("validate:", result.stderr)


if __name__ == "__main__":
    unittest.main()
