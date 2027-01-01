"""Regression checks for the normal STEPS desktop flow and pinned packages."""
from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

from app.main import main
from app.ui.custom_widgets import RoundedButton
from app.ui.ecosystem import StartPage, show_action_picker, show_component_gallery
from glide_bento.marketing import PortfolioView, ProductAboutView
from glide_shell.app_host import AppHost
from glide_shell.controls import SearchField, ShellButton
from glide_shell.software_catalog import load_ecosystem
from src.steps.progression.guided import chord_choices
from src.steps.progression.session import ProgressionSession

ROOT = Path(__file__).resolve().parents[1]


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class EmptyProjectRegression(unittest.TestCase):
    def test_insert_first_chord_at_tick_zero(self):
        for position in (None, 0, -1, 4):
            with self.subTest(position=position):
                session = ProgressionSession(initial_chords=[])
                session.add_chord("Cmaj7", position)
                self.assertEqual(session.chords, ["Cmaj7"])
                self.assertEqual(session.state.chord_event_timings, [(0, session.state.chord_duration_ticks)])
                session.undo()
                self.assertEqual(session.chords, [])
                self.assertEqual(session.state.chord_event_timings, [])

    def test_guided_palettes_use_theory_and_project_notation(self):
        main = chord_choices("C", False, "triad", "main", "INT")
        self.assertEqual([chord.symbol for chord in main], ["C", "Dm", "Em", "F", "G", "Am", "Bdim"])
        applied = chord_choices("C", False, "triad", "secondary_dominants", "DE")
        self.assertIn(("H7", "Em"), [(chord.symbol, chord.target) for chord in applied])
        borrowed = chord_choices("C", False, "triad", "modal_interchange", "INT")
        self.assertTrue({"Eb", "Ab", "Fm"}.issubset({chord.symbol for chord in borrowed}))
        dark = chord_choices("A", True, "seventh", "harmonic_minor", "INT")
        self.assertIn("E7", [chord.symbol for chord in dark])
        diminished = chord_choices("C", False, "seventh", "secondary_diminished", "INT")
        self.assertIn(("F#dim7", "G7"), [(chord.symbol, chord.target) for chord in diminished])
        neapolitan, = chord_choices("A", True, "triad", "neapolitan", "INT")
        self.assertEqual((neapolitan.symbol, neapolitan.target), ("Bb/D", "E"))


class GlideEcosystemDesktop(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, {"STEPS_DATA_DIR": directory}))

    def open(self, *arguments):
        if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
            if os.environ.get("STEPS_REQUIRE_DESKTOP_TK") == "1":
                self.fail("A desktop Tk display is required for this UI smoke test")
            self.skipTest("Linux runs without a display use the headless CLI; UI coverage runs under Xvfb")

        run = AppHost.run
        create_root = AppHost.create_root
        hosts = []

        def start(host, factory):
            hosts.append(host)
            self.addCleanup(host.shutdown)
            return run(host, factory, mainloop=False)

        def start_root(host):
            try:
                return create_root(host)
            except tk.TclError as error:
                if os.environ.get("STEPS_REQUIRE_DESKTOP_TK") == "1":
                    self.fail(f"Tk is required: {error}")
                self.skipTest(f"No Tk graphics display: {error}")

        with patch.object(AppHost, "run", start), patch.object(AppHost, "create_root", start_root):
            self.assertEqual(main(list(arguments)), 0)
        return hosts[0]

    def test_editor_clears_last_chord_inspection_and_localizes_the_empty_roll(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        window.workspace_host.nav_buttons["workspace"].invoke()
        self.assertEqual(window.chord_entry.get(), "")
        window.chord_entry.insert(0, "Cmaj7")
        window.chord_entry.focus_force()
        root.update()
        self.assertIs(root.focus_get(), window.chord_entry)
        window.chord_entry.event_generate("<Return>")
        root.update()
        self.assertTrue(window.chord_entry.selection_present())
        self.assertIn("Cmaj7", window.editor_preview_title.cget("text"))
        window._on_remove_chord()
        root.update()
        controller = window.controller
        data = controller.session.state
        revision = controller.revision
        self.assertEqual(controller.session.chords, [])
        self.assertIsNone(window.keyboard_dock.workbench.selected_index)
        for language in ("de", "en"):
            window._on_language_change(language)
            root.update()
            self.assertEqual(window.editor_preview_title.cget("text"), "")
            self.assertIn(window.i18n.translate("timeline.empty"), [
                window.timeline_roll.itemcget(item, "text")
                for item in window.timeline_roll.find_all()
                if window.timeline_roll.type(item) == "text"
            ])
            self.assertEqual(controller.session.state, data)
            self.assertEqual(controller.revision, revision)
            with patch("app.ui.main_window.messagebox.showinfo") as info, patch(
                "app.ui.main_window.MidiExportOptionsDialog",
            ) as export_dialog:
                window.export_btn.invoke()
            export_dialog.assert_not_called()
            self.assertEqual(info.call_args.args[1], window.i18n.translate("midi.export.empty"))
        window._on_undo()
        self.assertEqual(controller.session.chords, ["Cmaj7"])
        self.assertIn("Cmaj7", window.editor_preview_title.cget("text"))
        self.assertEqual(window.keyboard_dock.workbench.selected_index, 0)

    def test_chord_input_feedback_uses_active_language_and_preserves_notation(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        window.workspace_host.nav_buttons["workspace"].invoke()
        window.chord_entry.insert(0, "B")
        window._on_add_chord()
        window.chord_entry.delete(0, tk.END)
        window.chord_entry.insert(0, "Bb")
        window._on_add_chord()
        controller = window.controller
        midi_dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        before = controller.export_midi(midi_dir / "reference.mid").read_bytes()
        for notation, symbols in (("INT", ["B", "Bb"]), ("DE", ["H", "B"])):
            controller.set_notation_convention(notation)
            for language in ("de", "en"):
                with self.subTest(notation=notation, language=language):
                    revision = controller.revision
                    project = controller.session.state
                    window._on_language_change(language)
                    root.update()
                    self.assertEqual(controller.session.chords, symbols)
                    self.assertTrue(window.editor_preview_title.cget("text").startswith(symbols[1] + " "))
                    for draft, key in (("", "chord.input.required"), ("Cmaj7Cmaj7", "chord.invalid")):
                        window.chord_entry.delete(0, tk.END)
                        window.chord_entry.insert(0, draft)
                        with patch("app.ui.main_window.messagebox.showerror") as error:
                            window._on_add_chord()
                        error.assert_not_called()
                        self.assertEqual(window.editor_hint.cget("text"), window.i18n.translate(key))
                        self.assertEqual(window.chord_entry.get(), draft)
                    self.assertEqual(controller.revision, revision)
                    self.assertEqual(controller.session.state, project)
                    actual = controller.export_midi(midi_dir / f"{notation}-{language}.mid").read_bytes()
                    self.assertEqual(actual, before)

    def test_guided_catalogue_filters_and_only_commits_on_add(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        window.workspace_host.show("guided")
        root.update()
        guide = window.workspace_host.view("guided")
        session = window.controller.session
        catalog = guide._open_chord_catalog()
        root.update()
        try:
            family, chords = (node for node in descendants(catalog.window) if isinstance(node, ttk.Combobox))
            self.assertEqual(len(chords["values"]), 31)
            family.set("Seventh chords")
            family.event_generate("<<ComboboxSelected>>")
            root.update()
            self.assertIn("Cmaj7", chords["values"])
            self.assertNotIn("Csus4", chords["values"])
            chords.set("Cmaj7")
            chords.event_generate("<<ComboboxSelected>>")
            root.update()
            self.assertFalse(session.is_dirty)
            self.assertFalse(session.can_undo)
            add = next(node for node in descendants(catalog.window)
                       if isinstance(node, RoundedButton) and node["text"] == window.i18n.translate("guided.add"))
            add.invoke()
            root.update()
            self.assertEqual(session.chords, ["Cmaj7"])
            window._on_undo()
            self.assertEqual(session.chords, [])
        finally:
            if catalog.window.winfo_exists():
                catalog._close()

    def test_exact_reviewed_link_uses_existing_library_without_editing_project(self):
        host = self.open("--language", "de")
        window, root = host.controller, host.root
        window.workspace_host.show("guided")
        root.update()
        guide = window.workspace_host.view("guided")
        for symbol in ("C", "G", "Am", "F"):
            window.controller.add_chord(symbol)
        root.update()
        self.assertTrue(guide.reviewed_row.winfo_ismapped())
        dialog = guide._open_reviewed_examples()
        root.update()
        try:
            self.assertEqual([x.progression.prog_id for x in dialog._examples], ["PROG-001"])
            self.assertEqual(window.controller.session.chords, ["C", "G", "Am", "F"])
        finally:
            dialog._close()
        window.controller.move_chord(0, 1)
        root.update()
        self.assertFalse(guide.reviewed_row.winfo_ismapped())
        window.controller.undo()
        root.update()
        self.assertTrue(guide.reviewed_row.winfo_ismapped())
        guide.key_value.set("D")
        guide._change_context(None)
        root.update()
        self.assertFalse(guide.reviewed_row.winfo_ismapped())

    def test_workspace_preview_priority_and_keyboard_release(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        dock = window.keyboard_dock
        workspaces = window.workspace_host
        workspaces.show("workspace")
        for chord in ("C", "F"):
            window.controller.add_chord(chord)
        window._refresh_all(selected_index=1)
        workspaces.show("guided")
        root.update()
        guide = workspaces.view("guided")
        self.assertEqual(dock.preview_symbol, guide.preview_symbol)
        dock.keyboard.focus_force()
        root.update()
        dock.keyboard.event_generate("<KeyPress-y>")
        dock.keyboard.event_generate("<KeyPress-z>")
        self.assertEqual(dock.held, {"y": 68, "z": 68})
        dock.keyboard.event_generate("<KeyRelease-y>")
        self.assertEqual(dock.held, {"z": 68})
        dock.keyboard.event_generate("<KeyPress-a>", state=0x40)
        self.assertNotIn("a", dock.held)
        workspaces.show("workspace")
        root.update()
        self.assertEqual(dock.held, {})
        self.assertIsNone(dock.preview_symbol)
        self.assertEqual(window._selected_chord_index(), 1)
        self.assertIs(root.focus_get(), window.chord_listbox)
        self.assertIs(window.keyboard_dock, dock)

    def test_modal_text_focus_and_new_project_clear_temporary_input(self):
        host = self.open("--language", "de")
        window, root = host.controller, host.root
        window.workspace_host.show("guided")
        root.update()
        guide = window.workspace_host.view("guided")
        dock = window.keyboard_dock
        dock.keyboard.focus_force()
        root.update()
        dock.keyboard.event_generate("<KeyPress-a>")
        self.assertEqual(dock.held, {"a": 60})
        catalog = guide._open_chord_catalog()
        root.update()
        try:
            self.assertEqual(dock.held, {})
            dock.keyboard.event_generate("<KeyPress-a>")
            self.assertEqual(dock.held, {})
        finally:
            catalog._close()
        window.controller.add_chord("C")
        entry = ttk.Entry(root)
        entry.pack()
        entry.focus_force()
        root.update()
        with patch.object(window, "_on_undo") as undo:
            event = tk.Event()
            event.widget = entry
            self.assertIsNone(window._on_undo_shortcut(event))
            undo.assert_not_called()
        self.assertEqual(dock.held, {})
        guide.key_value.set("D")
        guide._change_context(None)
        with patch.object(window, "_confirm_unsaved_changes", return_value=True):
            self.assertTrue(window._on_new_project())
        self.assertEqual(guide.tonic, "C")
        self.assertEqual(window.controller.session.chords, [])

    def test_project_change_from_settings_releases_previous_musical_preview(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        controller = window.controller
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        original, other = directory / "original.stepsproj", directory / "other.stepsproj"
        ProgressionSession(["Cmaj7", "Am7"]).save_to_file(original)
        ProgressionSession(["G", "D"], key_root="G").save_to_file(other)

        def open_project(path):
            with patch("app.ui.main_window.filedialog.askopenfilename", return_value=str(path)):
                self.assertTrue(window._on_open_project())

        open_project(original)
        window.workspace_host.nav_buttons["guided"].invoke()
        root.update()
        guide = window.workspace_host.view("guided")
        guide._select_roll_event(1)
        guide.key_value.set("D")
        guide._change_context(None)
        guide._open_harmony()
        controller.set_preview_chord("Dm7")
        self.assertEqual(controller.musical_preview.tonic, "D")
        self.assertEqual(window.keyboard_dock.preview_symbol, "Dm7")
        window.open_settings("appearance")
        self.assertEqual(window.keyboard_dock.preview_symbol, "Dm7")
        revision = controller.revision

        open_project(other)
        self.assertEqual(controller.revision, revision + 1)
        self.assertEqual(controller.session.chords, ["G", "D"])
        self.assertEqual(controller.musical_preview.tonic, "G")
        # A mounted Map initializes the first degree for the new project's key.
        self.assertEqual(controller.musical_preview.selected_symbol, "Gmaj7")
        self.assertIsNone(window.keyboard_dock.preview_symbol)
        self.assertEqual(guide.tonic, "G")
        self.assertEqual(window._selected_chord_index(), 0)
        self.assertFalse(controller.session.can_undo)

        self.assertTrue(window._on_new_project())
        self.assertIsNone(window._selected_chord_index())
        open_project(original)
        window.workspace_host.nav_buttons["guided"].invoke()
        root.update()
        self.assertIn("(1/2): Cmaj7", guide.roll_status.cget("text"))
        self.assertEqual(controller.session.chords, ["Cmaj7", "Am7"])
        self.assertFalse(controller.session.can_undo)

    def test_guided_piano_roll_inspects_chords_by_click_and_keyboard_without_mutation(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        window.workspace_host.nav_buttons["guided"].invoke()
        root.update()
        guide = window.workspace_host.view("guided")
        self.assertEqual(guide.roll_status.cget("text"), window.i18n.translate("guided.roll_hint"))
        self.assertGreaterEqual(int(float(guide.roll.cget("highlightthickness"))), 2)
        self.assertEqual(guide.roll.cget("highlightcolor"), window.theme.colors.border_focus)

        for symbol in ("Cmaj7", "Am7", "Dm7", "G7"):
            guide._append(symbol)
        root.update()
        revision = window.controller.revision
        self.assertEqual(guide._selected_event, 3)
        self.assertIn("(4/4): G7", guide.roll_status.cget("text"))

        guide.roll.focus_force()
        guide.roll.event_generate("<Left>")
        root.update()
        self.assertEqual(guide._selected_event, 2)
        self.assertEqual(window.keyboard_dock.preview_symbol, "Dm7")
        self.assertIn("(3/4): Dm7", guide.roll_status.cget("text"))

        guide.roll.event_generate("<Home>")
        root.update()
        self.assertEqual(guide._selected_event, 0)
        self.assertEqual(window.keyboard_dock.preview_symbol, "Cmaj7")
        self.assertIn("(1/4): Cmaj7", guide.roll_status.cget("text"))

        guide.roll.event_generate("<End>")
        root.update()
        self.assertEqual(guide._selected_event, 3)

        # Simulate clicking the second chord (Am7) in the Piano Roll
        coords = [guide.roll.coords(item) for item in guide.roll.find_withtag("event:1")]
        self.assertTrue(coords)
        cx = int((coords[0][0] + coords[0][2]) / 2)
        cy = int((coords[0][1] + coords[0][3]) / 2)
        guide.roll.event_generate("<Button-1>", x=cx, y=cy)
        root.update()
        self.assertEqual(guide._selected_event, 1)
        self.assertEqual(window.keyboard_dock.preview_symbol, "Am7")
        self.assertEqual(window.controller.revision, revision)
        self.assertEqual(window.controller.session.chords, ["Cmaj7", "Am7", "Dm7", "G7"])

        # Switch to German + DE notation and verify H/B and localized status
        window.controller.set_notation_convention("DE")
        window._on_language_change("de")
        root.update()
        guide.roll.focus_force()
        guide.roll.event_generate("<Home>")
        root.update()
        self.assertIn("(1/4): Cmaj7", guide.roll_status.cget("text"))
        self.assertIn("H", guide.roll_status.cget("text"))

        # Opening Detailed Editor preserves the inspected chord selection
        guide._select_roll_event(1)
        guide._open_detailed_editor()
        root.update()
        self.assertEqual(window.workspace_host.current, "workspace")
        self.assertEqual(window.chord_listbox.curselection(), (1,))

    def test_chord_inspection_follows_selection_between_composition_and_editor(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        workspaces = window.workspace_host
        workspaces.nav_buttons["guided"].invoke()
        root.update()
        guide = workspaces.view("guided")
        for symbol in ("Cmaj7", "Am7", "Dm7", "G7"):
            guide._append(symbol)
        root.update()
        session = window.controller.session
        revision = window.controller.revision
        midi_dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        before = window.controller.export_midi(midi_dir / "before.mid").read_bytes()

        guide.roll.focus_force()
        guide.roll.event_generate("<Left>")
        root.update()
        workspaces.nav_buttons["workspace"].invoke()
        root.update()
        self.assertEqual(window.chord_listbox.curselection(), (2,))
        self.assertEqual(window.keyboard_dock.workbench.selected_index, 2)

        window.timeline_roll.focus_force()
        root.update()
        self.assertIs(root.focus_get(), window.timeline_roll)
        self.assertEqual(window.timeline_roll.cget("highlightcolor"), window.theme.colors.border_focus)
        window.timeline_roll.event_generate("<Left>")
        root.update()
        self.assertEqual(window.chord_listbox.curselection(), (1,))
        selected_note = window.timeline_roll.find_withtag("event:1")[0]
        self.assertEqual(float(window.timeline_roll.itemcget(selected_note, "width")), 2.0)
        workspaces.nav_buttons["harmony"].invoke()
        workspaces.nav_buttons["guided"].invoke()
        root.update()
        self.assertIn("(2/4): Am7", guide.roll_status.cget("text"))
        self.assertEqual(window.keyboard_dock.preview_symbol, "Am7")
        self.assertEqual(window.controller.revision, revision)
        self.assertEqual(session.chords, ["Cmaj7", "Am7", "Dm7", "G7"])
        after = window.controller.export_midi(midi_dir / "after.mid").read_bytes()
        self.assertEqual(after, before)

        workspaces.nav_buttons["workspace"].invoke()
        window.chord_entry.delete(0, tk.END)
        window.chord_entry.insert(0, "Am7/C")
        window._on_update_chord()
        window._on_move_chord(1)
        self.assertEqual((window._selected_chord_index(), session.chords[2]), (2, "Am7/C"))
        for action, expected in ((window._on_undo, "Dm7"), (window._on_redo, "Am7/C")):
            action()
            workspaces.nav_buttons["guided"].invoke()
            root.update()
            self.assertIn(f"(3/4): {expected}", guide.roll_status.cget("text"))
            self.assertEqual(window.keyboard_dock.preview_symbol, expected)
            workspaces.nav_buttons["workspace"].invoke()

    def test_guided_key_preview_transfers_to_map_without_changing_the_project(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        controller = window.controller
        session = controller.session
        controller.add_chord("Cmaj7")
        window.workspace_host.nav_buttons["guided"].invoke()
        root.update()
        guide = window.workspace_host.view("guided")
        state = session.state
        revision = controller.revision
        guide.key_picker.set("A")
        guide.mode_picker.current(1)
        guide.mode_picker.event_generate("<<ComboboxSelected>>")
        self.assertIn("Project key: C Major", guide.context_note.cget("text"))
        self.assertIn("Palette preview: A Minor", guide.context_note.cget("text"))
        action = next(
            widget for widget in descendants(guide) if isinstance(widget, ShellButton)
            and widget.text == window.i18n.translate("guided.explore_in_map")
        )
        action.invoke()
        root.update()
        harmony = window.workspace_host.view("harmony")
        self.assertEqual(window.workspace_host.current, "harmony")
        self.assertEqual(harmony.project_context_label.cget("text"), "C Major")
        self.assertEqual((harmony.tonic_var.get(), harmony.mode_var.get()), ("A", "aeolian"))
        harmony._set_mode_label(window.i18n.translate("harmony.mode.dorian"), {
            "dorian": window.i18n.translate("harmony.mode.dorian"),
        })
        self.assertEqual(controller.musical_preview.mode, "dorian")
        window.workspace_host.nav_buttons["workspace"].invoke()
        window.workspace_host.nav_buttons["guided"].invoke()
        self.assertEqual((guide.tonic, guide.minor), ("A", True))
        self.assertEqual(session.state, state)
        self.assertEqual(controller.revision, revision)

        guide.apply_key.invoke()
        self.assertEqual((session.key_root, session.is_minor), ("A", True))
        self.assertEqual(controller.revision, revision + 1)
        window._on_undo()
        self.assertEqual(session.state, state)
        self.assertTrue(session.can_redo)
        window._on_redo()
        self.assertEqual((session.key_root, session.is_minor), ("A", True))
        window._on_transpose(2)
        self.assertEqual(session.chords, ["Dmaj7"])

        controller.set_notation_convention("DE")
        window._on_language_change("de")
        guide.key_picker.set("H")
        guide.key_picker.event_generate("<<ComboboxSelected>>")
        guide._open_harmony()
        self.assertEqual(harmony.tonic_var.get(), "H")
        self.assertIn("H", harmony.tonic_picker.cget("values"))
        self.assertIn("Vorschau", window.i18n.translate("harmony.preview_tonic"))
        self.assertEqual(session.convention, "DE")

    def test_guided_suggestion_preview_updates_diagram_and_dock_without_mutation(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        window.workspace_host.nav_buttons["guided"].invoke()
        root.update()
        guide = window.workspace_host.view("guided")
        guide._append("Cmaj7")
        root.update()
        revision = window.controller.revision
        state = window.controller.session.state
        preview_buttons = [
            widget for widget in descendants(guide.suggestion_row)
            if isinstance(widget, ShellButton) and widget.text == window.i18n.translate("guided.preview_suggestion")
        ]
        add_buttons = [
            widget for widget in descendants(guide.suggestion_row)
            if isinstance(widget, ShellButton) and widget.text.startswith("+ ")
        ]
        self.assertTrue(preview_buttons)
        self.assertEqual(len(preview_buttons), len(add_buttons))

        expected_symbol = add_buttons[0].text.removeprefix("+ ")
        preview_buttons[0].invoke()
        root.update()
        self.assertEqual(window.controller.session.chords, ["Cmaj7"])
        self.assertEqual(window.controller.revision, revision)
        self.assertTrue(guide.chord_label.cget("text").startswith(f"{expected_symbol}  ·"))
        self.assertEqual(window.keyboard_dock.preview_symbol, expected_symbol)
        self.assertEqual(window.controller.session.state, state)
        self.assertIn(f"Preview: {expected_symbol}", guide.suggestion_detail.cget("text"))
        self.assertIn("Shared chord tones (any octave): C", guide.suggestion_detail.cget("text"))
        self.assertIn("Calculated relationship", guide.suggestion_detail.cget("text"))
        window.workspace_host.nav_buttons["workspace"].invoke()
        window.workspace_host.nav_buttons["harmony"].invoke()
        window.workspace_host.nav_buttons["guided"].invoke()
        root.update()
        self.assertEqual(window.keyboard_dock.preview_symbol, expected_symbol)
        self.assertEqual(guide.suggestion_detail.winfo_manager(), "pack")
        self.assertIn(f"Preview: {expected_symbol}", guide.suggestion_detail.cget("text"))
        self.assertEqual(window.controller.revision, revision)
        preview_buttons[-1].invoke()
        self.assertIn("No shared chord tones.", guide.suggestion_detail.cget("text"))
        self.assertIn("Independent musical review pending.", guide.suggestion_detail.cget("text"))
        self.assertEqual(window.controller.session.state, state)
        self.assertIn("After Cmaj7 in the project key C Major", [
            node.cget("text") for node in guide.suggestion_row.winfo_children() if isinstance(node, tk.Label)
        ])

        alternative = add_buttons[-1].text.removeprefix("+ ")
        window.open_settings("appearance")
        window._on_language_change("de")
        window.set_theme_preference("light")
        window.close_settings()
        root.update()
        self.assertIn(window.i18n.translate("guided.suggestion_preview_detail", chord=alternative),
                      guide.suggestion_detail.cget("text"))
        self.assertEqual(window.keyboard_dock.preview_symbol, alternative)
        self.assertEqual(window.controller.revision, revision)
        add = next(widget for widget in descendants(guide.suggestion_row)
                   if isinstance(widget, ShellButton) and widget.text == f"+ {expected_symbol}")
        add.invoke()
        root.update()
        self.assertEqual(window.controller.session.chords, ["Cmaj7", expected_symbol])
        self.assertEqual(guide._selected_event, 1)

    def test_guided_tempo_draft_survives_composition_until_applied_or_project_replaced(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        workspace = window.workspace_host
        session = window.controller.session
        workspace.nav_buttons["guided"].invoke()
        root.update()
        guide = workspace.view("guided")
        original_bpm = session.bpm
        guide.tempo.delete(0, tk.END)
        guide.tempo.insert(0, "108,5")
        guide.add.invoke()
        self.assertEqual(len(session.chords), 1)
        self.assertEqual(session.bpm, original_bpm)
        self.assertEqual(guide.tempo.get(), "108,5")

        revision = window.controller.revision
        preview = next(
            widget for widget in descendants(guide.suggestion_row)
            if isinstance(widget, ShellButton)
            and widget.text == window.i18n.translate("guided.preview_suggestion")
        )
        preview.invoke()
        self.assertEqual(window.controller.revision, revision)
        self.assertEqual(guide.tempo.get(), "108,5")
        guide.roll.focus_force()
        guide.roll.event_generate("<Home>")
        root.update()
        self.assertEqual(window.keyboard_dock.preview_symbol, session.chords[0])
        self.assertEqual(window.controller.revision, revision)
        self.assertEqual(guide.tempo.get(), "108,5")

        workspace.nav_buttons["home"].invoke()
        workspace.nav_buttons["guided"].invoke()
        window._on_language_change("de")
        window.set_theme_preference("light")
        root.update()
        self.assertEqual(guide.tempo.get(), "108,5")
        self.assertEqual(session.bpm, original_bpm)

        guide._apply_tempo()
        self.assertEqual(guide.tempo.get(), "108.5")
        self.assertEqual(session.bpm, 108.5)
        window._on_undo()
        self.assertEqual(guide.tempo.get(), f"{original_bpm:g}")
        self.assertEqual(len(session.chords), 1)

        guide.tempo.delete(0, tk.END)
        guide.tempo.insert(0, "bad")
        guide._apply_tempo()
        self.assertEqual(guide.tempo.get(), "bad")
        self.assertEqual(session.bpm, original_bpm)
        with patch.object(window, "_confirm_unsaved_changes", return_value=True):
            self.assertTrue(window._on_new_project())
        self.assertEqual(guide.tempo.get(), f"{session.bpm:g}")

    def test_guided_tempo_error_and_unchanged_apply_keep_their_context(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        workspace = window.workspace_host
        session = window.controller.session
        workspace.nav_buttons["guided"].invoke()
        root.update()
        guide = workspace.view("guided")
        guide.key_value.set("D")
        guide.mode_picker.current(1)
        guide._change_context(None)
        guide._open_harmony()
        root.update()
        workspace.nav_buttons["guided"].invoke()
        root.update()
        revision = window.controller.revision
        guide._apply_tempo()
        root.update()
        self.assertEqual(window.controller.revision, revision)
        self.assertFalse(session.can_undo)
        self.assertEqual(window.controller.musical_preview.tonic, "D")
        self.assertEqual((guide.tonic, guide.minor), ("D", True))

        for invalid in ("bad", "nan", "inf", "19,9", "400.1"):
            with self.subTest(invalid=invalid):
                guide.tempo.delete(0, tk.END)
                guide.tempo.insert(0, invalid)
                guide._apply_tempo()
                root.update()
                self.assertTrue(guide.tempo_error.winfo_ismapped())
                self.assertEqual(window.controller.revision, revision)
        workspace.nav_buttons["workspace"].invoke()
        window.open_settings("appearance")
        window._on_language_change("de")
        window.set_theme_preference("light")
        workspace.nav_buttons["guided"].invoke()
        root.update()
        self.assertEqual(guide.tempo.get(), "400.1")
        self.assertEqual(window.controller.revision, revision)
        self.assertTrue(guide.tempo_error.winfo_ismapped())
        self.assertEqual(guide.tempo_error.cget("text"), window.i18n.translate("guided.tempo_error"))
        guide.tempo.delete(0, tk.END)
        guide.tempo.insert(0, "96")
        guide._apply_tempo()
        root.update()
        self.assertFalse(guide.tempo_error.winfo_ismapped())
        self.assertEqual(session.bpm, 96)
        window._on_undo()
        root.update()
        self.assertFalse(guide.tempo_error.winfo_ismapped())
        self.assertEqual(guide.tempo.get(), f"{session.bpm:g}")

    def test_map_dialog_nested_catalog_returns_modality_and_records_one_history_step(self):
        host = self.open("--language", "de")
        window, root = host.controller, host.root
        controller = window.controller
        controller.add_chord("Dm7")
        window._refresh_all(selected_index=0)
        root.update()
        modal = window._on_open_harmonic_map()
        root.update()
        try:
            self.assertEqual(root.grab_current(), modal.window)
            catalogue = modal._open_chord_types()
            root.update()
            self.assertEqual(root.grab_current(), catalogue.window)
            family, picker = (node for node in descendants(catalogue.window) if isinstance(node, ttk.Combobox))
            picker.set("Cmaj9")
            picker.event_generate("<<ComboboxSelected>>")
            family.current(2)
            family.event_generate("<<ComboboxSelected>>")
            root.update()
            self.assertIn(picker.get(), picker["values"])
            picker.focus_force()
            root.update()
            self.assertIs(root.focus_get(), picker)
            picker.event_generate("<Escape>")
            root.update()
            self.assertFalse(catalogue.window.winfo_exists())
            self.assertTrue(modal.window.winfo_exists())
            self.assertEqual(root.grab_current(), modal.window)
            self.assertEqual(controller.session.chords, ["Dm7"])
            undo_before = controller.session.can_undo

            catalogue = modal._open_chord_types()
            root.update()
            _, picker = (node for node in descendants(catalogue.window) if isinstance(node, ttk.Combobox))
            picker.set("Cadd9")
            picker.event_generate("<<ComboboxSelected>>")
            apply = next(node for node in descendants(catalogue.window)
                         if isinstance(node, RoundedButton) and node["text"] == window.i18n.translate("harmony.apply"))
            apply.invoke()
            root.update()
            self.assertFalse(catalogue.window.winfo_exists())
            self.assertEqual(root.grab_current(), modal.window)
            self.assertEqual(controller.session.chords, ["Dm7", "Cadd9"])
            self.assertEqual(window._selected_chord_index(), 1)
            self.assertTrue(undo_before)
            window._on_undo()
            self.assertEqual(controller.session.chords, ["Dm7"])
            window._on_redo()
            self.assertEqual(controller.session.chords, ["Dm7", "Cadd9"])
        finally:
            if modal.window.winfo_exists():
                modal._close()
        root.update()
        self.assertIsNone(root.grab_current())

    def test_guided_actions_fit_compact_and_wide_workspaces(self):
        host = self.open("--language", "de")
        window, root = host.controller, host.root
        window.workspace_host.show("guided")
        window._on_scale_change("large")
        window.toggle_compact_mode()
        guide = window.workspace_host.view("guided")
        keys = (
            "guided.set_project_key", "context.apply", "guided.add",
            "guided.add_target", "chord.types", "guided.explore_in_map", "midi.export",
        )
        for language, theme, geometry in (("de", "dark", "480x560"), ("en", "light", "1280x800")):
            with self.subTest(language=language, theme=theme, geometry=geometry):
                window._on_language_change(language)
                window.set_theme_preference(theme)
                root.geometry(geometry)
                root.update()
                buttons = {node.text: node for node in descendants(guide) if isinstance(node, ShellButton)}
                for key in keys:
                    button = buttons[window.i18n.translate(key)]
                    self.assertTrue(button.winfo_ismapped(), key)
                    self.assertGreaterEqual(button.winfo_width(), button.winfo_reqwidth(), key)
                    self.assertLessEqual(
                        button.winfo_rootx() + button.winfo_width(),
                        guide.canvas.winfo_rootx() + guide.canvas.winfo_width(),
                        key,
                    )

    def test_guided_composition_scroll_harmony_and_polyphonic_keyboard(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        root.geometry("860x600")
        root.update()
        window.workspace_host.nav_buttons["harmony"].invoke()
        root.update()
        self.assertEqual(window.workspace_host.current, "harmony")
        harmony = window.workspace_host.view("harmony")
        self.assertTrue(harmony.map_canvas.find_all())
        self.assertEqual(harmony.chord_keyboard.model.viewport.low, 60)
        harmony._select_node(2)
        root.update()
        accent = window.theme.colors.border_focus
        root_key = harmony.chord_keyboard.item_ids(62)["rect"]
        self.assertEqual(harmony.chord_keyboard.itemcget(root_key, "fill"), accent)
        tonic_node = harmony.map_canvas.find_withtag("node-1")[0]
        self.assertEqual(harmony.map_canvas.itemcget(tonic_node, "fill"), accent)

        catalogue = harmony._open_chord_types()
        try:
            _, picker = (widget for widget in descendants(catalogue.window) if isinstance(widget, ttk.Combobox))
            self.assertIn("D13", picker["values"])
            self.assertEqual(window.controller.session.chords, [])
        finally:
            catalogue._close()

        modal = window._on_open_harmonic_map()
        try:
            modal_catalogue = modal._open_chord_types()
            try:
                _, picker = (node for node in descendants(modal_catalogue.window) if isinstance(node, ttk.Combobox))
                self.assertEqual(len(picker["values"]), 31)
                self.assertIn("Cadd9", picker["values"])
                self.assertEqual(window.controller.session.chords, [])
            finally:
                modal_catalogue._close()
        finally:
            modal._close()

        window.workspace_host.nav_buttons["workspace"].invoke()
        root.update()
        self.assertTrue(window.editor_hint.winfo_ismapped())
        self.assertFalse(window.prog_frame.winfo_ismapped())
        self.assertFalse(window.context_bar.winfo_ismapped())
        window.editor_options_btn.invoke()
        root.update()
        self.assertTrue(window.tempo_entry.winfo_ismapped())
        window.editor_options_btn.invoke()
        window.chord_entry.insert(0, "Cmaj7")
        window.add_btn.invoke()
        root.update()
        self.assertEqual(window.controller.session.chords, ["Cmaj7"])
        self.assertGreaterEqual(window.timeline_roll.winfo_height(), 150)
        self.assertEqual(window.editor_preview_title["text"], "Cmaj7  ·  C · E · G · B")
        self.assertFalse(window.detail_text.winfo_ismapped())
        window.editor_theory_btn.invoke()
        root.update()
        self.assertTrue(window.detail_text.winfo_ismapped())
        window.undo_btn.invoke()
        root.update()
        self.assertEqual(window.controller.session.chords, [])
        self.assertFalse(window.prog_frame.winfo_ismapped())

        window.workspace_host.nav_buttons["guided"].invoke()
        root.update()
        guide = window.workspace_host.view("guided")
        labels = [widget.cget("text") for widget in descendants(guide) if isinstance(widget, tk.Label)]
        self.assertIn("Key", labels)
        self.assertIn("Highlighted keys are chord tones. Outlines show the scale.", labels)
        before = window.controller.session.state
        self.assertFalse(guide.apply_key.enabled)
        self.assertEqual(guide.context_note.cget("text"), "Project key: C Major")
        guide.key_picker.set("G")
        guide.key_picker.event_generate("<<ComboboxSelected>>")
        root.update()
        self.assertEqual(window.controller.session.state, before)
        self.assertTrue(guide.apply_key.enabled)
        self.assertIn("C Major", guide.context_note.cget("text"))
        self.assertEqual(guide.options.get(0), "G")
        guide._apply_key()
        root.update()
        self.assertEqual(window.controller.session.key_root, "G")
        add_x, add_y = guide.add.winfo_width() // 2, guide.add.winfo_height() // 2
        guide.add.event_generate("<ButtonPress-1>", x=add_x, y=add_y)
        guide.add.event_generate("<ButtonRelease-1>", x=add_x, y=add_y)
        root.update()
        self.assertEqual(window.controller.session.chords, ["G"])
        suggestion_buttons = [widget for widget in descendants(guide.suggestion_row)
                              if isinstance(widget, ShellButton) and widget.text.startswith("+ ")]
        self.assertTrue(suggestion_buttons)
        reasons = [widget.cget("text") for widget in descendants(guide.suggestion_row)
                   if isinstance(widget, tk.Label) and widget.master is not guide.suggestion_row]
        categories = ("In the key", "Dominant preparation", "From the parallel key", "Chromatic colour")
        self.assertEqual(len(reasons), len(suggestion_buttons))
        self.assertTrue(all(reason.startswith(categories) for reason in reasons), reasons)
        suggestion_buttons[0].invoke()
        root.update()
        self.assertEqual(len(window.controller.session.chords), 2)
        self.assertTrue(guide.roll.find_withtag("piano-key"))

        window.workspace_host.nav_buttons["workspace"].invoke()
        root.update()
        window.chord_listbox.selection_clear(0, tk.END)
        window.chord_listbox.selection_set(1)
        window._on_chord_selected(None)
        replacement = next(
            symbol for symbol in ("C", "D", "Em", "Am")
            if symbol != window.controller.session.chords[1]
        )
        window.chord_entry.delete(0, tk.END)
        window.chord_entry.insert(0, replacement)
        window._on_update_chord()
        root.update()
        self.assertEqual(window.controller.session.chords[1], replacement)

        window.workspace_host.nav_buttons["guided"].invoke()
        root.update()
        export_button = next(
            widget for widget in descendants(guide)
            if isinstance(widget, ShellButton) and widget.text == window.i18n.translate("midi.export")
        )
        with patch("app.ui.main_window.MidiExportOptionsDialog") as dialog_class:
            export_button.invoke()
        dialog_class.assert_called_once()
        self.assertEqual(
            dialog_class.call_args.kwargs["preview"],
            window.controller.midi_export_preview,
        )

        guide.tempo.delete(0, tk.END)
        guide.tempo.insert(0, "60")
        guide._apply_tempo()
        root.update()
        self.assertEqual(window.controller.session.bpm, 60)
        self.assertTrue(any(
            "0:04" in guide.roll.itemcget(i, "text")
            for i in guide.roll.find_withtag("time-label")
        ))

        dock = window.keyboard_dock
        dock.keyboard.focus_force()
        dock.keyboard.event_generate("<KeyPress-a>")
        dock.keyboard.event_generate("<KeyPress-d>")
        root.update()
        self.assertEqual(set(dock.held.values()), {60, 64})
        for note in (60, 64):
            key = dock.keyboard.item_ids(note)["rect"]
            self.assertEqual(dock.keyboard.itemcget(key, "fill"), window.theme.colors.border_focus)
        dock.keyboard.event_generate("<KeyRelease-a>")
        self.assertEqual(set(dock.held.values()), {64})

        window.workspace_host.nav_buttons["home"].invoke()
        root.update()
        home = window.workspace_host.view("home")
        self.assertLess(home.canvas.yview()[1], 1)
        home.canvas.event_generate("<MouseWheel>", delta=-120)
        root.update()
        self.assertGreater(home.canvas.yview()[0], 0)
        if home._has_precise_scroll:
            home.canvas.yview_moveto(0)
            home.canvas.event_generate("<TouchpadScroll>", delta=65516)
            root.update()
            self.assertGreater(home.canvas.yview()[0], 0)

    def test_reference_progression_save_reopen_and_midi_export_from_composition(self):
        host = self.open("--language", "en")
        window, root = host.controller, host.root
        session = window.controller.session
        project_dir = Path(self.enterContext(tempfile.TemporaryDirectory()))
        project = project_dir / "reference.stepsproj"
        before_export = project_dir / "before.mid"
        after_export = project_dir / "after.mid"
        chords = ["Cmaj7", "Am7", "Dm7", "G7"]

        self.assertTrue(window._on_new_project())
        window.workspace_host.nav_buttons["guided"].invoke()
        root.update()
        guide = window.workspace_host.view("guided")
        guide.key_picker.set("G")
        guide.key_picker.event_generate("<<ComboboxSelected>>")
        guide.apply_key.invoke()
        self.assertEqual(session.key_root, "G")
        guide.key_picker.set("C")
        guide.key_picker.event_generate("<<ComboboxSelected>>")
        guide.apply_key.invoke()
        self.assertEqual(session.key_root, "C")

        guide.type_picker.current(1)
        guide.type_picker.event_generate("<<ComboboxSelected>>")
        for symbol in chords:
            index = guide.options.get(0, tk.END).index(symbol)
            guide.options.selection_clear(0, tk.END)
            guide.options.selection_set(index)
            guide.options.event_generate("<<ListboxSelect>>")
            guide.add.invoke()
        root.update()
        self.assertEqual(session.chords, chords)
        self.assertTrue(guide.roll.find_withtag("piano-key"))
        self.assertTrue(any(isinstance(widget, ShellButton)
                            for widget in descendants(guide.suggestion_row)))

        window.workspace_host.nav_buttons["workspace"].invoke()
        root.update()
        window.chord_listbox.selection_clear(0, tk.END)
        window.chord_listbox.selection_set(3)
        window.chord_listbox.event_generate("<<ListboxSelect>>")
        window.chord_entry.delete(0, tk.END)
        window.chord_entry.insert(0, "G")
        window._on_update_chord()
        self.assertEqual(session.chords[-1], "G")
        window._on_undo()
        self.assertEqual(session.chords, chords)
        window._on_redo()
        self.assertEqual(session.chords[-1], "G")
        window._on_undo()

        window.workspace_host.nav_buttons["guided"].invoke()
        with patch("app.ui.main_window.filedialog.asksaveasfilename", return_value=str(project)):
            self.assertTrue(window._on_save_project())
        self.assertFalse(session.is_dirty)

        for target, language in ((before_export, "en"), (after_export, "de")):
            with self.subTest(language=language):
                if target == after_export:
                    self.assertTrue(window._on_new_project())
                    with patch("app.ui.main_window.filedialog.askopenfilename", return_value=str(project)):
                        self.assertTrue(window._on_open_project())
                    self.assertEqual(window.controller.session.chords, chords)
                    window._on_language_change(language)
                root.update()
                export_button = next(
                    widget for widget in descendants(guide)
                    if isinstance(widget, ShellButton) and widget.text == window.i18n.translate("midi.export")
                )
                dialog = export_button.invoke()
                root.update()
                self.assertFalse(window.detail_text.winfo_viewable())
                self.assertTrue(dialog._voicing_var.get())
                self.assertTrue(dialog._preview_label.cget("text"))
                with (
                    patch("app.ui.main_window.filedialog.asksaveasfilename", return_value=str(target)),
                    patch("app.ui.main_window.messagebox.showinfo") as success,
                ):
                    dialog._export_button.invoke()
                success.assert_called_once_with(
                    window.i18n.translate("midi.options.title"),
                    window.i18n.translate("midi.export.success", path=target),
                    parent=dialog.window,
                )
                self.assertFalse(dialog.window.winfo_exists())
                self.assertTrue(target.read_bytes().startswith(b"MThd"))

        self.assertEqual(before_export.read_bytes(), after_export.read_bytes())

    def test_long_project_keeps_events_and_midi_through_workspace_cycles_and_reopen(self):
        host = self.open("--workspace", "--language", "en", "--theme", "dark")
        window, root = host.controller, host.root
        controller, workspaces = window.controller, window.workspace_host
        session = controller.session
        directory = Path(self.enterContext(tempfile.TemporaryDirectory()))
        path = directory / "long.stepsproj"
        export = directory / "long.mid"
        chords = ["Cmaj7", "Am7", "Dm7", "G7"] * 6
        for chord in chords:
            controller.add_chord(chord)
        controller.set_context("C", False, 96, (3, 4))
        controller.set_chord_event_timing(0, 0, 2100)
        controller.set_chord_event_timing(12, 12 * 1920 + 120, 721)
        controller.set_chord_event_timing(23, 23 * 1920, 960)
        window._refresh_all(selected_index=12)
        window._on_chord_event_edit("split")
        window._on_move_chord(1)
        edited = session.state
        window._on_undo()
        window._on_redo()
        self.assertEqual(session.state, edited)
        self.assertEqual(session.chords.count("Cmaj7"), 7)
        self.assertEqual(session.get_chord_event_timing(14), (12 * 1920 + 480, 361))

        with patch("app.ui.main_window.filedialog.asksaveasfilename", return_value=str(path)):
            self.assertTrue(window._on_save_project())
        original = json.loads(path.read_text(encoding="utf-8"))
        original["metadata"].pop("modified_at")

        def midi_outputs():
            self.assertIn("ROOTLESS", controller.midi_voicing_failures())
            return {
                (layout, format_): controller.export_midi(
                    export, voicing_type=layout, smf_format=format_,
                ).read_bytes()
                for layout, format_ in (("CLOSE", 0), ("CLOSE", 1), ("DROP2", 1))
            }

        def resources():
            names = set(map(str, root.tk.call("image", "names")))
            # Tk 9 caches native check/radio indicators by size and palette.
            # Only these toolkit-owned images may be populated on first use.
            indicators = {name for name in names if name.startswith("::tk::icons::indicator")}
            return (
                len(names - indicators),
                len(root.tk.call("after", "info")),
                tuple(controller._listeners),
                tuple(controller._preview_listeners),
            ), indicators

        def switch_workspaces():
            for name in ("guided", "harmony", "workspace"):
                workspaces.nav_buttons[name].invoke()
                root.update()

        midi = midi_outputs()
        revision = controller.revision
        before_history = (session.can_undo, session.can_redo)
        dock = window.keyboard_dock
        switch_workspaces()
        baseline, initial_indicators = resources()
        warmed_indicators = None
        # The first complete light/dark cycle may populate the native cache.
        # Two identical cycles must then reuse it without further growth.
        for cycle in range(3):
            for language, theme in (("de", "light"), ("en", "dark")):
                window._on_language_change(language)
                window.apply_theme(theme)
                window.open_settings("about")
                root.update()
                window.close_settings()
                switch_workspaces()
                self.assertIs(window.keyboard_dock, dock)
                self.assertEqual(window.chord_listbox.curselection(), (14,))
                low, high = window.chord_listbox.yview()
                self.assertLessEqual(low, 14 / len(session.chords))
                self.assertGreater(high, 14 / len(session.chords))
                self.assertTrue(window.timeline_roll.find_withtag("event:14"))
            current, indicators = resources()
            self.assertEqual(current, baseline, f"Application resources after cycle {cycle + 1}")
            if warmed_indicators is None:
                warmed_indicators = indicators
                print("TK_INDICATOR_CACHE_WARMUP", sorted(indicators - initial_indicators))
            else:
                self.assertEqual(indicators, warmed_indicators,
                                 f"Native indicator cache changed after cycle {cycle + 1}")
            self.assertEqual(controller.revision, revision)
            self.assertEqual(session.state, edited)
            self.assertFalse(session.is_dirty)
            self.assertEqual((session.can_undo, session.can_redo), before_history)
            self.assertEqual(midi_outputs(), midi)
        self.assertEqual(controller.revision, revision)
        self.assertEqual(session.state, edited)
        self.assertFalse(session.is_dirty)
        self.assertEqual((session.can_undo, session.can_redo), before_history)
        self.assertEqual(midi_outputs(), midi)

        self.assertTrue(window._on_new_project())
        self.assertIsNone(dock.preview_symbol)
        with patch("app.ui.main_window.filedialog.askopenfilename", return_value=str(path)):
            self.assertTrue(window._on_open_project())
        self.assertEqual(session.state, edited)
        self.assertFalse(session.is_dirty)
        self.assertEqual(midi_outputs(), midi)
        self.assertTrue(window._on_save_project())
        reopened = json.loads(path.read_text(encoding="utf-8"))
        reopened["metadata"].pop("modified_at")
        self.assertEqual(reopened, original)

    def test_default_home_routes_to_composition_and_uses_shared_breakpoints(self):
        host = self.open("--language", "en")
        window = host.controller
        root = host.root
        root.update()
        self.assertEqual(window.workspace_host.current, "home")
        self.assertEqual(window.controller.session.chords, [])
        home = window.workspace_host.view("home")
        self.assertIsInstance(home, StartPage)
        plans = ((500, 1), (840, 2), (1350, 3))
        root.minsize(360, 420)
        root.maxsize(1550, 900)
        for width, columns in plans:
            with self.subTest(width=width):
                root.geometry(f"{width}x690+20+20")
                root.update()
                home.grid_view.reflow()
                self.assertEqual(home.grid_view.current_columns, columns)
        home.open_workspace()
        self.assertEqual(window.workspace_host.current, "guided")
        window.controller.add_chord("Dm7")
        picker = show_action_picker(window)
        root.update()
        search = next(widget for widget in descendants(picker.window) if isinstance(widget, SearchField))
        results = next(widget for widget in descendants(picker.window) if isinstance(widget, tk.Listbox))
        search.set("Home")
        search.flush()
        self.assertIn("Home", results.get(0))
        results.event_generate("<Return>", when="tail")
        root.update()
        if window.workspace_host.current != "home":
            results.focus_force()
            results.event_generate("<Return>")
        self.assertEqual(window.workspace_host.current, "home")
        root.update()
        self.assertIn("Dm7", [widget.cget("text") for widget in descendants(home)
                              if isinstance(widget, tk.Label)])
        keyboard_action = next(widget for widget in descendants(home)
                               if isinstance(widget, ShellButton) and widget.text == "Keyboard")
        keyboard_action.invoke()
        root.update()
        dialogs = [widget for widget in root.winfo_children() if isinstance(widget, tk.Toplevel)]
        self.assertTrue(any("Keyboard" in widget.title() for widget in dialogs))

    def test_resize_updates_only_changed_chrome_and_retains_canvas_surface(self):
        host = self.open("--workspace", "--language", "en")
        window, root = host.controller, host.root
        root.geometry("1030x700")
        root.update()
        original_surface = window.toolbar_card.find_withtag("surface")
        self.assertEqual(len(original_surface), 1)

        with (
            patch.object(window, "_apply_sidebar_visibility", wraps=window._apply_sidebar_visibility) as sidebar,
            patch.object(window, "_sync_height_density", wraps=window._sync_height_density) as height,
            patch.object(window, "sync_header_logo", wraps=window.sync_header_logo) as header,
        ):
            root.geometry("1060x720")
            root.update()
            sidebar.assert_not_called()
            height.assert_not_called()
            header.assert_not_called()
            self.assertEqual(window.toolbar_card.find_withtag("surface"), original_surface)

            root.geometry("880x800")
            root.update()
            sidebar.assert_called_once()
            height.assert_called_once()
            header.assert_called_once()
            self.assertEqual(window.workspace_host.sidebar.winfo_width(), 56)
            self.assertEqual(window.toolbar_card.find_withtag("surface"), original_surface)

    def test_editor_chord_count_tracks_first_chord_and_history_in_both_languages(self):
        host = self.open("--language", "en", "--workspace")
        window, root = host.controller, host.root
        for language, words in (("en", ("chord", "chords")), ("de", ("Akkord", "Akkorde"))):
            with self.subTest(language=language):
                window._on_language_change(language)
                root.update()
                self.assertTrue(window.subtitle_lbl.cget("text").startswith(f"0 {words[1]} · "))
                window.chord_entry.delete(0, tk.END)
                window.chord_entry.insert(0, "Cmaj7")
                window.add_btn.invoke()
                self.assertTrue(window.subtitle_lbl.cget("text").startswith(f"1 {words[0]} · "))
                window.add_btn.invoke()
                self.assertTrue(window.subtitle_lbl.cget("text").startswith(f"2 {words[1]} · "))
                window._on_undo()
                self.assertTrue(window.subtitle_lbl.cget("text").startswith(f"1 {words[0]} · "))
                window._on_undo()

    def test_explicit_workspace_and_catalog_in_both_languages(self):
        host = self.open("--workspace", "--language", "de")
        window = host.controller
        root = host.root
        self.assertEqual(window.workspace_host.current, "workspace")
        self.assertEqual(window.controller.session.chords, [])
        catalog = load_ecosystem()
        for theme, language in (("dark", "de"), ("light", "en")):
            with self.subTest(theme=theme, language=language), patch("app.ui.ecosystem.webbrowser.open") as open_link:
                window.apply_theme(theme)
                window._on_language_change(language)
                panel = window.open_settings("about")
                root.update()
                about_view = next(widget for widget in descendants(panel) if isinstance(widget, ProductAboutView))
                self.assertTrue(about_view.has_hero_logo)
                self.assertGreaterEqual(about_view.hero_logo_image.width(), 64)
                about_labels = [
                    widget.cget("text")
                    for widget in descendants(panel)
                    if isinstance(widget, tk.Label)
                ]
                if language == "en":
                    self.assertIn("♥ AI-assisted code", about_labels)
                    self.assertIn("♥ Human-made design", about_labels)
                else:
                    self.assertIn("♥ KI-unterstützter Code", about_labels)
                    self.assertIn("♥ Menschliches Design", about_labels)
                open_link.assert_not_called()
                about_view.hero_actions.buttons[0].invoke()
                open_link.assert_called_once()
                self.assertTrue(str(open_link.call_args.args[0]).startswith("https://"))
                open_link.reset_mock()
                panel.select("ecosystem")
                root.update()
                portfolio = next(widget for widget in descendants(panel) if isinstance(widget, PortfolioView))
                self.assertEqual(sorted(portfolio.cards), ["chess-and-chains", "glide", "steps"])
                self.assertTrue(portfolio.cards["steps"].current)
                for key, card in portfolio.cards.items():
                    self.assertTrue(card.has_logo)
                    self.assertGreater(card.logo_image.width(), 0)
                    self.assertEqual(card.logo_image.width(), card.logo_image.height())
                    self.assertEqual(card.current, key == "steps")
                    self.assertEqual(card.description_label.cget("text"), catalog.get(key).description[language])
                    self.assertTrue(card.actions)
                    labels = [button.text if isinstance(button, ShellButton) else button.cget("text")
                              for button in card.actions.buttons]
                    self.assertIn("GitHub", labels)
                open_link.assert_not_called()
                panel.request_close()
                root.update()
        gallery = show_component_gallery(window)
        root.update()
        picker = next(widget for widget in descendants(gallery.window) if isinstance(widget, tk.Listbox))
        self.assertGreater(picker.size(), 25)
        picker.selection_set(0)
        picker.event_generate("<<ListboxSelect>>")
        root.update()
        gallery._cancel(None)


class GlideManifestCounterexamples(unittest.TestCase):
    def test_rejects_contract_and_package_defects(self):
        with tempfile.TemporaryDirectory() as temp:
            host = Path(temp)
            originals = ("GLIDE_INTEGRATION_MANIFEST.json", "VERSION", "pyproject.toml")
            for name in originals:
                shutil.copyfile(ROOT / name, host / name)
            for name in ("glide_shell", "glide_bento", "app", "src", "scripts", "manifests/glide",
                         ".agents/skills/design-richtlinien", ".agents/skills/glide-aufbau",
                         ".agents/skills/glide-shell", ".agents/skills/glide-bento", ".claude/skills",
                         "docs/governance/glide"):
                shutil.copytree(ROOT / name, host / name, ignore=shutil.ignore_patterns("__pycache__"))
            (host / "tools").mkdir()
            shutil.copyfile(ROOT / "tools/glide_layout_qa.py", host / "tools/glide_layout_qa.py")
            cmd = [sys.executable, "-B", "scripts/check_glide_integration.py"]
            result = subprocess.run(cmd, cwd=host, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            manifest = host / "GLIDE_INTEGRATION_MANIFEST.json"
            altered = json.loads(manifest.read_bytes())
            altered["approved_exceptions"] = [{"name": "unapproved divergence"}]
            failures = (
                ("glide_bento/__init__.py", None, "missing or redirected"),
                ("glide_shell/brand_assets/steps.svg", b"changed", "bytes differ"),
                ("tools/glide_layout_qa.py", b"QA_CONTRACT_VERSION = '1.2.0'\n", "bytes differ"),
                (".agents/skills/design-richtlinien/SKILL.md", None, "missing or redirected"),
                ("docs/governance/glide/upstream/DESIGN_RICHTLINIEN.md", None, "missing or redirected"),
                ("app/ui/ecosystem.py", b"def wrong_home(): pass\n", "productive binding missing"),
                ("VERSION", b"99.0.0-dev\n", "contradictory package version"),
                ("GLIDE_INTEGRATION_MANIFEST.json", json.dumps(altered).encode(), "unapproved exception"),
                ("glide_shell/SHELL_MANIFEST.json", b"{}", "FAIL"),
                ("src/steps/__init__.py", b"import glide_bento\n__version__ = '0.9.0.dev0'\n", "music layer"),
            )
            for name, replacement, expected in failures:
                with self.subTest(path=name):
                    path = host / name
                    original = path.read_bytes()
                    try:
                        if replacement is None:
                            path.unlink()
                        else:
                            path.write_bytes(replacement)
                        result = subprocess.run(cmd, cwd=host, capture_output=True, text=True, timeout=30)
                        self.assertEqual(result.returncode, 1, result.stdout)
                        self.assertIn(expected, result.stderr)
                    finally:
                        path.write_bytes(original)

