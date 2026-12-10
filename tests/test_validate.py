import contextlib
import copy
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tooling"))
import validate  # noqa: E402


def mock_stderr():
    return contextlib.redirect_stderr(io.StringIO())


def load(rel):
    return validate.load_toml(ROOT / rel)


class Base(unittest.TestCase):
    def setUp(self):
        self.rules = load("core/schema/manifest-rules.toml")
        self.template = load("kit/templates/manifest.template.toml")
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

    def test_template_ships_every_module_off(self):
        self.assertFalse(any(self.template["modules"].values()))
        self.assertIs(self.template["optimization_run"]["enabled"], False)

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

        def gate(path, *conds):
            def mutate(t, r):
                self.rule(r, path)["requires"] = list(conds)
            return mutate

        def requires_not_list(t, r):
            self.rule(r, "lanes")["requires"] = "modules.roster = true"

        def schema_true(t, r):
            r["schema"] = True

        def schema_float(t, r):
            r["schema"] = 1.0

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
            ("rule requires not a condition", gate("lanes", "modules.roster"), "rules: lanes: requires 'modules.roster' is not 'path = value'"),
            ("rule requires newline", gate("lanes", "modules.roster = true\nx = 1"), "is not 'path = value'"),
            ("rule requires trailing junk", gate("lanes", "modules.roster = true x"), "is not 'path = value'"),
            ("rule requires comment", gate("lanes", "modules.roster = true # on"), "is not 'path = value'"),
            ("rule requires deep nesting", gate("lanes", "modules.roster = " + "[" * 5000), "is not 'path = value'"),
            ("rule requires unknown path", gate("lanes", "modules.magic = true"), "requires path 'modules.magic' is not a manifest key"),
            ("rule requires itself", gate("lanes", "lanes = []"), "requires its own key 'lanes'"),
            ("rule requires wrong type", gate("lanes", "modules.roster = 1"), "value is not a boolean"),
            ("rule requires value outside choices", gate("lanes", "environments.production.access = 'write'"), "value not in ['none', 'read-only']"),
            ("rule requires not a list", requires_not_list, "rules: lanes: requires must be an array of strings"),
            ("rules schema true", schema_true, "rules: schema must be 1"),
            ("rules schema float", schema_float, "rules: schema must be 1"),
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

    def test_gated_key_may_be_empty_while_its_module_is_off(self):
        manifest = copy.deepcopy(self.filled)
        manifest["modules"]["scheduled_ops"] = False
        manifest["optimization_run"]["day"] = ""
        manifest["optimization_run"]["per_run_cap"]["cost"] = ""
        self.assertEqual(validate.check_manifest(manifest, self.rules), [])

    def test_gated_key_is_required_while_its_module_is_on(self):
        manifest = copy.deepcopy(self.filled)
        self.assertTrue(manifest["modules"]["scheduled_ops"])
        manifest["optimization_run"]["day"] = ""
        self.assertHas(validate.check_manifest(manifest, self.rules), "optimization_run.day: required ask value is empty")

    def test_every_gate_condition_must_hold(self):
        manifest = copy.deepcopy(self.filled)
        manifest["optimization_run"]["enabled"] = False
        manifest["optimization_run"]["day"] = ""
        self.assertEqual(validate.check_manifest(manifest, self.rules), [])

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

        def schema_true(r):
            r["schema"] = True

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
            ("schema true", schema_true, "registry: schema must be 1"),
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

        def no_questions(b, r):
            b["question"] = []

        def schema_true(b, r):
            b["schema"] = True

        def not_asked_non_string(b, r):
            b["not_asked"] = ["humans", 1, ["x"]]

        def requires_self(b, r):
            self.q(b, "lanes")["requires"] = ["modules.roster = true", "lanes = []"]

        def requires_deep_nesting(b, r):
            self.q(b, "lanes")["requires"] = ["modules.roster = " + "[" * 5000]

        def requires_outside_choices(b, r):
            q = self.q(b, "lanes")
            q["requires"] = ["modules.roster = true", "environments.production.access = 'write'"]

        def requires_lacks_rule_condition(b, r):
            del self.q(b, "lanes")["requires"]

        def requires_lacks_one_of_two(b, r):
            self.q(b, "optimization-run-day")["requires"] = ["optimization_run.enabled = true"]

        def free_boolean(b, r):
            q = self.q(b, "module-roster")
            del q["options"], q["recommended"]
            q["free"] = True

        def free_with_choices(b, r):
            self.rule(r, "owner.title")["choices"] = ["Owner", "Lead"]

        def confirm_without_detect(b, r):
            self.q(b, "owner-name")["confirm"] = True

        def confirm_false(b, r):
            self.q(b, "lanes")["confirm"] = False

        def rationale_null_byte(b, r):
            self.q(b, "owner-name")["rationale"] = "docs/rationale/\x00.md"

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
            ("requires bad literal", requires_bad_literal, "with a readable value"),
            ("requires unknown path", requires_unknown_path, "requires path 'modules.magic' is not a manifest key"),
            ("requires wrong type", requires_wrong_type, "value is not a boolean"),
            ("requires a later question", requires_later_question, "which is not asked earlier"),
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
            ("no questions", no_questions, "questions: no questions"),
            ("schema true", schema_true, "questions: schema must be 1"),
            ("not_asked non-string", not_asked_non_string, "not_asked must be an array of strings"),
            ("requires its own key", requires_self, "requires 'lanes', which is not asked earlier"),
            ("requires deep nesting", requires_deep_nesting, "with a readable value"),
            ("requires value outside choices", requires_outside_choices, "value not in ['none', 'read-only']"),
            ("requires lacks the rule's condition", requires_lacks_rule_condition, "requires lacks 'modules.roster = true'"),
            ("requires lacks one rule condition", requires_lacks_one_of_two, "requires lacks 'modules.scheduled_ops = true'"),
            ("free on a boolean key", free_boolean, "has a closed value set; give options, not free"),
            ("free on a key with choices", free_with_choices, "key 'owner.title' has a closed value set"),
            ("confirm without detect", confirm_without_detect, "confirm needs detect"),
            ("confirm false", confirm_false, "confirm must be true when present"),
            ("rationale with a null byte", rationale_null_byte, "not found under docs/rationale/"),
        ]
        for name, mutate, fragment in cases:
            with self.subTest(name):
                bank, rules = copy.deepcopy(self.questions), copy.deepcopy(self.rules)
                mutate(bank, rules)
                self.assertHas(validate.check_questions(bank, rules, ROOT), fragment)


    def test_non_ask_key_skips_option_checks(self):
        bank = copy.deepcopy(self.questions)
        self.q(bank, "module-roster")["key"] = "env_prefix"
        errors = validate.check_questions(bank, self.rules, ROOT)
        self.assertHas(errors, "not ask")
        self.assertFalse(any("is not a string" in e for e in errors), errors)

    def test_solo_recommended_path_yields_a_valid_manifest(self):
        """Walk the bank taking every recommendation; the manifest must validate."""
        manifest = copy.deepcopy(self.filled)
        leaves = validate.template_leaves(manifest, self.rules)
        by_path = validate._rule_map(self.rules)
        empty = {"string": "", "list": [], "table": {}, "boolean": False}
        asked = []
        for q in self.questions["question"]:
            rule = by_path[q["key"]]
            if validate._holds(q.get("requires", []), leaves):
                asked.append(q["id"])
                value = q["recommended"] if "recommended" in q else leaves[q["key"]]
            else:
                value = empty[rule["type"]]
            leaves[q["key"]] = value
            table = manifest
            *parents, last = q["key"].split(".")
            for part in parents:
                table = table[part]
            table[last] = value
        self.assertEqual(validate.check_manifest(manifest, self.rules), [])
        self.assertFalse(any(manifest["modules"].values()))
        self.assertEqual(len(asked), 26, asked)


class Cli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / "tooling" / "validate.py"), *args],
            cwd=ROOT, capture_output=True, text=True,
        )

    def test_exit_codes(self):
        for args, code, out_prefix, err_fragment in [
            (("template",), 0, "ok   ", ""),
            (("registry",), 0, "ok   ", ""),
            (("questions",), 0, "ok   ", ""),
            (("manifest", "tests/fixtures/manifest.filled.toml"), 0, "ok   ", ""),
            (("manifest", "kit/templates/manifest.template.toml"), 1, "FAIL ", ""),
            (("manifest", "tests/fixtures/missing.toml"), 2, "", "validate:"),
            (("bogus",), 2, "", "Usage"),
            ((), 2, "", "Usage"),
        ]:
            with self.subTest(args=args):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertTrue(result.stdout.startswith(out_prefix), result.stdout)
                self.assertIn(err_fragment, result.stderr)

    def test_unexpected_error_exits_2_without_traceback(self):
        def boom(*args):
            raise ValueError("bad input")

        original = validate.check_manifest
        validate.check_manifest = boom
        try:
            with tempfile.TemporaryDirectory() as tmp, mock_stderr() as err:
                path = Path(tmp) / "m.toml"
                path.write_text("a = 1\n")
                self.assertEqual(validate.main(["validate.py", "manifest", str(path)]), 2)
            self.assertIn("validate: malformed input (ValueError: bad input)", err.getvalue())
        finally:
            validate.check_manifest = original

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


class CatalogChecks(unittest.TestCase):
    ENTRY = ROOT / "catalog/routines/weekly-health-check"

    def copy_entry(self, tmp):
        dst = Path(tmp) / "catalog/routines/weekly-health-check"
        shutil.copytree(self.ENTRY, dst)
        return dst

    def test_shipped_catalog_passes(self):
        errors, n = validate.check_catalog(ROOT / "catalog", ROOT)
        self.assertEqual(errors, [])
        self.assertGreaterEqual(n, 1)

    def test_failures(self):
        base = validate.load_toml(self.ENTRY / "entry.toml")
        cases = [
            ("schema", lambda e: e.update(schema=True), "schema must be the integer 1"),
            ("id", lambda e: e.update(id="other-name"), "does not match folder"),
            ("kebab", lambda e: e.update(id="Bad_Id"), "not kebab-case"),
            ("kind", lambda e: e.update(kind="skill"), "must be 'routine'"),
            ("version", lambda e: e.update(version="1.0"), "not semantic"),
            ("core", lambda e: e.update(core="missing.md"), "core file"),
            ("rationale", lambda e: e.update(rationale=["docs/nope.md"]), "rationale 'docs/nope.md' not found"),
            ("perm mode", lambda e: e["permissions"].update(mode="write"), "permissions.mode"),
            ("perm list", lambda e: e["permissions"].update(allow="all"), "permissions.allow"),
            ("no perms", lambda e: e.pop("permissions"), "permissions table is required"),
            ("connectors", lambda e: e["connectors"].update(required=[1]), "connectors.required"),
            ("schedule", lambda e: e.pop("schedule"), "need a [schedule] table"),
            ("tier", lambda e: e["tiers"].update(analyze="huge"), "tiers.analyze"),
            ("missing string", lambda e: e.pop("title"), "title must be a non-empty string"),
        ]
        for name, mutate, expected in cases:
            with self.subTest(name):
                entry = copy.deepcopy(base)
                mutate(entry)
                errors = validate.check_catalog_entry(entry, self.ENTRY, ROOT)
                self.assertTrue(any(expected in e for e in errors), errors)

    def test_folder_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            dst = self.copy_entry(tmp)
            (dst / "adapters" / "Bad Name.txt").write_text("x")
            (Path(tmp) / "catalog/routines/empty-entry").mkdir()
            (Path(tmp) / "catalog/widgets").mkdir()
            errors, _ = validate.check_catalog(Path(tmp) / "catalog", ROOT)
            joined = "\n".join(errors)
            self.assertIn("adapter 'Bad Name.txt'", joined)
            self.assertIn("empty-entry: missing entry.toml", joined)
            self.assertIn("unknown catalog folder", joined)


if __name__ == "__main__":
    unittest.main()
