"""Compiler-backed Boolean comparison guards preserve transaction outcomes."""

import unittest

import test_cli as cli


class ComparisonGuardTests(unittest.TestCase):
    setUp = cli.CliTests.setUp
    write = cli.CliTests.write
    check = cli.CliTests.check
    lint = cli.CliTests.lint

    def inspect_guard(self, condition, *, result="true", setup="", tail=None, flag="valid"):
        self.write("src/engine/engine.odin", "package engine\n"
                   "Owner :: struct {rows: map[int]int, depth: int, failed: bool}\n"
                   "begin :: proc(owner: ^Owner) -> bool {if owner.failed {return false}; "
                   "owner.depth += 1; return " + result + "}\n"
                   "finish :: proc(owner: ^Owner) {owner.depth -= 1}\n"
                   "update :: proc(owner: ^Owner) {owner.rows[1] = 2}\n")
        if tail is None:
            tail = "engine.update(owner); engine.finish(owner)"
        source = self.write("src/procedures/procedures.odin", "package procedures\n"
                            'import "../engine"\n'
                            "run :: proc(owner, other: ^engine.Owner, " + flag + ": bool) {"
                            "_ = other; _ = " + flag + "; " + setup + "if " + condition
                            + " {return}; " + tail + "}\n")
        caller = self.write("src/application/application.odin", "package application\n"
                            'import "../engine"\nimport "../procedures"\n'
                            "owner, other: engine.Owner\n"
                            "run :: proc(valid: bool) {procedures.run(&owner, &other, valid)}\n")
        self.check(caller.parent, "-vet-tabs", "-vet-using-param", "-vet-nil-deref",
                   "-vet-uninitialized", "-vet-atomic-access", library=True)
        inspected = self.lint(source, caller)
        self.assertIn(inspected.returncode, (0, 1), inspected.stderr)
        return inspected.stderr

    def test_boolean_literal_comparisons_preserve_scope_outcomes(self):
        for condition in ("engine.begin(owner) == false", "false == engine.begin(owner)",
                          "engine.begin(owner) != true", "true != engine.begin(owner)",
                          "!engine.begin(owner) == true", "true == !engine.begin(owner)",
                          "!engine.begin(owner) != false", "false != !engine.begin(owner)"):
            with self.subTest(condition=condition):
                self.assertNotIn("OWN002:", self.inspect_guard(condition))

    def test_comparison_preserves_short_circuit_and_saved_guards(self):
        for condition, setup in (
                ("(valid && engine.begin(owner)) == false", ""),
                ("false == (valid && engine.begin(owner))", ""),
                ("(!valid || !engine.begin(owner)) != false", ""),
                ("entered != true", "entered := engine.begin(owner); "),
                ("(entered == true) == false", "entered := engine.begin(owner); ")):
            with self.subTest(condition=condition):
                self.assertNotIn("OWN002:", self.inspect_guard(condition, setup=setup))

    def test_comparisons_do_not_hide_unfinished_or_changed_scopes(self):
        cases = (
            {"condition": "engine.begin(owner) == false", "result": "false"},
            {"condition": "engine.begin(owner) != true", "tail": "engine.update(owner)"},
            {"condition": "entered == false",
             "setup": "entered := engine.begin(owner); engine.finish(owner); "},
            {"condition": "engine.begin(owner) != valid"},
            {"condition": "engine.begin(owner) != true", "flag": "true"},
            {"condition": "engine.begin(owner) == false", "flag": "false"},
            {"condition": "engine.begin(owner) == false",
             "tail": "engine.update(other); engine.finish(owner)"},
        )
        for case in cases:
            with self.subTest(case=case):
                self.assertIn("OWN002:", self.inspect_guard(**case))


if __name__ == "__main__":
    unittest.main()
