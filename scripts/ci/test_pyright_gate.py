"""Tests for pyright_gate.py: python3 -m unittest discover -s scripts/ci -p 'test_*.py'"""

import json
import os
import sys
import tempfile
import unittest
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pyright_gate as gate  # noqa: E402


def diag(file, rule, severity="error", line=0):
    return {
        "file": file,
        "rule": rule,
        "severity": severity,
        "message": "m\nmore",
        "range": {"start": {"line": line}},
    }


class Gate(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.root = Path(self.dir.name).resolve()
        self.baseline = self.root / "baseline.json"
        self.critical = self.root / "critical.toml"
        self.critical.write_text("[svc]\nfiles = []\n", encoding="utf-8")
        self._saved = gate.BASELINE, gate.CRITICAL
        gate.BASELINE, gate.CRITICAL = self.baseline, self.critical
        self.cwd = os.getcwd()
        os.chdir(self.root)

    def tearDown(self):
        os.chdir(self.cwd)
        gate.BASELINE, gate.CRITICAL = self._saved
        self.dir.cleanup()

    def run_gate(self, diagnostics, *flags):
        report = self.root / "pyright.json"
        report.write_text(
            json.dumps({"generalDiagnostics": diagnostics}), encoding="utf-8"
        )
        out = StringIO()
        with redirect_stdout(out):
            code = gate.main(["svc", str(report), *flags])
        return code, out.getvalue()

    def f(self, rel):
        return str(self.root / rel)

    def test_counts_errors_only_per_file_and_rule(self):
        found, _ = gate.counts(
            {
                "generalDiagnostics": [
                    diag(self.f("a.py"), "reportX"),
                    diag(self.f("a.py"), "reportX"),
                    diag(self.f("a.py"), "reportY", "warning"),
                    diag(self.f("b/c.py"), None),
                ]
            },
            self.root,
        )
        self.assertEqual(
            found, Counter({("a.py", "reportX"): 2, ("b/c.py", "(no rule)"): 1})
        )

    def test_update_then_same_errors_pass(self):
        errors = [diag(self.f("a.py"), "reportX"), diag(self.f("a.py"), "reportX")]
        self.assertEqual(self.run_gate(errors, "--update")[0], 0)
        self.assertEqual(
            json.loads(self.baseline.read_text())["svc"], {"a.py": {"reportX": 2}}
        )
        code, out = self.run_gate(errors)
        self.assertEqual(code, 0)
        self.assertIn("OK", out)

    def test_a_new_error_fails_and_is_listed(self):
        self.run_gate([diag(self.f("a.py"), "reportX")], "--update")
        code, out = self.run_gate(
            [diag(self.f("a.py"), "reportX"), diag(self.f("a.py"), "reportX", line=41)]
        )
        self.assertEqual(code, 1)
        self.assertIn("a.py:42", out)
        code, _ = self.run_gate(
            [diag(self.f("new.py"), "reportX"), diag(self.f("a.py"), "reportX")]
        )
        self.assertEqual(code, 1)

    def test_fewer_errors_pass_with_a_notice(self):
        self.run_gate(
            [diag(self.f("a.py"), "reportX"), diag(self.f("a.py"), "reportX")],
            "--update",
        )
        code, out = self.run_gate([diag(self.f("a.py"), "reportX")])
        self.assertEqual(code, 0)
        self.assertIn("fewer", out)

    def test_moving_an_error_to_another_rule_fails(self):
        self.run_gate([diag(self.f("a.py"), "reportX")], "--update")
        self.assertEqual(self.run_gate([diag(self.f("a.py"), "reportY")])[0], 1)

    def test_no_json_fails(self):
        report = self.root / "pyright.json"
        report.write_text("Error: something broke", encoding="utf-8")
        with redirect_stdout(StringIO()):
            self.assertEqual(gate.main(["svc", str(report)]), 1)

    def test_other_projects_are_kept_on_update(self):
        self.baseline.write_text(
            json.dumps({"other": {"x.py": {"r": 1}}}), encoding="utf-8"
        )
        self.run_gate([diag(self.f("a.py"), "reportX")], "--update")
        data = json.loads(self.baseline.read_text())
        self.assertEqual(data["other"], {"x.py": {"r": 1}})
        self.assertEqual(data["svc"], {"a.py": {"reportX": 1}})

    def critical_module(self, text):
        self.critical.write_text('[svc]\nfiles = ["a.py"]\n', encoding="utf-8")
        (self.root / "a.py").write_text(text, encoding="utf-8")
        return self.run_gate([])

    def test_a_critical_module_in_strict_mode_passes(self):
        code, _ = self.critical_module('# pyright: strict\n"""Doc."""\n')
        self.assertEqual(code, 0)
        code, _ = self.critical_module(
            "# pyright: strict\n# pyright: reportMissingTypeStubs=false\n"
        )
        self.assertEqual(code, 0)

    def test_a_critical_module_without_strict_mode_fails(self):
        for text in (
            "",
            '"""Doc."""\n',
            '"""Doc.\n# pyright: strict\n"""\n',
            "# pyright: strict, basic\n",
            "# pyright: strict\n# pyright: basic\n",
            "# pyright: strict\n#pyright:standard\n",
        ):
            with self.subTest(text):
                code, out = self.critical_module(text)
                self.assertEqual(code, 1)
                self.assertIn("a.py is a critical module", out)

    def test_a_critical_module_that_is_gone_fails(self):
        self.critical_module("# pyright: strict\n")
        (self.root / "a.py").unlink()
        code, out = self.run_gate([])
        self.assertEqual(code, 1)
        self.assertIn("doesn't exist", out)

    def test_a_project_without_a_list_of_critical_modules_fails(self):
        self.critical.write_text("[other]\nfiles = []\n", encoding="utf-8")
        code, out = self.run_gate([])
        self.assertEqual(code, 1)
        self.assertIn("no [svc]", out)


if __name__ == "__main__":
    unittest.main()
