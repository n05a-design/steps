"""E13-C: wheel routing of the STEPS viewports (nested widgets, edges, lifecycle)."""

from __future__ import annotations

import tkinter as tk
import unittest

from app.ui.ecosystem import BentoViewport
from tests import test_settings_workspace as _harness


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class ScrollRoutingTests(unittest.TestCase):
    setUp = _harness.SettingsWorkspaceTests.setUp
    open = _harness.SettingsWorkspaceTests.open

    def guided_viewport(self):
        window, root = self.open(geometry="1000x500")
        window.workspace_host.show("guided")
        root.update()
        viewport = next(w for w in descendants(root) if isinstance(w, BentoViewport) and w.winfo_ismapped())
        listbox = next(w for w in descendants(viewport) if isinstance(w, tk.Listbox))
        return window, root, viewport, listbox

    def wheel(self, root, widget, delta):
        widget.event_generate("<MouseWheel>", delta=delta, x=5, y=5)
        root.update()

    def test_nested_listbox_scrolls_alone_and_hands_over_at_its_edge(self):
        """Before E13-C one notch over a scrollable Listbox also moved the surrounding viewport."""
        _window, root, viewport, listbox = self.guided_viewport()
        for index in range(60):
            listbox.insert("end", f"item {index}")
        viewport.bind_scrolling()
        root.update()
        self.assertLess(listbox.yview()[1], 1.0, "precondition: listbox is scrollable")
        self.assertLess(viewport.canvas.yview()[1], 1.0, "precondition: viewport is scrollable")
        outer = viewport.canvas.yview()[0]
        self.wheel(root, listbox, -120)
        self.assertGreater(listbox.yview()[0], 0.0, "inner widget scrolls")
        self.assertEqual(viewport.canvas.yview()[0], outer, "viewport must not scroll with it")
        listbox.yview_moveto(1.0)
        root.update()
        self.wheel(root, listbox, -120)
        self.assertGreater(viewport.canvas.yview()[0], outer, "at the inner bottom edge the viewport takes over")
        self.assertEqual(listbox.yview()[1], 1.0)

    def test_repeated_workspace_switches_keep_foreign_global_bindings(self):
        window, root = self.open()
        root.bind_all("<MouseWheel>", lambda _event: None)
        self.addCleanup(root.unbind_all, "<MouseWheel>")
        host = window.workspace_host
        for _ in range(3):
            for workspace in ("home", "guided", "harmony", "workspace"):
                host.show(workspace)
                root.update()
        # The settings view is excluded on purpose: its `bind_all`/`unbind_all` is the documented
        # Glide finding A (tests/test_settings_framework_defects.py), not a STEPS host defect.
        self.assertTrue(root.bind_all("<MouseWheel>"), "a global binding of another component must survive")

    def test_tab_reveals_offscreen_composition_controls_at_compact_width(self):
        window, root = self.open(preload={"font_scale": "large"})
        window.toggle_compact_mode()
        root.geometry("480x560")
        window.workspace_host.show("guided")
        root.update()
        guide = window.workspace_host.view("guided")
        canvas = guide.canvas
        canvas.yview_moveto(0)
        canvas.focus_force()
        root.update()
        self.assertEqual(root.winfo_width(), 480)
        self.assertGreaterEqual(guide.roll.winfo_rooty(), canvas.winfo_rooty() + canvas.winfo_height())
        revision = window.controller.revision

        def tab_until(target, sequence):
            for _ in range(60):
                current = root.focus_get()
                if current is target:
                    return
                self.assertIsNotNone(current)
                current.event_generate(sequence)
                root.update()
            self.fail(f"{target} was not reached with {sequence}")

        tab_until(guide.roll, "<Tab>")
        self.assertIs(root.focus_get(), guide.roll)
        self.assertGreater(canvas.yview()[0], 0)
        self.assertGreaterEqual(guide.roll.winfo_rooty(), canvas.winfo_rooty())
        self.assertLessEqual(guide.roll.winfo_rooty() + guide.roll.winfo_height(),
                             canvas.winfo_rooty() + canvas.winfo_height())
        self.assertEqual(guide.roll.cget("highlightcolor"), window.theme.colors.border_focus)

        tab_until(guide.key_picker, "<Shift-Tab>")
        self.assertLessEqual(guide.key_picker.winfo_rooty() + guide.key_picker.winfo_height(),
                             canvas.winfo_rooty() + canvas.winfo_height())
        self.assertGreaterEqual(guide.key_picker.winfo_rooty(), canvas.winfo_rooty())
        self.assertEqual(window.controller.revision, revision)

    def test_destroyed_viewport_leaves_no_class_binding(self):
        window, root = self.open()
        host = window.workspace_host
        host.show("guided")
        root.update()
        viewport = next(w for w in descendants(root) if isinstance(w, BentoViewport) and w.winfo_ismapped())
        tag = viewport._wheel_tag
        self.assertTrue(root.bind_class(tag, "<MouseWheel>"), "precondition: tag bound")
        viewport.destroy()
        root.update()
        self.assertFalse(root.bind_class(tag, "<MouseWheel>"))
        self.assertFalse(root.bind_class(tag, "<FocusIn>"))


if __name__ == "__main__":
    unittest.main()
