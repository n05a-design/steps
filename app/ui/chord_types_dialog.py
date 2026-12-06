"""Browse playable chord symbols for the current root."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.ui.dialog_support import ModalDialog
from app.ui.keyboard_dock import ChordKeyboardDiagram
from app.ui.keyboard_view import readable_text
from app.ui.theme import create_button
from src.steps.keyboard.chord_tones import render_chord_symbol
from src.steps.theory.chord import CHORD_TEMPLATES, ChordDefinition, parse_chord
from src.steps.theory.exceptions import MusicTheoryError


class ChordTypesDialog(ModalDialog):
    def __init__(self, parent, theme, translate, convention, symbol, on_apply, apply_label):
        super().__init__(parent)
        self.window.title(translate("chord.types"))
        colors, sp = theme.colors, theme.spacing
        self.window.configure(bg=colors.bg_window)
        source = parse_chord(symbol, convention=convention)
        symbols = tuple(
            render_chord_symbol(ChordDefinition(source.root, quality), convention)
            for quality in CHORD_TEMPLATES
        )
        card = theme.make_surface_card(self.window, radius=theme.corner_radius, padding=sp.md, auto_height=True)
        card.pack(fill=tk.BOTH, expand=True, padx=sp.lg, pady=sp.lg)
        fg = readable_text(colors.border_focus)
        tk.Label(card.inner, text=translate("chord.types.prompt"), anchor=tk.W,
                 bg=colors.border_focus, fg=fg, padx=sp.sm, pady=sp.xs).pack(fill=tk.X)
        picker = ttk.Combobox(card.inner, values=symbols, state="readonly")
        picker.current(tuple(CHORD_TEMPLATES).index(source.quality))
        picker.pack(fill=tk.X, pady=sp.sm)
        piano = ChordKeyboardDiagram(card.inner, colors, theme.font_spec(10), height=96)
        piano.pack(fill=tk.X)
        notes = tk.Label(card.inner, bg=colors.bg_surface, fg=colors.text_primary, anchor=tk.W)
        notes.pack(fill=tk.X, pady=sp.sm)

        def preview(_event=None):
            names = piano.set_chord(picker.get(), convention)
            notes.configure(text=f"{picker.get()}  ·  {names}")

        def apply():
            try:
                on_apply(picker.get())
            except MusicTheoryError as error:
                messagebox.showerror(
                    translate("harmony.error.title"),
                    translate("harmony.error.apply", error=error),
                    parent=self.window,
                )
                return
            self._close()

        picker.bind("<<ComboboxSelected>>", preview)
        actions = tk.Frame(card.inner, bg=colors.bg_surface)
        actions.pack(fill=tk.X)
        create_button(actions, text=translate(apply_label), command=apply,
                      bg=colors.border_focus, fg=fg).pack(side=tk.RIGHT)
        create_button(actions, text=translate("library.close"), command=self._close,
                      bg=colors.bg_active, fg=colors.text_primary).pack(side=tk.RIGHT, padx=(0, sp.sm))
        preview()
        self._show(picker)
