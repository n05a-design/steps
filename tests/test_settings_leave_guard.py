"""E13-C: unsaved settings are never dropped silently by navigation or by quitting."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from tests import test_settings_workspace as _harness


class SettingsLeaveGuardTests(unittest.TestCase):
    setUp = _harness.SettingsWorkspaceTests.setUp
    open = _harness.SettingsWorkspaceTests.open
    saved = _harness.SettingsWorkspaceTests.saved

    def edited_settings(self):
        window, root = self.open()
        panel = window.open_settings("appearance")
        root.update()
        panel.draft.set("theme_preference", "light")
        self.assertTrue(panel.dirty, "precondition: unsaved edit")
        return window, root, panel

    def navigate(self, window, root, answer):
        with patch("tkinter.messagebox.askyesnocancel", return_value=answer) as ask:
            window.workspace_host.nav_buttons["home"].invoke()
            root.update()
        return ask

    def test_navigation_asks_once_and_cancel_keeps_the_edited_settings_open(self):
        window, root, panel = self.edited_settings()
        revision = window.controller.revision
        ask = self.navigate(window, root, None)
        self.assertEqual(ask.call_count, 1)
        self.assertEqual(window.workspace_host.current, "settings")
        self.assertTrue(panel.dirty)
        self.assertEqual(window.controller.revision, revision)

    def test_navigation_discard_leaves_and_stores_nothing(self):
        window, root, panel = self.edited_settings()
        ask = self.navigate(window, root, False)
        self.assertEqual(ask.call_count, 1)
        self.assertEqual(window.workspace_host.current, "home")
        self.assertNotEqual(self.saved().get("theme_preference") if self.settings_file.exists() else None, "light")

    def test_navigation_save_stores_the_edit_and_leaves(self):
        window, root, _panel = self.edited_settings()
        ask = self.navigate(window, root, True)
        self.assertEqual(ask.call_count, 1)
        self.assertEqual(window.workspace_host.current, "home")
        self.assertEqual(self.saved()["theme_preference"], "light")

    def test_failed_save_keeps_the_settings_open_with_every_edit(self):
        window, root, panel = self.edited_settings()
        with patch("app.settings.os.replace", side_effect=OSError("disk full")), \
                patch("tkinter.messagebox.showerror"):
            self.navigate(window, root, True)
        self.assertEqual(window.workspace_host.current, "settings")
        self.assertTrue(panel.dirty)
        self.assertEqual(panel.draft.value("theme_preference"), "light")

    def test_clean_settings_leave_without_a_dialog(self):
        window, root = self.open()
        window.open_settings("appearance")
        root.update()
        ask = self.navigate(window, root, None)
        self.assertEqual(ask.call_count, 0)
        self.assertEqual(window.workspace_host.current, "home")

    def test_quitting_asks_about_the_settings_first_and_cancel_keeps_the_app_open(self):
        window, root, _panel = self.edited_settings()
        window._shutdown = MagicMock()
        with patch("tkinter.messagebox.askyesnocancel", return_value=None) as ask:
            window._on_close()
        self.assertEqual(ask.call_count, 1)
        self.assertEqual(ask.call_args.args[0], window.i18n.translate("settings.unsaved.title"))
        window._shutdown.assert_not_called()
        self.assertEqual(window.workspace_host.current, "settings")

    def test_quitting_with_settings_and_project_changes_asks_each_question_once(self):
        window, root, _panel = self.edited_settings()
        self.assertTrue(window.controller.session.is_dirty, "precondition: unsaved project")
        window._shutdown = MagicMock()
        with patch("tkinter.messagebox.askyesnocancel", return_value=False) as ask:
            window._on_close()
        self.assertEqual([c.args[0] for c in ask.call_args_list],
                         [window.i18n.translate("settings.unsaved.title"), window.i18n.translate("project.unsaved.title")])
        window._shutdown.assert_called_once()
        self.assertNotEqual(self.saved().get("theme_preference"), "light")

    def test_cancelling_project_close_after_saving_settings_keeps_both_views_consistent(self):
        window, root, panel = self.edited_settings()
        session = window.controller.session
        self.assertTrue(session.is_dirty, "precondition: unsaved project")
        window._shutdown = MagicMock()
        with patch("tkinter.messagebox.askyesnocancel", side_effect=[True, None]) as ask:
            window._on_close()
            root.update()
        self.assertEqual([call.args[0] for call in ask.call_args_list], [
            window.i18n.translate("settings.unsaved.title"),
            window.i18n.translate("project.unsaved.title"),
        ])
        window._shutdown.assert_not_called()
        self.assertEqual(window.workspace_host.current, "settings")
        self.assertFalse(panel.dirty)
        self.assertEqual(self.saved()["theme_preference"], "light")
        self.assertTrue(session.is_dirty)


if __name__ == "__main__":
    unittest.main()
