"""E13-B: qualify the four documented SettingsView / workspace findings (UPSTREAM_REQUESTS.md).

Reproduced framework defects are pinned with `known_defect`, not with `expectedFailure`:
`expectedFailure` would also swallow setup errors (TclError, AttributeError, missing widgets,
broken workspace initialisation).  Here, preparation and preconditions run outside the
exception, and only the single assertion that expresses the documented defect may fail.
If it stops failing (a qualified framework fix), the test fails with "defect fixed" and the
marker and local workaround must be removed.  G6 is pinned at present.
"""

from __future__ import annotations

import contextlib
import gc
import tkinter as tk
import unittest
import weakref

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
        """Former defect A, fixed upstream with the ScrollRouter-based SettingsView."""
        window, root = self.open()
        root.bind_all("<MouseWheel>", lambda _event: None)
        before = root.bind_all("<MouseWheel>")
        self.assertTrue(before, "precondition: the foreign binding is registered")
        view = window.open_settings("general").view
        view.canvas.event_generate("<Enter>")
        view.canvas.event_generate("<Leave>")
        root.update()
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
    def assert_header_is_stacked(self, view, language):
        """Title above, search row below; label and entry of that row do not overlap or clip."""
        title, label, entry = view.title_label, view._search_placeholder, view.search_entry
        for widget in (title, label, entry):
            self.assertGreater(widget.winfo_width(), 1, "precondition: header laid out")
        row_top = min(label.winfo_rooty(), entry.winfo_rooty())
        self.assertGreaterEqual(row_top, title.winfo_rooty() + title.winfo_height(), language)
        self.assertGreaterEqual(entry.winfo_rootx() - (label.winfo_rootx() + label.winfo_width()), 8, language)
        self.assertLessEqual(title.winfo_reqwidth(), title.winfo_width(), language)
        self.assertLessEqual(label.winfo_reqwidth(), label.winfo_width(), language)
        right = view.header.winfo_rootx() + view.header.winfo_width()
        self.assertLessEqual(entry.winfo_rootx() + entry.winfo_width(), right, language)

    def test_header_title_and_search_keep_a_gap_at_the_compact_minimum_width(self):
        """Former defect B, fixed upstream: the search row sits below the title."""
        for language in ("de", "en"):
            window, root = self.open(language=language, geometry="1000x700")
            window.toggle_compact_mode()
            root.update()
            root.geometry(f"{layout_policy.COMPACT_MIN[0]}x700")
            view = window.open_settings("general").view
            root.update()
            root.update()
            self.assertEqual(root.winfo_width(), layout_policy.COMPACT_MIN[0], "precondition: compact minimum applied")
            self.assert_header_is_stacked(view, language)

    def test_header_has_room_at_the_normal_minimum_width(self):
        for language in ("de", "en"):
            window, root = self.open(language=language, geometry=f"{layout_policy.NORMAL_MIN[0]}x700")
            view = window.open_settings("general").view
            root.update()
            self.assert_header_is_stacked(view, language)

    # -- E13-C / Finding E: licence view adaptive wrap --------------------------
    def test_glide_licence_view_wraps_adaptively_at_compact_and_normal_widths(self):
        """Former defect E, fixed upstream in Bento 0.12.0: LicenseView wraps within available width."""
        from glide_bento.license_view import LicenseView
        for language in ("de", "en"):
            for width in (layout_policy.COMPACT_MIN[0], layout_policy.NORMAL_MIN[0], 1100):
                with self.subTest(language=language, width=width):
                    window, root = self.open(language=language, geometry="1000x700")
                    if width == layout_policy.COMPACT_MIN[0]:
                        window.toggle_compact_mode()
                    root.update()
                    root.geometry(f"{width}x700")
                    panel = window.open_settings("license")
                    root.update()
                    root.update()
                    self.assertEqual(root.winfo_width(), width)
                    view = next(w for w in descendants(panel) if isinstance(w, LicenseView))
                    labels = [w for w in descendants(view) if isinstance(w, tk.Label) and int(str(w.cget("wraplength"))) > 0]
                    self.assertTrue(labels, "precondition: wrapped labels present")
                    self.assertTrue(all(w.winfo_width() > 1 for w in labels), "precondition: laid out")
                    self.assertTrue(all(w.winfo_reqwidth() <= w.winfo_width() for w in labels), (language, width))

    # -- Finding F: settings actions visibility, keyboard focus & resize ----------
    def test_settings_actions_wrap_cleanly_with_dock_and_preserve_focus_across_resizes(self):
        """Former defect F, fixed upstream in Bento 0.12.0: actions remain unclipped with permanent dock."""
        for language in ("de", "en"):
            with self.subTest(language=language):
                window, root = self.open(language=language, geometry="960x700")
                window.toggle_compact_mode()
                root.update()
                root.geometry(f"{layout_policy.COMPACT_MIN[0]}x700")
                panel = window.open_settings("general")
                root.update()
                root.update()
                self.assertEqual(root.winfo_width(), layout_policy.COMPACT_MIN[0])
                # Permanent Instrument Dock stays visible per OWNER-05
                self.assertTrue(window.keyboard_dock.winfo_ismapped())
                view = panel.view
                buttons = [view.save_button, view.discard_button, view.defaults_button, view.close_button]
                actions_right = view.action_buttons.winfo_rootx() + view.action_buttons.winfo_width()
                for btn in buttons:
                    self.assertTrue(btn.winfo_ismapped(), (language, btn.text))
                    self.assertGreaterEqual(btn.winfo_width(), btn.winfo_reqwidth(), (language, btn.text))
                    self.assertLessEqual(btn.winfo_rootx() + btn.winfo_width(), actions_right, (language, btn.text))
                # No pairwise bounding-box overlap among action buttons
                boxes = [
                    (b.winfo_rootx(), b.winfo_rooty(), b.winfo_rootx() + b.winfo_width(), b.winfo_rooty() + b.winfo_height())
                    for b in buttons
                ]
                for i, (ax1, ay1, ax2, ay2) in enumerate(boxes):
                    for bx1, by1, bx2, by2 in boxes[i + 1:]:
                        overlaps = ax1 < bx2 and ax2 > bx1 and ay1 < by2 and ay2 > by1
                        self.assertFalse(overlaps, f"overlapping action buttons in {language}: {boxes}")
                if language == "de":
                    self.assertGreaterEqual(len({b.winfo_rooty() for b in buttons}), 2, "DE actions wrap onto 2 rows at 480px")
                # Focus Close action and resize 480 -> 960 -> 480 without losing focus
                target_btn = view.close_button
                target_btn.focus_force()
                root.update()
                self.assertEqual(root.focus_get(), target_btn)
                for w in (960, layout_policy.COMPACT_MIN[0]):
                    root.geometry(f"{w}x700")
                    root.update()
                    root.update()
                self.assertIsNotNone(root.focus_get())
                self.assertTrue(window.keyboard_dock.winfo_ismapped())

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

    # -- G4: SettingsView search_var trace & lifecycle release ------------------
    def test_settings_lifecycle_releases_host_callbacks_and_search_trace(self):
        from app.ui.settings_panel import AppearancePreview, SettingsPanel

        window, root = self.open(geometry="1000x700")
        for idx in range(3):
            panel = SettingsPanel(root, window, initial="appearance")
            panel.pack(fill=tk.BOTH, expand=True)
            root.update()
            view = panel.view
            previews = [w for w in descendants(panel) if isinstance(w, AppearancePreview)]
            self.assertTrue(previews, "precondition: AppearancePreview mounted")
            search_var = view.search_var
            search_var.set(f"acc_{idx}")
            root.update()
            panel.destroy()
            root.update()
            self.assertIsNone(panel._focus_job)
            self.assertIsNone(panel._retheme_job)
            for preview in previews:
                self.assertIsNone(preview._stop)
            # Former defect G4, fixed upstream in Bento 0.16.2.
            self.assertEqual(search_var.trace_info(), [], "search_var trace leaked after SettingsView destroy")

    # -- G5: Compact radio options at narrow/large-font DE & EN -----------------
    def test_settings_compact_radio_options_stay_unclipped(self):
        """Former defect G5, fixed upstream in Bento 0.16.2: the options wrap inside their own row."""
        from glide_shell.custom_controls import GlideRadiobutton
        from tests import glide_qa_adapter

        for language in ("de", "en"):
            window, root = self.open(language=language, geometry="1000x740")
            window.theme.set_font_scale_choice("large")
            window.apply_theme("dark")
            for geom, compact in (("1000x740", False), ("640x510", False), (f"{layout_policy.COMPACT_MIN[0]}x700", True)):
                with self.subTest(language=language, geometry=geom):
                    if compact:
                        window.toggle_compact_mode()
                    root.update()
                    root.geometry(geom)
                    panel = window.open_settings("appearance")
                    root.update()
                    root.update()
                    radios = [w for w in descendants(panel.view) if isinstance(w, GlideRadiobutton)]
                    self.assertTrue(radios, "precondition: compact radio options present")
                    # Each setting has its own option row.
                    for row in dict.fromkeys(radio.master for radio in radios):
                        glide_qa_adapter.assert_no_content_clipping(
                            row,
                            [radio for radio in radios if radio.master is row],
                            label=f"radio-options/{language}/{geom}",
                        )
                    panel.request_close()
                    root.update()

    def test_space_key_selects_the_focused_radio_option(self):
        from glide_shell.custom_controls import GlideRadiobutton

        window, root = self.open(geometry="1000x740")
        panel = window.open_settings("appearance")
        root.update()
        radios = [w for w in descendants(panel.view) if isinstance(w, GlideRadiobutton)]
        row = [radio for radio in radios if radio.master is radios[0].master]
        target = next(radio for radio in row if not radio._is_checked())
        target.focus_force()
        root.update()
        self.assertIs(root.focus_get(), target)
        target.event_generate("<KeyPress-space>")
        root.update()
        self.assertTrue(target._is_checked())
        self.assertEqual([radio for radio in row if radio._is_checked()], [target])

    # -- Closed windows are released (UPSTREAM_REQUESTS.md) ---------------------
    def closed_window_survives(self, root, build):
        window = tk.Toplevel(root)
        build(window)
        root.update()
        closed = weakref.ref(window)
        window.destroy()
        del window
        root.update()
        gc.collect()
        return closed() is not None

    def test_closed_toplevel_with_scroll_router_is_released(self):
        """Fixed upstream in Shell 0.27.2; older versions leaked under Tk 8.6 only."""
        from glide_shell.workspaces import ScrollRouter

        _window, root = self.open()

        def build(toplevel):
            canvas = tk.Canvas(toplevel)
            canvas.pack()
            ScrollRouter.for_widget(canvas).register(canvas)

        self.assertFalse(self.closed_window_survives(root, build))

    def test_closed_toplevel_with_search_field_stays_alive(self):
        from app.ui.ecosystem import theme_roles
        from glide_shell.controls import SearchField

        window, root = self.open()
        roles = theme_roles(window.theme)
        survives = self.closed_window_survives(root, lambda toplevel: SearchField(toplevel, roles).pack())
        with known_defect(self, "G6"):
            self.assertFalse(survives)

    # -- Repeated theme & language switches preserve focus & Aqua lifecycle -----
    def test_settings_repeated_theme_and_language_switches_preserve_focus(self):
        window, root = self.open(language="de", geometry="1000x700")
        panel = window.open_settings("appearance")
        root.update()
        panel.view.search_entry.focus_force()
        root.update()
        self.assertIsNotNone(root.focus_get())

        for theme_name in ("light", "dark", "light"):
            window.apply_theme(theme_name)
            root.update()
            self.assertIsNotNone(root.focus_get())

        for lang in ("en", "de", "en"):
            window._on_language_change(lang)
            root.update()
            self.assertIsNotNone(root.focus_get())


if __name__ == "__main__":
    unittest.main()
