"""Browse playable chord symbols for the current root."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox, ttk

from app.ui.dialog_support import ModalDialog
from app.ui.keyboard_dock import ChordKeyboardDiagram
from app.ui.keyboard_view import readable_text
from app.ui.theme import create_button
from src.steps.keyboard.chord_catalog import chord_catalog
from src.steps.theory.chord import parse_chord
from src.steps.theory.exceptions import MusicTheoryError


class ChordTypesDialog(ModalDialog):
    def __init__(self, parent, theme, translate, convention, symbol, on_apply, apply_label):
        super().__init__(parent)
        self.window.title(translate("chord.types"))
        colors, sp = theme.colors, theme.spacing
        self.window.configure(bg=colors.bg_window)
        source = parse_chord(symbol, convention=convention)
        entries = chord_catalog(source.root, convention)
        families = tuple(dict.fromkeys(entry.family for entry in entries))
        card = theme.make_surface_card(self.window, radius=theme.corner_radius, padding=sp.md, auto_height=True)
        card.pack(fill=tk.BOTH, expand=True, padx=sp.md, pady=sp.md)
        fg = readable_text(colors.border_focus)
        tk.Label(card.inner, text=translate("chord.types.prompt"), anchor=tk.W,
                 bg=colors.border_focus, fg=fg, padx=sp.sm, pady=sp.xs).pack(fill=tk.X)
        family_picker = ttk.Combobox(card.inner, state="readonly", values=(
            translate("chord.catalog.family.all"),
            *(translate(f"chord.catalog.family.{family.lower()}") for family in families),
        ))
        family_picker.current(0)
        family_picker.pack(fill=tk.X, pady=(sp.sm, 0))
        picker = ttk.Combobox(card.inner, values=tuple(entry.symbol for entry in entries), state="readonly")
        picker.current(next(i for i, entry in enumerate(entries) if entry.quality == source.quality))
        picker.pack(fill=tk.X, pady=sp.sm)
        piano = ChordKeyboardDiagram(card.inner, colors, theme.font_spec(10), height=96)
        piano.pack(fill=tk.X)
        notes = tk.Label(card.inner, bg=colors.bg_surface, fg=colors.text_primary, anchor=tk.W)
        notes.pack(fill=tk.X, pady=sp.sm)

        def preview(_event=None):
            names = piano.set_chord(picker.get(), convention)
            notes.configure(text=f"{picker.get()}  ·  {names}")

        def filter_family(_event):
            selection = family_picker.current()
            symbols = tuple(
                entry.symbol for entry in entries if selection == 0 or entry.family == families[selection - 1]
            )
            previous = picker.get()
            picker.configure(values=symbols)
            picker.current(symbols.index(previous) if previous in symbols else 0)
            preview()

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

        family_picker.bind("<<ComboboxSelected>>", filter_family)
        picker.bind("<<ComboboxSelected>>", preview)
        actions = tk.Frame(card.inner, bg=colors.bg_surface)
        actions.pack(fill=tk.X)
        create_button(actions, text=translate(apply_label), command=apply,
                      bg=colors.border_focus, fg=fg).pack(side=tk.RIGHT)
        create_button(actions, text=translate("library.close"), command=self._close,
                      bg=colors.bg_active, fg=colors.text_primary).pack(side=tk.RIGHT, padx=(0, sp.sm))
        preview()
        self._show(picker)
