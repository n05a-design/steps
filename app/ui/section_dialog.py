"""Name, move or remove song sections, starting from the selected chord."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable, Sequence
from tkinter import ttk

from app.ui.dialog_support import ModalDialog
from app.ui.keyboard_view import readable_text
from app.ui.theme import ThemeManager, create_button, style_entry

_SUGGESTIONS = ("intro", "verse", "prechorus", "chorus", "bridge", "solo", "outro")


class SectionDialog(ModalDialog):
    """Edit one section; an empty name removes it. The list reaches sections without a chord."""

    def __init__(
        self, parent: tk.Misc, theme: ThemeManager, translate: Callable[..., str],
        *, chord: str, start_tick: int, sections: Sequence[tuple[int, str]],
        format_position: Callable[[int], str], on_apply: Callable[[str, str, int | None], str | None],
    ) -> None:
        """``on_apply`` takes name, position text and edited tick, and returns an error to show or None."""
        super().__init__(parent)
        self._on_apply = on_apply
        self._format_position = format_position
        self._sections = tuple(sections)
        self.window.title(translate("section.title"))
        colors, sp = theme.colors, theme.spacing
        font = theme.font_spec(theme.typography.size_sm)
        self.window.configure(bg=colors.bg_window)
        card = theme.make_surface_card(self.window, radius=theme.corner_radius, padding=sp.md, auto_height=True)
        card.pack(fill=tk.BOTH, expand=True, padx=sp.md, pady=sp.md)

        def label(text: str, color: str = colors.text_primary, top: int = 0) -> tk.Label:
            widget = tk.Label(
                card.inner, text=text, font=font, anchor=tk.W, justify=tk.LEFT,
                bg=colors.bg_surface, fg=color, wraplength=sp.md * 26,
            )
            widget.pack(fill=tk.X, pady=(top, 0))
            return widget

        label(translate("section.prompt", chord=chord, position=format_position(start_tick)))
        label(translate("section.name"), colors.text_secondary, sp.sm)
        self.name_field = ttk.Combobox(
            card.inner, font=font, values=tuple(translate(f"section.name.{key}") for key in _SUGGESTIONS),
        )
        self.name_field.pack(fill=tk.X)
        label(translate("event.start"), colors.text_secondary, sp.sm)
        self.position_field = tk.Entry(card.inner)
        style_entry(self.position_field, colors)
        self.position_field.pack(fill=tk.X)
        for field in (self.name_field, self.position_field):
            field.bind("<Return>", self._apply_from_keyboard)
        self.error_label = label("")

        self.section_list: tk.Listbox | None = None
        if self._sections:
            label(translate("section.list"), colors.text_secondary, sp.sm)
            self.section_list = tk.Listbox(
                card.inner, font=font, height=min(6, len(self._sections)), exportselection=False,
                bg=colors.bg_surface, fg=colors.text_primary, selectbackground=colors.harmonic_tonic,
                selectforeground=colors.text_inverted, relief=tk.FLAT, borderwidth=0, activestyle="dotbox",
                highlightthickness=2, highlightbackground=colors.bg_surface, highlightcolor=colors.border_focus,
            )
            for tick, text in self._sections:
                self.section_list.insert(tk.END, f"{format_position(tick)}   ·   {text}")
            self.section_list.pack(fill=tk.X)
            self.section_list.bind("<<ListboxSelect>>", self._edit_listed)
            self.section_list.bind("<Return>", self._apply_from_keyboard)
        label(translate("section.hint"), colors.text_secondary, sp.sm)

        actions = tk.Frame(card.inner, bg=colors.bg_surface)
        actions.pack(fill=tk.X, pady=(sp.md, 0))
        # Creation order is the Tab order from left to right.
        self.remove_button = create_button(
            actions, text=translate("section.remove"), command=lambda: self._apply(""),
            bg=colors.bg_active, fg=colors.text_primary,
        ) if self._sections else None
        cancel = create_button(
            actions, text=translate("midi.options.cancel"), command=self._close,
            bg=colors.bg_active, fg=colors.text_primary,
        )
        self.apply_button = create_button(
            actions, text=translate("section.apply"), command=self._apply,
            bg=colors.border_focus, fg=readable_text(colors.border_focus),
        )
        if self.remove_button is not None:
            self.remove_button.pack(side=tk.LEFT, padx=(0, sp.md))
        self.apply_button.pack(side=tk.RIGHT)
        cancel.pack(side=tk.RIGHT, padx=(0, sp.sm))

        ticks = [tick for tick, _ in self._sections]
        listed = ticks.index(start_tick) if start_tick in ticks else None
        if listed is not None:
            self.section_list.selection_set(listed)
            self.section_list.activate(listed)
            self.section_list.see(listed)
        self._load(listed, start_tick)
        self._show(self.name_field)

    def _load(self, listed: int | None, start_tick: int) -> None:
        self._edited = None if listed is None else start_tick
        for field, text in (
            (self.name_field, "" if listed is None else self._sections[listed][1]),
            (self.position_field, self._format_position(start_tick)),
        ):
            field.delete(0, tk.END)
            field.insert(0, text)
        self.name_field.selection_range(0, tk.END)
        self.error_label.configure(text="")
        if self.remove_button is not None:
            self.remove_button.configure(state=tk.DISABLED if listed is None else tk.NORMAL)

    def _edit_listed(self, _event: tk.Event) -> None:
        selection = self.section_list.curselection()
        if selection:
            self._load(selection[0], self._sections[selection[0]][0])

    def _apply_from_keyboard(self, _event: tk.Event) -> str:
        self._apply()
        return "break"

    def _apply(self, name: str | None = None) -> None:
        text = self.name_field.get() if name is None else name
        error = self._on_apply(text, self.position_field.get(), self._edited)
        if error is not None:
            self.error_label.configure(text=error)
            self.position_field.focus_set()
            self.position_field.selection_range(0, tk.END)
            return
        self._close()
