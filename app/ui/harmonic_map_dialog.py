"""STEPS Harmonic Map: deterministic composition and preview workspace."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Callable

from app.i18n import LocaleManager
from app.ui.chord_types_dialog import ChordTypesDialog
from app.ui.dialog_support import ModalDialog, configure_readonly_preview
from app.ui.keyboard_dock import ChordKeyboardDiagram
from app.ui.keyboard_view import readable_text
from app.ui.session_controller import ProgressionSessionController
from app.ui.theme import ThemeManager, apply_window_geometry, create_button
from src.steps.progression.harmonic_map import (
    HARMONIC_MAP_MODES,
    HarmonicMapNode,
    harmonic_relationships,
)


# Canonical tonic lists live in the Tk-free domain (E11-B1); names kept for importers.
from src.steps.theory.keys import TONIC_OPTIONS_DE, TONIC_OPTIONS_INT as TONIC_OPTIONS, tonic_options


class HarmonicMapDialog(ModalDialog):
    def __init__(
        self,
        parent: tk.Misc,
        controller: ProgressionSessionController,
        i18n: LocaleManager,
        theme: ThemeManager,
        on_project_change: Callable[[int | None], None] | None = None,
    ) -> None:
        super().__init__(parent)
        self.controller = controller
        self.i18n = i18n
        self.theme = theme
        self.on_project_change = on_project_change
        self.selected_node: HarmonicMapNode | None = None

        self.window.title(i18n.translate("harmony.map.title"))
        apply_window_geometry(self.window, 920, 680, 760, 520)
        self.window.minsize(720, 500)
        colors = theme.colors
        spacing = theme.spacing
        self.window.configure(bg=colors.bg_window)

        context = tk.Frame(self.window, bg=colors.bg_surface, padx=spacing.md, pady=spacing.sm)
        context.pack(fill=tk.X, padx=spacing.md, pady=(spacing.md, spacing.sm))
        project = controller.session
        project_mode = i18n.translate("context.minor" if project.is_minor else "context.major")
        project_row = tk.Frame(context, bg=colors.bg_surface)
        project_row.pack(fill=tk.X, pady=(0, spacing.xs))
        tk.Label(
            project_row, text=i18n.translate("guided.project_key", project_key=f"{project.key_root} {project_mode}"),
            fg=colors.text_secondary, bg=colors.bg_surface,
        ).pack(anchor=tk.W)
        selectors = tk.Frame(context, bg=colors.bg_surface)
        selectors.pack(fill=tk.X)
        tk.Label(
            selectors, text=i18n.translate("harmony.preview_tonic"), fg=readable_text(colors.border_focus),
            bg=colors.border_focus, padx=spacing.xs, pady=spacing.xs,
        ).pack(side=tk.LEFT, padx=(0, spacing.xs))
        options = tonic_options(controller.session.convention, controller.session.key_root)
        self.tonic_var = tk.StringVar(selectors, value=self.controller.session.key_root)
        self.tonic_menu = tk.OptionMenu(selectors, self.tonic_var, *options, command=self._refresh_map)
        self.tonic_menu.configure(bg=colors.bg_active, fg=colors.text_primary, highlightthickness=0)
        self.tonic_menu.pack(side=tk.LEFT, padx=(0, spacing.md))
        tk.Label(
            selectors, text=i18n.translate("harmony.mode"), fg=colors.text_primary,
            bg=colors.bg_surface,
        ).pack(side=tk.LEFT, padx=(0, spacing.xs))
        self.mode_var = tk.StringVar(selectors, value="aeolian" if controller.session.is_minor else "ionian")
        self._mode_labels = {
            mode: i18n.translate(f"harmony.mode.{mode}")
            for mode in HARMONIC_MAP_MODES
        }
        self.mode_menu = tk.OptionMenu(
            selectors,
            tk.StringVar(selectors, value=self._mode_labels[self.mode_var.get()]),
            *(self._mode_labels[mode] for mode in HARMONIC_MAP_MODES),
            command=self._refresh_mode_choice,
        )
        self.mode_menu.configure(bg=colors.bg_active, fg=colors.text_primary, highlightthickness=0)
        self.mode_menu.pack(side=tk.LEFT)
        tk.Label(
            selectors, text=i18n.translate("harmony.chord_type"),
            bg=colors.bg_surface, fg=colors.text_primary,
        ).pack(side=tk.LEFT, padx=(spacing.md, spacing.xs))
        self.chord_type_var = tk.StringVar(selectors, value="seventh")
        for value, key in (("triad", "harmony.chord_type.triad"), ("seventh", "harmony.chord_type.seventh")):
            tk.Radiobutton(
                selectors,
                text=i18n.translate(key),
                variable=self.chord_type_var,
                value=value,
                command=self._refresh_map,
                bg=colors.bg_surface,
                fg=colors.text_primary,
                activebackground=colors.bg_surface,
                selectcolor=colors.harmonic_tonic,
            ).pack(side=tk.LEFT, padx=(0, spacing.xs))

        body = tk.Frame(self.window, bg=colors.bg_window)
        body.pack(fill=tk.BOTH, expand=True, padx=spacing.md, pady=(0, spacing.md))
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2)
        body.rowconfigure(0, weight=1)

        self.map_frame = theme.make_surface_card(body, radius=theme.corner_radius, padding=spacing.sm)
        self.map_frame.grid(row=0, column=0, sticky="nsew", padx=(0, spacing.sm))
        self.map_canvas = tk.Canvas(
            self.map_frame.inner, bg=colors.bg_surface, highlightthickness=0,
            takefocus=True,
        )
        self.map_canvas.pack(fill=tk.BOTH, expand=True)
        self.map_canvas.bind("<Configure>", lambda _event: self._draw_map())
        self.map_canvas.bind("<Left>", lambda event: self._move_selection(-1))
        self.map_canvas.bind("<Right>", lambda event: self._move_selection(1))
        self.map_canvas.bind("<Up>", lambda event: self._move_selection(-1))
        self.map_canvas.bind("<Down>", lambda event: self._move_selection(1))
        self.map_canvas.bind("<Return>", lambda event: self._apply_selected())
        self.node_list = tk.Listbox(
            self.map_frame.inner,
            height=7,
            exportselection=False,
            activestyle="dotbox",
            bg=colors.bg_surface,
            fg=colors.text_primary,
            selectbackground=colors.harmonic_tonic,
            selectforeground=colors.text_inverted,
            highlightthickness=2,
            highlightbackground=colors.bg_surface,
            highlightcolor=colors.border_focus,
            font=theme.font_spec(theme.typography.size_sm),
        )
        self.node_list.pack(fill=tk.X, pady=(spacing.xs, 0))
        self.node_list.bind("<<ListboxSelect>>", self._list_selection)
        self.node_list.bind("<Return>", lambda _event: self._apply_selected())
        self.legend = tk.Label(
            self.map_frame.inner,
            text=i18n.translate("harmony.legend"),
            bg=colors.bg_surface,
            fg=colors.text_secondary,
            font=theme.font_spec(theme.typography.size_sm),
            wraplength=200,
            justify=tk.LEFT,
        )
        self.legend.pack(fill=tk.X, pady=(spacing.xs, 0))
        self.legend.bind("<Configure>", lambda event: self.legend.configure(wraplength=event.width))
        create_button(
            self.map_frame.inner, text=i18n.translate("chord.types"), command=self._open_chord_types,
            bg=colors.bg_active, fg=colors.text_primary, hover_bg=colors.bg_surface_hover,
        ).pack(anchor=tk.W, pady=(spacing.xs, 0))

        detail_frame = theme.make_surface_card(body, radius=theme.corner_radius, padding=spacing.sm)
        detail_frame.grid(row=0, column=1, sticky="nsew")
        self.chord_keyboard = ChordKeyboardDiagram(detail_frame.inner, colors, theme.font_spec(10), height=104)
        self.chord_keyboard.configure(width=1)
        self.chord_keyboard.pack(fill=tk.X, pady=(0, spacing.sm))
        self.detail_text = tk.Text(
            detail_frame.inner, width=1, height=4, wrap=tk.WORD, relief=tk.FLAT, bd=0,
            bg=colors.bg_surface, fg=colors.text_primary,
            font=theme.font_spec(theme.typography.size_sm),
            padx=spacing.sm, pady=spacing.sm,
        )
        configure_readonly_preview(self.detail_text, colors)
        self.detail_text.pack(fill=tk.BOTH, expand=True)

        actions = tk.Frame(detail_frame.inner, bg=colors.bg_surface)
        actions.pack(fill=tk.X)
        self.preview_var = tk.BooleanVar(actions, value=True)
        tk.Label(
            actions, text=i18n.translate("harmony.preview_only"),
            bg=colors.bg_surface, fg=colors.text_secondary,
        ).pack(side=tk.LEFT)
        self.apply_button = create_button(
            actions, text=i18n.translate("harmony.apply"),
            command=self._apply_selected,
            bg=colors.border_focus, fg=readable_text(colors.border_focus),
            hover_bg=colors.border_focus, relief=tk.FLAT, padx=spacing.sm,
            state=tk.DISABLED,
        )
        self.apply_button.pack(side=tk.RIGHT)
        close_button = create_button(
            actions, text=i18n.translate("library.close"), command=self._close,
            bg=colors.bg_active, fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover, relief=tk.FLAT, padx=spacing.sm,
        )
        close_button.pack(side=tk.RIGHT, padx=(0, spacing.xs))

        self._refresh_map()
        self._show(self.map_canvas)

    def _close(self) -> None:
        ModalDialog._close(self)

    def _refresh_mode_choice(self, label: str) -> None:
        for mode, translated in self._mode_labels.items():
            if translated == label:
                self.mode_var.set(mode)
                self._refresh_map()
                return

    def _refresh_map(self, _value: str | None = None) -> None:
        try:
            if self.controller.session.convention == "DE":
                tonic = self.tonic_var.get()
                convert = {"C#": "Cis", "Eb": "Es", "F#": "Fis", "Ab": "As", "Bb": "B"}
                tonic = convert.get(tonic, tonic)
            else:
                tonic = self.tonic_var.get()
            self.harmonic_map = self.controller.set_harmonic_preview_context(
                tonic, self.mode_var.get(),
            )
        except Exception as exc:
            messagebox.showerror(
                self.i18n.translate("harmony.error.title"),
                self.i18n.translate("harmony.error.preview", error=exc),
                parent=self.window,
            )
            return
        self.selected_node = self.harmonic_map.nodes[0]
        self.node_list.delete(0, tk.END)
        for node in self.harmonic_map.nodes:
            symbol = node.seventh_symbol if self.chord_type_var.get() == "seventh" else node.symbol
            roman = node.roman_seventh if self.chord_type_var.get() == "seventh" else node.roman_triad
            self.node_list.insert(
                tk.END,
                f"{roman}  ·  {symbol}",
            )
        self.node_list.selection_clear(0, tk.END)
        self.node_list.selection_set(0)
        self.node_list.activate(0)
        self._draw_map()
        self._select_node(self.selected_node.degree)

    def _list_selection(self, _event: tk.Event | None = None) -> str:
        selection = self.node_list.curselection()
        if selection:
            self._select_node(selection[0] + 1)
        return "break"

    def _draw_map(self) -> None:
        canvas = self.map_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 300)
        height = max(canvas.winfo_height(), 300)
        colors = self.theme.colors
        nodes = self.harmonic_map.nodes
        positions = (
            (0.50, 0.18), (0.25, 0.32), (0.75, 0.32),
            (0.18, 0.58), (0.82, 0.58), (0.32, 0.82), (0.68, 0.82),
        )
        chord_type = getattr(self, "chord_type_var", None)
        use_seventh = chord_type is None or chord_type.get() == "seventh"
        radius = max(34, min(44, int(min(width, height) * 0.09)))
        for index, node in enumerate(nodes):
            x, y = positions[index]
            px, py = int(width * x), int(height * y)
            selected = self.selected_node is not None and node.degree == self.selected_node.degree
            symbol = node.seventh_symbol if use_seventh else node.symbol
            roman = node.roman_seventh if use_seventh else node.roman_triad
            tonic = node.relation == "TONIC"
            fill = colors.border_focus if tonic else colors.bg_active
            outline = (readable_text(fill) if tonic else colors.border_focus) if selected else colors.border
            oval = canvas.create_oval(px - radius, py - radius, px + radius, py + radius, fill=fill, outline=outline, width=3)
            symbol_text = canvas.create_text(
                px, py - 8, text=symbol,
                fill=readable_text(fill) if tonic else colors.text_primary,
                font=self.theme.font_spec(self.theme.typography.size_md, "bold"),
            )
            roman_text = canvas.create_text(
                px, py + 16, text=roman,
                fill=readable_text(fill) if tonic else colors.text_secondary,
                font=self.theme.font_spec(self.theme.typography.size_sm),
            )
            tag = f"node-{node.degree}"
            canvas.addtag_withtag(tag, oval)
            canvas.addtag_withtag(tag, symbol_text)
            canvas.addtag_withtag(tag, roman_text)
            canvas.tag_bind(tag, "<Button-1>", lambda _event, degree=node.degree: self._select_node(degree))

    def _move_selection(self, delta: int) -> str:
        if self.selected_node is None:
            degree = 1
        else:
            degree = self.selected_node.degree - 1
            degree = (degree + delta) % 7 + 1
        self._select_node(degree)
        return "break"

    def _select_node(self, degree: int) -> None:
        self.selected_node = next(node for node in self.harmonic_map.nodes if node.degree == degree)
        if 0 <= degree - 1 < self.node_list.size():
            self.node_list.selection_clear(0, tk.END)
            self.node_list.selection_set(degree - 1)
            self.node_list.activate(degree - 1)
            self.node_list.see(degree - 1)
        chord_type = self.chord_type_var.get()
        symbol = self.selected_node.seventh_symbol if chord_type == "seventh" else self.selected_node.symbol
        self.controller.set_preview_chord(
            symbol,
            chord_type=chord_type,
            source="harmonic_map",
        )
        self.apply_button.configure(state=tk.NORMAL)
        t = self.i18n.translate
        notes = self.chord_keyboard.set_chord(
            symbol, self.controller.session.convention, self.harmonic_map.tonic, self.harmonic_map.mode,
        )
        text = f"{symbol}  ·  {notes}\n{t('guided.diagram_hint')}"
        self.detail_text.configure(state=tk.NORMAL)
        self.detail_text.delete("1.0", tk.END)
        self.detail_text.insert("1.0", text)
        self.detail_text.configure(state=tk.DISABLED)
        self._draw_map()

    def _open_chord_types(self) -> ChordTypesDialog:
        preview = self.controller.musical_preview
        return ChordTypesDialog(
            self.window, self.theme, self.i18n.translate, self.controller.session.convention,
            preview.selected_symbol or preview.tonic, self._add_catalog_chord, "harmony.apply",
        )

    def _add_catalog_chord(self, symbol: str) -> None:
        self.controller.add_chord(symbol)
        if self.on_project_change is not None:
            self.on_project_change(len(self.controller.session.chords) - 1)
        self._refresh_map()

    def _apply_selected(self, _event: tk.Event | None = None) -> str:
        if self.selected_node is None:
            return "break"
        try:
            symbol = self.controller.apply_harmonic_chord()
        except (ValueError, Exception) as exc:
            messagebox.showerror(
                self.i18n.translate("harmony.error.title"),
                self.i18n.translate("harmony.error.apply", error=exc),
                parent=self.window,
            )
            return "break"
        if self.on_project_change is not None:
            self.on_project_change(len(self.controller.session.chords) - 1)
        self.detail_text.configure(state=tk.NORMAL)
        self.detail_text.insert(tk.END, "\n\n" + self.i18n.translate("harmony.added", symbol=symbol))
        self.detail_text.configure(state=tk.DISABLED)
        return "break"
