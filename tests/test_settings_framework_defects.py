"""E13-B: qualify the four documented SettingsView / workspace findings (UPSTREAM_REQUESTS.md).

Reproduced framework defects are pinned with `known_defect`, not with `expectedFailure`:
`expectedFailure` would also swallow setup errors (TclError, AttributeError, missing widgets,
broken workspace initialisation).  Here, preparation and preconditions run outside the
exception, and only the single assertion that expresses the documented defect may fail.
If it stops failing (a qualified framework fix), the test fails with "defect fixed" and the
marker and local workaround must be removed.
"""

from __future__ import annotations

import contextlib
import tkinter as tk
from tkinter import font as tkfont
import unittest

from app.ui import layout_policy
from app.ui.settings_panel import _choice_names
from tests import test_settings_workspace as _harness


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


@contextlib.contextmanager
def known_defect(case, defect_id):
    """Only an AssertionError raised inside the block counts as the documented defect."""
    try:
        yield
    except AssertionError:
        return
    case.fail(f"{defect_id}: documented defect no longer reproduces; remove the marker and the workaround")


class SettingsFrameworkFindings(unittest.TestCase):
    setUp = _harness.SettingsWorkspaceTests.setUp
    open = _harness.SettingsWorkspaceTests.open
    saved = _harness.SettingsWorkspaceTests.saved

    # -- P6-A: mouse wheel scope ------------------------------------------------
    def test_wheel_scrolls_once_and_leaves_no_binding_behind(self):
        window, root = self.open(geometry="1000x500")
        panel = window.open_settings("ecosystem")
        root.update()
        view = panel.view
        self.assertGreater(view.canvas.yview()[1] - view.canvas.yview()[0], 0)
        self.assertLess(view.canvas.yview()[1], 1.0)
        view.canvas.event_generate("<Enter>")
        root.update()
        start = view.canvas.yview()[0]
        view.canvas.event_generate("<MouseWheel>", delta=-120, x=300, y=300)
        root.update()
        moved = view.canvas.yview()[0] - start
        self.assertGreater(moved, 0)
        self.assertLess(moved, 0.5, "a single notch must not scroll twice or jump")
        # Closing the workspace (pointer still inside) releases the global binding.
        panel.request_close()
        root.update()
        self.assertEqual(root.bind_all("<MouseWheel>"), "")
        self.assertEqual(root.bind_all("<Button-4>"), "")

    def test_foreign_global_wheel_binding_survives_leaving_the_scroll_area(self):
        """Defect A (SettingsView `bind_all`/`unbind_all`), see UPSTREAM_REQUESTS.md."""
        window, root = self.open()
        root.bind_all("<MouseWheel>", lambda _event: None)
        before = root.bind_all("<MouseWheel>")
        self.assertTrue(before, "precondition: the foreign binding is registered")
        view = window.open_settings("general").view
        view.canvas.event_generate("<Enter>")
        view.canvas.event_generate("<Leave>")
        root.update()
        with known_defect(self, "A: bind_all wheel scope"):
            self.assertEqual(root.bind_all("<MouseWheel>"), before)

    # -- P6-B: localised choice labels ------------------------------------------
    def test_every_multi_option_choice_shows_localised_unique_names_and_stores_ids(self):
        from app.ui.settings_panel import labeled_choice

        for language in ("de", "en"):
            with self.subTest(language=language):
                window, root = self.open(language=language)
                panel = window.open_settings("appearance")
                root.update()
                choices = [s for s in map(panel.registry.get, panel.registry.keys())
                           if s.kind == "choice" and len(s.choices) > 4 and s.key in panel.view.controls]
                self.assertTrue(choices)
                for setting in choices:
                    names = _choice_names(setting, language)
                    self.assertEqual(set(names), set(setting.choices), setting.key)
                    labels = [names[choice] for choice in setting.choices]
                    self.assertEqual(len(set(labels)), len(labels), f"duplicate display names in {setting.key}")
                    menu = next(w for w in descendants(panel.view.controls[setting.key])
                                if isinstance(w, tk.Menubutton)) if not isinstance(
                        panel.view.controls[setting.key], tk.Menubutton) else panel.view.controls[setting.key]
                    entries = [menu["menu"].entrycget(i, "label") for i in range(menu["menu"].index("end") + 1)]
                    self.assertEqual(entries, labels, setting.key)
                    # Selecting a visible name stores the stable id, restoring defaults shows the default name.
                    target = setting.choices[-1]
                    menu["menu"].invoke(len(setting.choices) - 1)
                    self.assertEqual(panel.draft.values()[setting.key], target)
                panel.draft.revert()

    def test_restored_defaults_and_discard_show_the_default_choice_name(self):
        window, root = self.open(language="de")
        panel = window.open_settings("appearance")
        root.update()
        setting = panel.registry.get("accent_color")
        panel.draft.set("accent_color", setting.choices[-1])
        panel.view.restore_defaults()
        root.update()
        self.assertEqual(panel.draft.values()["accent_color"], setting.default)
        control = panel.view.controls["accent_color"]
        menu = control if isinstance(control, tk.Menubutton) else next(
            w for w in descendants(control) if isinstance(w, tk.Menubutton))
        self.assertEqual(menu.cget("text"), _choice_names(setting, "de")[setting.default])

    # -- P6-C: header at the narrowest window --------------------------------------
    def test_header_title_and_search_keep_a_gap_at_the_compact_minimum_width(self):
        """Defect B: at the 480 px compact minimum the title and search entry touch."""
        for language in ("de", "en"):
            window, root = self.open(language=language, geometry="1000x700")
            window.toggle_compact_mode()
            root.update()
            root.geometry(f"{layout_policy.COMPACT_MIN[0]}x700")
            view = window.open_settings("general").view
            root.update()
            root.update()
            title, entry = view.title_label, view.search_entry
            self.assertEqual(root.winfo_width(), layout_policy.COMPACT_MIN[0], "precondition: compact minimum applied")
            self.assertGreater(title.winfo_width(), 1, "precondition: title laid out")
            self.assertGreater(entry.winfo_width(), 1, "precondition: search entry laid out")
            gaps = {
                "entry": entry.winfo_x() - (title.winfo_x() + title.winfo_width()),
                "placeholder": view._search_placeholder.winfo_x() - (title.winfo_x() + title.winfo_width()),
            }
            gap = min(gaps.values())
            title_font = tkfont.Font(root=root, font=title.cget("font"))
            profile = (
                root.tk.call("tk", "windowingsystem"), root.tk.call("info", "patchlevel"),
                title_font.actual("family"), title_font.actual("size"), title_font.metrics("linespace"),
            )
            # Measured at 480 px on Windows 11 against the pinned checkpoint.
            if profile == ("win32", "9.0.4", "Arial", 22, 34):
                if language == "en":
                    self.assertGreaterEqual(gap, 8, (language, profile, gaps))
                    continue
                self.assertGreaterEqual(gap, 0, (language, profile, gaps))
            with known_defect(self, f"B: compact header gap ({language}, {profile})"):
                self.assertGreaterEqual(gap, 8, (language, profile, gaps))

    def test_header_has_room_at_the_normal_minimum_width(self):
        for language in ("de", "en"):
            window, root = self.open(language=language, geometry=f"{layout_policy.NORMAL_MIN[0]}x700")
            view = window.open_settings("general").view
            root.update()
            title, placeholder = view.title_label, view._search_placeholder
            self.assertGreaterEqual(placeholder.winfo_x() - (title.winfo_x() + title.winfo_width()), 16, language)

    # -- E13-C: licence view wrap -------------------------------------------------
    def test_glide_licence_view_text_is_clipped_at_the_compact_minimum(self):
        """Defect E: glide_bento.license_view wraps at a fixed 520 px and is clipped in compact windows."""
        from glide_bento.license_view import LicenseView
        for language in ("de", "en"):
            window, root = self.open(language=language, geometry="1000x700")
            window.toggle_compact_mode()
            root.update()
            root.geometry(f"{layout_policy.COMPACT_MIN[0]}x700")
            panel = window.open_settings("license")
            root.update()
            root.update()
            self.assertEqual(root.winfo_width(), layout_policy.COMPACT_MIN[0], "precondition: compact minimum applied")
            view = next(w for w in descendants(panel) if isinstance(w, LicenseView))
            labels = [w for w in descendants(view) if isinstance(w, tk.Label) and int(str(w.cget("wraplength"))) == 520]
            self.assertTrue(labels, "precondition: fixed-wrap labels present")
            self.assertTrue(all(w.winfo_width() > 1 for w in labels), "precondition: laid out")
            with known_defect(self, f"E: licence view fixed wrap ({language})"):
                self.assertTrue(all(w.winfo_reqwidth() <= w.winfo_width() for w in labels), language)

    # -- P6-D: unlisted workspace --------------------------------------------------
    def test_settings_stay_out_of_the_navigation_list_and_the_tab_cycle(self):
        window, root = self.open()
        host = window.workspace_host
        listed = [workspace.id for workspace in host.registry.ordered()]
        self.assertNotIn("settings", listed)
        window.open_settings()
        root.update()
        self.assertEqual(host.current, "settings")
        self.assertNotIn("settings", [workspace.id for workspace in host.registry.ordered()])
        for step in (1, -1):
            current = listed[0]
            seen = []
            for _ in range(len(listed) + 1):
                current = host.registry.neighbour(current, step)
                seen.append(current)
            self.assertNotIn("settings", seen)
        self.assertEqual(host.registry.neighbour("settings", 1), host.registry.ids()[0])
        before = self.saved() if self.settings_file.exists() else {}
        host.view("settings").request_close()
        root.update()
        after = self.saved() if self.settings_file.exists() else {}
        self.assertEqual(before.get("sidebar_state"), after.get("sidebar_state"))


if __name__ == "__main__":
    unittest.main()
