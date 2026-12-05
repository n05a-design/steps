"""Tests for active UI text localization inventory."""

import subprocess
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class TestUiTextInventory(unittest.TestCase):
    def test_active_ui_text_has_no_uncataloged_literal_widget_text(self):
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "scripts/check_ui_text_inventory.py",
                "--check",
            ],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("UI TEXT INVENTORY PASS", result.stdout)


class TestRawExceptionTextDetector(unittest.TestCase):
    def _findings(self, source: str) -> list[str]:
        import ast
        import importlib.util

        spec = importlib.util.spec_from_file_location(
            "check_ui_text_inventory", ROOT / "scripts/check_ui_text_inventory.py",
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        path = ROOT / "app/ui/example.py"
        return module.raw_exception_findings(path, ast.parse(source))

    def test_raw_exception_text_in_dialogs_and_text_widgets_is_reported(self):
        source = (
            "def handler(self):\n"
            "    try:\n"
            "        pass\n"
            "    except ValueError as exc:\n"
            "        messagebox.showerror(title, str(exc))\n"
            "        self.detail.insert('end', '\\n\\n' + str(exc))\n"
        )
        self.assertEqual(len(self._findings(source)), 2)

    def test_localized_frame_around_exception_text_passes(self):
        source = (
            "def handler(self):\n"
            "    try:\n"
            "        pass\n"
            "    except ValueError as exc:\n"
            "        messagebox.showerror(title, t('harmony.error.apply', error=exc))\n"
            "        self.detail.insert('end', t('harmony.error.apply', error=exc))\n"
        )
        self.assertEqual(self._findings(source), [])
