"""E13-A: shared three-state navigation, SettingsView workspace and preference persistence."""

from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.i18n import LocaleManager
from app.main import create_desktop_host
from app.ui import layout_policy
from app.ui.session_controller import ProgressionSessionController
from app.ui.theme import ThemeManager


class SettingsWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"STEPS_DATA_DIR": str(self.directory)}))
        self.settings_file = self.directory / "settings.json"

    def test_settings_combined_rebuild_transaction(self):
        window, root = self.open()
        panel = window.open_settings("appearance")
        root.update()
        view = panel.view
        session = window.controller.session
        before = (session.state, session.convention)
        panel.draft.set("hints_visible", False)
        view.search_var.set("theme")
        root.update()
        controls = ("search_entry", "defaults_button", "save_button", "discard_button", "close_button")
        for reverse in (False, True):
            for name in (*controls, "appearance", "interaction", "about", "license"):
                with self.subTest(target=name, reverse=reverse):
                    def target():
                        return getattr(view, name) if name in controls else view.nav_items[name]
                    old = target()
                    old.focus_force()
                    root.update()
                    self.assertIs(root.focus_get(), old)
                    if reverse:
                        panel.set_language()
                        panel.set_theme()
                    else:
                        panel.set_theme()
                        panel.set_language()
                    panel.set_theme()
                    panel.set_language()
                    self.assertIsNot(old, target())
                    root.update()
                    self.assertIs(root.focus_get(), target())
                    self.assertEqual(view.search_var.get(), "theme")
                    self.assertEqual(view.active, "appearance")
        view.search_entry.focus_force()
        root.update()
        window._on_language_change("de")
        self.assertEqual(view.language, "de")
        root.update()
        self.assertIs(root.focus_get(), view.search_entry)
        self.assertFalse(panel.draft.value("hints_visible"))
        self.assertEqual((session.state, session.convention), before)
        panel.set_theme()
        panel.set_language()
        root.focus_force()
        root.update()
        self.assertIs(root.focus_get(), root)
        panel.set_theme()
        panel.set_language()
        panel.destroy()
        root.update()
        self.assertIsNone(panel._focus_job)
        self.assertIsNone(panel._retheme_job)

    def test_settings_keeps_keyboard_focus_after_theme_and_language_rebuild(self):
        window, root = self.open()
        panel = window.open_settings("appearance")
        root.update()
        view = panel.view
        for name, rebuild in (("search_entry", panel.set_theme),
                              ("defaults_button", panel.set_language),
                              ("close_button", panel.set_theme)):
            with self.subTest(target=name):
                old = getattr(view, name)
                old.focus_force()
                root.update()
                self.assertIs(root.focus_get(), old)
                rebuild()
                root.update()
                self.assertIsNot(old, getattr(view, name))
                self.assertIs(root.focus_get(), getattr(view, name))

        view.nav_items["appearance"].focus_force()
        root.update()
        panel.set_language()
        root.update()
        self.assertIs(root.focus_get(), view.nav_items["appearance"])
        root.focus_force()
        root.update()
        panel.set_theme()
        root.update()
        self.assertIs(root.focus_get(), root)

    def test_settings_focus_edge_cases_and_state_preservation(self):
        import tkinter as tk

        window, root = self.open()
        session = window.controller.session
        window.controller.add_chord("Fmaj7")
        before_chords = list(session.chords)
        before_notation = session.convention

        panel = window.open_settings("appearance")
        panel.draft.set("hints_visible", False)
        root.update()
        view = panel.view

        # Save and Discard buttons when draft is dirty, plus repeated consecutive rebuilds.
        for name in ("save_button", "discard_button"):
            with self.subTest(target=name):
                old = getattr(view, name)
                old.focus_force()
                root.update()
                self.assertIs(root.focus_get(), old)
                panel.set_theme()
                root.update()
                after_theme = getattr(view, name)
                self.assertIsNot(old, after_theme)
                self.assertIs(root.focus_get(), after_theme)
                panel.set_language()
                root.update()
                after_lang = getattr(view, name)
                self.assertIsNot(after_theme, after_lang)
                self.assertIs(root.focus_get(), after_lang)
                panel.set_theme()
                root.update()
                after_theme2 = getattr(view, name)
                self.assertIsNot(after_lang, after_theme2)
                self.assertIs(root.focus_get(), after_theme2)

        # Category switches and product page nav items keep focus across rebuilds.
        for category in ("interaction", "about", "license"):
            with self.subTest(category=category):
                panel.select(category)
                root.update()
                old_nav = view.nav_items[category]
                old_nav.focus_force()
                root.update()
                panel.set_language()
                root.update()
                new_nav = view.nav_items[category]
                self.assertIsNot(old_nav, new_nav)
                self.assertIs(root.focus_get(), new_nav)

        # Compact mode (480 px) rebuild keeps focus.
        window.toggle_compact_mode()
        root.update()
        root.geometry(f"{layout_policy.COMPACT_MIN[0]}x700")
        root.update()
        old_search = view.search_entry
        old_search.focus_force()
        root.update()
        panel.set_theme()
        root.update()
        self.assertIsNot(old_search, view.search_entry)
        self.assertIs(root.focus_get(), view.search_entry)

        # Modal dialog keeps focus across settings rebuilds.
        modal = tk.Toplevel(root)
        modal.transient(root)
        modal_entry = tk.Entry(modal)
        modal_entry.pack()
        modal.update()
        modal.grab_set()
        modal_entry.focus_force()
        root.update()
        self.assertIs(root.focus_get(), modal_entry)
        old_save = view.save_button
        panel.set_theme()
        root.update()
        self.assertIsNot(old_save, view.save_button)
        self.assertIs(root.focus_get(), modal_entry)
        old_save2 = view.save_button
        panel.set_language()
        root.update()
        self.assertIsNot(old_save2, view.save_button)
        self.assertIs(root.focus_get(), modal_entry)
        modal.grab_release()
        modal.destroy()
        root.update()

        # Focus loss (None / KeyError / TclError) never raises during rebuild, and rebuild still runs.
        for focus_mock in (
            patch.object(panel, "focus_get", return_value=None),
            patch.object(panel, "focus_get", side_effect=KeyError("gone")),
            patch.object(panel, "focus_get", side_effect=tk.TclError("bad window path name")),
        ):
            before_btn = view.close_button
            with focus_mock:
                panel.set_theme()
                root.update()
            self.assertIsNot(before_btn, view.close_button)

        # Draft edits, progression, undo/redo behavior, and notation stay intact.
        self.assertFalse(panel.draft.value("hints_visible"))
        self.assertTrue(panel.dirty)
        self.assertEqual(list(session.chords), before_chords)
        self.assertEqual(session.convention, before_notation)
        window.controller.undo()
        self.assertNotIn("Fmaj7", session.chords)
        window.controller.redo()
        self.assertEqual(list(session.chords), before_chords)

    def open(self, *, preload=None, language="en", geometry="1100x760"):
        import tkinter as tk
        from app.ui.main_window import StepsMainWindow

        if preload is not None:
            self.settings_file.write_text(json.dumps(preload), encoding="utf-8")
        host = create_desktop_host(ThemeManager(mode="dark"))
        try:
            root = host.create_root()
        except tk.TclError as exc:
            if os.environ.get("STEPS_REQUIRE_DESKTOP_TK") == "1":
                self.fail(f"Tk init failed: {exc}")
            self.skipTest("No Tk graphics display")
        controller = ProgressionSessionController()
        for symbol in ("Dm7", "G7", "Cmaj7"):
            controller.add_chord(symbol)
        window = host.build(lambda r: StepsMainWindow(
            r, controller=controller, theme=ThemeManager(mode="dark"),
            locale_manager=LocaleManager(preference=language), startup_workspace="workspace",
            shutdown=host.shutdown), root)
        def cleanup():
            try:
                if root.winfo_exists():
                    root.destroy()
            except tk.TclError:
                pass

        self.addCleanup(cleanup)
        root.geometry(geometry)
        root.update()
        return window, root

    def saved(self):
        return json.loads(self.settings_file.read_text(encoding="utf-8"))

    # -- navigation ----------------------------------------------------------
    def test_navigation_uses_the_shared_three_state_host_and_lists_every_workspace(self):
        window, root = self.open()
        host = window.workspace_host
        self.assertEqual(sorted(host.nav_buttons), ["guided", "harmony", "home", "workspace"])
        self.assertNotIn("settings", host.registry.ids())
        self.assertFalse(hasattr(window, "_sidebar_visible"))
        seen = []
        for _ in range(3):
            window.toggle_sidebar()
            root.update()
            seen.append(host.sidebar_state)
        self.assertEqual(seen, ["compact", "hidden", "expanded"])
        self.assertEqual(window.effective_sidebar_mode(), "wide")
        window.toggle_sidebar_narrow()
        self.assertEqual(host.sidebar_state, "compact")

    def test_sidebar_choice_is_stored_and_restored_after_restart(self):
        window, root = self.open()
        window.toggle_sidebar()
        window.toggle_sidebar()
        root.update()
        self.assertEqual(self.saved()["sidebar_state"], "hidden")
        root.destroy()
        window2, root2 = self.open()
        self.assertEqual(window2.workspace_host.sidebar_state, "hidden")
        self.assertFalse(window2.workspace_host.sidebar.winfo_manager())

    def test_old_profile_with_two_sidebar_flags_is_migrated(self):
        window, _root = self.open(preload={"sidebar_visible": True, "sidebar_narrow": True, "language": "en"})
        self.assertEqual(window.workspace_host.sidebar_state, "compact")
        self.assertEqual(window.workspace_host.sidebar.winfo_width(), 56)

    def test_narrow_window_narrows_but_never_stores_and_compact_mode_hides(self):
        window, root = self.open()
        host = window.workspace_host
        root.geometry("880x700")
        root.update()
        self.assertEqual(host.sidebar_state, "compact")
        self.assertEqual(host.sidebar_user_state, "expanded")
        root.geometry("1100x760")
        root.update()
        self.assertEqual(host.sidebar_state, "expanded")
        self.assertNotIn("sidebar_state", self.saved() if self.settings_file.exists() else {})
        self.assertEqual(layout_policy.effective_sidebar_state("expanded", True, 1400), "hidden")

    # -- settings workspace --------------------------------------------------
    def test_settings_replace_the_sidebar_and_return_to_the_previous_workspace(self):
        window, root = self.open()
        window._show_workspace("harmony")
        root.update()
        dock = window.keyboard_dock
        chords = list(window.controller.session.chords)
        tempo = window.controller.session.tempo if hasattr(window.controller.session, "tempo") else None
        window.open_settings()
        root.update()
        host = window.workspace_host
        self.assertEqual(host.current, "settings")
        self.assertFalse(host.sidebar.winfo_manager())
        self.assertIs(window.keyboard_dock, dock)
        self.assertEqual(dock.winfo_width(), host.area.winfo_width())
        names = [c.id for c in host.view("settings").registry.categories(host.view("settings").draft.values())]
        self.assertEqual(names, ["general", "appearance", "interaction"])
        host.view("settings").request_close()
        root.update()
        self.assertEqual(host.current, "harmony")
        self.assertTrue(host.sidebar.winfo_manager())
        self.assertEqual(list(window.controller.session.chords), chords)
        if tempo is not None:
            self.assertEqual(window.controller.session.tempo, tempo)
        self.assertIsNone(host.view("settings"))

    def test_save_applies_and_stores_theme_language_and_sidebar_together(self):
        window, root = self.open()
        panel = window.open_settings("appearance")
        panel.draft.set("theme_preference", "light")
        panel.draft.set("corner_radius", "flat")
        panel.draft.set("sidebar_state", "compact")
        panel.draft.set("language", "de")
        self.assertFalse(self.settings_file.exists())
        self.assertNotEqual(window.theme.mode, "light")
        ok, problems = panel.view.save()
        root.update()
        root.update()
        self.assertTrue(ok, problems)
        saved = self.saved()
        self.assertEqual((saved["theme_preference"], saved["corner_radius"], saved["sidebar_state"], saved["language"]),
                         ("light", "flat", "compact", "de"))
        self.assertEqual(window.theme.mode, "light")
        self.assertEqual(window.i18n.language, "de")
        self.assertEqual(window.workspace_host.sidebar_user_state, "compact")
        self.assertEqual(panel.view.title_label.cget("text"), "Einstellungen")

    def test_unsaved_edits_are_never_stored_or_applied(self):
        window, root = self.open()
        panel = window.open_settings("appearance")
        panel.draft.set("theme_preference", "light")
        panel.draft.set("font_scale", "large")
        window._persist_settings()  # e.g. window close while the view has pending edits
        root.update()
        self.assertEqual(self.saved()["theme_preference"], "dark")
        self.assertEqual(self.saved()["font_scale"], "standard")
        self.assertEqual(window.theme.mode, "dark")
        panel.view.discard()
        self.assertFalse(panel.dirty)

    def test_failed_save_keeps_edits_reports_failure_and_changes_nothing(self):
        window, root = self.open()
        window._persist_settings()
        before = self.settings_file.read_text(encoding="utf-8")
        panel = window.open_settings("appearance")
        panel.draft.set("theme_preference", "light")
        with patch("app.ui.main_window.save_settings_strict", side_effect=OSError("read-only")):
            ok, problems = panel.view.save()
        self.assertFalse(ok)
        self.assertIn("read-only", problems[0])
        self.assertTrue(panel.dirty)
        self.assertEqual(window.theme.mode, "dark")
        self.assertEqual(self.settings_file.read_text(encoding="utf-8"), before)
        self.assertIn(panel.view.texts["save_failed"], panel.view.status_label.cget("text"))

    def test_restore_defaults_is_a_draft_until_saved(self):
        window, _root = self.open(preload={"theme_preference": "light", "font_scale": "large"})
        panel = window.open_settings("appearance")
        panel.view.restore_defaults()
        self.assertEqual(panel.draft.value("font_scale"), "standard")
        self.assertEqual(self.saved()["font_scale"], "large")
        ok, _ = panel.view.save()
        self.assertTrue(ok)
        self.assertEqual(self.saved()["font_scale"], "standard")

    def test_every_editable_setting_is_offered_with_readable_choice_names(self):
        from app.settings import EDITABLE_KEYS

        window, root = self.open()
        panel = window.open_settings()
        shown = set()
        for category in ("general", "appearance", "interaction"):
            panel.view.select(category)
            root.update()
            shown |= set(panel.view.controls)
        self.assertEqual(shown, set(EDITABLE_KEYS))
        panel.view.select("appearance")
        menu = panel.view.controls["background_color"]
        labels = [menu["menu"].entrycget(i, "label") for i in range(menu["menu"].index("end") + 1)]
        self.assertIn("Theme Default", labels)
        self.assertNotIn("default", labels)

    def test_close_with_pending_edits_asks_and_can_keep_them_open(self):
        window, root = self.open()
        panel = window.open_settings()
        panel.draft.set("hints_visible", False)
        with patch("app.ui.settings_panel.messagebox.askyesnocancel", return_value=None):
            self.assertFalse(panel.request_close())
        self.assertEqual(window.workspace_host.current, "settings")
        with patch("app.ui.settings_panel.messagebox.askyesnocancel", return_value=False):
            self.assertTrue(panel.request_close())
        root.update()
        self.assertEqual(window.workspace_host.current, "workspace")
        self.assertTrue(window.theme.hints_visible)

    def test_settings_search_finds_a_setting_in_german(self):
        window, root = self.open(language="de")
        panel = window.open_settings()
        hits = panel.view.search("Seitenleiste")
        root.update()
        self.assertTrue(any(hit.key == "sidebar_state" for hit in hits))

    def test_settings_do_not_touch_project_data(self):
        window, root = self.open()
        session = window.controller.session
        before = (list(session.chords), session.key if hasattr(session, "key") else None, session.is_dirty)
        panel = window.open_settings()
        panel.draft.set("language", "de")
        panel.draft.set("theme_preference", "contrast-dark")
        panel.draft.set("sidebar_state", "hidden")
        panel.view.save()
        window.close_settings()
        root.update()
        after = (list(session.chords), session.key if hasattr(session, "key") else None, session.is_dirty)
        self.assertEqual(before, after)

    def test_embedded_window_without_host_opens_the_same_view_in_a_dialog(self):
        import tkinter as tk
        from app.ui.main_window import StepsMainWindow

        try:
            root = tk.Tk()
        except tk.TclError:
            self.skipTest("No Tk graphics display")
        self.addCleanup(root.destroy)
        window = StepsMainWindow(root, theme=ThemeManager(mode="dark"), locale_manager=LocaleManager(preference="en"))
        root.update()
        panel = window.open_settings("appearance")
        root.update()
        self.assertEqual(panel.view.active, "appearance")
        panel.draft.set("hints_visible", False)
        ok, _ = panel.view.save()
        self.assertTrue(ok)
        self.assertFalse(self.saved()["hints_visible"])
        panel.request_close()
        root.update()
        self.assertFalse(panel.winfo_exists())


if __name__ == "__main__":
    unittest.main()
