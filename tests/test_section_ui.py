"""Desktop workflow for song sections: menu, shortcut, dialog, rows, piano roll and export preview."""

from __future__ import annotations

import os
import sys
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from app.i18n import LocaleManager
from app.ui.main_window import StepsMainWindow
from app.ui.midi_export_dialog import MidiExportOptionsDialog
from app.ui.piano_roll import PianoRoll, TickViewport
from app.ui.session_controller import ProgressionSessionController
from app.ui.theme import ThemeManager, default_theme
from src.steps.progression.session import ProgressionSession, SectionMarker
from tests.test_song_sections import markers

BAR = 1920
SECTION_ENTRY = 2


class SectionDesktop(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(
            os.environ, {"STEPS_DATA_DIR": self.enterContext(tempfile.TemporaryDirectory())}))
        try:
            self.root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"Tk initialization failed: {exc}")
        self.addCleanup(self.root.destroy)

    def window(self, language="de"):
        controller = ProgressionSessionController(ProgressionSession(["C", "G", "Am", "F"]))
        window = StepsMainWindow(
            self.root, controller=controller, theme=ThemeManager(mode="dark"),
            locale_manager=LocaleManager(preference=language),
        )
        self.root.update()
        return window, controller

    def select(self, window, index):
        window._refresh_all(selected_index=index)
        self.root.update()

    def test_menu_entry_follows_the_selection(self):
        window, controller = self.window()
        self.select(window, 1)
        self.assertEqual(window.chord_menu.entrycget(SECTION_ENTRY, "label"), "Songabschnitt benennen")
        self.assertEqual(window.chord_menu.entrycget(SECTION_ENTRY, "state"), tk.NORMAL)
        controller.new_project()
        window._refresh_all()
        self.assertEqual(window.chord_menu.entrycget(SECTION_ENTRY, "state"), tk.DISABLED)

    def test_shortcut_dialog_sets_renames_and_removes_the_section(self):
        window, controller = self.window()
        self.select(window, 2)
        window.chord_listbox.focus_force()
        modifier = "Command" if sys.platform == "darwin" else "Control"
        window.chord_listbox.event_generate(f"<{modifier}-e>")
        dialog = window._section_dialog
        self.assertTrue(dialog.window.winfo_exists())
        self.assertIsNone(dialog.remove_button)
        self.assertIn("Refrain", dialog.name_field.cget("values"))
        dialog.name_field.insert(0, "Refrain")
        dialog.name_field.focus_force()
        dialog.name_field.event_generate("<Return>")
        self.root.update()
        self.assertFalse(dialog.window.winfo_exists())
        self.assertEqual(controller.session.sections, (SectionMarker(2 * BAR, "Refrain"),))
        self.assertIn("Refrain", window.chord_listbox.get(2))
        self.assertNotIn("Refrain", window.chord_listbox.get(1))
        self.assertEqual(window.chord_listbox.curselection(), (2,))

        window.chord_menu.invoke(SECTION_ENTRY)
        dialog = window._section_dialog
        self.assertEqual(dialog.name_field.get(), "Refrain")
        dialog.remove_button.invoke()
        self.root.update()
        self.assertEqual(controller.session.sections, ())
        self.assertNotIn("Refrain", window.chord_listbox.get(2))
        window.undo_btn.invoke()
        self.assertIn("Refrain", window.chord_listbox.get(2))

    def open_dialog(self, window, index):
        self.select(window, index)
        window.chord_menu.invoke(SECTION_ENTRY)
        return window._section_dialog

    def enter(self, field, text):
        field.delete(0, tk.END)
        field.insert(0, text)

    def test_position_moves_the_section_and_errors_keep_the_dialog_open(self):
        window, controller = self.window()
        controller.set_section(0, "Vers")
        controller.set_section(2, "Refrain")
        dialog = self.open_dialog(window, 0)
        self.assertEqual(dialog.position_field.get(), "1:1")
        for position, message in (("x", "Takt und Schlag"), ("3:1", "beginnt schon")):
            self.enter(dialog.position_field, position)
            dialog.apply_button.invoke()
            self.root.update()
            self.assertTrue(dialog.window.winfo_exists())
            self.assertIn(message, dialog.error_label.cget("text"))
        self.assertEqual(controller.session.sections[0], SectionMarker(0, "Vers"))
        self.enter(dialog.position_field, "1:3:10")
        dialog.position_field.focus_force()
        dialog.position_field.event_generate("<Return>")
        self.root.update()
        self.assertFalse(dialog.window.winfo_exists())
        self.assertEqual(controller.session.sections[0], SectionMarker(970, "Vers"))

    def test_section_without_chord_is_edited_and_removed_from_the_list(self):
        window, controller = self.window()
        controller.place_section(BAR + 480, "Zwischenteil")
        controller.set_section(0, "Intro")
        dialog = self.open_dialog(window, 0)
        rows = dialog.section_list.get(0, tk.END)
        self.assertEqual(len(rows), 2)
        self.assertIn("2:2", rows[1])
        self.assertIn("Zwischenteil", rows[1])
        dialog.section_list.focus_force()
        self.root.update()
        dialog.section_list.event_generate("<Down>")
        self.root.update()
        self.assertEqual(
            (dialog.name_field.get(), dialog.position_field.get()), ("Zwischenteil", "2:2"))
        self.enter(dialog.name_field, "Bridge")
        dialog.apply_button.invoke()
        self.root.update()
        self.assertEqual(
            controller.session.sections, (SectionMarker(0, "Intro"), SectionMarker(BAR + 480, "Bridge")))

        dialog = self.open_dialog(window, 3)
        self.assertEqual(dialog.name_field.get(), "")
        self.assertEqual(dialog.section_list.curselection(), ())
        dialog.section_list.selection_set(1)
        dialog.section_list.event_generate("<<ListboxSelect>>")
        self.root.update()
        dialog.remove_button.invoke()
        self.root.update()
        self.assertEqual(controller.session.sections, (SectionMarker(0, "Intro"),))

    def test_desktop_export_writes_markers_in_both_formats(self):
        window, controller = self.window()
        for index, name in enumerate(("Intro", "Vers", "Refrain", "Freier Teil äöü")):
            controller.set_section(index, name)
        controller.place_section(BAR + 960, "Bridge")
        expected = [(0, "Intro"), (BAR, "Vers"), (BAR + 960, "Bridge"), (2 * BAR, "Refrain"),
                    (3 * BAR, "Freier Teil äöü")]
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder, "song.stepsproj")
            controller.save(project)
            controller.load(project)
            window._refresh_all()
            for smf_format in (0, 1):
                with self.subTest(smf_format=smf_format):
                    target = Path(folder, f"song{smf_format}.mid")
                    dialog = window._on_export_midi()
                    dialog._format_var.set(str(smf_format))
                    with patch("app.ui.main_window.filedialog.asksaveasfilename", return_value=str(target)), \
                            patch("app.ui.main_window.messagebox"):
                        dialog._export_button.invoke()
                    raw = target.read_bytes()
                    self.assertEqual(int.from_bytes(raw[8:10], "big"), smf_format)
                    self.assertEqual(markers(target), [expected] + [[]] * (0 if smf_format == 0 else 2))

    def test_escape_discards_the_input(self):
        window, controller = self.window("en")
        self.select(window, 0)
        window.chord_menu.invoke(SECTION_ENTRY)
        dialog = window._section_dialog
        dialog.name_field.insert(0, "Verse")
        dialog.name_field.focus_force()
        dialog.name_field.event_generate("<Escape>")
        self.root.update()
        self.assertFalse(dialog.window.winfo_exists())
        self.assertFalse(controller.session.can_undo)

    def test_language_switch_keeps_project_section_names(self):
        window, controller = self.window()
        controller.set_section(0, "Vers")
        self.select(window, 0)
        window.i18n.set_preference("en", persist=False)
        window._localize_widgets()
        self.assertEqual(window.chord_menu.entrycget(SECTION_ENTRY, "label"), "Name song section")
        self.assertIn("Vers", window.chord_listbox.get(0))

    def test_roll_labels_sections_without_overlap(self):
        roll = PianoRoll(self.root, default_theme.colors, default_theme.font_spec(10))
        roll.place(x=0, y=0, width=420, height=160)
        self.root.geometry("440x180")
        self.root.update()

        def draw(sections):
            roll.draw(
                ((0, BAR), (BAR, BAR)), ((60, 64, 67), (62, 65, 69)), (60, 69),
                TickViewport(0, 2 * BAR), 0, sections=sections,
            )
            return [roll.itemcget(item, "text") for item in roll.find_withtag("section-label")]

        self.assertEqual(draw(()), [])
        self.assertEqual(draw(((0, "Vers"), (BAR, "Solo"))), ["Vers", "Solo"])
        self.assertEqual(draw(((9 * BAR, "Später"),)), [])
        labels = draw(((0, "Ein sehr langer Abschnittsname " * 4), (BAR, "Solo " * 40)))
        self.assertEqual(len(labels), 2)
        first, second = (roll.bbox(item) for item in roll.find_withtag("section-label"))
        self.assertLessEqual(first[2], second[0])
        self.assertLessEqual(second[2], roll.bbox(roll.find_withtag("tempo-label")[0])[0])

    def test_timeline_roll_shows_project_sections(self):
        window, controller = self.window()
        controller.set_section(1, "Solo")
        with patch.object(window.timeline_roll, "draw") as draw:
            window._refresh_timeline_roll()
        self.assertEqual(draw.call_args.kwargs["sections"], ((BAR, "Solo"),))

    def test_export_preview_names_the_marker_count(self):
        window, controller = self.window()
        for count, expected in ((0, None), (1, "MIDI-Marker für Songabschnitte: 1")):
            with self.subTest(count=count):
                if count:
                    controller.set_section(0, "Vers")
                dialog = MidiExportOptionsDialog(
                    self.root, window.i18n, window.theme, lambda _options: False, {},
                    controller.midi_export_preview,
                )
                text = dialog._preview_label.cget("text")
                dialog._close()
                if expected:
                    self.assertIn(expected, text)
                else:
                    self.assertNotIn("Marker", text)


if __name__ == "__main__":
    unittest.main()
