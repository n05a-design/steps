"""E13-C: a failed open or save never changes the open project (synthetic files only)."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tests import test_settings_workspace as _harness


class ProjectFailureStateTests(unittest.TestCase):
    setUp = _harness.SettingsWorkspaceTests.setUp
    open = _harness.SettingsWorkspaceTests.open

    def snapshot(self, window):
        session = window.controller.session
        return (list(session.chords), window.controller.revision, session.is_dirty, window._project_path)

    def test_failed_open_leaves_the_open_project_untouched_and_reports_the_error(self):
        window, _root = self.open()
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        good = folder / "good.stepsproj"
        with patch("tkinter.filedialog.asksaveasfilename", return_value=str(good)):
            self.assertTrue(window._on_save_project())
        window.controller.add_chord("Em7")
        before = self.snapshot(window)
        broken = {
            "corrupt": "{not json",
            "future": json.dumps({"schema_version": 999, "chords": ["C"]}),
            "future-semver": json.dumps({
                "schema_version": "99.0.0",
                "app_version": "0.10.0-dev",
                "project_id": "future-test",
                "title": "Future",
                "time_settings": {
                    "ppq": 480,
                    "time_signature": {"numerator": 4, "denominator": 4},
                    "tempo_bpm": 120.0,
                },
                "tracks": [],
            }),
            "unknown-chord": json.dumps({"schema_version": 1, "chords": ["Zzz9"]}),
            "unknown-chord-semver": json.dumps({
                "schema_version": "1.0.0",
                "app_version": "0.10.0-dev",
                "project_id": "unknown-chord-test",
                "title": "Bad Chord",
                "time_settings": {
                    "ppq": 480,
                    "time_signature": {"numerator": 4, "denominator": 4},
                    "tempo_bpm": 120.0,
                },
                "tracks": [
                    {
                        "track_id": "trk_chords",
                        "track_type": "CHORDS",
                        "name": "Chords Track",
                        "channel": 0,
                        "events": [{"start_tick": 0, "duration_ticks": 480, "payload": {"symbol": "Zzz9"}}],
                    }
                ],
            }),
            "empty": "",
        }
        for name, text in broken.items():
            with self.subTest(name):
                path = folder / f"{name}.stepsproj"
                path.write_text(text, encoding="utf-8")
                with patch("tkinter.filedialog.askopenfilename", return_value=str(path)), \
                        patch("tkinter.messagebox.askyesnocancel", return_value=False), \
                        patch("tkinter.messagebox.showerror") as error, \
                        patch("tkinter.messagebox.showinfo") as info:
                    self.assertFalse(window._on_open_project())
                self.assertEqual(error.call_count, 1)
                info.assert_not_called()
                self.assertEqual(self.snapshot(window), before)

    @unittest.skipIf(os.name == "nt" or os.geteuid() == 0, "needs POSIX permissions and a non-root user")
    def test_failed_save_to_a_read_only_folder_reports_the_error_and_keeps_the_dirty_state(self):
        window, _root = self.open()
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        locked = folder / "locked"
        locked.mkdir()
        locked.chmod(0o500)
        self.addCleanup(locked.chmod, 0o700)
        before = self.snapshot(window)
        self.assertTrue(before[2], "precondition: unsaved project")
        with patch("tkinter.filedialog.asksaveasfilename", return_value=str(locked / "x.stepsproj")), \
                patch("tkinter.messagebox.showerror") as error:
            self.assertFalse(window._on_save_project_as())
        self.assertEqual(error.call_count, 1)
        self.assertEqual(self.snapshot(window), before)
        self.assertFalse((locked / "x.stepsproj").exists())


if __name__ == "__main__":
    unittest.main()
