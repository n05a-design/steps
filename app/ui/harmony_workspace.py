"""Integrated harmonic exploration workspace for composition."""

from __future__ import annotations

import tkinter as tk
from typing import Callable

from app.i18n import LocaleManager
from app.ui.dialog_support import configure_readonly_preview
from app.ui.keyboard_view import PianoKeyboardCanvas
from app.ui.session_controller import ProgressionSessionController
from app.ui.theme import ThemeManager, create_button
from src.steps.keyboard.workbench import KeyboardMode, KeyboardWorkbench
from src.steps.progression.harmonic_map import (
    HARMONIC_MAP_MODES,
    HarmonicMapNode,
    harmonic_relationships,
)


TONIC_OPTIONS = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")
TONIC_OPTIONS_DE = ("C", "Cis", "D", "Es", "E", "F", "Fis", "G", "As", "A", "B", "H")


class HarmonyWorkspace(tk.Frame):
    """Embedded map, progression and instrument workspace without project mutation."""

    def __init__(
        self,
        parent: tk.Misc,
        controller: ProgressionSessionController,
        i18n: LocaleManager,
        theme: ThemeManager,
        on_project_change: Callable[[int | None], None] | None = None,
    ) -> None:
        super().__init__(parent, bg=theme.colors.bg_window)
        self.controller = controller
        self.i18n = i18n
        self.theme = theme
        self.on_project_change = on_project_change
        self.selected_node: HarmonicMapNode | None = None
        self._project_listener = self._refresh
        self._preview_listener = self._refresh_preview
        self.controller.add_listener(self._project_listener)
        self.controller.add_preview_listener(self._preview_listener)
        self.bind("<Destroy>", self._unsubscribe, add="+")
        self._build()
        self._refresh_map()
        self._refresh()

    def _unsubscribe(self, event: tk.Event) -> None:
        if event.widget is self:
            self.controller.remove_listener(self._project_listener)
            self.controller.remove_preview_listener(self._preview_listener)

    def _build(self) -> None:
        colors = self.theme.colors
        sp = self.theme.spacing
        context = tk.Frame(self, bg=colors.bg_surface, padx=sp.sm, pady=sp.sm)
        context.pack(fill=tk.X, padx=sp.sm, pady=(sp.sm, sp.xs))

        tk.Label(context, text=self.i18n.translate("harmony.project_context"),
                 bg=colors.bg_surface, fg=colors.text_secondary).pack(side=tk.LEFT)
        self.project_context_label = tk.Label(context, text="", bg=colors.bg_surface, fg=colors.text_primary)
        self.project_context_label.pack(side=tk.LEFT, padx=(sp.xs, sp.md))

        tk.Label(context, text=self.i18n.translate("harmony.tonic"),
                 bg=colors.bg_surface, fg=colors.text_primary).pack(side=tk.LEFT)
        tonic_options = TONIC_OPTIONS_DE if self.controller.session.convention == "DE" else TONIC_OPTIONS
        preview = self.controller.musical_preview
        self.tonic_var = tk.StringVar(context, value=preview.tonic)
        tk.OptionMenu(context, self.tonic_var, *tonic_options, command=self._refresh_map).pack(
            side=tk.LEFT, padx=(sp.xs, sp.md)
        )
        tk.Label(context, text=self.i18n.translate("harmony.mode"),
                 bg=colors.bg_surface, fg=colors.text_primary).pack(side=tk.LEFT)
        self.mode_var = tk.StringVar(context, value=preview.mode)
        mode_labels = {
            mode: self.i18n.translate(f"harmony.mode.{mode}")
            for mode in HARMONIC_MAP_MODES
        }
        display_mode = tk.StringVar(context, value=mode_labels[preview.mode])
        tk.OptionMenu(
            context,
            display_mode,
            *(mode_labels[mode] for mode in HARMONIC_MAP_MODES),
            command=lambda label: self._set_mode_label(label, mode_labels),
        ).pack(side=tk.LEFT, padx=(sp.xs, sp.md))

        tk.Label(context, text=self.i18n.translate("harmony.chord_type"),
                 bg=colors.bg_surface, fg=colors.text_primary).pack(side=tk.LEFT)
        self.chord_type_var = tk.StringVar(context, value=preview.chord_type)
        for value, key in (("triad", "harmony.chord_type.triad"),
                           ("seventh", "harmony.chord_type.seventh")):
            tk.Radiobutton(
                context, text=self.i18n.translate(key),
                variable=self.chord_type_var, value=value,
                command=self._refresh_map,
                bg=colors.bg_surface, fg=colors.text_primary,
                activebackground=colors.bg_surface,
                selectcolor=colors.harmonic_tonic,
            ).pack(side=tk.LEFT)

        body = tk.PanedWindow(self, orient=tk.HORIZONTAL, bg=colors.bg_window,
                              sashwidth=sp.sm, sashrelief=tk.FLAT)
        body.pack(fill=tk.BOTH, expand=True, padx=sp.sm, pady=(0, sp.sm))

        left = tk.Frame(body, bg=colors.bg_window)
        body.add(left, minsize=420)
        map_card = self.theme.make_surface_card(left, radius=self.theme.corner_radius, padding=sp.sm)
        map_card.pack(fill=tk.BOTH, expand=True)
        self.map_canvas = tk.Canvas(map_card.inner, bg=colors.bg_surface, highlightthickness=0, takefocus=True)
        self.map_canvas.pack(fill=tk.BOTH, expand=True)
        self.map_canvas.bind("<Configure>", lambda _event: self._draw_map())
        self.map_canvas.bind("<Left>", lambda _event: self._move_selection(-1))
        self.map_canvas.bind("<Right>", lambda _event: self._move_selection(1))
        self.map_canvas.bind("<Up>", lambda _event: self._move_selection(-1))
        self.map_canvas.bind("<Down>", lambda _event: self._move_selection(1))

        self.node_list = tk.Listbox(
            map_card.inner, height=7, exportselection=False, activestyle="dotbox",
            bg=colors.bg_surface, fg=colors.text_primary,
            selectbackground=colors.harmonic_tonic, selectforeground=colors.text_inverted,
            highlightthickness=2, highlightbackground=colors.bg_surface,
            highlightcolor=colors.border_focus,
            font=self.theme.font_spec(self.theme.typography.size_sm),
        )
        self.node_list.pack(fill=tk.X)
        self.node_list.bind("<<ListboxSelect>>", self._list_selection)
        self.node_list.bind("<Return>", lambda _event: self._apply_append())

        right = tk.Frame(body, bg=colors.bg_window)
        body.add(right, minsize=280)
        detail_card = self.theme.make_surface_card(right, radius=self.theme.corner_radius, padding=sp.sm)
        detail_card.pack(fill=tk.X)
        self.detail_text = tk.Text(
            detail_card.inner, wrap=tk.WORD, relief=tk.FLAT, bd=0,
            bg=colors.bg_surface, fg=colors.text_primary,
            font=self.theme.font_spec(self.theme.typography.size_sm),
        )
        configure_readonly_preview(self.detail_text, colors)
        self.detail_text.pack(fill=tk.BOTH, expand=True)

        actions = tk.Frame(detail_card.inner, bg=colors.bg_surface)
        actions.pack(fill=tk.X)
        self.append_button = create_button(
            actions, text=self.i18n.translate("harmony.action.append"),
            command=self._apply_append, bg=colors.harmonic_tonic,
            fg=colors.text_inverted, hover_bg=colors.harmonic_tonic,
        )
        self.append_button.pack(side=tk.LEFT, padx=(0, sp.xs))
        self.replace_button = create_button(
            actions, text=self.i18n.translate("harmony.action.replace"),
            command=self._apply_replace, bg=colors.bg_active,
            fg=colors.text_primary, hover_bg=colors.bg_surface_hover,
        )
        self.replace_button.pack(side=tk.LEFT)

        keyboard_card = self.theme.make_surface_card(right, radius=self.theme.corner_radius, padding=sp.sm)
        keyboard_card.pack(fill=tk.BOTH, expand=True, pady=(sp.sm, 0))
        self.keyboard_label = tk.Label(
            keyboard_card.inner, text="", bg=colors.bg_surface, fg=colors.text_secondary,
            font=self.theme.font_spec(self.theme.typography.size_sm),
        )
        self.keyboard_label.pack(fill=tk.X)
        self.workbench = KeyboardWorkbench(lambda: self.controller.session)
        self.workbench.mode = KeyboardMode.HARMONIC_PREVIEW
        self.workbench.show_scale = True
        self.workbench.scale_root = preview.tonic
        self.workbench.scale_name = preview.mode
        self.keyboard = PianoKeyboardCanvas(
            keyboard_card.inner, colors,
            self.theme.font_spec(self.theme.typography.size_sm),
            height=150,
        )
        self.keyboard.pack(fill=tk.BOTH, expand=True)

    def _set_mode_label(self, label: str, mode_labels: dict[str, str]) -> None:
        for mode, translated in mode_labels.items():
            if translated == label:
                self.mode_var.set(mode)
                self._refresh_map()
                return

    def _refresh_map(self, _value: str | None = None) -> None:
        try:
            tonic = self.tonic_var.get()
            harmonic_map = self.controller.set_harmonic_preview_context(
                tonic, self.mode_var.get(),
            )
        except (ValueError, Exception) as exc:
            self.detail_text.configure(state=tk.NORMAL)
            self.detail_text.delete("1.0", tk.END)
            self.detail_text.insert("1.0", str(exc))
            self.detail_text.configure(state=tk.DISABLED)
            return
        self.harmonic_map = harmonic_map
        self.selected_node = harmonic_map.nodes[0]
        self.node_list.delete(0, tk.END)
        for node in harmonic_map.nodes:
            symbol = node.seventh_symbol if self.chord_type_var.get() == "seventh" else node.symbol
            roman = node.roman_seventh if self.chord_type_var.get() == "seventh" else node.roman_triad
            self.node_list.insert(tk.END, f"{roman}  ·  {symbol}")
        self.node_list.selection_set(0)
        self.node_list.activate(0)
        self._select_node(1)

    def _refresh_preview(self) -> None:
        if hasattr(self, "detail_text"):
            self._refresh_keyboard()

    def _refresh(self) -> None:
        session = self.controller.session
        project_key = f"{session.key_root} {'m' if session.is_minor else ''}".strip()
        if hasattr(self, "project_context_label"):
            self.project_context_label.configure(text=project_key)
        preview = self.controller.musical_preview
        if hasattr(self, "tonic_var") and preview.source == "project":
            self.tonic_var.set(preview.tonic)
            self.mode_var.set(preview.mode)
            self.chord_type_var.set(preview.chord_type)
            self._refresh_map()
        if hasattr(self, "workbench"):
            self.workbench.sync()
            self.workbench.scale_root = self.controller.musical_preview.tonic
            self.workbench.scale_name = self.controller.musical_preview.mode
        self._refresh_keyboard()

    def _list_selection(self, _event: tk.Event | None = None) -> str:
        selection = self.node_list.curselection()
        if selection:
            self._select_node(selection[0] + 1)
        return "break"

    def _move_selection(self, delta: int) -> str:
        degree = 1 if self.selected_node is None else self.selected_node.degree
        self._select_node((degree - 1 + delta) % 7 + 1)
        return "break"

    def _select_node(self, degree: int) -> None:
        self.selected_node = next(node for node in self.harmonic_map.nodes if node.degree == degree)
        chord_type = self.chord_type_var.get()
        symbol = self.selected_node.seventh_symbol if chord_type == "seventh" else self.selected_node.symbol
        roman = self.selected_node.roman_seventh if chord_type == "seventh" else self.selected_node.roman_triad
        self.controller.set_preview_chord(symbol, chord_type=chord_type, source="harmonic_map")
        if 0 <= degree - 1 < self.node_list.size():
            self.node_list.selection_clear(0, tk.END)
            self.node_list.selection_set(degree - 1)
            self.node_list.see(degree - 1)
        t = self.i18n.translate
        common = " · ".join(str(pc) for pc in self.selected_node.pitch_classes)
        shared = harmonic_relationships(self.harmonic_map, degree, chord_type=chord_type)
        relationship_text = ", ".join(
            f"{item.to_degree}: {item.shared_count}" for item in shared
        )
        text = "\n".join((
            t("harmony.detail.degree", roman=roman),
            t("harmony.detail.symbol", symbol=symbol),
            t("harmony.detail.relation", relation=t(f"harmony.relation.{self.selected_node.relation.lower()}")),
            t("harmony.detail.pcs", pcs=common),
            t("harmony.detail.scale", scale=" - ".join(self.harmonic_map.scale_notes)),
            t("harmony.detail.shared", relationships=relationship_text),
        ))
        self.detail_text.configure(state=tk.NORMAL)
        self.detail_text.delete("1.0", tk.END)
        self.detail_text.insert("1.0", text)
        self.detail_text.configure(state=tk.DISABLED)
        self.workbench.preview_symbol = symbol
        self.workbench.show_scale = True
        self.workbench.scale_root = self.harmonic_map.tonic
        self.workbench.scale_name = self.harmonic_map.mode
        self._draw_map()
        self._refresh_keyboard()

    def _draw_map(self) -> None:
        canvas = self.map_canvas
        canvas.delete("all")
        width = max(canvas.winfo_width(), 300)
        height = max(canvas.winfo_height(), 300)
        colors = self.theme.colors
        nodes = self.harmonic_map.nodes
        positions = (
            (0.50, 0.16), (0.25, 0.31), (0.75, 0.31),
            (0.18, 0.58), (0.82, 0.58), (0.32, 0.82), (0.68, 0.82),
        )
        radius = max(34, min(44, int(min(width, height) * 0.09)))
        use_seventh = self.chord_type_var.get() == "seventh"
        if self.selected_node is not None:
            sx, sy = int(width * positions[self.selected_node.degree - 1][0]), int(height * positions[self.selected_node.degree - 1][1])
            shared = harmonic_relationships(self.harmonic_map, self.selected_node.degree, chord_type=self.chord_type_var.get())
            shared_degrees = {item.to_degree for item in shared if item.shared_count > 0}
            for degree in shared_degrees:
                x, y = positions[degree - 1]
                canvas.create_line(sx, sy, int(width * x), int(height * y),
                                   fill=colors.harmonic_minor, width=2,
                                   dash=(4, 4), tags=("relationship",))
        canvas.tag_lower("relationship")
        for index, node in enumerate(nodes):
            x, y = positions[index]
            px, py = int(width * x), int(height * y)
            selected = self.selected_node is not None and node.degree == self.selected_node.degree
            symbol = node.seventh_symbol if use_seventh else node.symbol
            roman = node.roman_seventh if use_seventh else node.roman_triad
            fill = colors.harmonic_tonic if selected else (
                colors.harmonic_dominant if node.relation == "TONIC" else colors.bg_active
            )
            oval = canvas.create_oval(px - radius, py - radius, px + radius, py + radius,
                                      fill=fill, outline=colors.border_focus if selected else colors.card_border,
                                      width=3)
            symbol_text = canvas.create_text(px, py - 8, text=symbol,
                                             fill=colors.text_inverted if selected or node.relation == "TONIC" else colors.text_primary,
                                             font=self.theme.font_spec(self.theme.typography.size_md, "bold"))
            roman_text = canvas.create_text(px, py + 16, text=roman,
                                            fill=colors.text_inverted if selected or node.relation == "TONIC" else colors.text_secondary,
                                            font=self.theme.font_spec(self.theme.typography.size_sm))
            tag = f"node-{node.degree}"
            for item in (oval, symbol_text, roman_text):
                canvas.addtag_withtag(tag, item)
            canvas.tag_bind(tag, "<Button-1>",
                            lambda _event, degree=node.degree: self._select_node(degree))

    def _refresh_keyboard(self) -> None:
        if not hasattr(self, "keyboard"):
            return
        preview = self.controller.musical_preview
        if preview.selected_symbol:
            self.workbench.preview_symbol = preview.selected_symbol
            self.keyboard_label.configure(
                text=self.i18n.translate(
                    "harmony.keyboard.preview",
                    symbol=preview.selected_symbol,
                )
            )
        else:
            self.workbench.preview_symbol = None
            self.keyboard_label.configure(text=self.i18n.translate("harmony.keyboard.harmonic_preview"))
        self.workbench.sync()
        self.keyboard.set_model(self.workbench.view_model())

    def _apply_append(self, _event: tk.Event | None = None) -> str:
        try:
            symbol = self.controller.apply_harmonic_chord()
        except (IndexError, ValueError, Exception) as exc:
            self.detail_text.configure(state=tk.NORMAL)
            self.detail_text.insert(tk.END, "\n\n" + str(exc))
            self.detail_text.configure(state=tk.DISABLED)
            return "break"
        if self.on_project_change is not None:
            self.on_project_change(len(self.controller.session.chords) - 1)
        self.detail_text.configure(state=tk.NORMAL)
        self.detail_text.insert(tk.END, "\n\n" + self.i18n.translate("harmony.added", symbol=symbol))
        self.detail_text.configure(state=tk.DISABLED)
        return "break"

    def _apply_replace(self, _event: tk.Event | None = None) -> str:
        try:
            selected = self.controller.session.chords[
                self.workbench.selected_index
            ] if self.workbench.selected_index is not None else None
            if selected is None:
                raise ValueError("No progression event is selected.")
            symbol = self.controller.replace_harmonic_chord(self.workbench.selected_index)
        except (IndexError, ValueError, Exception) as exc:
            self.detail_text.configure(state=tk.NORMAL)
            self.detail_text.insert(tk.END, "\n\n" + str(exc))
            self.detail_text.configure(state=tk.DISABLED)
            return "break"
        if self.on_project_change is not None:
            self.on_project_change(self.workbench.selected_index)
        self.detail_text.configure(state=tk.NORMAL)
        self.detail_text.insert(tk.END, "\n\n" + self.i18n.translate("harmony.replaced", symbol=symbol))
        self.detail_text.configure(state=tk.DISABLED)
        return "break"
