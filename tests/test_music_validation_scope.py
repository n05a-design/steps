"""Scope decision for the pull-request music validation job (P1-A7)."""

import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

from scripts import music_validation_scope as scope


class MusicValidationScopeTest(unittest.TestCase):
    def test_musical_paths_are_applicable(self):
        for path in ("src/steps/theory/chord.py", "knowledge/claims/x.json",
                     "app/ui/main_window.py", "app/ui/session_controller.py", "app/knowledge.py",
                     "pyproject.toml",
                     "schemas/project.schema.json", "tests/test_x.py",
                     ".github/workflows/python-tests.yml",
                     "scripts/music-audit-stateful-requirements.txt"):
            with self.subTest(path=path):
                self.assertTrue(scope.classify([path])["relevant"])

    def test_documentation_only_changes_are_not_applicable(self):
        decision = scope.classify(["docs/README.md", "CHANGELOG.md", "README.md"])
        self.assertFalse(decision["relevant"])
        self.assertEqual(decision["status"], "NOT_APPLICABLE")
        self.assertEqual(decision["changed_files"], 3)

    def test_prefix_does_not_match_sibling_directories(self):
        self.assertFalse(scope.is_relevant("srcs/x.py"))
        self.assertFalse(scope.is_relevant("testsuite/x.py"))
        self.assertFalse(scope.is_relevant("application/x.py"))

    def test_diff_failure_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "scope.json"
            error = subprocess.CalledProcessError(128, ["git"])
            with mock.patch.object(scope, "changed_paths", side_effect=error), \
                    mock.patch("builtins.print") as printed:
                self.assertEqual(scope.main(["--base", "missing", "--json-out", str(report)]), 0)
            printed.assert_called_once_with("relevant=true")
            self.assertTrue(json.loads(report.read_text(encoding="utf-8"))["relevant"])

    def test_workflow_checks_out_full_history_for_the_scope_diff(self):
        # A conditional expression such as ``cond && 0 || 1`` evaluates to 1
        # because 0 is falsy; the base commit is then missing and the scope
        # step fails closed instead of reporting NOT_APPLICABLE.
        workflow = (Path(__file__).resolve().parents[1] / ".github" / "workflows"
                    / "python-tests.yml").read_text(encoding="utf-8")
        job = workflow.split("continuous-music-validation:", 1)[1]
        checkout = job.split("- uses: actions/setup-python", 1)[0]
        self.assertIn("fetch-depth: 0\n", checkout)


if __name__ == "__main__":
    unittest.main()
