"""Automated Glide Spacing, Bento Layout, Dock, and Dialog Compliance Tests."""
from __future__ import annotations

import os
import re
import tempfile
import unittest
import unittest.mock
from pathlib import Path

from glide_bento.tokens import DEFAULT_TOKENS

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

        # 2. All four workspaces share canonical outer grid_margin (16px) and gap_default (12px)
        for ws in ("home", "guided", "workspace", "harmony"):
            win._show_workspace(ws)
            self.root.update()
            view = win.workspace_host.view(ws)
            origin = getattr(view, "content", view)
            vx, vy = origin.winfo_rootx(), origin.winfo_rooty()
            self.assertEqual(win.shell_frame.winfo_width(), self.root.winfo_width())
            if hasattr(view, "canvas") and origin.master is view.canvas:
                inset = int(view.canvas.cget("highlightthickness")) + int(view.canvas.cget("borderwidth"))
                self.assertEqual(origin.winfo_width(), view.canvas.winfo_width() - 2 * inset)
            row = view.grid_view if ws == "home" else origin
            mapped = [child for child in row.winfo_children() if child.winfo_ismapped()]
            right = max(child.winfo_rootx() + child.winfo_width() for child in mapped)
            self.assertEqual(vx + origin.winfo_width() - right, DEFAULT_TOKENS.grid_margin)
            if ws == "home":
                cards = [c for c in view.grid_view.winfo_children() if c.winfo_ismapped()]
                self.assertTrue(cards)
                self.assertEqual(cards[0].winfo_rootx() - vx, DEFAULT_TOKENS.grid_margin)
                self.assertEqual(cards[0].winfo_rooty() - vy, DEFAULT_TOKENS.grid_margin)
            elif ws == "guided":
                cards = [c for c in view.content.winfo_children() if c.winfo_ismapped()]
                self.assertGreaterEqual(len(cards), 3)
                self.assertEqual(cards[0].winfo_rootx() - vx, DEFAULT_TOKENS.grid_margin)
                self.assertEqual(cards[0].winfo_rooty() - vy, DEFAULT_TOKENS.grid_margin)
                self.assertEqual(
                    cards[1].winfo_rooty() - (cards[0].winfo_rooty() + cards[0].winfo_height()),
                    DEFAULT_TOKENS.gap_default,
                )
                self.assertEqual(len({c.winfo_rootx() for c in cards}), 1)
                self.assertEqual(len({c.winfo_rootx() + c.winfo_width() for c in cards}), 1)
            elif ws == "workspace":
                tb, pf = win.toolbar_card, win.prog_frame
                self.assertEqual(tb.winfo_rootx() - vx, DEFAULT_TOKENS.grid_margin)
                self.assertEqual(tb.winfo_rooty() - vy, DEFAULT_TOKENS.grid_margin)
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
                self.assertEqual(children[0].winfo_rootx() - vx, DEFAULT_TOKENS.grid_margin)
                self.assertEqual(children[0].winfo_rooty() - vy, DEFAULT_TOKENS.grid_margin)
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


if __name__ == "__main__":
    unittest.main()
