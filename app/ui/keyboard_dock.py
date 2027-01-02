"""Persistent keyboard and compact chord diagrams for STEPS workspaces."""
from __future__ import annotations

import tkinter as tk

from collections.abc import Sequence
from dataclasses import replace

from glide_bento.tokens import DEFAULT_TOKENS
from app.ui.custom_widgets import RoundedSurfaceCard
from app.ui.keyboard_view import PianoKeyboardCanvas, computer_key_index, is_keyboard_shortcut
from src.steps.keyboard.chord_tones import chord_tones
from src.steps.keyboard.model import KeyboardViewport
from src.steps.keyboard.state import KeyboardLayers, build_view_model
from src.steps.keyboard.workbench import KeyboardMode, KeyboardWorkbench
from src.steps.theory.chord import parse_chord
from src.steps.theory.pitch import NoteSpelling


def voicing_note_labels(
    chords: Sequence[str],
    midi_notes: Sequence[Sequence[int]],
    convention: str,
) -> tuple[tuple[str, ...], ...]:
    """Render concrete voicing pitches with the chord core's written spellings."""
    if len(chords) != len(midi_notes):
        raise ValueError("Chord symbols and MIDI voicings must have matching lengths.")
    labels = []
    for symbol, notes in zip(chords, midi_notes, strict=True):
        spellings: dict[int, list[NoteSpelling]] = {}
        for tone in chord_tones(parse_chord(symbol, convention=convention)):
            if tone.spelling is not None:
                spellings.setdefault(int(tone.pitch_class), []).append(tone.spelling)
        event_labels = []
        for midi in notes:
            rendered = []
            for spelling in spellings.get(midi % 12, ()):
                octave = spelling.octave + (midi - spelling.midi_number) // 12
                name = replace(spelling, octave=octave).render(convention)
                if name not in rendered:
                    rendered.append(name)
            event_labels.append(" / ".join(rendered))
        labels.append(tuple(event_labels))
    return tuple(labels)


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
    canvas.set_show_badges(True)
    canvas.set_model(build_view_model(KeyboardViewport(60, 72), layers, convention))
    return " · ".join(tone.name(convention) for tone in tones if tone.spelling)


class ChordKeyboardDiagram(PianoKeyboardCanvas):
    """Compact, state-labelled C-to-C chord and scale diagram."""

    def __init__(self, parent, colors, font, *, height=96):
        super().__init__(parent, colors, font, height=height, show_badges=True)
        self.configure(takefocus=False)

    def set_chord(self, symbol, convention, scale_root=None, scale_name=None):
        return chord_diagram(self, symbol, convention, scale_root, scale_name)


# Below this height the white keys lose their labels and are hard to hit.
MIN_KEYS_HEIGHT = 44


class KeyboardDock(tk.Frame):
    """One keyboard card below the workspace with independent pointer and computer-key holds."""

    def __init__(self, parent, window):
        self.window = window
        self.workbench = KeyboardWorkbench(lambda: window.controller.session, auto_fit=False)
        self.workbench.viewport = KeyboardViewport(36, 84)
        self.held = {}
        self.preview_symbol = None
        colors = window.theme.colors
        sp = window.theme.spacing
        super().__init__(parent, bg=colors.bg_window)
        self.card = RoundedSurfaceCard(
            self, colors.bg_window, colors.bg_surface, colors.border,
            radius=window.theme.corner_radius, padding=DEFAULT_TOKENS.gap_compact,
        )
        self.card.pack(fill=tk.BOTH, expand=True, padx=DEFAULT_TOKENS.grid_margin)
        body = self.card.inner
        self.context = tk.Label(body, anchor=tk.W, padx=sp.xs)
        self.context.pack(fill=tk.X)
        self.hint = tk.Label(body, anchor=tk.W, padx=sp.xs)
        self.hint.pack(fill=tk.X, pady=(0, sp.xs))
        self.card.bind("<Configure>", self._fit_hint, add="+")
        self.separator = tk.Frame(body, height=1, bg=colors.border)
        self.separator.pack(fill=tk.X)
        self.keyboard = PianoKeyboardCanvas(
            body, colors, window.theme.font_spec(window.theme.typography.size_sm),
            on_press=lambda note: self._press("mouse", note),
            on_release=lambda _note: self._release("mouse"),
            show_badges=False,
        )
        self.keyboard.pack(fill=tk.BOTH, expand=True)
        self.keyboard.bind("<KeyPress>", self._key_down)
        self.keyboard.bind("<KeyRelease>", self._key_up)
        self.keyboard.bind("<FocusOut>", self._clear)
        self.set_theme()

    def _fit_hint(self, _event=None):
        """Wrap the hint to the card and give its room to the keys when the dock is too low."""
        # The card has the size the dock gives it; its inner frame also follows the hint itself.
        if self.card.winfo_width() <= 1:
            return
        sp = self.window.theme.spacing
        inset = 2 * DEFAULT_TOKENS.gap_compact
        available = max(1, self.card.winfo_width() - inset - 2 * sp.xs)
        if int(self.hint.cget("wraplength")) != available:
            self.hint.configure(wraplength=available)
        keys = self.card.winfo_height() - inset - self.context.winfo_reqheight() - self.hint.winfo_reqheight() - sp.xs - 1
        if keys < MIN_KEYS_HEIGHT:
            self.hint.pack_forget()
        elif not self.hint.winfo_manager():
            self.hint.pack(fill=tk.X, pady=(0, sp.xs), before=self.separator)

    def set_theme(self):
        colors = self.window.theme.colors
        self.configure(bg=colors.bg_window)
        self.card.set_theme(colors.bg_window, colors.bg_surface, colors.border, self.window.theme.corner_radius)
        self.separator.configure(bg=colors.border)
        self.context.configure(
            bg=colors.bg_surface, fg=colors.text_primary,
            font=self.window.theme.font_spec(self.window.theme.typography.size_sm, "bold"),
        )
        self.hint.configure(
            text=self.window.i18n.translate("dock.keyboard.hint"),
            bg=colors.bg_surface, fg=colors.text_secondary,
            font=self.window.theme.font_spec(self.window.theme.typography.size_sm),
        )
        self._fit_hint()
        self.keyboard.set_colors(colors)
        self.sync()

    def sync(self):
        self.workbench.mode = KeyboardMode.HARMONIC_PREVIEW if self.preview_symbol else KeyboardMode.PROGRESSION
        self.workbench.preview_symbol = self.preview_symbol
        self.workbench.selected_index = self.window._selected_chord_index() if hasattr(self.window, "chord_listbox") else None
        self.workbench.sync()
        layers = self.workbench.layers()
        layers.pressed = frozenset(self.held.values())
        self.keyboard.set_model(build_view_model(self.workbench.viewport, layers, self.workbench.convention))
        session = self.workbench.session
        mode = self.window.i18n.translate(
            "dock.keyboard.mode.minor" if session.is_minor else "dock.keyboard.mode.major"
        )
        key = f"{session.key_root} {mode}"
        if self.preview_symbol:
            text = self.window.i18n.translate(
                "dock.keyboard.context.preview", key=key, chord=self.preview_symbol,
            )
        elif not session.chords or self.workbench.selected_index is None:
            text = self.window.i18n.translate("dock.keyboard.context.empty", key=key)
        else:
            index = self.workbench.selected_index
            text = self.window.i18n.translate(
                "dock.keyboard.context.chord",
                key=key,
                chord=session.chords[index],
                position=index + 1,
                total=len(session.chords),
            )
        self.context.configure(text=text)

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
        self.release_input()

    def release_input(self):
        """Release temporary holds without changing the displayed selection."""
        if self.held:
            self.held.clear()
            self.sync()

    def _key_down(self, event):
        key = event.keysym.lower()
        if self.grab_current() is not None or is_keyboard_shortcut(
            event.state, self.tk.call("tk", "windowingsystem"),
        ):
            return None
        index = computer_key_index(key)
        if index is None:
            return None
        return self._press(key, 60 + index)

    def _key_up(self, event):
        return self._release(event.keysym.lower())
