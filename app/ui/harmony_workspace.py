"""Integrated harmonic exploration workspace for composition."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable

from app.i18n import LocaleManager
from app.ui.chord_types_dialog import ChordTypesDialog
from app.ui.dialog_support import configure_readonly_preview
from app.ui.ecosystem import BentoViewport, bento_context
from app.ui.keyboard_dock import ChordKeyboardDiagram, voicing_note_labels
from app.ui.keyboard_view import readable_text
from app.ui.instrument_panel import InstrumentPanel
from app.ui.piano_roll import PianoRoll, TickViewport
from app.ui.session_controller import ProgressionSessionController
from app.ui.theme import ThemeManager, create_button
from src.steps.keyboard.workbench import KeyboardMode, KeyboardWorkbench
from src.steps.keyboard.voicing_inspector import inspect_voicing
from src.steps.progression.session import ProgressionSession
from src.steps.theory.exceptions import MusicTheoryError
from src.steps.progression.advanced_harmony import (
    AdvancedHarmonyCandidate,
    build_advanced_harmony_candidates,
)
from src.steps.progression.harmonic_map import (
    HARMONIC_MAP_MODES,
    HarmonicMapNode,
    harmonic_relationships,
)


# Canonical tonic lists live in the Tk-free domain (E11-B1); names kept for importers.
from src.steps.theory.keys import KeySelection, TONIC_OPTIONS_DE, TONIC_OPTIONS_INT as TONIC_OPTIONS, tonic_options


class HarmonyWorkspace(BentoViewport):
    """Embedded map, progression and instrument workspace without project mutation."""

    def __init__(
        self,
        parent: tk.Misc,
        controller: ProgressionSessionController,
        i18n: LocaleManager,
        theme: ThemeManager,
        on_project_change: Callable[[int | None], None] | None = None,
    ) -> None:
        super().__init__(parent, bento_context(theme, parent))
        self.controller = controller
        self.i18n = i18n
        self.theme = theme
        self.on_project_change = on_project_change
        self.selected_node: HarmonicMapNode | None = None
        self._restore_scroll_job: str | None = None
        self._project_listener = self._refresh
        self._preview_listener = self._refresh_preview
        self._build()
        self._refresh_map()
        self._refresh()
        self.bind_scrolling()
        self.controller.add_listener(self._project_listener)
        self.controller.add_preview_listener(self._preview_listener)
        self.bind("<Destroy>", self._unsubscribe, add="+")

    def _unsubscribe(self, event: tk.Event) -> None:
        if event.widget is self:
            self.controller.remove_listener(self._project_listener)
            self.controller.remove_preview_listener(self._preview_listener)
            if self._restore_scroll_job is not None:
                self.after_cancel(self._restore_scroll_job)

    def set_theme(self, roles) -> None:
        scroll = self.canvas.yview()[0]
        relationship = self.relationship_var.get()
        origin = self.origin_mode_var.get()
        semitones, replacement = self.variation_semitones.get(), self.variation_replacement.get()
        preview = self.controller.musical_preview
        for child in self.content.winfo_children():
            child.destroy()
        super().set_theme(roles)
        self._build(relationship, origin)
        self.variation_semitones.set(semitones)
        self.variation_replacement.set(replacement)
        self._refresh()
        self._refresh_map()
        if relationship == "diatonic":
            for node in self.harmonic_map.nodes:
                symbol = node.seventh_symbol if preview.chord_type == "seventh" else node.symbol
                if symbol == preview.selected_symbol:
                    self._select_node(node.degree)
                    break
        else:
            for index, candidate in enumerate(self.advanced_candidates):
                if candidate.symbol == preview.selected_symbol:
                    self.candidate_list.selection_clear(0, tk.END)
                    self.candidate_list.selection_set(index)
                    self._select_candidate(index)
                    break
        self._refresh_preview()
        self.bind_scrolling()
        if self._restore_scroll_job is not None:
            self.after_cancel(self._restore_scroll_job)
        self._restore_scroll_job = self.after_idle(self._restore_scroll, scroll)

    def _restore_scroll(self, fraction: float) -> None:
        self._restore_scroll_job = None
        self.canvas.yview_moveto(fraction)

    def _build(self, relationship="diatonic", origin_mode="aeolian") -> None:
        colors = self.theme.colors
        sp = self.theme.spacing
        tokens = self.context.tokens
        margin = tokens.grid_margin
        card_insets = {"inner_pad_x": tokens.card_padding_x, "inner_pad_y": tokens.card_padding_y}
        context_card = self.theme.make_surface_card(
            self.content, radius=self.theme.corner_radius, auto_height=True, **card_insets,
        )
        context_card.pack(fill=tk.X, padx=margin, pady=(margin, sp.md))
        context = context_card.inner
        context_primary = tk.Frame(context, bg=colors.bg_surface)
        context_primary.pack(fill=tk.X)
        context_secondary = tk.Frame(context, bg=colors.bg_surface)
        context_secondary.pack(fill=tk.X, pady=(sp.xs, 0))

        project_row = tk.Frame(context, bg=colors.bg_surface)
        project_row.pack(fill=tk.X, before=context_primary, pady=(0, sp.xs))
        tk.Label(project_row, text=self.i18n.translate("harmony.project_context"),
                 bg=colors.bg_surface, fg=colors.text_secondary).pack(side=tk.LEFT)
        self.project_context_label = tk.Label(project_row, text="", bg=colors.bg_surface, fg=colors.text_primary)
        self.project_context_label.pack(side=tk.LEFT, padx=(sp.xs, sp.md))

        tk.Label(context_primary, text=self.i18n.translate("harmony.preview_tonic"),
                 bg=colors.border_focus, fg=readable_text(colors.border_focus),
                 padx=sp.xs, pady=sp.xs).pack(side=tk.LEFT)
        preview = self.controller.musical_preview
        options = tonic_options(self.controller.session.convention, preview.tonic)
        self.tonic_var = tk.StringVar(context_primary, value=preview.tonic)
        self.tonic_picker = ttk.Combobox(
            context_primary, textvariable=self.tonic_var, values=options, state="readonly", width=8,
        )
        self.tonic_picker.pack(side=tk.LEFT, padx=(sp.xs, sp.md))
        self.tonic_picker.bind("<<ComboboxSelected>>", self._refresh_map)
        tk.Label(context_primary, text=self.i18n.translate("harmony.mode"),
                 bg=colors.bg_surface, fg=colors.text_primary).pack(side=tk.LEFT)
        self.mode_var = tk.StringVar(context_primary, value=preview.mode)
        mode_labels = {
            mode: self.i18n.translate(f"harmony.mode.{mode}")
            for mode in HARMONIC_MAP_MODES
        }
        self.mode_display = tk.StringVar(context_primary, value=mode_labels[preview.mode])
        tk.OptionMenu(
            context_primary,
            self.mode_display,
            *(mode_labels[mode] for mode in HARMONIC_MAP_MODES),
            command=lambda label: self._set_mode_label(label, mode_labels),
        ).pack(side=tk.LEFT, padx=(sp.xs, sp.md))

        tk.Label(context_primary, text=self.i18n.translate("harmony.chord_type"),
                 bg=colors.bg_surface, fg=colors.text_primary).pack(side=tk.LEFT)
        self.chord_type_var = tk.StringVar(context_primary, value=preview.chord_type)
        for value, key in (("triad", "harmony.chord_type.triad"),
                           ("seventh", "harmony.chord_type.seventh")):
            tk.Radiobutton(
                context_primary, text=self.i18n.translate(key),
                variable=self.chord_type_var, value=value,
                command=self._refresh_map,
                bg=colors.bg_surface, fg=colors.text_primary,
                activebackground=colors.bg_surface,
                selectcolor=colors.harmonic_tonic,
            ).pack(side=tk.LEFT)
        tk.Label(
            context_secondary,
            text=self.i18n.translate("harmony.relationship"),
            bg=colors.bg_surface,
            fg=colors.text_primary,
        ).pack(side=tk.LEFT, padx=(0, sp.xs))
        self.relationship_var = tk.StringVar(context_secondary, value=relationship)
        relationship_labels = (
            ("diatonic", "harmony.relationship.diatonic"),
            ("secondary_dominants", "harmony.relationship.secondary"),
            ("modal_interchange", "harmony.relationship.modal"),
        )
        self.relationship_labels = {
            value: self.i18n.translate(key)
            for value, key in relationship_labels
        }
        relationship_display = tk.StringVar(
            context_secondary,
            value=self.relationship_labels[relationship],
        )
        self.relationship_menu = tk.OptionMenu(
            context_secondary,
            relationship_display,
            *(self.relationship_labels[value] for value, _key in relationship_labels),
            command=self._set_relationship,
        )
        self.relationship_menu.configure(
            bg=colors.bg_active,
            fg=colors.text_primary,
            highlightthickness=0,
        )
        self.relationship_menu.pack(side=tk.LEFT)
        tk.Label(
            context_secondary,
            text=self.i18n.translate("harmony.origin_mode"),
            bg=colors.bg_surface,
            fg=colors.text_primary,
        ).pack(side=tk.LEFT, padx=(sp.md, sp.xs))
        self.origin_mode_var = tk.StringVar(context_secondary, value=origin_mode)
        origin_labels = {
            mode: self.i18n.translate(f"harmony.mode.{mode}")
            for mode in HARMONIC_MAP_MODES
        }
        origin_display = tk.StringVar(context_secondary, value=origin_labels[origin_mode])
        self._origin_labels = origin_labels
        self.origin_mode_menu = tk.OptionMenu(
            context_secondary,
            origin_display,
            *(origin_labels[mode] for mode in HARMONIC_MAP_MODES),
            command=self._set_origin_mode,
        )
        self.origin_mode_menu.configure(
            bg=colors.bg_active,
            fg=colors.text_primary,
            highlightthickness=0,
        )
        self.origin_mode_menu.pack(side=tk.LEFT)
        create_button(
            context_secondary, text=self.i18n.translate("chord.types"),
            command=self._open_chord_types, bg=colors.bg_active, fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
        ).pack(side=tk.LEFT, padx=(sp.sm, 0))

        variation_row = tk.Frame(context, bg=colors.bg_surface)
        variation_row.pack(fill=tk.X, pady=(sp.sm, 0))
        variation_actions = tk.Frame(context, bg=colors.bg_surface)
        variation_actions.pack(fill=tk.X, pady=(sp.xs, 0))
        tk.Label(
            variation_row,
            text=self.i18n.translate("harmony.variation.transpose"),
            bg=colors.bg_surface,
            fg=colors.text_primary,
        ).pack(side=tk.LEFT, padx=(0, sp.xs))
        self.variation_semitones = tk.StringVar(variation_row, value="0")
        tk.Spinbox(
            variation_row,
            from_=-12,
            to=12,
            width=4,
            textvariable=self.variation_semitones,
            bg=colors.bg_surface,
            fg=colors.text_primary,
        ).pack(side=tk.LEFT)

        tk.Label(
            variation_row,
            text=self.i18n.translate("harmony.variation.replace"),
            bg=colors.bg_surface,
            fg=colors.text_primary,
        ).pack(side=tk.LEFT, padx=(sp.sm, sp.xs))
        self.variation_replacement = tk.StringVar(variation_row, value="")
        tk.Entry(
            variation_row,
            textvariable=self.variation_replacement,
            width=8,
            bg=colors.bg_surface,
            fg=colors.text_primary,
        ).pack(side=tk.LEFT)

        create_button(
            variation_actions,
            text=self.i18n.translate("harmony.variation.preview"),
            command=self._create_variation,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
        ).pack(side=tk.LEFT, padx=(0, sp.xs))
        self.variation_apply_button = create_button(
            variation_actions,
            text=self.i18n.translate("harmony.variation.apply"),
            command=self._apply_variation,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
        )
        self.variation_apply_button.configure(state=tk.DISABLED)
        self.variation_apply_button.pack(side=tk.LEFT, padx=(0, sp.xs))
        self.variation_discard_button = create_button(
            variation_actions,
            text=self.i18n.translate("harmony.variation.discard"),
            command=self._discard_variation,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
        )
        self.variation_discard_button.configure(state=tk.DISABLED)
        self.variation_discard_button.pack(side=tk.LEFT)

        body = tk.PanedWindow(self.content, orient=tk.HORIZONTAL, bg=colors.bg_window,
                              sashwidth=sp.md, sashrelief=tk.FLAT)
        body.pack(fill=tk.BOTH, expand=True, padx=margin, pady=(0, margin))

        left = tk.Frame(body, bg=colors.bg_window)
        body.add(left, minsize=290, stretch="always")
        map_card = self.theme.make_surface_card(left, radius=self.theme.corner_radius, **card_insets)
        map_card.pack(fill=tk.BOTH, expand=True)
        self.map_canvas = tk.Canvas(map_card.inner, width=290, height=300, bg=colors.bg_surface, highlightthickness=0, takefocus=True)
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
        self.candidate_list = tk.Listbox(
            map_card.inner,
            height=7,
            exportselection=False,
            activestyle="dotbox",
            bg=colors.bg_surface,
            fg=colors.text_primary,
            selectbackground=colors.harmonic_dominant,
            selectforeground=colors.text_inverted,
            highlightthickness=2,
            highlightbackground=colors.bg_surface,
            highlightcolor=colors.border_focus,
            font=self.theme.font_spec(self.theme.typography.size_sm),
        )
        self.candidate_list.bind("<<ListboxSelect>>", self._candidate_selection)
        self.candidate_list.bind("<Return>", lambda _event: self._apply_append())

        right = tk.Frame(body, bg=colors.bg_window)
        body.add(right, minsize=290, stretch="always")
        detail_card = self.theme.make_surface_card(right, radius=self.theme.corner_radius, auto_height=True, **card_insets)
        detail_card.pack(fill=tk.X)
        self.chord_keyboard = ChordKeyboardDiagram(detail_card.inner, colors, self.theme.font_spec(10), height=92)
        self.chord_keyboard.configure(width=1)
        self.chord_keyboard.pack(fill=tk.X, pady=(0, sp.sm))
        self.detail_text = tk.Text(
            detail_card.inner, width=1, height=4, wrap=tk.WORD, relief=tk.FLAT, bd=0,
            bg=colors.bg_surface, fg=colors.text_primary,
            font=self.theme.font_spec(self.theme.typography.size_sm),
        )
        configure_readonly_preview(self.detail_text, colors)
        self.detail_text.pack(fill=tk.X)

        actions = tk.Frame(detail_card.inner, bg=colors.bg_surface)
        actions.pack(fill=tk.X)
        self.append_button = create_button(
            actions, text=self.i18n.translate("harmony.action.append"),
            command=self._apply_append, bg=colors.border_focus,
            fg=readable_text(colors.border_focus), hover_bg=colors.border_focus,
        )
        self.append_button.pack(side=tk.LEFT, padx=(0, sp.xs))
        self.insert_button = create_button(
            actions,
            text=self.i18n.translate("harmony.action.insert"),
            command=self._apply_insert,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
        )
        self.insert_button.pack(side=tk.LEFT, padx=(0, sp.xs))
        self.replace_button = create_button(
            actions, text=self.i18n.translate("harmony.action.replace"),
            command=self._apply_replace, bg=colors.bg_active,
            fg=colors.text_primary, hover_bg=colors.bg_surface_hover,
        )
        self.replace_button.pack(side=tk.LEFT)

        self.variation_message = tk.Label(
            detail_card.inner, bg=colors.bg_surface, fg=colors.text_secondary,
            justify=tk.LEFT, anchor=tk.W,
        )
        self.variation_message.bind("<Configure>", lambda event: self.variation_message.configure(wraplength=event.width))
        self.variation_rolls = tk.Frame(detail_card.inner, bg=colors.bg_surface)
        tk.Label(
            self.variation_rolls,
            text=self.i18n.translate("harmony.variation.original", symbols=""),
            bg=colors.bg_surface,
            fg=colors.text_secondary,
            font=self.theme.font_spec(self.theme.typography.size_sm),
        ).pack(anchor=tk.W)
        self.original_variation_roll = PianoRoll(
            self.variation_rolls,
            colors,
            self.theme.font_spec(self.theme.typography.size_sm),
        )
        self.original_variation_roll.configure(height=80)
        self.original_variation_roll.pack(fill=tk.X)

        tk.Label(
            self.variation_rolls,
            text=self.i18n.translate("harmony.variation.alternative", symbols=""),
            bg=colors.bg_surface,
            fg=colors.text_secondary,
            font=self.theme.font_spec(self.theme.typography.size_sm),
        ).pack(anchor=tk.W)
        self.alternative_variation_roll = PianoRoll(
            self.variation_rolls,
            colors,
            self.theme.font_spec(self.theme.typography.size_sm),
        )
        self.alternative_variation_roll.configure(height=80)
        self.alternative_variation_roll.pack(fill=tk.X)

        for roll in (self.original_variation_roll, self.alternative_variation_roll):
            roll.bind("<Configure>", self._on_variation_roll_resize)

        keyboard_card = self.theme.make_surface_card(right, radius=self.theme.corner_radius, auto_height=True, **card_insets)
        keyboard_card.pack(fill=tk.X, pady=(sp.md, 0))
        self.workbench = KeyboardWorkbench(lambda: self.controller.session)
        self.workbench.mode = KeyboardMode.HARMONIC_PREVIEW
        self.workbench.show_scale = True
        self.workbench.scale_root = preview.tonic
        self.workbench.scale_name = preview.mode
        self.instrument_panel = InstrumentPanel(
            keyboard_card.inner,
            self.workbench,
            self.theme,
            self.i18n.translate,
            height=110,
            initially_collapsed=True,
        )
        self.instrument_panel.pack(fill=tk.BOTH, expand=True)

    def _open_chord_types(self) -> ChordTypesDialog:
        preview = self.controller.musical_preview
        return ChordTypesDialog(
            self, self.theme, self.i18n.translate, self.controller.session.convention,
            preview.selected_symbol or preview.tonic, self._add_catalog_chord, "harmony.action.append",
        )

    def _add_catalog_chord(self, symbol: str) -> None:
        self.controller.add_chord(symbol)
        if self.on_project_change is not None:
            self.on_project_change(len(self.controller.session.chords) - 1)

    def explore_key(self, key: KeySelection) -> None:
        """Show a Guided Composition key in the transient Map context."""
        self.tonic_picker.configure(values=tonic_options(self.controller.session.convention, key.tonic))
        self.tonic_var.set(key.tonic)
        self._show_preview_mode("aeolian" if key.minor else "ionian")
        self._refresh_map()

    def _show_preview_mode(self, mode: str) -> None:
        self.mode_var.set(mode)
        self.mode_display.set(self.i18n.translate(f"harmony.mode.{mode}"))

    def _set_mode_label(self, label: str, mode_labels: dict[str, str]) -> None:
        for mode, translated in mode_labels.items():
            if translated == label:
                self._show_preview_mode(mode)
                self._refresh_map()
                return

    def _set_relationship(self, label: str) -> None:
        for relation, translated in self.relationship_labels.items():
            if translated == label:
                self.relationship_var.set(relation)
                self._refresh_map()
                return

    def _set_origin_mode(self, label: str) -> None:
        for mode, translated in self._origin_labels.items():
            if translated == label:
                self.origin_mode_var.set(mode)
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
            self.detail_text.insert(
                "1.0", self.i18n.translate("harmony.error.preview", error=exc),
            )
            self.detail_text.configure(state=tk.DISABLED)
            return
        self.harmonic_map = harmonic_map
        relation = self.relationship_var.get()
        if relation != "diatonic":
            try:
                self.advanced_candidates = list(build_advanced_harmony_candidates(
                    tonic,
                    self.mode_var.get(),
                    relation,
                    self.controller.session.convention,
                    chord_type=self.chord_type_var.get(),
                    origin_mode=self.origin_mode_var.get(),
                ))
            except (ValueError, Exception) as exc:
                self.advanced_candidates = []
                self.detail_text.configure(state=tk.NORMAL)
                self.detail_text.delete("1.0", tk.END)
                self.detail_text.insert(
                    "1.0", self.i18n.translate("harmony.error.preview", error=exc),
                )
                self.detail_text.configure(state=tk.DISABLED)
                return
            self.node_list.pack_forget()
            self.candidate_list.pack(fill=tk.X, pady=(self.theme.spacing.xs, 0))
            self.candidate_list.delete(0, tk.END)
            for candidate in self.advanced_candidates:
                target = f" → {candidate.target_symbol}" if candidate.target_symbol else ""
                origin = f" · {self.i18n.translate(f'harmony.mode.{candidate.origin_mode}')}" if candidate.origin_mode else ""
                self.candidate_list.insert(
                    tk.END,
                    f"{candidate.roman}  ·  {candidate.symbol}{target}{origin}",
                )
            if self.advanced_candidates:
                self.candidate_list.selection_set(0)
                self.candidate_list.activate(0)
                self._select_candidate(0)
            self._draw_map()
            return
        self.candidate_list.pack_forget()
        self.node_list.pack(fill=tk.X, pady=(self.theme.spacing.xs, 0))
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
        variation = self.controller.creative_variation.variation
        available = variation is not None
        self.variation_apply_button.configure(state=tk.NORMAL if available else tk.DISABLED)
        self.variation_discard_button.configure(state=tk.NORMAL if available else tk.DISABLED)
        if available:
            self.variation_rolls.pack(fill=tk.X, pady=(self.theme.spacing.sm, 0))
            self._refresh_variation_rolls(variation)
        else:
            self.variation_rolls.pack_forget()
            self.original_variation_roll.delete("all")
            self.alternative_variation_roll.delete("all")
            self.variation_message.pack_forget()
        self._refresh_keyboard()

    def _on_variation_roll_resize(self, _event) -> None:
        variation = self.controller.creative_variation.variation
        if variation is not None:
            self._refresh_variation_rolls(variation)

    def _show_variation_message(self, text: str) -> None:
        self.variation_message.configure(text=text)
        self.variation_message.pack(fill=tk.X, pady=(self.theme.spacing.xs, 0), before=self.variation_rolls
                                    if self.variation_rolls.winfo_manager() else None)

    def _refresh_variation_rolls(self, variation) -> None:
        if not hasattr(self, "original_variation_roll"):
            return
        session = self.controller.session
        alternative = ProgressionSession(
            list(variation.symbols),
            variation.key_root,
            session.is_minor,
            session.convention,
            session.bpm,
            session.voice_leading_style,
            title=session.state.title,
        )
        for index, timing in enumerate(variation.timings):
            alternative.set_chord_event_timing(index, *timing)
        try:
            original_voicings = session.get_voicings("CLOSE")
            alternative_voicings = alternative.get_voicings("CLOSE")
        except Exception:
            return
        original_notes = [tuple(voicing.midi_notes) for voicing in original_voicings]
        alternative_notes = [tuple(voicing.midi_notes) for voicing in alternative_voicings]
        all_notes = [note for notes in (*original_notes, *alternative_notes) for note in notes]
        if not all_notes:
            return
        low, high = min(all_notes), max(all_notes)
        if low == high:
            low, high = low - 4, high + 4
        original_timings = tuple(session.state.chord_event_timings)
        alternative_timings = tuple(alternative.state.chord_event_timings)
        original_labels = voicing_note_labels(session.chords, original_notes, session.convention)
        alternative_labels = voicing_note_labels(variation.symbols, alternative_notes, session.convention)
        original_end = max(
            (start + duration for start, duration in original_timings),
            default=1920,
        )
        alternative_end = max(
            (start + duration for start, duration in alternative_timings),
            default=1920,
        )
        end = max(original_end, alternative_end, 1)
        viewport = TickViewport(0, end)
        selected = self.workbench.selected_index
        if selected is None:
            selected = 0
        self.original_variation_roll.draw(
            original_timings,
            original_notes,
            (low, high),
            viewport,
            selected,
            bpm=session.bpm, ppq=session.state.ppq, convention=session.convention,
            time_signature=session.time_signature,
            note_labels=original_labels,
            tempo_map=session.tempo_map,
        )
        self.alternative_variation_roll.draw(
            alternative_timings,
            alternative_notes,
            (low, high),
            viewport,
            min(selected, max(0, len(alternative_notes) - 1)),
            bpm=session.bpm, ppq=session.state.ppq, convention=session.convention,
            time_signature=session.time_signature,
            note_labels=alternative_labels,
            tempo_map=session.tempo_map,
        )

    def _create_variation(self) -> None:
        replacement_text = self.variation_replacement.get().strip()
        if replacement_text and self.workbench.selected_index is None:
            self._show_variation_message(self.i18n.translate("harmony.error.select_event"))
            return
        try:
            semitones = int(self.variation_semitones.get())
            replacement = None
            if replacement_text:
                replacement = (self.workbench.selected_index, replacement_text)
            variation = self.controller.create_variation(
                semitones=semitones,
                replacement=replacement,
            )
        except (ValueError, MusicTheoryError) as exc:
            self._show_variation_message(self.i18n.translate("harmony.variation.error", error=str(exc)))
            return
        self.variation_apply_button.configure(state=tk.NORMAL)
        self.variation_discard_button.configure(state=tk.NORMAL)
        self._refresh_variation_rolls(variation)
        comparison = self.controller.compare_variation()
        original = " - ".join(self.controller.session.chords)
        alternative = " - ".join(variation.symbols)
        changed = " - ".join(str(index + 1) for index in (comparison.different_symbol_positions if comparison else ()))
        changed = changed or "–"
        text = "\n".join((
            self.i18n.translate("harmony.variation.title"),
            self.i18n.translate("harmony.variation.original", symbols=original),
            self.i18n.translate("harmony.variation.alternative", symbols=alternative),
            self.i18n.translate("harmony.variation.changed", positions=changed),
            self.i18n.translate("harmony.variation.disclaimer"),
        ))
        self._show_variation_message(text)

    def _discard_variation(self) -> None:
        self.controller.discard_variation()
        self._show_variation_message(self.i18n.translate("harmony.variation.discarded"))

    def _apply_variation(self) -> None:
        if self.controller.creative_variation.variation is None:
            self.variation_apply_button.configure(state=tk.DISABLED)
            return
        try:
            variation = self.controller.apply_variation()
        except (ValueError, MusicTheoryError) as exc:
            self._show_variation_message(self.i18n.translate("harmony.variation.error", error=str(exc)))
            return
        self.variation_apply_button.configure(state=tk.DISABLED)
        self.variation_discard_button.configure(state=tk.DISABLED)
        self.original_variation_roll.delete("all")
        self.alternative_variation_roll.delete("all")
        if self.on_project_change is not None:
            self.on_project_change(len(self.controller.session.chords) - 1)
        self._show_variation_message(self.i18n.translate(
            "harmony.variation.applied", symbols=" - ".join(variation.symbols),
        ))

    def _refresh(self) -> None:
        session = self.controller.session
        mode = self.i18n.translate("context.minor" if session.is_minor else "context.major")
        project_key = f"{session.key_root} {mode}"
        if hasattr(self, "project_context_label"):
            self.project_context_label.configure(text=project_key)
        preview = self.controller.musical_preview
        if hasattr(self, "tonic_var") and preview.source == "project":
            self.tonic_picker.configure(values=tonic_options(session.convention, preview.tonic))
            self.tonic_var.set(preview.tonic)
            self._show_preview_mode(preview.mode)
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

    def _candidate_selection(self, _event: tk.Event | None = None) -> str:
        selection = self.candidate_list.curselection()
        if selection:
            self._select_candidate(selection[0])
        return "break"

    def _select_candidate(self, index: int) -> None:
        if not 0 <= index < len(self.advanced_candidates):
            return
        candidate = self.advanced_candidates[index]
        self.selected_candidate = candidate
        self.controller.set_preview_chord(
            candidate.symbol,
            chord_type=candidate.chord_type,
            source="harmonic_map",
        )
        t = self.i18n.translate
        notes = self.chord_keyboard.set_chord(
            candidate.symbol, self.controller.session.convention,
            self.harmonic_map.tonic, candidate.origin_mode or self.harmonic_map.mode,
        )
        target = t("guided.moves_to", chord=candidate.target_symbol) if candidate.target_symbol else ""
        text = "\n".join(filter(None, (f"{candidate.symbol}  ·  {notes}", target, t("guided.diagram_hint"))))
        self.detail_text.configure(state=tk.NORMAL)
        self.detail_text.delete("1.0", tk.END)
        self.detail_text.insert("1.0", text)
        self.detail_text.configure(state=tk.DISABLED)
        self.workbench.preview_symbol = candidate.symbol
        self._draw_map()
        self._refresh_keyboard()

    def _move_selection(self, delta: int) -> str:
        degree = 1 if self.selected_node is None else self.selected_node.degree
        self._select_node((degree - 1 + delta) % 7 + 1)
        return "break"

    def _select_node(self, degree: int) -> None:
        self.selected_node = next(node for node in self.harmonic_map.nodes if node.degree == degree)
        chord_type = self.chord_type_var.get()
        symbol = self.selected_node.seventh_symbol if chord_type == "seventh" else self.selected_node.symbol
        self.controller.set_preview_chord(symbol, chord_type=chord_type, source="harmonic_map")
        if 0 <= degree - 1 < self.node_list.size():
            self.node_list.selection_clear(0, tk.END)
            self.node_list.selection_set(degree - 1)
            self.node_list.see(degree - 1)
        t = self.i18n.translate
        notes = self.chord_keyboard.set_chord(
            symbol, self.controller.session.convention, self.harmonic_map.tonic, self.harmonic_map.mode,
        )
        text = f"{symbol}  ·  {notes}\n{t('guided.diagram_hint')}"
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
        width = max(canvas.winfo_width(), 220)
        height = max(canvas.winfo_height(), 220)
        colors = self.theme.colors
        if self.relationship_var.get() != "diatonic" and hasattr(self, "advanced_candidates"):
            candidates = self.advanced_candidates
            positions = (
                (0.50, 0.18), (0.25, 0.32), (0.75, 0.32),
                (0.18, 0.58), (0.82, 0.58), (0.32, 0.82), (0.68, 0.82),
            )
            radius = max(34, min(44, int(min(width, height) * 0.09)))
            selected = getattr(self, "selected_candidate", None)
            for index, candidate in enumerate(candidates[:7]):
                px = int(width * positions[index][0])
                py = int(height * positions[index][1])
                is_selected = selected is candidate
                fill = colors.harmonic_tonic if is_selected else colors.harmonic_dominant
                oval = canvas.create_oval(
                    px - radius, py - radius, px + radius, py + radius,
                    fill=fill,
                    outline=colors.border_focus if is_selected else colors.border,
                    width=3,
                )
                symbol_text = canvas.create_text(
                    px, py - 8, text=candidate.symbol,
                    fill=colors.text_inverted,
                    font=self.theme.font_spec(self.theme.typography.size_md, "bold"),
                )
                roman_text = canvas.create_text(
                    px, py + 16, text=candidate.roman,
                    fill=colors.text_inverted,
                    font=self.theme.font_spec(self.theme.typography.size_sm),
                )
                tag = f"candidate-{index}"
                for item in (oval, symbol_text, roman_text):
                    canvas.addtag_withtag(tag, item)
                canvas.tag_bind(
                    tag,
                    "<Button-1>",
                    lambda _event, candidate_index=index: self._select_candidate(candidate_index),
                )
            return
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
            tonic = node.relation == "TONIC"
            fill = colors.border_focus if tonic else colors.bg_active
            outline = (readable_text(fill) if tonic else colors.border_focus) if selected else colors.border
            oval = canvas.create_oval(px - radius, py - radius, px + radius, py + radius,
                                      fill=fill, outline=outline, width=3)
            symbol_text = canvas.create_text(px, py - 8, text=symbol,
                                             fill=readable_text(fill) if tonic else colors.text_primary,
                                             font=self.theme.font_spec(self.theme.typography.size_md, "bold"))
            roman_text = canvas.create_text(px, py + 16, text=roman,
                                            fill=readable_text(fill) if tonic else colors.text_secondary,
                                            font=self.theme.font_spec(self.theme.typography.size_sm))
            tag = f"node-{node.degree}"
            for item in (oval, symbol_text, roman_text):
                canvas.addtag_withtag(tag, item)
            canvas.tag_bind(tag, "<Button-1>",
                            lambda _event, degree=node.degree: self._select_node(degree))

    def _refresh_keyboard(self) -> None:
        if not hasattr(self, "instrument_panel"):
            return
        preview = self.controller.musical_preview
        if preview.selected_symbol:
            self.workbench.preview_symbol = preview.selected_symbol
            self.instrument_panel.set_status(
                self.i18n.translate("harmony.keyboard.preview", symbol=preview.selected_symbol)
            )
        else:
            self.workbench.preview_symbol = None
            self.instrument_panel.set_status(
                self.i18n.translate("harmony.keyboard.harmonic_preview")
            )
        self.instrument_panel.sync()

    def _apply_append(self, _event: tk.Event | None = None) -> str:
        try:
            symbol = self.controller.apply_harmonic_chord()
        except (IndexError, ValueError, Exception) as exc:
            self.detail_text.configure(state=tk.NORMAL)
            self.detail_text.insert(
                tk.END, "\n\n" + self.i18n.translate("harmony.error.apply", error=exc),
            )
            self.detail_text.configure(state=tk.DISABLED)
            return "break"
        if self.on_project_change is not None:
            self.on_project_change(len(self.controller.session.chords) - 1)
        self.detail_text.configure(state=tk.NORMAL)
        self.detail_text.insert(tk.END, "\n\n" + self.i18n.translate("harmony.added", symbol=symbol))
        self.detail_text.configure(state=tk.DISABLED)
        return "break"

    def _apply_insert(self, _event: tk.Event | None = None) -> str:
        try:
            selected_index = self.workbench.selected_index
            position = 0 if selected_index is None else selected_index + 1
            symbol = self.controller.insert_harmonic_chord(position)
        except (IndexError, ValueError, Exception) as exc:
            self.detail_text.configure(state=tk.NORMAL)
            self.detail_text.insert(
                tk.END, "\n\n" + self.i18n.translate("harmony.error.apply", error=exc),
            )
            self.detail_text.configure(state=tk.DISABLED)
            return "break"
        if self.on_project_change is not None:
            self.on_project_change(position)
        self.detail_text.configure(state=tk.NORMAL)
        self.detail_text.insert(tk.END, "\n\n" + self.i18n.translate("harmony.inserted", symbol=symbol))
        self.detail_text.configure(state=tk.DISABLED)
        return "break"

    def _apply_replace(self, _event: tk.Event | None = None) -> str:
        if self.workbench.selected_index is None:
            self.detail_text.configure(state=tk.NORMAL)
            self.detail_text.insert(
                tk.END, "\n\n" + self.i18n.translate("harmony.error.select_event"),
            )
            self.detail_text.configure(state=tk.DISABLED)
            return "break"
        try:
            # A stale selection raises IndexError and is reported below.
            self.controller.session.chords[self.workbench.selected_index]
            symbol = self.controller.replace_harmonic_chord(self.workbench.selected_index)
        except (IndexError, ValueError, Exception) as exc:
            self.detail_text.configure(state=tk.NORMAL)
            self.detail_text.insert(
                tk.END, "\n\n" + self.i18n.translate("harmony.error.apply", error=exc),
            )
            self.detail_text.configure(state=tk.DISABLED)
            return "break"
        if self.on_project_change is not None:
            self.on_project_change(self.workbench.selected_index)
        self.detail_text.configure(state=tk.NORMAL)
        self.detail_text.insert(tk.END, "\n\n" + self.i18n.translate("harmony.replaced", symbol=symbol))
        self.detail_text.configure(state=tk.DISABLED)
        return "break"
