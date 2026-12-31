"""Automated Glide Spacing, Bento Layout, Dock, and Dialog Compliance Tests."""
from __future__ import annotations

import os
import re
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from glide_bento.tokens import DEFAULT_TOKENS
from tests import glide_qa_adapter
from tests.test_settings_framework_defects import known_defect

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestStaticSpacingTokenCompliance(unittest.TestCase):
    """Ensure tokenized UI modules do not regress to unjustified hardcoded pixel margins."""

    TOKENIZED_MODULES = (
        "app/ui/settings_panel.py",
        "app/ui/ecosystem.py",
        "app/ui/guided_composition.py",
        "app/ui/keyboard_dock.py",
        "app/ui/chord_types_dialog.py",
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

        # 1. Global Instrument Dock separator, alignment, and 20% full-width contract
        dock = win.keyboard_dock
        self.assertTrue(hasattr(dock, "separator"))
        self.assertEqual(dock.separator.cget("bg"), win.theme.colors.border)
        self.assertEqual(int(dock.context.cget("padx")), win.theme.spacing.md)
        self.assertEqual(int(dock.hint.cget("padx")), win.theme.spacing.md)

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
            self.assertEqual(win.shell_frame.winfo_width(), self.root.winfo_width())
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
            expected_top = (
                DEFAULT_TOKENS.grid_margin + view.grid_view._header_frame.winfo_height()
                if ws == "home" else DEFAULT_TOKENS.grid_margin
            )
            if ws == "home":
                top_widget = next(c for _s, c in view.grid_view._cards if c.winfo_ismapped())
            elif ws == "guided":
                top_widget = [c for c in view.content.winfo_children() if c.winfo_ismapped()][0]
            elif ws == "workspace":
                top_widget = win.toolbar_card
            else:
                top_widget = [c for c in view.content.winfo_children() if c.winfo_ismapped()][0]
            self._assert_vertical_alignment(
                self,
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
            self._assert_vertical_alignment(
                self,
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
            self.assertEqual(dock.winfo_width(), self.root.winfo_width())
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

    @staticmethod
    def _assert_vertical_alignment(
        case: unittest.TestCase,
        *,
        area_y: int,
        canvas_y: int,
        origin_y: int,
        canvas_inset: int,
        card_top: int,
        expected_top: int,
        yview_top: float,
        label: str = "",
    ) -> None:
        """Delegate vertical outer-alignment checks to the STEPS Consumer-QA adapter."""
        glide_qa_adapter.assert_vertical_outer_alignment(
            case,
            area_y=area_y,
            canvas_y=canvas_y,
            origin_y=origin_y,
            canvas_inset=canvas_inset,
            card_top=card_top,
            expected_top=expected_top,
            yview_top=yview_top,
            label=label,
        )

    @staticmethod
    def _assert_outer_alignment(
        case: unittest.TestCase,
        *,
        container_x: int,
        container_y: int,
        container_w: int,
        container_h: int,
        canvas_w: int,
        canvas_inset: int,
        card_left: int,
        card_right: int,
        expected_margin: int,
        scrollbar_box: tuple[int, int, int, int] | None = None,
        actionbar_box: tuple[int, int, int] | None = None,
        label: str = "",
    ) -> None:
        """Delegate shared outer-alignment checks to the STEPS Consumer-QA adapter."""
        glide_qa_adapter.assert_outer_alignment(
            case,
            container_x=container_x,
            container_y=container_y,
            container_w=container_w,
            container_h=container_h,
            canvas_w=canvas_w,
            canvas_inset=canvas_inset,
            card_left=card_left,
            card_right=card_right,
            expected_margin=expected_margin,
            scrollbar_box=scrollbar_box,
            actionbar_box=actionbar_box,
            label=label,
        )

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
                        if ws == "home":
                            seen_cols.add(view.grid_view.current_columns)
                            mapped = [c for _s, c in view.grid_view._cards if c.winfo_ismapped()]
                        else:
                            mapped = [c for c in row.winfo_children() if c.winfo_ismapped()]
                        self.assertTrue(mapped, (ws, geom))
                        card_left = min(c.winfo_rootx() for c in mapped)
                        card_right = max(c.winfo_rootx() + c.winfo_width() for c in mapped)
                        sb = vp.scrollbar
                        self._assert_outer_alignment(
                            self,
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
                        # Dock remains full window width with canonical 20% height proportion
                        self.assertEqual(win.keyboard_dock.winfo_width(), self.root.winfo_width())
                        self.assertEqual(win.keyboard_dock.winfo_height(), max(94, round(self.root.winfo_height() * 0.20)))
                        # Non-empty actionbar carries the sidebar toggle when shown
                        self.assertGreater(len(host.actionbar.winfo_children()), 0)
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
            self._assert_outer_alignment(
                self,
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

    def test_portable_bento_defects_are_pinned_without_patching_managed_copies(self):
        """Pin known upstream Bento 0.12.0 defects (NOT passing functional assertions).

        Each pin first checks that the observed value matches ONLY the exact
        documented defect (never an arbitrary deviation). Removal condition:
        after adopting a qualified Glide checkpoint that fixes G1 (`SettingsView`
        right scrollbar gap) and/or G2 (`BentoGrid` empty header), `known_defect`
        fails explicitly with "no longer reproduces". Remove the pin and replace
        it with a direct `0 px` equality assertion.
        """
        win = self._make_window(["Cmaj7", "Am7", "Dm7", "G7"])
        self.root.geometry("1280x820+40+40")
        self.root.update()
        self.root.update()
        home = win.workspace_host.view("home")
        self.assertEqual(len(home.grid_view._header_frame.winfo_children()), 0, "precondition: empty BentoGrid header")
        header_h = home.grid_view._header_frame.winfo_height()
        self.assertIn(header_h, (0, 1), f"unexpected empty BentoGrid header height {header_h}px (documented G2 is 1px)")
        with known_defect(self, "BENTO-0.12.0-EMPTY-HEADER (G2)"):
            self.assertEqual(header_h, 0)

        panel = win.open_settings("appearance")
        self.root.update()
        self.root.update()
        sv = panel.view
        hdr_r = sv.header_card.winfo_rootx() + sv.header_card.winfo_width()
        cat_r = sv.category_card.winfo_rootx() + sv.category_card.winfo_width()
        self.assertEqual(sv.scrollbar.winfo_manager(), "pack", "precondition: SettingsView packs scrollbar")
        gap = hdr_r - cat_r
        sb_w = sv.scrollbar.winfo_width()
        self.assertIn(gap, (0, sb_w), f"unexpected SettingsView right gap {gap}px (expected 0 or scrollbar width {sb_w}px)")
        with known_defect(self, "BENTO-0.12.0-SETTINGS-SCROLLBAR-GAP (G1)"):
            self.assertEqual(gap, 0)
        panel.request_close()

    def test_narrow_or_missing_gutter_falls_back_to_usable_packed_scrollbar(self):
        from glide_bento import BentoContext
        from app.ui.ecosystem import BentoViewport

        for margin, expect_gutter in ((2, False), (6, False), (16, True)):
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
        self._assert_outer_alignment(self, label="valid", **base)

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
                    self._assert_outer_alignment(self, label=name, **kwargs)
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
        self._assert_vertical_alignment(self, label="v-valid", **vbase)
        with self.assertRaises(AssertionError) as ctx:
            self._assert_vertical_alignment(self, label="wrong-top-margin", **{**vbase, "card_top": 124})
        self.assertIn("inner top margin misaligned", str(ctx.exception))

        # Probe 9: vertical viewport shift at yview=0 (logical origin displaced relative to area edge)
        with self.assertRaises(AssertionError) as ctx:
            self._assert_vertical_alignment(self, label="shifted-origin-at-top", **{**vbase, "origin_y": 110, "card_top": 124})
        self.assertIn("logical content origin shifted at yview=0", str(ctx.exception))

    def test_glide_qa_adapter_contracts(self):
        from app.ui.custom_widgets import RoundedSurfaceCard
        from app.ui.ecosystem import BentoViewport, bento_context

        self.assertIsNone(glide_qa_adapter.load_official_glide_qa(REPO_ROOT / "tools" / "missing_glide_layout_qa.py"))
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

        bounds = glide_qa_adapter.visible_surface_bounds(card)
        self.assertEqual(len(bounds), 4)
        self.assertLess(bounds[0], bounds[2])
        self.assertLess(bounds[1], bounds[3])
        glide_qa_adapter.assert_no_content_clipping(self, card.inner, [lbl], label="adapter-card")
        glide_qa_adapter.assert_semantic_metrics(self, lbl, min_height=12, max_height=48, label="adapter-label")

        tall = self.tk.Frame(vp.content, height=700, bg="#222222")
        glide_qa_adapter.assert_scrollability_stability(
            self,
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
            glide_qa_adapter.assert_no_content_clipping(self, card.inner, [wide], label="adapter-clipped")


if __name__ == "__main__":
    unittest.main()
