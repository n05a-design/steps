"""Name, rename or remove the song section starting at a chord."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from app.ui.dialog_support import ModalDialog
from app.ui.keyboard_view import readable_text
from app.ui.theme import ThemeManager, create_button

_SUGGESTIONS = ("intro", "verse", "prechorus", "chorus", "bridge", "solo", "outro")


class SectionDialog(ModalDialog):
    """Edit one section name; an empty name removes the section."""

    def __init__(
        self, parent: tk.Misc, theme: ThemeManager, translate: Callable[..., str],
        *, chord: str, position: str, name: str, on_apply: Callable[[str], None],
    ) -> None:
        super().__init__(parent)
        self._on_apply = on_apply
        self.window.title(translate("section.title"))
        colors, sp = theme.colors, theme.spacing
        font = theme.font_spec(theme.typography.size_sm)
        self.window.configure(bg=colors.bg_window)
        card = theme.make_surface_card(self.window, radius=theme.corner_radius, padding=sp.md, auto_height=True)
        card.pack(fill=tk.BOTH, expand=True, padx=sp.md, pady=sp.md)
        tk.Label(
            card.inner, text=translate("section.prompt", chord=chord, position=position), font=font,
            anchor=tk.W, justify=tk.LEFT, bg=colors.bg_surface, fg=colors.text_primary,
        ).pack(fill=tk.X)
        self.name_field = ttk.Combobox(
            card.inner, font=font, values=tuple(translate(f"section.name.{key}") for key in _SUGGESTIONS),
        )
        self.name_field.insert(0, name)
        self.name_field.selection_range(0, tk.END)
        self.name_field.pack(fill=tk.X, pady=sp.sm)
        self.name_field.bind("<Return>", self._apply_from_keyboard)
        tk.Label(
            card.inner, text=translate("section.hint"), font=font, anchor=tk.W, justify=tk.LEFT,
            bg=colors.bg_surface, fg=colors.text_secondary, wraplength=sp.md * 26,
        ).pack(fill=tk.X, pady=(0, sp.md))

        actions = tk.Frame(card.inner, bg=colors.bg_surface)
        actions.pack(fill=tk.X)
        # Creation order is the Tab order from left to right.
        self.remove_button = create_button(
            actions, text=translate("section.remove"), command=lambda: self._apply(""),
            bg=colors.bg_active, fg=colors.text_primary,
        ) if name else None
        cancel = create_button(
            actions, text=translate("midi.options.cancel"), command=self._close,
            bg=colors.bg_active, fg=colors.text_primary,
        )
        apply = create_button(
            actions, text=translate("section.apply"), command=self._apply,
            bg=colors.border_focus, fg=readable_text(colors.border_focus),
        )
        if self.remove_button is not None:
            self.remove_button.pack(side=tk.LEFT, padx=(0, sp.md))
        apply.pack(side=tk.RIGHT)
        cancel.pack(side=tk.RIGHT, padx=(0, sp.sm))
        self._show(self.name_field)

    def _apply_from_keyboard(self, _event: tk.Event) -> str:
        self._apply()
        return "break"

    def _apply(self, name: str | None = None) -> None:
        text = self.name_field.get() if name is None else name
        self._close()
        self._on_apply(text)
