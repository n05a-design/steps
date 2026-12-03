"""Persistent keyboard and compact chord diagrams for STEPS workspaces."""
from __future__ import annotations

import tkinter as tk
from dataclasses import replace

from app.ui.keyboard_dialog import COMPUTER_KEYS
from app.ui.keyboard_view import PianoKeyboardCanvas
from src.steps.keyboard.chord_tones import chord_tones
from src.steps.keyboard.model import KeyboardViewport
from src.steps.keyboard.state import KeyboardLayers, build_view_model
from src.steps.keyboard.workbench import KeyboardMode, KeyboardWorkbench
from src.steps.theory.chord import parse_chord


def chord_diagram(canvas, symbol, convention, scale_root=None, scale_name=None):
    """Fold named chord and optional scale tones to a physical C-to-C octave."""
    tones = chord_tones(parse_chord(symbol, convention=convention)) if symbol else ()
    layers = KeyboardLayers()
    for tone in tones:
        midi = 60 + int(tone.pitch_class)
        layers.chord_notes[midi] = tone.role
        if tone.spelling is not None:
            octave = tone.spelling.octave + (midi - tone.spelling.midi_number) // 12
            layers.spellings[midi] = replace(tone.spelling, octave=octave)
        if midi == 60:
            layers.chord_notes[72] = tone.role
            if tone.spelling is not None:
                layers.spellings[72] = replace(layers.spellings[midi], octave=octave + 1)
    if scale_root and scale_name:
        from src.steps.theory.pitch import parse_spelling
        from src.steps.theory.scale import construct_scale

        scale = construct_scale(parse_spelling(scale_root, convention=convention), scale_name)
        layers.scale_pitch_classes = {int(note.pitch_class): degree for degree, note in enumerate(scale.spellings, 1)}
        layers.scale_spellings = {int(note.pitch_class): note for note in scale.spellings}
    canvas.set_model(build_view_model(KeyboardViewport(60, 72), layers, convention))
    return " · ".join(tone.name(convention) for tone in tones if tone.spelling)


class KeyboardDock(tk.Frame):
    """One full-width keyboard with independent pointer and computer-key holds."""

    def __init__(self, parent, window):
        self.window = window
        self.workbench = KeyboardWorkbench(lambda: window.controller.session, auto_fit=False)
        self.workbench.viewport = KeyboardViewport(36, 84)
        self.held = {}
        self.preview_symbol = None
        colors = window.theme.colors
        super().__init__(parent, bg=colors.bg_surface)
        self.hint = tk.Label(self, anchor=tk.W, padx=window.theme.spacing.sm)
        self.hint.pack(fill=tk.X)
        self.keyboard = PianoKeyboardCanvas(
            self, colors, window.theme.font_spec(window.theme.typography.size_sm),
            on_press=lambda note: self._press("mouse", note),
            on_release=lambda _note: self._release("mouse"),
            show_badges=False,
        )
        self.keyboard.pack(fill=tk.BOTH, expand=True)
        self.keyboard.bind("<KeyPress>", self._key_down)
        self.keyboard.bind("<KeyRelease>", self._key_up)
        self.keyboard.bind("<FocusOut>", self._clear)
        self.set_theme()

    def set_theme(self):
        colors = self.window.theme.colors
        self.configure(bg=colors.bg_surface)
        self.hint.configure(
            text=self.window.i18n.translate("dock.keyboard.hint"),
            bg=colors.bg_surface, fg=colors.text_secondary,
            font=self.window.theme.font_spec(self.window.theme.typography.size_sm),
        )
        self.keyboard.set_colors(colors)
        self.sync()

    def sync(self):
        self.workbench.mode = KeyboardMode.HARMONIC_PREVIEW if self.preview_symbol else KeyboardMode.PROGRESSION
        self.workbench.preview_symbol = self.preview_symbol
        self.workbench.selected_index = self.window._selected_chord_index() if hasattr(self.window, "chord_listbox") else None
        layers = self.workbench.layers()
        layers.pressed = frozenset(self.held.values())
        self.keyboard.set_model(build_view_model(self.workbench.viewport, layers, self.workbench.convention))

    def _press(self, key, note):
        if key not in self.held:
            self.held[key] = note
            self.sync()
        return "break"

    def _release(self, key):
        if self.held.pop(key, None) is not None:
            self.sync()
            return "break"
        return None

    def _clear(self, _event):
        if self.held:
            self.held.clear()
            self.sync()

    def _key_down(self, event):
        key = event.keysym.lower()
        mapped = "y" if key == "z" else key
        if event.state & (0x4 | 0x8 | 0x10 | 0x80) or mapped not in COMPUTER_KEYS:
            return None
        return self._press(key, 60 + COMPUTER_KEYS.index(mapped))

    def _key_up(self, event):
        return self._release(event.keysym.lower())
