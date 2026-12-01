"""Reusable collapsible STEPS instrument panel for modal and embedded hosts."""

from __future__ import annotations

import tkinter as tk
from typing import Callable

from app.ui.keyboard_view import PianoKeyboardCanvas
from app.ui.theme import ThemeManager, create_button
from src.steps.keyboard.workbench import KeyboardWorkbench


class InstrumentPanel(tk.Frame):
    """Host the existing PianoKeyboardCanvas and KeyboardWorkbench once."""

    def __init__(
        self,
        parent: tk.Misc,
        workbench: KeyboardWorkbench,
        theme: ThemeManager,
        translate: Callable[..., str],
        *,
        on_press: Callable[[int], None] | None = None,
        on_release: Callable[[int], None] | None = None,
        height: int = 150,
        initially_collapsed: bool = False,
    ) -> None:
        colors = theme.colors
        super().__init__(parent, bg=colors.bg_surface)
        self.workbench = workbench
        self.theme = theme
        self.translate = translate
        self._collapsed = initially_collapsed

        header = tk.Frame(self, bg=colors.bg_surface)
        header.pack(fill=tk.X)
        self.status_label = tk.Label(
            header,
            text=translate("instrument.panel.project"),
            bg=colors.bg_surface,
            fg=colors.text_secondary,
            font=theme.font_spec(theme.typography.size_sm),
        )
        self.status_label.pack(side=tk.LEFT, padx=(theme.spacing.sm, 0), pady=theme.spacing.xs)
        self.toggle_button = create_button(
            header,
            text="",
            command=self.toggle,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            padx=theme.spacing.sm,
        )
        self.toggle_button.pack(side=tk.RIGHT, padx=theme.spacing.xs, pady=theme.spacing.xs)

        self.body = tk.Frame(self, bg=colors.bg_surface)
        self.keyboard = PianoKeyboardCanvas(
            self.body,
            colors,
            theme.font_spec(theme.typography.size_sm),
            on_press=on_press,
            on_release=on_release,
            height=height,
        )
        self.keyboard.pack(fill=tk.BOTH, expand=True)
        self._sync_toggle_text()
        if not self._collapsed:
            self.body.pack(fill=tk.BOTH, expand=True)

    def set_status(self, status: str) -> None:
        self.status_label.configure(text=status)

    def set_preview_symbol(self, symbol: str | None) -> None:
        self.workbench.preview_symbol = symbol

    def sync(self) -> None:
        self.workbench.sync()
        self.keyboard.set_model(self.workbench.view_model())

    def toggle(self) -> None:
        self._collapsed = not self._collapsed
        if self._collapsed:
            self.body.pack_forget()
        else:
            self.body.pack(fill=tk.BOTH, expand=True)
        self._sync_toggle_text()

    def _sync_toggle_text(self) -> None:
        key = "instrument.panel.expand" if self._collapsed else "instrument.panel.collapse"
        self.toggle_button.configure(text=self.translate(key))
