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
        self.questions = load("core/questions.toml")

    def assertHas(self, errors, fragment):
        self.assertTrue(any(fragment in e for e in errors), f"{fragment!r} not in {errors}")

    def rule(self, rules, path):
        return next(r for r in rules["key"] if r["path"] == path)


class ShippedFiles(Base):
    def test_template_passes(self):
        self.assertEqual(validate.check_template(self.template, self.rules), [])

    def test_registry_passes(self):
        self.assertEqual(validate.check_registry(self.registry, ROOT), [])

    def test_questions_pass(self):
        self.assertEqual(validate.check_questions(self.questions, self.rules, ROOT), [])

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


class QuestionChecks(Base):
    def q(self, bank, qid):
        return next(q for q in bank["question"] if q["id"] == qid)

    def test_failures(self):
        def options(*values):
            return [{"value": v, "label": f"option {n}"} for n, v in enumerate(values)]

        def duplicate_id(b, r):
            b["question"].append(copy.deepcopy(self.q(b, "owner-name")))

        def non_kebab(b, r):
            self.q(b, "owner-name")["id"] = "Owner_Name"

        def unknown_field(b, r):
            self.q(b, "owner-name")["colour"] = "red"

        def empty_prompt(b, r):
            self.q(b, "owner-name")["prompt"] = " "

        def list_id(b, r):
            self.q(b, "owner-name")["id"] = ["owner-name"]

        def list_key(b, r):
            self.q(b, "owner-name")["key"] = ["owner.name"]

        def unknown_key(b, r):
            self.q(b, "owner-name")["key"] = "owner.nickname"

        def key_not_ask(b, r):
            self.q(b, "owner-name")["key"] = "env_prefix"

        def option_wrong_type(b, r):
            self.q(b, "module-roster")["options"][0]["value"] = "no"

        def option_not_in_choices(b, r):
            self.rule(r, "owner.title")["choices"] = ["Owner", "Lead"]
            q = self.q(b, "owner-title")
            del q["free"]
            q["options"], q["recommended"] = options("Owner", "Boss"), "Owner"

        def recommended_not_an_option(b, r):
            self.q(b, "module-roster")["recommended"] = 0

        def missing_recommended(b, r):
            del self.q(b, "module-roster")["recommended"]

        def one_option(b, r):
            self.q(b, "module-roster")["options"] = options(False)

        def five_options(b, r):
            q = self.q(b, "owner-title")
            del q["free"]
            q["options"], q["recommended"] = options("a", "b", "c", "d", "e"), "a"

        def boolean_without_yes(b, r):
            self.q(b, "module-roster")["options"] = [{"value": False, "label": "No"}, {"value": False, "label": "Never"}]

        def duplicate_option(b, r):
            q = self.q(b, "owner-title")
            del q["free"]
            q["options"], q["recommended"] = options("a", "a"), "a"

        def option_without_label(b, r):
            del self.q(b, "module-roster")["options"][0]["label"]

        def option_without_value(b, r):
            del self.q(b, "module-roster")["options"][0]["value"]

        def option_unknown_field(b, r):
            self.q(b, "module-roster")["options"][0]["hint"] = "x"

        def options_not_tables(b, r):
            self.q(b, "module-roster")["options"] = [False, True]

        def free_and_options(b, r):
            self.q(b, "module-roster")["free"] = True

        def neither_free_nor_options(b, r):
            del self.q(b, "owner-name")["free"]

        def free_false(b, r):
            self.q(b, "owner-name")["free"] = False

        def free_recommended_wrong_type(b, r):
            self.q(b, "outward-channels")["recommended"] = "none"

        def requires_not_condition(b, r):
            self.q(b, "lanes")["requires"] = ["modules.roster"]

        def requires_bad_literal(b, r):
            self.q(b, "lanes")["requires"] = ["modules.roster = yess"]

        def requires_unknown_path(b, r):
            self.q(b, "lanes")["requires"] = ["modules.magic = true"]

        def requires_wrong_type(b, r):
            self.q(b, "lanes")["requires"] = ["modules.roster = 1"]

        def requires_later_question(b, r):
            self.q(b, "owner-name")["requires"] = ["modules.roster = true"]

        def requires_not_list(b, r):
            self.q(b, "lanes")["requires"] = "modules.roster = true"

        def empty_detect(b, r):
            self.q(b, "owner-timezone")["detect"] = ""

        def missing_rationale(b, r):
            self.q(b, "owner-name")["rationale"] = "docs/rationale/99-nothing.md"

        def rationale_traversal(b, r):
            self.q(b, "owner-name")["rationale"] = "docs/rationale/../../README.md"

        def uncovered_key(b, r):
            b["question"] = [q for q in b["question"] if q["id"] != "owner-title"]

        def asked_and_not_asked(b, r):
            b["not_asked"].append("owner.name")

        def not_asked_not_ask_key(b, r):
            b["not_asked"].append("env_prefix")

        def not_asked_twice(b, r):
            b["not_asked"].append("humans")

        def key_asked_twice(b, r):
            self.q(b, "owner-title")["key"] = "owner.name"

        def not_asked_not_list(b, r):
            b["not_asked"] = "humans"

        def unknown_top_level(b, r):
            b["order"] = []

        def no_schema(b, r):
            del b["schema"]

        def question_not_tables(b, r):
            b["question"] = "oops"

        cases = [
            ("duplicate id", duplicate_id, "duplicate id 'owner-name'"),
            ("non-kebab id", non_kebab, "id is not kebab-case"),
            ("unknown field", unknown_field, "unknown field 'colour'"),
            ("empty prompt", empty_prompt, "prompt is missing or empty"),
            ("list-valued id", list_id, "id is missing or empty"),
            ("list-valued key", list_key, "key is missing or empty"),
            ("unknown key", unknown_key, "key 'owner.nickname' is not a manifest key"),
            ("key not ask", key_not_ask, "key 'env_prefix' has source 'default', not ask"),
            ("option wrong type", option_wrong_type, "value 'no' is not a boolean"),
            ("option not in choices", option_not_in_choices, "value 'Boss' not in"),
            ("recommended not an option", recommended_not_an_option, "recommended 0 is not an option value"),
            ("missing recommended", missing_recommended, "recommended is required with options"),
            ("one option", one_option, "options must have 2-4 entries, got 1"),
            ("five options", five_options, "options must have 2-4 entries, got 5"),
            ("boolean without yes", boolean_without_yes, "needs yes and no options"),
            ("duplicate option value", duplicate_option, "duplicate value 'a'"),
            ("option without label", option_without_label, "label is missing or empty"),
            ("option without value", option_without_value, "value is missing"),
            ("option unknown field", option_unknown_field, "unknown field 'hint'"),
            ("options not tables", options_not_tables, "options must be an array of tables"),
            ("free and options", free_and_options, "set exactly one of options or free = true"),
            ("neither free nor options", neither_free_nor_options, "set exactly one of options or free = true"),
            ("free false", free_false, "free must be true when present"),
            ("free recommended wrong type", free_recommended_wrong_type, "recommended 'none' is not a list"),
            ("requires not a condition", requires_not_condition, "is not 'path = value'"),
            ("requires bad literal", requires_bad_literal, "has an unreadable value"),
            ("requires unknown path", requires_unknown_path, "requires path 'modules.magic' is not a manifest key"),
            ("requires wrong type", requires_wrong_type, "value is not a boolean"),
            ("requires a later question", requires_later_question, "which is asked later"),
            ("requires not a list", requires_not_list, "requires must be an array of strings"),
            ("empty detect", empty_detect, "detect must be a non-empty string"),
            ("missing rationale", missing_rationale, "not found under docs/rationale/"),
            ("rationale traversal", rationale_traversal, "not found under docs/rationale/"),
            ("uncovered ask key", uncovered_key, "ask key 'owner.title' has no question"),
            ("asked and not_asked", asked_and_not_asked, "'owner.name' is both asked and in not_asked"),
            ("not_asked non-ask key", not_asked_not_ask_key, "not_asked 'env_prefix' is not an ask key"),
            ("not_asked twice", not_asked_twice, "not_asked lists 'humans' 2 times"),
            ("key asked twice", key_asked_twice, "key 'owner.name' is asked by 2 questions"),
            ("not_asked not a list", not_asked_not_list, "not_asked must be an array of strings"),
            ("unknown top-level field", unknown_top_level, "unknown top-level field 'order'"),
            ("no schema", no_schema, "schema must be 1"),
            ("question not tables", question_not_tables, "[[question]] must be an array of tables"),
        ]
        for name, mutate, fragment in cases:
            with self.subTest(name):
                bank, rules = copy.deepcopy(self.questions), copy.deepcopy(self.rules)
                mutate(bank, rules)
                self.assertHas(validate.check_questions(bank, rules, ROOT), fragment)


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
            (("questions",), 0, "ok   ", ""),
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
