"""Automated Glide Spacing, Bento Layout, Dock, and Dialog Compliance Tests."""
from __future__ import annotations

import gc
import os
import re
import tempfile
import time
import unittest
from unittest.mock import patch
import unittest.mock
import weakref
from pathlib import Path

from glide_bento.tokens import DEFAULT_TOKENS
from tests import glide_qa_adapter

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestStaticSpacingTokenCompliance(unittest.TestCase):
    """Ensure tokenized UI modules do not regress to unjustified hardcoded pixel margins."""

    TOKENIZED_MODULES = (
        "app/ui/settings_panel.py",
        "app/ui/ecosystem.py",
        "app/ui/guided_composition.py",
        "app/ui/keyboard_dock.py",
        "app/ui/chord_types_dialog.py",
        "app/ui/section_dialog.py",
    )

    def test_no_hardcoded_nonzero_padding_literals_in_tokenized_modules(self):
        pattern = re.compile(r"(?:padx|pady|padding)\s*=\s*(?:\(\s*\d+\s*,\s*\d+\s*\)|[1-9]\d*)")
        for rel in self.TOKENIZED_MODULES:
            with self.subTest(module=rel):
                text = (REPO_ROOT / rel).read_text(encoding="utf-8")
                matches = pattern.findall(text)
                self.assertEqual(
                    matches, [],
                    f"Hardcoded spacing literals found in {rel}: {matches}",
                )


class TestNativeSpacingAndBentoCompliance(unittest.TestCase):
    def setUp(self):
        self.enterContext(unittest.mock.patch.dict(
            os.environ, {"STEPS_DATA_DIR": self.enterContext(tempfile.TemporaryDirectory())}))
        require_tk = os.environ.get("STEPS_REQUIRE_DESKTOP_TK") == "1"
        try:
            import tkinter as tk
            self.root = tk.Tk()
            self.tk = tk
        except Exception as exc:
            if require_tk:
                self.fail(f"Tk is required for spacing compliance tests: {exc}")
            self.skipTest("Tk display unavailable")
        self._tmpdir = tempfile.TemporaryDirectory(prefix="steps_spacing_test_")
        self._prev_home = os.environ.get("HOME")
        self._prev_settings = os.environ.get("STEPS_SETTINGS_PATH")
        os.environ["HOME"] = self._tmpdir.name
        os.environ["STEPS_SETTINGS_PATH"] = str(Path(self._tmpdir.name) / "settings.json")

    def tearDown(self):
        try:
            self.root.destroy()
        except Exception:
            pass
        if self._prev_home is None:
            os.environ.pop("HOME", None)
        else:
            os.environ["HOME"] = self._prev_home
        if self._prev_settings is None:
            os.environ.pop("STEPS_SETTINGS_PATH", None)
        else:
            os.environ["STEPS_SETTINGS_PATH"] = self._prev_settings
        self._tmpdir.cleanup()

    def test_workspaces_and_dock_follow_canonical_glide_bento_spacing(self):
        from app.i18n import LocaleManager
        from app.ui.main_window import StepsMainWindow
        from app.ui.session_controller import ProgressionSessionController
        from app.ui.theme import ThemeManager
        from src.steps.progression.session import ProgressionSession

        session = ProgressionSession(["Cmaj7", "Am7", "Dm7", "G7"])
        win = StepsMainWindow(
            self.root,
            controller=ProgressionSessionController(session),
            theme=ThemeManager("dark"),
            locale_manager=LocaleManager(preference="de"),
            startup_workspace="home",
        )
        self.root.geometry("1280x820+40+40")
        self.root.update()

        # 1. Global Instrument Dock separator, alignment, and 20% workspace-height contract
        dock = win.keyboard_dock
        self.assertTrue(hasattr(dock, "separator"))
        self.assertEqual(dock.separator.cget("bg"), win.theme.colors.border)
        self.assertEqual(dock.card.winfo_rootx() - dock.winfo_rootx(), DEFAULT_TOKENS.grid_margin)
        for widget in (dock.context, dock.hint, dock.keyboard):
            self.assertIs(widget.master, dock.card.inner)
            self.assertTrue(widget.winfo_ismapped())
            self.assertLessEqual(widget.winfo_rooty() + widget.winfo_height(),
                                 dock.card.winfo_rooty() + dock.card.winfo_height())

        # 2. All four workspaces share canonical outer grid_margin (16px) relative to the real host area
        for ws in ("home", "guided", "workspace", "harmony"):
            win._show_workspace(ws)
            self.root.update()
            area = win.workspace_host.area
            ax, ay, ar = area.winfo_rootx(), area.winfo_rooty(), area.winfo_rootx() + area.winfo_width()
            view = win.workspace_host.view(ws)
            vp = win.editor_viewport if ws == "workspace" else view
            origin = vp.content
            inset = vp.canvas_inset
            self.assertEqual(win.shell_frame.winfo_width(), self.root.winfo_width() - DEFAULT_TOKENS.grid_margin)
            self.assertEqual(vp.canvas.winfo_width(), area.winfo_width())
            self.assertEqual(origin.winfo_width(), vp.canvas.winfo_width() - 2 * inset)
            row = view.grid_view if ws == "home" else origin
            mapped = [child for child in row.winfo_children() if child.winfo_ismapped()]
            left = min(child.winfo_rootx() for child in mapped)
            right = max(child.winfo_rootx() + child.winfo_width() for child in mapped)
            self.assertEqual(left - ax, DEFAULT_TOKENS.grid_margin, ws)
            self.assertEqual(ar - right, DEFAULT_TOKENS.grid_margin, ws)
            # Distinguish logical content origin, viewport outer edge (ay), scroll
            # position (yview), and visible card position: first assert internal
            # margin regardless of focus auto-scroll, then reset scroll to 0.0 and
            # assert zero vertical shift against the real workspace outer edge.
            expected_top = DEFAULT_TOKENS.grid_margin
            if ws == "home":
                top_widget = next(c for _s, c in view.grid_view._cards if c.winfo_ismapped())
            elif ws == "guided":
                top_widget = [c for c in view.content.winfo_children() if c.winfo_ismapped()][0]
            elif ws == "workspace":
                top_widget = win.toolbar_card
            else:
                top_widget = [c for c in view.content.winfo_children() if c.winfo_ismapped()][0]
            glide_qa_adapter.assert_vertical_outer_alignment(
                area_y=ay,
                canvas_y=vp.canvas.winfo_rooty(),
                origin_y=origin.winfo_rooty(),
                canvas_inset=inset,
                card_top=top_widget.winfo_rooty(),
                expected_top=expected_top,
                yview_top=vp.canvas.yview()[0],
                label=f"{ws}/pre-reset",
            )
            vp.canvas.yview_moveto(0.0)
            self.root.update()
            glide_qa_adapter.assert_vertical_outer_alignment(
                area_y=ay,
                canvas_y=vp.canvas.winfo_rooty(),
                origin_y=origin.winfo_rooty(),
                canvas_inset=inset,
                card_top=top_widget.winfo_rooty(),
                expected_top=expected_top,
                yview_top=vp.canvas.yview()[0],
                label=f"{ws}/at-top",
            )
            if ws == "home":
                cards = [c for _s, c in view.grid_view._cards if c.winfo_ismapped()]
                self.assertTrue(cards)
                self.assertEqual(cards[0].winfo_rootx() - ax, DEFAULT_TOKENS.grid_margin)
                self.assertEqual(cards[0].winfo_rooty() - ay, expected_top)
            elif ws == "guided":
                cards = [c for c in view.content.winfo_children() if c.winfo_ismapped()]
                self.assertGreaterEqual(len(cards), 3)
                self.assertEqual(cards[0].winfo_rootx() - ax, DEFAULT_TOKENS.grid_margin)
                self.assertEqual(cards[0].winfo_rooty() - ay, expected_top)
                self.assertEqual(
                    cards[1].winfo_rooty() - (cards[0].winfo_rooty() + cards[0].winfo_height()),
                    DEFAULT_TOKENS.gap_default,
                )
                self.assertEqual(len({c.winfo_rootx() for c in cards}), 1)
                self.assertEqual(len({c.winfo_rootx() + c.winfo_width() for c in cards}), 1)
            elif ws == "workspace":
                tb, pf = win.toolbar_card, win.prog_frame
                self.assertEqual(tb.winfo_rootx() - ax, DEFAULT_TOKENS.grid_margin)
                self.assertEqual(tb.winfo_rooty() - ay, expected_top)
                self.assertEqual(tb.winfo_rootx(), pf.winfo_rootx())
                self.assertEqual(tb.winfo_rootx() + tb.winfo_width(), pf.winfo_rootx() + pf.winfo_width())
                self.assertEqual(
                    pf.winfo_rooty() - (tb.winfo_rooty() + tb.winfo_height()),
                    DEFAULT_TOKENS.gap_default,
                )
                self.assertEqual(tb.inner_pad_x, DEFAULT_TOKENS.card_padding_x)
                self.assertEqual(tb.inner_pad_y, DEFAULT_TOKENS.card_padding_y)
                self.assertEqual(pf.inner_pad_x, DEFAULT_TOKENS.card_padding_x)
                self.assertEqual(pf.inner_pad_y, DEFAULT_TOKENS.card_padding_y)
            elif ws == "harmony":
                children = [c for c in view.content.winfo_children() if c.winfo_ismapped()]
                self.assertGreaterEqual(len(children), 2)
                self.assertEqual(children[0].winfo_rootx() - ax, DEFAULT_TOKENS.grid_margin)
                self.assertEqual(children[0].winfo_rooty() - ay, expected_top)
                self.assertEqual(children[0].winfo_rootx(), children[1].winfo_rootx())
                self.assertEqual(
                    children[1].winfo_rooty() - (children[0].winfo_rooty() + children[0].winfo_height()),
                    DEFAULT_TOKENS.gap_default,
                )

        # 3. Responsive sizes and theme switch keep Dock separator and proportions intact
        win.apply_theme("light")
        self.assertEqual(dock.separator.cget("bg"), win.theme.colors.border)
        for geom in ("860x600+40+40", "960x680+40+40", "1280x820+40+40", "1600x960+40+40"):
            self.root.geometry(geom)
            self.root.update()
            self.assertEqual(dock.winfo_width(), win.workspace_host.area.winfo_width())
            self.assertEqual(dock.winfo_height(), round(self.root.winfo_height() * 0.20))

    def test_dialogs_open_without_initial_content_overflow(self):
        from app.i18n import LocaleManager
        from app.ui.main_window import StepsMainWindow
        from app.ui.session_controller import ProgressionSessionController
        from app.ui.theme import ThemeManager
        from src.steps.progression.session import ProgressionSession

        session = ProgressionSession(["Cmaj7", "Am7", "Dm7", "G7"])
        win = StepsMainWindow(
            self.root,
            controller=ProgressionSessionController(session),
            theme=ThemeManager("light"),
            locale_manager=LocaleManager(preference="de"),
            startup_workspace="home",
        )
        self.root.geometry("1280x820+40+40")
        self.root.update()

        for name, opener in (
            ("keyboard", win._on_open_keyboard),
            ("harmonic_map", win._on_open_harmonic_map),
            ("voice_lab", win._on_open_voice_leading_lab),
            ("reviewed_library", win._on_browse_reviewed_library),
        ):
            with self.subTest(dialog=name):
                res = opener()
                self.root.update()
                top = self.root.grab_current() or (res.window if hasattr(res, "window") else res)
                self.assertIsInstance(top, self.tk.Toplevel)
                self.assertLessEqual(top.winfo_reqwidth(), top.winfo_width() + 4)
                self.assertLessEqual(top.winfo_reqheight(), top.winfo_height() + 4)
                top.destroy()
                self.root.update()

    def _assert_content_shown(self, viewport, label):
        """The canvas must map its content; on failure say whether scrolling or drawing hid it."""
        def state():
            canvas = viewport.canvas
            return {
                "content": (viewport.content.winfo_ismapped(), viewport.content.winfo_geometry(),
                            viewport.content.winfo_reqheight()),
                "canvas": canvas.winfo_geometry(), "yview": canvas.yview(), "top": canvas.canvasy(0),
                "scrollregion": canvas.cget("scrollregion"), "bbox": canvas.bbox("all"),
                "focus": str(self.root.focus_get()),
            }

        deadline = time.monotonic() + 1
        while not viewport.content.winfo_ismapped() and time.monotonic() < deadline:
            time.sleep(0.01)
            self.root.update()
        if viewport.content.winfo_ismapped():
            return
        seen = [state()]
        viewport.canvas.yview_moveto(0)
        self.root.update()
        seen.append(("after scroll to top", state()))
        self.fail((label, seen))

    def _make_window(self, chords, *, theme="dark", language="de", font_scale="standard"):
        from app.i18n import LocaleManager
        from app.ui.main_window import StepsMainWindow
        from app.ui.session_controller import ProgressionSessionController
        from app.ui.theme import ThemeManager
        from src.steps.progression.session import ProgressionSession

        tm = ThemeManager(theme)
        tm.set_font_scale_choice(font_scale)
        win = StepsMainWindow(
            self.root,
            controller=ProgressionSessionController(ProgressionSession(chords)),
            theme=tm,
            locale_manager=LocaleManager(preference=language),
            startup_workspace="home",
        )
        return win

    def test_content_that_shrinks_above_the_scroll_position_comes_back(self):
        """Tk unmaps content outside the view and then sends it no <Configure>: the page stayed blank."""
        from app.ui.ecosystem import BentoViewport, bento_context
        from app.ui.theme import ThemeManager

        self.root.geometry("600x400+40+40")
        viewport = BentoViewport(self.root, bento_context(ThemeManager("dark"), self.root))
        try:
            viewport.pack(fill="both", expand=True)
            block = self.tk.Frame(viewport.content, height=960)
            block.pack(fill="x")
            self.root.update()
            viewport.canvas.yview_moveto(1)
            self.root.update()
            self.assertGreater(viewport.canvas.canvasy(0), 480)
            block.configure(height=480)
            self.root.update()
            self._assert_content_shown(viewport, "shrunk")
            self.assertEqual(viewport.canvas.cget("scrollregion").split()[3], "480")
        finally:
            viewport.destroy()

    def test_header_toggle_keeps_its_place_and_works_in_every_sidebar_state(self):
        win = self._make_window(["Cmaj7"])
        try:
            self.root.geometry("1280x820+40+40")
            self.root.update()
            places = set()
            for expected in ("compact", "hidden", "expanded"):
                win.header_toggle.focus_force()
                win.header_toggle.event_generate("<space>")
                self.root.update()
                self.assertEqual(win.workspace_host.sidebar_state, expected)
                self.assertTrue(win.header_toggle.winfo_ismapped())
                places.add((win.header_toggle.winfo_rootx(), win.header_toggle.winfo_rooty()))
            self.assertEqual(len(places), 1)
            for workspace, title in (("harmony", "Harmonik"), ("settings", "STEPS"), ("home", "Start")):
                win.workspace_host.show(workspace)
                self.assertEqual(win.title_lbl.cget("text"), title)
        finally:
            for child in list(self.root.winfo_children()):
                child.destroy()

    def test_header_toggle_restores_navigation_from_compact_mode(self):
        win = self._make_window(["Cmaj7"])
        try:
            win._set_user_sidebar_state("compact")
            win.enter_compact_mode()
            self.root.update()
            self.assertEqual(win.workspace_host.sidebar_state, "hidden")
            self.assertEqual(str(win.header_toggle.cget("takefocus")), "1")
            for change in (win.toggle_sidebar, win.toggle_sidebar_narrow):
                change()
                self.assertEqual(win._sidebar_state, "compact", "stored choice changed without a visible effect")
            win.header_toggle.invoke()
            self.assertFalse(win.compact_mode_active())
            self.root.geometry("1280x820+40+40")
            self.root.update()
            self.assertEqual(win.workspace_host.sidebar_state, "compact")
            self.assertEqual(str(win.header_toggle.cget("takefocus")), "1")
        finally:
            for child in list(self.root.winfo_children()):
                child.destroy()

    def test_compact_mode_keeps_shared_edges_and_playable_keys(self):
        from app.ui.keyboard_dock import MIN_KEYS_HEIGHT

        win = self._make_window(["Cmaj7"], language="en", font_scale="large")
        try:
            self.root.update()
            win.enter_compact_mode()
            dock = win.keyboard_dock
            def settle(geom, minimum=MIN_KEYS_HEIGHT):
                with patch("app.ui.keyboard_dock.MIN_KEYS_HEIGHT", minimum):
                    self.root.geometry(geom)
                    self.root.update()
                    dock._fit_hint()
                    self.root.update()
                return bool(dock.hint.winfo_ismapped()), dock.keyboard.winfo_height()

            # How much fits beside the hint depends on the platform font, the rule does not.
            _hint, keys = settle("480x600+40+40")
            self.assertGreaterEqual(keys, MIN_KEYS_HEIGHT)
            self.assertEqual(win.header_card.winfo_rootx(), dock.card.winfo_rootx())
            self.assertEqual(win.app_header.winfo_height(), win.header_toggle.winfo_height())
            shown, beside = settle("480x1000+40+40")
            self.assertTrue(shown)
            self.assertGreaterEqual(beside, MIN_KEYS_HEIGHT)
            shown, alone = settle("480x1000+40+40", beside + 1)
            self.assertFalse(shown, "the hint must make room for the keys")
            self.assertGreater(alone, beside)
            self.assertEqual(settle("480x1000+40+40"), (True, beside))
        finally:
            for child in list(self.root.winfo_children()):
                child.destroy()

    def test_outer_alignment_matrix_across_nav_sizes_themes_languages_fonts_and_states(self):
        matrix = (
            ("1280x820+40+40", "expanded", "dark", "de", "standard", ["Cmaj7", "Am7", "Dm7", "G7"]),
            ("1280x820+40+40", "compact", "dark", "de", "standard", ["Cmaj7", "Am7", "Dm7", "G7"]),
            ("1280x820+40+40", "hidden", "dark", "de", "standard", ["Cmaj7", "Am7", "Dm7", "G7"]),
            ("1600x960+40+40", "expanded", "light", "en", "standard", []),
            ("960x680+40+40", "expanded", "dark", "en", "large", ["Cmaj7", "Fmaj7"]),
            ("860x600+40+40", "expanded", "light", "de", "standard", ["Cmaj7", "Am7", "Dm7", "G7"]),
            ("860x600+40+40", "hidden", "dark", "en", "standard", []),
        )
        seen_cols = set()
        for geom, nav_state, theme_name, lang, font_scale, chords in matrix:
            with self.subTest(geom=geom, nav=nav_state, theme=theme_name, lang=lang, font=font_scale, populated=bool(chords)):
                win = self._make_window(chords, theme=theme_name, language=lang, font_scale=font_scale)
                try:
                    win.workspace_host.set_sidebar_state(nav_state, persist=False)
                    self.root.geometry(geom)
                    self.root.update()
                    self.root.update()
                    for ws in ("home", "guided", "workspace", "harmony"):
                        win._show_workspace(ws)
                        self.root.update()
                        self.root.update()
                        host = win.workspace_host
                        area = host.area
                        view = host.view(ws)
                        vp = win.editor_viewport if ws == "workspace" else view
                        row = view.grid_view if ws == "home" else vp.content
                        if ws != "home":
                            self._assert_content_shown(vp, (ws, geom))
                        if ws == "home":
                            seen_cols.add(view.grid_view.current_columns)
                            mapped = [c for _s, c in view.grid_view._cards if c.winfo_ismapped()]
                        else:
                            mapped = [c for c in row.winfo_children() if c.winfo_ismapped()]
                        self.assertTrue(mapped, (ws, geom))
                        card_left = min(c.winfo_rootx() for c in mapped)
                        card_right = max(c.winfo_rootx() + c.winfo_width() for c in mapped)
                        sb = vp.scrollbar
                        glide_qa_adapter.assert_outer_alignment(
                            container_x=area.winfo_rootx(),
                            container_y=area.winfo_rooty(),
                            container_w=area.winfo_width(),
                            container_h=area.winfo_height(),
                            canvas_w=vp.canvas.winfo_width(),
                            canvas_inset=vp.canvas_inset,
                            card_left=card_left,
                            card_right=card_right,
                            expected_margin=DEFAULT_TOKENS.grid_margin,
                            scrollbar_box=(sb.winfo_rootx(), sb.winfo_rooty(), sb.winfo_width(), sb.winfo_height()),
                            actionbar_box=(host.actionbar.winfo_height(), len(host.actionbar.winfo_children()), bool(host.actionbar.winfo_ismapped())),
                            label=f"{ws}/{geom}/{nav_state}/{theme_name}/{lang}/{font_scale}",
                        )
                        # Dock spans the workspace with canonical 20% height proportion
                        self.assertEqual(win.keyboard_dock.winfo_width(), area.winfo_width())
                        self.assertEqual(win.keyboard_dock.winfo_height(), max(94, round(self.root.winfo_height() * 0.20)))
                        # Header, sidebar or page, and instrument share the same outer edges
                        self.assertEqual(win.header_card.winfo_rooty() - self.root.winfo_rooty(), 9)
                        self.assertEqual(win.header_toggle.winfo_rooty() - self.root.winfo_rooty(), 33)
                        edge = self.root.winfo_rootx() + DEFAULT_TOKENS.grid_margin
                        right = self.root.winfo_rootx() + self.root.winfo_width() - DEFAULT_TOKENS.grid_margin
                        header, dock_card = win.header_card, win.keyboard_dock.card
                        first = host.sidebar.winfo_rootx() if host.sidebar.winfo_ismapped() else card_left
                        self.assertEqual((header.winfo_rootx(), first, dock_card.winfo_rootx()), (edge, edge, card_left))
                        self.assertEqual((header.winfo_rootx() + header.winfo_width(), card_right,
                                          dock_card.winfo_rootx() + dock_card.winfo_width()), (right,) * 3)
                        # The toggle shares the window header with the page name, no row of its own
                        self.assertFalse(host.actionbar.winfo_ismapped())
                        self.assertEqual(win.header_toggle.winfo_rootx() + win.header_toggle.winfo_width(),
                                         win.header_card.winfo_rootx() + win.header_card.winfo_width() - DEFAULT_TOKENS.card_padding_x - 1)
                        self.assertTrue(win.title_lbl.winfo_ismapped())
                        self.assertEqual(win.title_lbl.cget("text"), win._header_title())
                        self.assertEqual((win.header_toggle.winfo_width(), win.header_toggle.winfo_height()), (50, 38))
                finally:
                    for child in list(self.root.winfo_children()):
                        child.destroy()
        # Verify compact 480px 1-column StartPage as well
        win = self._make_window(["Cmaj7", "Am7"], theme="light", language="de")
        try:
            win.toggle_compact_mode()
            self.root.update()
            self.root.geometry("480x700+40+40")
            self.root.update()
            self.root.update()
            host = win.workspace_host
            area = host.area
            home = host.view("home")
            seen_cols.add(home.grid_view.current_columns)
            mapped = [c for _s, c in home.grid_view._cards if c.winfo_ismapped()]
            sb = home.scrollbar
            glide_qa_adapter.assert_outer_alignment(
                container_x=area.winfo_rootx(),
                container_y=area.winfo_rooty(),
                container_w=area.winfo_width(),
                container_h=area.winfo_height(),
                canvas_w=home.canvas.winfo_width(),
                canvas_inset=home.canvas_inset,
                card_left=min(c.winfo_rootx() for c in mapped),
                card_right=max(c.winfo_rootx() + c.winfo_width() for c in mapped),
                expected_margin=DEFAULT_TOKENS.grid_margin,
                scrollbar_box=(sb.winfo_rootx(), sb.winfo_rooty(), sb.winfo_width(), sb.winfo_height()),
                label="home/480x700/compact",
            )
        finally:
            for child in list(self.root.winfo_children()):
                child.destroy()
        self.assertTrue({1, 2, 3}.issubset(seen_cols), f"Expected 1-, 2-, and 3-column grids, saw {seen_cols}")

    def test_scrollbar_gutter_interaction_focus_and_no_layout_jump(self):
        from app.ui.ecosystem import BentoViewport, bento_context

        # 1. Deterministic False -> True scrollability flip (OS font/screen independent)
        flip_host = self.tk.Frame(self.root, width=600, height=300)
        flip_host.pack()
        flip_host.pack_propagate(False)
        flip_vp = BentoViewport(flip_host, bento_context(self._make_theme("dark"), flip_host), gutter=True)
        flip_vp.pack(fill=self.tk.BOTH, expand=True)
        short = self.tk.Frame(flip_vp.content, height=100, bg="#222222")
        short.pack(fill=self.tk.X, padx=flip_vp.edge_margin)
        self.root.update()
        self.root.update()
        self.assertFalse(flip_vp.scrollbar.is_scrollable(), "precondition: short content fits")
        flip_cv_before = flip_vp.canvas.winfo_width()
        flip_r_before = short.winfo_rootx() + short.winfo_width()
        tall = self.tk.Frame(flip_vp.content, height=900, bg="#222222")
        tall.pack(fill=self.tk.X, padx=flip_vp.edge_margin)
        self.root.update()
        self.root.update()
        self.assertTrue(flip_vp.scrollbar.is_scrollable(), "precondition: tall content scrolls")
        self.assertEqual(flip_vp.canvas.winfo_width(), flip_cv_before, "canvas width jumped when scrollability flipped")
        self.assertEqual(short.winfo_rootx() + short.winfo_width(), flip_r_before,
                         "card right edge jumped when scrollability flipped")
        flip_host.destroy()

        # 2. Real editor viewport: scrollbar hit area, dragging, focus ring & stability
        win = self._make_window(["Cmaj7", "Am7", "Dm7", "G7"])
        self.root.geometry("1280x820+40+40")
        win._show_workspace("workspace")
        self.root.update()
        self.root.update()
        vp = win.editor_viewport
        card_right_before = win.toolbar_card.winfo_rootx() + win.toolbar_card.winfo_width()
        canvas_w_before = vp.canvas.winfo_width()

        # Add tall content so scrolling is guaranteed on every platform.
        filler = self.tk.Frame(vp.content, height=1200, bg=win.theme.colors.bg_window)
        filler.pack(fill=self.tk.X)
        self.root.update()
        self.root.update()
        self.assertTrue(vp.scrollbar.is_scrollable(), "precondition: viewport now scrollable")
        self.assertEqual(vp.canvas.winfo_width(), canvas_w_before, "canvas width jumped when content grew")
        self.assertEqual(win.toolbar_card.winfo_rootx() + win.toolbar_card.winfo_width(), card_right_before,
                         "card right edge jumped when content grew")

        # Scrollbar hit area & thumb width stay usable and drag moves the viewport.
        self.assertGreaterEqual(vp.scrollbar.winfo_width(), 12)
        tx1, ty1, tx2, ty2, thumb_y1, thumb_y2 = vp.scrollbar._metrics()
        self.assertGreaterEqual(tx2 - tx1, 6)
        vp.canvas.yview_moveto(0.0)
        self.root.update()
        start = vp.canvas.yview()[0]
        vp.scrollbar._moveto_from_thumb_y(ty1 + (ty2 - ty1) * 0.4, ty1, ty2, thumb_y2 - thumb_y1)
        self.root.update()
        self.assertGreater(vp.canvas.yview()[0], start)

        # Keyboard focus ring remains present and scrollbar stays strictly inside it.
        self.assertGreaterEqual(int(vp.canvas.cget("highlightthickness")), 2)
        vp.canvas.focus_force()
        self.root.update()
        self.assertIs(self.root.focus_get(), vp.canvas)
        self.assertEqual(vp.canvas.cget("highlightcolor"), win.theme.colors.border_focus)

    @staticmethod
    def _make_theme(mode="dark"):
        from app.ui.theme import ThemeManager

        return ThemeManager(mode)

    def test_gallery_dialog_keeps_non_gutter_scrollbar_separate(self):
        from app.ui.ecosystem import show_component_gallery

        win = self._make_window(["Cmaj7"])
        self.root.geometry("1280x820+40+40")
        self.root.update()
        dialog = show_component_gallery(win)
        try:
            self.root.update()
            body = dialog.window.winfo_children()[0]
            viewport = next(w for w in body.winfo_children() if hasattr(w, "canvas"))
            self.assertFalse(viewport.gutter)
            self.assertEqual(viewport.scrollbar.winfo_manager(), "pack")
            self.assertEqual(
                viewport.canvas.winfo_width() + viewport.scrollbar.winfo_width(),
                viewport.winfo_width(),
            )
        finally:
            dialog.window.destroy()
            self.root.update()

    def test_closed_toplevel_with_viewport_is_released(self):
        """The viewport's class bindings left Tcl commands behind that kept the closed window alive."""
        from app.ui.ecosystem import BentoViewport, bento_context

        window = self.tk.Toplevel(self.root)
        viewport = BentoViewport(window, bento_context(self._make_theme("dark"), window))
        viewport.pack(fill=self.tk.BOTH, expand=True)
        viewport.bind_scrolling()
        self.root.update()
        closed = weakref.ref(window)
        window.destroy()
        del window, viewport
        self.root.update()
        gc.collect()
        self.assertIsNone(closed())

    def test_empty_bento_header_and_settings_scrollbar_keep_shared_edges(self):
        """Former defects G2 and G1, fixed upstream in Bento 0.16.2."""
        qa = glide_qa_adapter.official_qa()
        win = self._make_window(["Cmaj7", "Am7", "Dm7", "G7"])
        self.root.geometry("1280x820+40+40")
        self.root.update()
        self.root.update()
        home = win.workspace_host.view("home")
        self.assertEqual(len(home.grid_view._header_frame.winfo_children()), 0, "precondition: empty BentoGrid header")
        qa.assert_empty_rows(bento_grid=home.grid_view, label="home")

        for geometry, category in (("1280x820", "appearance"), ("860x600", "appearance"), ("1280x820", "general")):
            with self.subTest(geometry=geometry, category=category):
                self.root.geometry(geometry)
                panel = win.open_settings(category)
                self.root.update()
                self.root.update()
                sv = panel.view
                qa.assert_outer_alignment(
                    sv.header_card, sv.header_card, [sv.category_card],
                    nav_widget=sv.nav, scrollbar=sv.scrollbar, host_window=self.root,
                    viewport_canvas=sv.canvas, label=f"settings/{category}/{geometry}",
                )
                panel.request_close()
                self.root.update()

    def test_painted_card_surfaces_match_their_widgets(self):
        qa = glide_qa_adapter.official_qa()
        win = self._make_window(["Cmaj7", "Am7", "Dm7", "G7"])
        for geometry in ("1280x820", "860x600"):
            self.root.geometry(geometry)
            panel = win.open_settings("appearance")
            self.root.update()
            self.root.update()
            for name in ("header_card", "category_card"):
                card = getattr(panel.view, name)
                with self.subTest(geometry=geometry, card=name):
                    info = qa.measure_surface(card, require_painted_surface=True)
                    self.assertTrue(info["has_painted_surface"])
                    self.assertEqual(info["widget_box"], qa.widget_bounds(card))
                    qa.assert_surface_matches_widget(card, info, label=f"{name}/{geometry}")
                    # Counter-probe: a contour painted 8 px too far right must be reported.
                    x1, y1, x2, y2 = info["polygon_box"]
                    with self.assertRaises(AssertionError):
                        qa.assert_surface_matches_widget(card, {**info, "polygon_box": (x1 + 8, y1, x2 + 8, y2)})
            panel.request_close()
            self.root.update()

    def test_narrow_or_missing_gutter_falls_back_to_usable_packed_scrollbar(self):
        from glide_bento import BentoContext
        from app.ui.ecosystem import BentoViewport

        for margin, expect_gutter in ((0, False), (2, False), (4, False), (6, False), (16, True)):
            with self.subTest(grid_margin=margin):
                ctx = BentoContext.for_host(
                    theme_provider=lambda: {"canvas_bg": "#111111", "card_border": "#666666", "accent": "#8888ff", "focus": "#ffffff"},
                    token_provider=lambda m=margin: {"grid_margin": m},
                )
                vp = BentoViewport(self.root, ctx, gutter=True)
                vp.pack(fill=self.tk.BOTH, expand=True)
                self.root.update()
                try:
                    self.assertEqual(vp.gutter, expect_gutter)
                    self.assertTrue(vp.scrollbar.winfo_ismapped())
                    if expect_gutter:
                        self.assertEqual(vp.scrollbar.winfo_manager(), "place")
                        tx1, _ty1, tx2, _ty2, _th1, _th2 = vp.scrollbar._metrics()
                        self.assertGreaterEqual(tx2 - tx1, 6)
                    else:
                        self.assertEqual(vp.scrollbar.winfo_manager(), "pack")
                        self.assertGreaterEqual(vp.scrollbar.winfo_width(), 12)
                finally:
                    vp.destroy()
                    self.root.update()

    def test_negative_counter_probes_detect_every_alignment_defect(self):
        base = dict(
            container_x=100, container_y=50, container_w=1000, container_h=600,
            canvas_w=1000, canvas_inset=2, card_left=116, card_right=1084,
            expected_margin=16, scrollbar_box=(1086, 52, 12, 596),
            actionbar_box=(0, 0, False),
        )
        # Baseline valid configuration must pass.
        glide_qa_adapter.assert_outer_alignment(label="valid", **base)

        probes = (
            ("packed-scrollbar-width-loss", {**base, "canvas_w": 986, "card_right": 1070}, "canvas lost width"),
            ("double-workspace-padding", {**base, "card_left": 132, "card_right": 1068}, "left outer edge misaligned"),
            ("uncompensated-canvas-highlight", {**base, "card_left": 118, "card_right": 1082}, "left outer edge misaligned"),
            ("wide-container-narrow-card", {**base, "card_right": 1050}, "right outer edge misaligned"),
            ("empty-actionbar-residual-height", {**base, "actionbar_box": (36, 0, True)}, "empty actionbar reserves"),
            ("scrollbar-overlapping-card", {**base, "scrollbar_box": (1080, 52, 12, 596)}, "scrollbar overlaps visible card"),
        )
        for name, kwargs, expected_msg in probes:
            with self.subTest(probe=name):
                with self.assertRaises(AssertionError) as ctx:
                    glide_qa_adapter.assert_outer_alignment(label=name, **kwargs)
                self.assertIn(expected_msg, str(ctx.exception))

        # Probe 7: layout jump when scrollability flips on a packed-scrollbar viewport fixture
        frame = self.tk.Frame(self.root, width=400, height=200)
        frame.pack()
        frame.pack_propagate(False)
        sb = self.tk.Frame(frame, width=14)
        cv = self.tk.Canvas(frame, width=10, height=10, bd=0, highlightthickness=0)
        cv.pack(side=self.tk.LEFT, fill=self.tk.BOTH, expand=True)
        self.root.update()
        before = cv.winfo_width()
        sb.pack(side=self.tk.RIGHT, fill=self.tk.Y, before=cv)
        self.root.update()
        after = cv.winfo_width()
        with self.assertRaises(AssertionError):
            self.assertEqual(after, before, "layout jump detected")
        frame.destroy()

        # Probe 8: wrong vertical inner top margin (caught even when scrolled)
        vbase = dict(area_y=100, canvas_y=100, origin_y=102, canvas_inset=2, card_top=116, expected_top=16, yview_top=0.0)
        glide_qa_adapter.assert_vertical_outer_alignment(label="v-valid", **vbase)
        with self.assertRaises(AssertionError) as ctx:
            glide_qa_adapter.assert_vertical_outer_alignment(label="wrong-top-margin", **{**vbase, "card_top": 124})
        self.assertIn("inner top margin misaligned", str(ctx.exception))

        # Probe 9: vertical viewport shift at yview=0 (logical origin displaced relative to area edge)
        with self.assertRaises(AssertionError) as ctx:
            glide_qa_adapter.assert_vertical_outer_alignment(label="shifted-origin-at-top", **{**vbase, "origin_y": 110, "card_top": 124})
        self.assertIn("logical content origin shifted at yview=0", str(ctx.exception))

    def test_glide_qa_adapter_contracts(self):
        from app.ui.custom_widgets import RoundedSurfaceCard
        from app.ui.ecosystem import BentoViewport, bento_context

        host = self.tk.Frame(self.root, width=520, height=260)
        host.pack()
        host.pack_propagate(False)
        vp = BentoViewport(host, bento_context(self._make_theme("dark"), host), gutter=True)
        vp.pack(fill=self.tk.BOTH, expand=True)
        card = RoundedSurfaceCard(
            vp.content, bg_color="#111111", fill_color="#222222",
            outline_color="#444444", radius=12, padding=12, auto_height=True,
        )
        card.pack(fill=self.tk.X, padx=vp.edge_margin, pady=vp.edge_margin)
        lbl = self.tk.Label(card.inner, text="STEPS QA Adapter", bg="#222222", fg="#ffffff")
        lbl.pack(anchor="w")
        self.root.update()
        self.root.update()

        bounds = glide_qa_adapter.official_qa().visible_surface_bounds(card)
        self.assertEqual(len(bounds), 4)
        self.assertLess(bounds[0], bounds[2])
        self.assertLess(bounds[1], bounds[3])
        glide_qa_adapter.assert_no_content_clipping(card.inner, [lbl], label="adapter-card")

        tall = self.tk.Frame(vp.content, height=700, bg="#222222")
        glide_qa_adapter.assert_scrollability_stability(
            vp,
            card,
            lambda: tall.pack(fill=self.tk.X, padx=vp.edge_margin),
            update_fn=self.root.update,
            label="adapter-scrollability",
        )
        # Negative clipping probe
        wide = self.tk.Frame(card.inner, width=900, height=20)
        wide.pack()
        self.root.update()
        with self.assertRaises(AssertionError):
            glide_qa_adapter.assert_no_content_clipping(card.inner, [wide], label="adapter-clipped")


if __name__ == "__main__":
    unittest.main()
