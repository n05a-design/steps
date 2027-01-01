"""Guided composition in the STEPS workspace and project session."""
from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from glide_bento import BentoCard, BentoCardSpec
from glide_shell.controls import ShellButton, Toolbar

from app.knowledge import matching_reviewed_progressions
from app.ui.chord_types_dialog import ChordTypesDialog
from app.ui.ecosystem import BentoViewport, bento_context
from app.ui.keyboard_dock import ChordKeyboardDiagram, voicing_note_labels
from app.ui.keyboard_view import readable_text
from app.ui.piano_roll import PianoRoll, TickViewport
from app.ui.reviewed_library_dialog import ReviewedProgressionLibraryDialog
from app.ui.theme import style_entry, theme_roles
from src.steps.keyboard.chord_tones import chord_tones
from src.steps.progression.guidance import guided_recommendations
from src.steps.progression.guided import chord_choices
from src.steps.progression.session import ChordRecommendation
from src.steps.theory.chord import parse_chord
from src.steps.theory.exceptions import MusicTheoryError
from src.steps.theory.keys import KeySelection, tonic_options

GROUPS = ("main", "secondary_dominants", "modal_interchange", "harmonic_minor",
          "secondary_diminished", "neapolitan")


class GuidedComposition(BentoViewport):
    def __init__(self, parent, window):
        self.window = window
        self.controller = window.controller
        super().__init__(parent, bento_context(window.theme, parent))
        self.tonic = self.controller.session.key_root
        self.minor = self.controller.session.is_minor
        self.chord_type = "triad"
        self.group = "main"
        self.selected = 0
        self._selected_event: int | None = None
        self._inspecting_event = False
        self._suggestion_preview: ChordRecommendation | None = None
        self.choices = ()
        self.project_context = self._project_context()
        self._project_bpm = self.controller.session.bpm
        self._tempo_input = tk.StringVar(self, value=f"{self._project_bpm:g}")
        self._tempo_invalid = False
        self._restore_scroll_job: str | None = None
        self.controller.add_listener(self._project_changed)
        self.bind("<Destroy>", self._unsubscribe, add="+")
        self._build()

    def _project_context(self):
        session = self.controller.session
        return session.key_root, session.is_minor, session.convention

    def _unsubscribe(self, event):
        if event.widget is self:
            self.controller.remove_listener(self._project_changed)
            if self._restore_scroll_job is not None:
                self.after_cancel(self._restore_scroll_job)

    def _project_changed(self):
        self._suggestion_preview = None
        previous = self.project_context
        self.project_context = self._project_context()
        if previous != self.project_context:
            self._restore_project_key()
        self._refresh_progression()

    def _restore_project_key(self):
        self.tonic, self.minor, _ = self.project_context
        self.key_value.set(self.tonic)
        self.mode_picker.current(int(self.minor))
        self._update_tonics()
        self._refresh_choices()

    def reset_project_preview(self):
        """Discard the previous project's explored key, choice and tempo input."""
        self.selected = 0
        self._selected_event = None
        self._inspecting_event = False
        self._suggestion_preview = None
        self._reset_tempo_input()
        self._restore_project_key()

    @property
    def preview_symbol(self):
        if self._suggestion_preview is not None:
            return self._suggestion_preview.candidate_symbol
        chords = self.controller.session.chords
        if self._inspecting_event and self._selected_event is not None and self._selected_event < len(chords):
            return chords[self._selected_event]
        return self.choices[self.selected].symbol if self.choices else None

    def _card(self, key, title):
        card = BentoCard(self.content, context=self.context, spec=BentoCardSpec(key, title=title), auto_height=True)
        margin = self.edge_margin
        top = margin if key == "guided-key" else self.context.tokens.gap_default
        card.pack(fill=tk.X, padx=margin, pady=(top, margin if key == "guided-progression" else 0))
        return card.body

    def _label(self, parent, text="", *, muted=False):
        colors = self.window.theme.colors
        return tk.Label(parent, text=text, anchor=tk.W, justify=tk.LEFT,
                        fg=colors.text_secondary if muted else colors.text_primary,
                        bg=colors.bg_surface, font=self.context.resolve_font(self.context.tokens.font_size_body, "normal"))

    def _button(self, parent, label, action, *, primary=False):
        button = ShellButton(parent, self.window.i18n.translate(label), action,
                             theme_roles(self.window.theme), variant="primary" if primary else "secondary",
                             font=self.context.resolve_font(self.context.tokens.font_size_small, "normal"))
        button.pack(side=tk.LEFT, padx=(0, self.context.tokens.header_icon_gap))
        return button

    def _picker(self, parent, caption, values, callback, *, primary=False):
        column = tk.Frame(parent, bg=self.window.theme.colors.bg_surface)
        column.pack(side=tk.LEFT, padx=(0, self.context.tokens.gap_default))
        label = self._label(column, caption)
        if primary:
            accent = self.context.resolve_color("accent")
            label.configure(bg=accent, fg=readable_text(accent), padx=self.context.tokens.header_icon_gap)
        label.pack(fill=tk.X)
        picker = ttk.Combobox(column, state="readonly", values=values, width=9)
        picker.pack(anchor=tk.W, pady=(self.context.tokens.header_icon_gap, 0))
        picker.bind("<<ComboboxSelected>>", callback)
        return picker

    def _build(self):
        t = self.window.i18n.translate
        for child in self.content.winfo_children():
            child.destroy()
        context = self._card("guided-key", t("guided.key_step"))
        self._build_context(context)
        choices = self._card("guided-choices", t("guided.chord_step"))
        self._build_choices(choices)
        progression = self._card("guided-progression", t("guided.progression_step"))
        self._build_progression(progression)
        self._refresh_choices()
        self._refresh_progression()
        self.bind_scrolling()

    def _build_context(self, body):
        t = self.window.i18n.translate
        row = tk.Frame(body, bg=self.window.theme.colors.bg_surface)
        row.pack(fill=tk.X)
        self.key_picker = self._picker(row, t("guided.key_label"), (), self._change_context, primary=True)
        self.key_value = tk.StringVar(self.key_picker, value=self.tonic)
        self.key_picker.configure(textvariable=self.key_value)
        self._update_tonics()
        self.mode_picker = self._picker(row, t("harmony.mode"), (t("context.major"), t("context.minor")),
                                        self._change_context)
        self.mode_picker.current(int(self.minor))
        self.type_picker = self._picker(row, t("harmony.chord_type"),
                                        (t("harmony.chord_type.triad"), t("harmony.chord_type.seventh")),
                                        self._change_context)
        self.type_picker.configure(width=15)
        self.type_picker.current(int(self.chord_type == "seventh"))
        actions = Toolbar(body, theme_roles(self.window.theme))
        actions.pack(fill=tk.X, pady=(self.context.tokens.header_gap, 0))
        self.apply_key = self._button(actions.add_group("key"), "guided.set_project_key", self._apply_key, primary=True)
        tempo_actions = actions.add_group("tempo")
        self._label(tempo_actions, t("guided.project_bpm")).pack(side=tk.LEFT, padx=self.context.tokens.header_icon_gap)
        self.tempo = tk.Entry(
            tempo_actions, width=6, textvariable=self._tempo_input,
            font=self.context.resolve_font(self.context.tokens.font_size_body, "normal"),
        )
        style_entry(self.tempo, self.window.theme.colors)
        self.tempo.pack(side=tk.LEFT, padx=(0, self.context.tokens.header_icon_gap))
        self.tempo.bind("<Return>", lambda _event: self._apply_tempo())
        self._button(tempo_actions, "context.apply", self._apply_tempo)
        self._button(actions.add_group("harmony"), "guided.explore_in_map", self._open_harmony)
        self.context_note = self._label(body, muted=True)
        self.context_note.pack(fill=tk.X, pady=(self.context.tokens.header_icon_gap, 0))
        self.context_note.bind("<Configure>", lambda event: self.context_note.configure(wraplength=event.width))
        self.tempo_error = self._label(body, t("guided.tempo_error"), muted=True)
        self.tempo_error.bind("<Configure>", lambda event: self.tempo_error.configure(wraplength=event.width))
        self._show_tempo_error(self._tempo_invalid)

    def _show_tempo_error(self, visible: bool):
        """Keep an unapplied invalid BPM draft explained across theme and language rebuilds."""
        self._tempo_invalid = visible
        if visible:
            self.tempo_error.pack(fill=tk.X, pady=(self.context.tokens.header_icon_gap, 0))
        else:
            self.tempo_error.pack_forget()

    def _update_tonics(self):
        self.key_picker.configure(values=tonic_options(self.controller.session.convention, self.tonic))

    def _build_choices(self, body):
        t = self.window.i18n.translate
        categories = ttk.Combobox(body, state="readonly", values=[t(f"guided.group.{g}") for g in GROUPS], width=26)
        categories.current(GROUPS.index(self.group))
        categories.pack(anchor=tk.W)
        categories.bind("<<ComboboxSelected>>", lambda _event: self._change_group(categories.current()))

        colors = self.window.theme.colors
        gap = self.context.tokens.gap_compact
        panel = tk.Frame(body, bg=colors.bg_surface)
        panel.pack(fill=tk.X, pady=(gap, 0))
        panel.columnconfigure(2, weight=1)
        self.options = tk.Listbox(panel, height=5, width=19, exportselection=False,
                                  bg=colors.bg_window, fg=colors.text_primary,
                                  selectbackground=colors.harmonic_tonic, selectforeground=colors.text_inverted,
                                  highlightthickness=2,
                                  highlightbackground=colors.border, highlightcolor=colors.border_focus)
        self.options.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(panel, orient=tk.VERTICAL, command=self.options.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.options.configure(yscrollcommand=scrollbar.set)
        self.options.bind("<<ListboxSelect>>", self._select)
        self.options.bind("<Return>", self._append_selected)

        preview = tk.Frame(panel, bg=colors.bg_surface)
        preview.grid(row=0, column=2, sticky="nsew", padx=(gap, 0))
        self.chord_label = self._label(preview)
        self.chord_label.pack(fill=tk.X)
        self.diagram = ChordKeyboardDiagram(preview, colors, self.window.theme.font_spec(10), height=104)
        self.diagram.configure(width=1, takefocus=False)
        self.diagram.pack(fill=tk.X, pady=(gap, 0))
        self.diagram_hint = self._label(preview, t("guided.diagram_hint"), muted=True)
        self.diagram_hint.pack(fill=tk.X, pady=(gap, 0))
        self.diagram_hint.bind(
            "<Configure>", lambda event: self.diagram_hint.configure(wraplength=event.width),
        )
        self.lesson = self._label(body, muted=True)
        self.lesson.pack(fill=tk.X, pady=(gap, 0))
        self.lesson.bind("<Configure>", lambda event: self.lesson.configure(wraplength=event.width))
        row = Toolbar(body, theme_roles(self.window.theme))
        row.pack(fill=tk.X, pady=(gap, 0))
        capture = row.add_group("capture")
        self.add = self._button(capture, "guided.add", self._append_selected, primary=True)
        self.target = self._button(capture, "guided.add_target", self._append_target)
        self._button(row.add_group("catalogue"), "chord.types", self._open_chord_catalog)

    def _build_progression(self, body):
        t = self.window.i18n.translate
        colors = self.window.theme.colors
        self.progression_label = self._label(body)
        self.progression_label.pack(fill=tk.X)
        self.progression_label.bind("<Configure>", lambda event: self.progression_label.configure(wraplength=event.width))
        self.roll = PianoRoll(body, colors, self.window.theme.font_spec(10))
        self.roll.configure(
            takefocus=True,
            highlightthickness=2,
            highlightbackground=colors.border,
            highlightcolor=colors.border_focus,
        )
        self.roll.pack(fill=tk.X, pady=self.context.tokens.gap_compact)
        self.roll.bind("<Configure>", self._draw_roll)
        self.roll.bind("<Button-1>", self._on_roll_click)
        self.roll.bind("<Left>", lambda _event: self._step_roll_selection(-1))
        self.roll.bind("<Right>", lambda _event: self._step_roll_selection(1))
        self.roll.bind("<Home>", lambda _event: self._select_roll_event(0))
        self.roll.bind("<End>", lambda _event: self._select_roll_event(len(self.controller.session.chords) - 1))
        self.roll_status = self._label(body, t("guided.roll_hint"), muted=True)
        self.roll_status.pack(fill=tk.X, pady=(0, self.context.tokens.gap_compact))
        self.roll_status.bind("<Configure>", lambda event: self.roll_status.configure(wraplength=event.width))
        self.suggestion_label = self._label(body, t("guided.next"))
        self.suggestion_label.pack(fill=tk.X)
        self.suggestion_row = tk.Frame(body, bg=colors.bg_surface)
        self.suggestion_row.pack(fill=tk.X, pady=self.context.tokens.gap_compact)
        self.suggestion_detail = self._label(body, muted=True)
        self.suggestion_detail.bind(
            "<Configure>", lambda event: self.suggestion_detail.configure(wraplength=event.width),
        )
        self.reviewed_row = tk.Frame(body, bg=colors.bg_surface)
        self._button(self.reviewed_row, "guided.reviewed_examples", self._open_reviewed_examples)
        actions = Toolbar(body, theme_roles(self.window.theme))
        actions.pack(fill=tk.X)
        self.progression_actions = actions
        history = actions.add_group("history")
        self.undo = self._button(history, "history.undo", self.window._on_undo)
        self.redo = self._button(history, "history.redo", self.window._on_redo)
        destinations = actions.add_group("destinations")
        self._button(destinations, "guided.editor", self._open_detailed_editor)
        self._button(destinations, "midi.export", self.window._on_export_midi)

    def set_theme(self, roles):
        scroll = self.canvas.yview()[0]
        super().set_theme(roles)
        self._build()
        if self._restore_scroll_job is not None:
            self.after_cancel(self._restore_scroll_job)
        self._restore_scroll_job = self.after_idle(self._restore_scroll, scroll)

    def _restore_scroll(self, fraction: float):
        self._restore_scroll_job = None
        self.canvas.yview_moveto(fraction)

    def _change_context(self, _event):
        self._clear_inspection()
        self.tonic = self.key_value.get()
        self.minor = self.mode_picker.current() == 1
        self.chord_type = "seventh" if self.type_picker.current() == 1 else "triad"
        self._refresh_choices()

    def _change_group(self, index):
        self._clear_inspection()
        self.group = GROUPS[index]
        self.selected = 0
        self._refresh_choices()

    def _apply_key(self):
        session = self.controller.session
        self.controller.set_context(self.tonic, self.minor, session.bpm)
        self.window._load_context_controls()
        self.window._refresh_all(preserve_selection=True)

    def _open_harmony(self):
        key = KeySelection(self.tonic, self.minor)
        self.window._show_workspace("harmony")
        self.window.workspace_host.view("harmony").explore_key(key)

    def _apply_tempo(self):
        session = self.controller.session
        try:
            self.controller.set_context(session.key_root, session.is_minor, float(self.tempo.get().replace(",", ".")))
        except (ValueError, MusicTheoryError):
            self._show_tempo_error(True)
            self.tempo.focus_set()
            return
        self._reset_tempo_input()
        self.window._load_context_controls()
        self.window._refresh_all(preserve_selection=True)

    def _reset_tempo_input(self):
        self._project_bpm = self.controller.session.bpm
        self._tempo_input.set(f"{self._project_bpm:g}")
        self._show_tempo_error(False)

    def _refresh_choices(self):
        t = self.window.i18n.translate
        self.choices = chord_choices(self.tonic, self.minor, self.chord_type, self.group,
                                     self.controller.session.convention)
        self.options.delete(0, tk.END)
        for chord in self.choices:
            self.options.insert(tk.END, f"{chord.symbol} → {chord.target}" if chord.target else chord.symbol)
        if self.choices:
            self.selected = min(self.selected, len(self.choices) - 1)
            self.options.selection_set(self.selected)
            self.options.activate(self.selected)
            self.options.see(self.selected)
        project_tonic, project_minor, _ = self.project_context
        exploring = KeySelection(self.tonic, self.minor).differs_from(project_tonic, project_minor)
        project_key = f"{project_tonic} {t('context.minor' if project_minor else 'context.major')}"
        status = t("guided.project_key", project_key=project_key)
        if exploring:
            preview_key = f"{self.tonic} {t('context.minor' if self.minor else 'context.major')}"
            status += "\n" + t("guided.exploring", preview_key=preview_key)
        self.context_note.configure(text=status)
        self.apply_key.set_enabled(exploring)
        self._refresh_preview()

    def _select(self, _event):
        selection = self.options.curselection()
        if selection:
            self._clear_inspection()
            self.selected = selection[0]
            self._refresh_preview()

    def _clear_inspection(self):
        self._inspecting_event = False
        self._suggestion_preview = None

    def _refresh_preview(self):
        t = self.window.i18n.translate
        choice = self.choices[self.selected] if self.choices else None
        self.suggestion_detail.pack_forget()
        self.add.set_enabled(choice is not None)
        self.target.set_enabled(bool(choice and choice.target and self.controller.session.chords
                                     and self.controller.session.chords[-1] == choice.symbol))
        if choice is None:
            self.chord_label.configure(text=t("guided.empty_group"))
            self.diagram.set_chord(None, self.controller.session.convention)
        else:
            notes = self.diagram.set_chord(
                choice.symbol, self.controller.session.convention, self.tonic, choice.scale_mode,
            )
            self.chord_label.configure(text=f"{choice.symbol}  ·  {notes}")
        if self._suggestion_preview is not None:
            self._render_suggestion_preview(self._suggestion_preview)
        if self.window.workspace_host.current == "guided":
            self.window._sync_keyboard(self.preview_symbol)
        self.lesson.configure(text=t(f"guided.lesson.{self.group}"))
        if self._matching_examples():
            self.reviewed_row.pack(fill=tk.X, before=self.progression_actions,
                                   pady=(0, self.context.tokens.gap_compact))
        else:
            self.reviewed_row.pack_forget()

    def _open_chord_catalog(self):
        symbol = self.choices[self.selected].symbol if self.choices else self.tonic
        return ChordTypesDialog(
            self, self.window.theme, self.window.i18n.translate,
            self.controller.session.convention, symbol, self._append, "guided.add",
        )

    def _matching_examples(self):
        session = self.controller.session
        if KeySelection(self.tonic, self.minor).differs_from(session.key_root, session.is_minor):
            return ()
        return matching_reviewed_progressions(
            self.window._reviewed_examples, session.key_root, session.is_minor,
            session.chords, session.convention,
        )

    def _open_reviewed_examples(self):
        examples = self._matching_examples()
        if examples:
            return ReviewedProgressionLibraryDialog(
                self.window.root, examples, self.window.i18n, self.window.theme,
                self.window._on_new_from_example,
            )

    def _append_selected(self, _event=None):
        if self.choices:
            self._append(self.choices[self.selected].symbol)
        return "break"

    def _append_target(self):
        choice = self.choices[self.selected]
        if choice.target and self.controller.session.chords and self.controller.session.chords[-1] == choice.symbol:
            self._append(choice.target)

    def _append(self, symbol):
        previous = self._selected_event
        self._selected_event = len(self.controller.session.chords)
        try:
            self.controller.add_chord(symbol)
        except (ValueError, MusicTheoryError):
            self._selected_event = previous
            raise
        self.window._refresh_all(selected_index=self._selected_event)
        self._refresh_preview()

    def _refresh_progression(self):
        t = self.window.i18n.translate
        session = self.controller.session
        if session.bpm != self._project_bpm:
            self._reset_tempo_input()
        self.progression_label.configure(text="  →  ".join(session.chords) or t("guided.empty_progression"))
        self.undo.set_enabled(session.can_undo)
        self.redo.set_enabled(session.can_redo)
        self._draw_roll()
        for child in self.suggestion_row.winfo_children():
            child.destroy()
        self._build_suggestions()
        self._refresh_preview()
        self.bind_scrolling()

    def _build_suggestions(self):
        session = self.controller.session
        t = self.window.i18n.translate
        if session.chords:
            index = len(session.chords) - 1
            revision = self.controller.revision
            items = guided_recommendations(
                self.controller.explore_next(index), session.key_root, session.is_minor, session.convention,
            )
            colors = self.window.theme.colors
            gap = self.context.tokens.gap_compact
            if items:
                mode = t("context.minor" if session.is_minor else "context.major")
                context = t(
                    "guided.suggestion_context", chord=session.chords[index],
                    project_key=f"{session.key_root} {mode}",
                )
                heading = self._label(self.suggestion_row, context, muted=True)
                heading.pack(fill=tk.X, pady=(0, gap))
                heading.bind("<Configure>", lambda event: heading.configure(wraplength=event.width))
            for position, item in enumerate(items):
                row = tk.Frame(self.suggestion_row, bg=colors.bg_surface)
                row.pack(fill=tk.X, pady=(0 if position == 0 else gap, 0))
                button = self._button(row, "guided.suggestion",
                                      lambda s=item.recommendation: self._append_suggestion(index, revision, s),
                                      primary=position == 0)
                button.set_text(f"+ {item.symbol}")
                self._button(row, "guided.preview_suggestion",
                             lambda rec=item.recommendation: self._preview_suggestion(rec))
                reason = self._label(row, t(f"guided.category.{item.category}"), muted=True)
                reason.pack(side=tk.LEFT, fill=tk.X, expand=True)
                reason.bind("<Configure>", lambda event, label=reason: label.configure(wraplength=event.width))
            if items:
                return
        key = "guided.no_suggestions" if session.chords else "guided.start_hint"
        self._label(self.suggestion_row, t(key), muted=True).pack(fill=tk.X)

    def _suggestion_reason(self, recommendation):
        """Explain model rules and cited concepts; unreviewed arrangement ideas stay neutral (E11-B4)."""
        t = self.window.i18n.translate
        if recommendation.evidence_kind == "CREATIVE_SUGGESTION":
            return t("next_chord.evidence.CREATIVE_SUGGESTION")
        if recommendation.reason_key is None:
            return t(f"next_chord.relation.{recommendation.relation_type}")
        return t(f"next_chord.detail.{recommendation.reason_key}",
                 current=recommendation.source_symbol, candidate=recommendation.candidate_symbol)

    def _append_suggestion(self, index, revision, candidate):
        previous = self._selected_event
        self._selected_event = index + 1
        try:
            self.controller.apply_next_recommendation(
                index, candidate.candidate_symbol, selected=candidate, expected_revision=revision,
            )
        except (ValueError, MusicTheoryError):
            self._selected_event = previous
            self._refresh_progression()
            return
        self.window._refresh_all(selected_index=index + 1)

    def _effective_selected_event(self, count: int) -> int | None:
        if count <= 0:
            return None
        if self._selected_event is None:
            return count - 1
        return max(0, min(self._selected_event, count - 1))

    def _on_roll_click(self, event):
        self.roll.focus_set()
        selected = self.roll.event_at(event.x, event.y)
        if selected is not None:
            self._select_roll_event(selected)
        return "break"

    def _step_roll_selection(self, delta: int):
        count = len(self.controller.session.chords)
        if count <= 0:
            return "break"
        current = self._effective_selected_event(count)
        assert current is not None
        self._select_roll_event(max(0, min(current + delta, count - 1)))
        return "break"

    def _select_roll_event(self, index: int):
        chords = self.controller.session.chords
        if not 0 <= index < len(chords):
            return "break"
        self.window._inspect_chord_event(index)
        return "break"

    def sync_event_selection(self, index: int | None, *, inspect: bool = False):
        """Reflect the editor selection in the guided roll."""
        if inspect:
            self._inspecting_event = True
            self._suggestion_preview = None
        if self._selected_event != index:
            self._selected_event = index
            self._draw_roll()
        if inspect:
            self._refresh_preview()

    def _open_detailed_editor(self):
        self.window._show_workspace("workspace")

    def _preview_suggestion(self, recommendation):
        self._suggestion_preview = recommendation
        self._render_suggestion_preview(recommendation)
        if self.window.workspace_host.current == "guided":
            self.window._sync_keyboard(self.preview_symbol)

    def _render_suggestion_preview(self, recommendation):
        session = self.controller.session
        symbol = recommendation.candidate_symbol
        source = parse_chord(recommendation.source_symbol or session.chords[-1], convention=session.convention)
        candidate = parse_chord(symbol, convention=session.convention)
        shared = source.pitch_class_set & candidate.pitch_class_set
        names = " · ".join(dict.fromkeys(
            tone.name(session.convention) for tone in chord_tones(candidate) if int(tone.pitch_class) in shared
        ))
        t = self.window.i18n.translate
        lines = [t("guided.suggestion_preview_detail", chord=symbol),
                 t("guided.suggestion_shared_tones", tones=names) if names else t("guided.suggestion_no_shared_tones")]
        if recommendation.evidence_kind != "CREATIVE_SUGGESTION":
            lines.append(t(f"next_chord.evidence.{recommendation.evidence_kind}"))
        lines.append(self._suggestion_reason(recommendation))
        self.suggestion_detail.configure(text="\n".join(lines))
        self.suggestion_detail.pack(fill=tk.X, after=self.suggestion_row)
        self.bind_scrolling()
        scale_mode = "minor" if session.is_minor else "major"
        notes = self.diagram.set_chord(symbol, session.convention, session.key_root, scale_mode)
        self.chord_label.configure(text=f"{symbol}  ·  {notes}")

    def _draw_roll(self, _event=None):
        t = self.window.i18n.translate
        session = self.controller.session
        timings = tuple(session.state.chord_event_timings)
        if not timings:
            self._selected_event = None
            self.roll.draw_empty(t("timeline.empty"))
            self.roll_status.configure(text=t("guided.roll_hint"))
            return
        selected = self._effective_selected_event(len(timings))
        assert selected is not None
        self._selected_event = selected
        _, voicings = session.analyze_progression_with_voicings()
        notes = tuple(tuple(item.midi_notes) for item in voicings)
        pitches = [note for event in notes for note in event]
        if pitches:
            labels = voicing_note_labels(session.chords, notes, session.convention)
            self.roll.draw(
                timings, notes, (min(pitches), max(pitches)),
                TickViewport(0, max(s + d for s, d in timings)), selected,
                bpm=session.bpm, ppq=session.state.ppq, convention=session.convention,
                time_signature=session.time_signature,
                note_labels=labels,
                tempo_map=session.tempo_map,
                sections=tuple((item.start_tick, item.text) for item in session.sections),
            )
            self.roll_status.configure(text=t(
                "guided.roll_selection",
                position=selected + 1,
                total=len(timings),
                chord=session.chords[selected],
                notes=" · ".join(labels[selected]),
            ))
        else:
            self.roll_status.configure(text=t("guided.roll_hint"))
