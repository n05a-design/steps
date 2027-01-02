"""Contracts for the shared instrument dock, compact diagrams, and note timeline."""

from __future__ import annotations

import os
import unittest
import unittest.mock
import tempfile

from app.ui.keyboard_dock import ChordKeyboardDiagram, voicing_note_labels
from app.ui.piano_roll import PianoRoll, TickViewport, elapsed_time_label, musical_position_label
from app.i18n import LocaleManager
from src.steps.keyboard.chord_tones import ChordToneRole
from src.steps.keyboard.model import KeyboardViewport
from src.steps.keyboard.state import KeyboardLayers, KeyState, build_view_model
from src.steps.models.timeline import TempoMap, TempoPoint
from src.steps.progression.session import ProgressionSession


class MusicalTimelineContracts(unittest.TestCase):
    def test_tick_ruler_uses_project_meter_and_ppq(self):
        self.assertEqual(musical_position_label(1920, 480, (4, 4)), "2.1")
        self.assertEqual(musical_position_label(720, 480, (6, 8)), "1.4")
        self.assertEqual(elapsed_time_label(1920, 120, 480), "0:02")
        self.assertEqual(elapsed_time_label(1920, 60, 480), "0:04")
        tempo_map = TempoMap(
            [TempoPoint(0, 120), TempoPoint(3840, 60)],
            ppq=480,
        )
        self.assertEqual(musical_position_label(3840, 480, (4, 4)), "3.1")
        self.assertEqual(elapsed_time_label(3840, 120, 480, tempo_map), "0:04")
        self.assertEqual(elapsed_time_label(7680, 120, 480, tempo_map), "0:12")
        self.assertEqual(tempo_map.tick_to_seconds(7680), 12.0)

    def test_roll_note_labels_preserve_domain_spelling_and_notation(self):
        cases = (
            ("INT", "F#7", ("F#3", "A#3", "C#4", "E4")),
            ("DE", "H7", ("H3", "Dis4", "Fis4", "A4")),
        )
        for convention, symbol, expected in cases:
            with self.subTest(convention=convention):
                session = ProgressionSession([symbol], convention=convention)
                notes = session.get_voicings("CLOSE")[0].midi_notes
                self.assertEqual(
                    voicing_note_labels(session.chords, [notes], convention),
                    (expected,),
                )

    def test_roll_labels_reject_misaligned_domain_data(self):
        with self.assertRaises(ValueError):
            voicing_note_labels(("C",), ((60, 64, 67), (62, 65, 69)), "INT")

    def test_keyboard_state_cues_do_not_depend_on_color(self):
        layers = KeyboardLayers(
            chord_notes={60: ChordToneRole.ROOT, 64: ChordToneRole.MAJOR_THIRD},
            scale_pitch_classes={0: 1, 4: 3},
            pressed=frozenset({67}),
            selected=frozenset({69}),
            comparison_held=frozenset({67}),
        )
        model = build_view_model(KeyboardViewport(60, 72), layers, "INT")
        self.assertEqual(model.visual(60).badges, ("1", "(1)"))
        self.assertEqual(model.visual(64).badges, ("3", "(3)"))
        self.assertIn("▾", model.visual(67).badges)
        self.assertIn("=", model.visual(67).badges)
        self.assertIn("●", model.visual(69).badges)
        self.assertEqual(model.visual(62).badges, ())
        self.assertIn(KeyState.CHORD_ROOT, model.visual(60).states)
        self.assertIn(KeyState.SCALE_ROOT, model.visual(60).states)
        self.assertIn(KeyState.PRESSED, model.visual(67).states)
        self.assertIn(KeyState.SELECTED, model.visual(69).states)


class TkInstrumentVisualTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(unittest.mock.patch.dict(
            os.environ, {"STEPS_DATA_DIR": self.enterContext(tempfile.TemporaryDirectory())}))
        if os.environ.get("STEPS_REQUIRE_DESKTOP_TK") == "1":
            require_tk = True
        else:
            require_tk = False
        try:
            import tkinter as tk
        except ImportError as exc:
            if require_tk:
                self.fail(f"Tk is required for instrument presentation tests: {exc}")
            self.skipTest("Tk display unavailable")
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            if require_tk:
                self.fail(f"Tk is required for instrument presentation tests: {exc}")
            self.skipTest("Tk display unavailable")
        self.tk = tk
        self.addCleanup(self._destroy)

    def _destroy(self):
        try:
            self.root.destroy()
        except self.tk.TclError:
            pass

    def test_compact_diagram_shows_both_c_boundaries_and_state_labels(self):
        from app.ui.theme import default_theme

        canvas = ChordKeyboardDiagram(
            self.root, default_theme.colors, default_theme.font_spec(10), height=100,
        )
        canvas.pack(fill=self.tk.X)
        canvas.set_chord("Cmaj7", "INT", "C", "ionian")
        self.root.update()

        model = canvas.model
        self.assertEqual((model.keys[0].midi, model.keys[-1].midi), (60, 72))
        for midi in (60, 72):
            self.assertIn(KeyState.CHORD_ROOT, model.visual(midi).states)
            self.assertIn("1", model.visual(midi).badges)
            self.assertIn("(1)", model.visual(midi).badges)
            badge = canvas.item_ids(midi)["badge"]
            self.assertIn("1", canvas.itemcget(badge, "text"))
        self.assertIn(KeyState.CHORD_TONE, model.visual(64).states)
        self.assertIn(KeyState.SCALE_TONE, model.visual(64).states)

    def test_piano_roll_shows_spelling_meter_tempo_and_empty_state(self):
        from app.ui.theme import default_theme

        roll = PianoRoll(self.root, default_theme.colors, default_theme.font_spec(10))
        roll.configure(width=960, height=180)
        roll.pack(fill=self.tk.X)
        self.root.update()
        roll.draw(
            ((0, 1920),),
            ((60,),),
            (60, 60),
            TickViewport(0, 3840),
            0,
            bpm=96,
            ppq=480,
            convention="INT",
            time_signature=(4, 4),
            note_labels=(("C4",),),
        )
        self.root.update()

        self.assertEqual(roll.itemcget(roll.find_withtag("tempo-label")[0], "text"), "96 BPM")
        self.assertTrue(any("2.1" in roll.itemcget(item, "text") for item in roll.find_withtag("time-label")))
        self.assertEqual(roll.itemcget(roll.find_withtag("note-label")[0], "text"), "C4")
        self.assertEqual(float(roll.itemcget(roll.find_withtag("note")[0], "width")), 2.0)
        roll.draw_empty("Add chords to see the timeline.")
        self.root.update()
        self.assertEqual(
            roll.itemcget(roll.find_withtag("empty-message")[0], "text"),
            "Add chords to see the timeline.",
        )

    def test_piano_roll_uses_tempo_map_for_elapsed_time_and_change_markers(self):
        from app.ui.theme import default_theme

        roll = PianoRoll(self.root, default_theme.colors, default_theme.font_spec(10))
        roll.configure(width=960, height=180)
        roll.pack(fill=self.tk.X)
        self.root.update()
        tempo_map = TempoMap(
            [TempoPoint(0, 120), TempoPoint(3840, 60)],
            ppq=480,
        )
        roll.draw(
            ((0, 7680),),
            ((60,),),
            (60, 60),
            TickViewport(0, 7680),
            0,
            bpm=120,
            ppq=480,
            time_signature=(4, 4),
            tempo_map=tempo_map,
        )
        self.root.update()

        labels = [
            roll.itemcget(item, "text")
            for item in roll.find_withtag("time-label")
        ]
        self.assertIn("3.1 · 0:04", labels)
        self.assertIn("5.1 · 0:12", labels)
        self.assertEqual(
            roll.itemcget(roll.find_withtag("tempo-label")[0], "text"),
            "120 BPM",
        )
        self.assertEqual(len(roll.find_withtag("tempo-change")), 1)
        self.assertEqual(
            roll.itemcget(roll.find_withtag("tempo-change-label")[0], "text"),
            "60",
        )

    def test_piano_roll_future_tempo_point_does_not_change_visible_elapsed_time(self):
        from app.ui.theme import default_theme

        roll = PianoRoll(self.root, default_theme.colors, default_theme.font_spec(10))
        roll.configure(width=960, height=180)
        roll.pack(fill=self.tk.X)
        self.root.update()
        roll.draw(
            ((0, 3840),),
            ((60,),),
            (60, 60),
            TickViewport(0, 3840),
            0,
            bpm=120,
            ppq=480,
            time_signature=(4, 4),
            tempo_map=TempoMap(
                [TempoPoint(0, 120), TempoPoint(7680, 60)],
                ppq=480,
            ),
        )
        self.root.update()

        labels = [
            roll.itemcget(item, "text")
            for item in roll.find_withtag("time-label")
        ]
        self.assertIn("3.1 · 0:04", labels)
        self.assertEqual(
            roll.itemcget(roll.find_withtag("tempo-label")[0], "text"),
            "120 BPM",
        )
        self.assertEqual(len(roll.find_withtag("tempo-change")), 0)

    def test_global_dock_survives_workspace_settings_and_resize(self):
        from app.ui.main_window import StepsMainWindow

        self.root.geometry("1024x800")
        window = StepsMainWindow(
            self.root, locale_manager=LocaleManager(preference="en"), startup_workspace="home",
        )
        self.root.update()
        dock = window.keyboard_dock
        window.controller.new_project()
        window._refresh_all()
        self.assertIn("No chord selected", dock.context.cget("text"))
        window.controller.add_chord("G/B")
        window._refresh_all(selected_index=0)
        self.root.update()
        self.assertIn("C major", dock.context.cget("text"))
        self.assertIn("G/B", dock.context.cget("text"))

        for workspace in ("home", "guided", "workspace", "harmony"):
            with self.subTest(workspace=workspace):
                window._show_workspace(workspace)
                self.root.update()
                self.assertIs(window.keyboard_dock, dock)
                self.assertTrue(dock.winfo_exists())

        window._show_workspace("guided")
        history_before = list(window.controller.session.chords)
        window.open_settings("appearance")
        self.root.update()
        self.assertEqual(window.workspace_host.current, "settings")
        self.assertIs(window.keyboard_dock, dock)
        self.assertTrue(dock.winfo_exists())
        self.assertEqual(dock.winfo_width(), window.workspace_host.area.winfo_width())
        window.close_settings()
        self.root.update()
        self.assertEqual(window.workspace_host.current, "guided")
        self.assertEqual(list(window.controller.session.chords), history_before)
        self.root.geometry("860x600")
        self.root.update()
        self.assertEqual(dock.winfo_width(), window.workspace_host.area.winfo_width())
        self.assertEqual(dock.winfo_height(), round(self.root.winfo_height() * 0.20))

    def test_e11_acceptance_ui_defect_closures(self):
        from tkinter import ttk
        from app.ui.main_window import StepsMainWindow
        from app.ui.theme import ThemeManager

        self.root.geometry("1280x820")
        window = StepsMainWindow(
            self.root,
            theme=ThemeManager("light"),
            locale_manager=LocaleManager(preference="de"),
            startup_workspace="home",
        )
        self.root.update()

        # D1: Dashboard library button fits cleanly without horizontal clipping in DE
        home = window.workspace_host.view("home")
        self.root.update_idletasks()
        from glide_shell.controls import ShellButton
        def _iter_buttons(widget):
            if isinstance(widget, ShellButton):
                yield widget
            for child in widget.winfo_children():
                yield from _iter_buttons(child)
        for btn in _iter_buttons(home):
            if btn.winfo_ismapped() and btn.winfo_width() > 1:
                self.assertLessEqual(btn.winfo_reqwidth(), btn.winfo_width() + 4)

        # D2: Guided mini-keyboard badges and note labels do not collide vertically
        window._show_workspace("guided")
        self.root.update()
        guided = window.workspace_host.view("guided")
        diagram = guided.diagram
        self.assertGreaterEqual(diagram.winfo_height(), 100)
        for midi in (60, 62, 64, 65, 67, 69, 71):
            items = diagram.item_ids(midi)
            badge_box = diagram.bbox(items["badge"])
            label_box = diagram.bbox(items["label"])
            if badge_box and label_box:
                self.assertLessEqual(badge_box[3], label_box[1] + 1)

        # D3: ttk.Combobox adopts light-theme colors
        style = ttk.Style(self.root)
        self.assertEqual(style.lookup("TCombobox", "fieldbackground"), window.theme.colors.bg_window)
        self.assertEqual(style.lookup("TCombobox", "foreground"), window.theme.colors.text_primary)

        # D4: PianoRoll suppresses overflowing note-labels on thin lanes and raises pitch labels
        roll = PianoRoll(self.root, window.theme.colors, window.theme.font_spec(10))
        roll.configure(width=600, height=110)
        roll.pack(fill=self.tk.X)
        self.root.update()
        roll.draw(
            ((0, 1920),),
            ((43, 55, 59, 62),),
            (43, 62),
            TickViewport(0, 1920),
            0,
            bpm=120,
            ppq=480,
            convention="INT",
            time_signature=(4, 4),
            note_labels=(("G2", "G3", "B3", "D4"),),
        )
        self.root.update()
        self.assertEqual(len(roll.find_withtag("note-label")), 0)
        all_items = roll.find_all()
        pitch_items = roll.find_withtag("pitch-label")
        key_items = roll.find_withtag("piano-key")
        self.assertTrue(pitch_items and key_items)
        self.assertGreater(all_items.index(pitch_items[0]), all_items.index(key_items[-1]))

    def test_native_accessibility_focus_rings_and_wcag_contrast(self):
        from app.ui.main_window import StepsMainWindow
        from app.ui.theme import ThemeManager, contrast

        for mode in (
            "dark", "light", "contrast-dark", "contrast-light",
            "minimal-dark", "minimal-light", "glass-dark", "glass-light",
        ):
            with self.subTest(theme=mode):
                colors = ThemeManager(mode).colors
                self.assertGreaterEqual(contrast(colors.text_primary, colors.bg_window), 4.5)
                self.assertGreaterEqual(contrast(colors.text_primary, colors.bg_surface), 4.5)
                self.assertGreaterEqual(contrast(colors.text_secondary, colors.bg_window), 4.5)
                self.assertGreaterEqual(contrast(colors.text_secondary, colors.bg_surface), 4.5)
                self.assertGreaterEqual(contrast(colors.border_focus, colors.bg_surface), 3.0)

        self.root.geometry("860x600")
        theme = ThemeManager("dark")
        theme.set_font_scale_choice("large")
        window = StepsMainWindow(
            self.root,
            theme=theme,
            locale_manager=LocaleManager(preference="de"),
            startup_workspace="home",
        )
        self.root.update()
        home = window.workspace_host.view("home")
        self.assertGreaterEqual(int(float(home.canvas.cget("highlightthickness"))), 2)
        self.assertEqual(home.canvas.cget("highlightcolor"), window.theme.colors.border_focus)

        window._show_workspace("guided")
        self.root.update()
        guided = window.workspace_host.view("guided")
        self.assertGreaterEqual(int(float(guided.canvas.cget("highlightthickness"))), 2)
        self.assertGreaterEqual(int(float(guided.options.cget("highlightthickness"))), 2)
        self.assertEqual(guided.options.cget("highlightcolor"), window.theme.colors.border_focus)
        self.assertGreaterEqual(int(float(window.keyboard_dock.keyboard.cget("highlightthickness"))), 2)
        self.assertEqual(window.keyboard_dock.winfo_width(), window.workspace_host.area.winfo_width())
        self.assertEqual(window.keyboard_dock.winfo_height(), round(self.root.winfo_height() * 0.20))


if __name__ == "__main__":
    unittest.main()
