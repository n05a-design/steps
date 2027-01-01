"""Tk piano roll for voicings on the project's absolute tick axis."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Sequence
from dataclasses import dataclass
from tkinter.font import Font

from glide_shell import custom_controls, text_fit

from app.ui.theme import ThemeColors
from app.ui.keyboard_view import KEY_EDGE, NATURAL_KEY, RAISED_KEY, readable_text
from src.steps.keyboard.model import is_black_key, octave_of
from src.steps.models.timeline import TempoMap, TempoPoint


@dataclass(frozen=True)
class TickViewport:
    """Visible interval on the absolute project tick axis."""

    start: int
    end: int

    @classmethod
    def around(cls, project_end: int, zoom: int, event: tuple[int, int]) -> TickViewport:
        duration = max(1, (project_end + zoom - 1) // zoom)
        event_start, event_duration = event
        center = event_start + event_duration // 2
        start = max(0, min(center - duration // 2, project_end - duration))
        return cls(start, start + duration)

    def clip_event(self, start: int, duration: int) -> tuple[int, int] | None:
        left = max(start, self.start)
        right = min(start + duration, self.end)
        return (left, right) if left < right else None


def pitch_axis_labels(low: int, high: int, height: int, line_height: int) -> tuple[int, ...]:
    """Keep the end labels and fit octave labels between them."""
    labels = [low]
    minimum_gap = line_height * (high - low)
    for note in range((low // 12 + 1) * 12, high, 12):
        if min(note - labels[-1], high - note) * height >= minimum_gap:
            labels.append(note)
    return (*labels, high)


def elapsed_time_label(
    tick: int,
    bpm: float,
    ppq: int,
    tempo_map: TempoMap | None = None,
) -> str:
    active_map = tempo_map or TempoMap([TempoPoint(0, bpm)], ppq=ppq)
    if active_map.ppq != ppq:
        raise ValueError("Tempo map and piano roll must use the same PPQ.")
    tenths = round(active_map.tick_to_seconds(tick) * 10)
    minutes, remainder = divmod(tenths, 600)
    seconds, decimal = divmod(remainder, 10)
    return f"{minutes}:{seconds:02d}.{decimal}" if decimal else f"{minutes}:{seconds:02d}"


def musical_position_label(tick: int, ppq: int, time_signature: tuple[int, int]) -> str:
    """Return one-based bar.beat position from the project's tick and meter data."""
    numerator, denominator = time_signature
    if tick < 0 or ppq <= 0 or numerator <= 0 or denominator <= 0:
        raise ValueError("Timeline position requires non-negative ticks and positive meter/PPQ.")
    beat_numerator = ppq * 4
    if beat_numerator % denominator:
        raise ValueError("PPQ cannot represent the selected time-signature denominator.")
    beat_ticks = beat_numerator // denominator
    bar, remaining = divmod(tick, beat_ticks * numerator)
    beat, _subdivision = divmod(remaining, beat_ticks)
    return f"{bar + 1}.{beat + 1}"


def piano_note_label(note: int, convention: str) -> str:
    names = (("C", "C♯", "D", "E♭", "E", "F", "F♯", "G", "A♭", "A", "B♭", "B")
             if convention != "DE" else
             ("C", "Cis", "D", "Es", "E", "F", "Fis", "G", "As", "A", "B", "H"))
    return f"{names[note % 12]}{octave_of(note)}"


class PianoRoll(tk.Canvas):
    """Draw notes using the scale shared by both comparison panes."""

    def __init__(self, parent: tk.Misc, colors: ThemeColors, label_font: tuple[str, int]) -> None:
        super().__init__(parent, width=320, height=140, bg=colors.bg_surface, highlightthickness=0)
        self._colors = colors
        self._label_font = Font(root=self, font=label_font)

    def set_colors(self, colors: ThemeColors) -> None:
        self._colors = colors
        self.configure(bg=colors.bg_surface)

    def event_at(self, x: int, y: int) -> int | None:
        """Find the topmost note with a small pointer hit area."""
        for item in reversed(self.find_overlapping(x - 3, y - 3, x + 3, y + 3)):
            for tag in self.gettags(item):
                if tag.startswith("event:"):
                    return int(tag.removeprefix("event:"))
        return None

    def draw(
        self,
        timings: Sequence[tuple[int, int]],
        midi_notes: Sequence[Sequence[int]],
        pitch_range: tuple[int, int],
        viewport: TickViewport,
        selected_event: int,
        *,
        bpm: float = 120.0,
        ppq: int = 480,
        convention: str = "INT",
        time_signature: tuple[int, int] = (4, 4),
        note_labels: Sequence[Sequence[str]] | None = None,
        empty_message: str | None = None,
        tempo_map: TempoMap | None = None,
        sections: Sequence[tuple[int, str]] = (),
    ) -> None:
        self.delete("all")
        if not timings:
            if empty_message:
                self.draw_empty(empty_message)
            return
        if self.winfo_width() < 64 or self.winfo_height() <= 30:
            return
        if len(timings) != len(midi_notes):
            raise ValueError("Timeline events and voicings must have matching lengths.")
        if note_labels is not None and (
            len(note_labels) != len(midi_notes)
            or any(len(labels) != len(notes) for labels, notes in zip(note_labels, midi_notes, strict=True))
        ):
            raise ValueError("Every MIDI note must have exactly one corresponding notation label.")
        numerator, denominator = time_signature
        beat_numerator = ppq * 4
        if (
            ppq <= 0 or numerator <= 0 or denominator <= 0
            or beat_numerator % denominator
            or viewport.start < 0 or viewport.end <= viewport.start
        ):
            raise ValueError("Timeline requires a valid tick viewport, PPQ, and time signature.")
        if tempo_map is not None and tempo_map.ppq != ppq:
            raise ValueError("Tempo map and piano roll must use the same PPQ.")
        active_tempo_map = TempoMap(
            list(tempo_map.points) if tempo_map is not None else [TempoPoint(0, bpm)],
            ppq=ppq,
        )
        w, h = self.winfo_width(), self.winfo_height()
        pts = custom_controls.rounded_rect_points(1, 1, w - 1, h - 1, 8)
        self.create_polygon(
            pts, smooth=True, splinesteps=20,
            fill=self._colors.bg_window, outline=self._colors.border, width=1,
            tags=("roll-backdrop",),
        )
        low, high = pitch_range
        low, high = max(0, low - 1), min(127, high + 1)
        label_width = max(self._label_font.measure(piano_note_label(note, convention))
                          for note in range(low, high + 1))
        left = max(44, label_width * 2 + 10)
        top = max(16, self._label_font.metrics("linespace") + 4) if sections else 16
        right, bottom = w - 10, h - self._label_font.metrics("linespace") - 6
        lane = (bottom - top) / (high - low + 1)
        colors = self._colors

        def x(tick: int) -> float:
            return left + (tick - viewport.start) / (viewport.end - viewport.start) * (right - left)

        def y(note: int) -> float:
            return bottom - (note - low + 0.5) * lane

        self._draw_keyboard(low, high, left, right, top, bottom, y, lane, convention)
        if 0 <= selected_event < len(timings):
            event = viewport.clip_event(*timings[selected_event])
            if event is not None:
                start, end = event
                self.create_rectangle(
                    x(start), top, x(end), bottom, outline=colors.border_focus,
                    tags=("selected-event",),
                )
            if selected_event + 1 < len(timings):
                following = viewport.clip_event(*timings[selected_event + 1])
                if following is not None:
                    start, end = following
                    self.create_rectangle(
                        x(start), top, x(end), bottom, dash=(4, 3),
                        outline=colors.border_focus, tags=("following-event",),
                    )

        beat_ticks = beat_numerator // denominator
        bar_ticks = beat_ticks * numerator
        pixels_per_beat = (right - left) * beat_ticks / (viewport.end - viewport.start)
        beat_stride = max(1, int(24 / pixels_per_beat) + 1)
        step = beat_ticks * beat_stride
        for tick in range((viewport.start // step + 1) * step, viewport.end, step):
            if tick % bar_ticks:
                self.create_line(x(tick), top, x(tick), bottom, fill=colors.border)
        first_bar = ((viewport.start + bar_ticks - 1) // bar_ticks) * bar_ticks
        for tick in range(first_bar, viewport.end, bar_ticks):
            self.create_line(x(tick), top, x(tick), bottom, fill=colors.border_focus, width=2)

        for point in active_tempo_map.points:
            if viewport.start < point.start_tick < viewport.end:
                marker_x = x(point.start_tick)
                self.create_line(
                    marker_x, top, marker_x, bottom,
                    fill=colors.harmonic_minor, dash=(3, 3), tags=("tempo-change",),
                )
                anchor = tk.NW if marker_x < (left + right) / 2 else tk.NE
                label_x = marker_x + 3 if anchor == tk.NW else marker_x - 3
                self.create_text(
                    label_x, top + 1, text=f"{point.bpm:g}", anchor=anchor,
                    fill=colors.text_secondary, font=self._label_font,
                    tags=("tempo-change-label",),
                )

        middle = (viewport.start + viewport.end) // 2
        for tick in sorted({viewport.start, middle, viewport.end}):
            anchor = tk.NW if tick == viewport.start else tk.NE if tick == viewport.end else tk.N
            label = (
                f"{musical_position_label(tick, ppq, time_signature)} · "
                f"{elapsed_time_label(tick, bpm, ppq, active_tempo_map)}"
            )
            self.create_text(
                x(tick), bottom + 2, text=label,
                anchor=anchor,
                fill=colors.text_secondary, font=self._label_font, tags=("time-label",),
            )
        current_tempo = active_tempo_map.get_tempo_at_tick(viewport.start)
        self.create_text(
            right, 2, text=f"{current_tempo:g} BPM", anchor=tk.NE,
            fill=colors.text_secondary, font=self._label_font, tags=("tempo-label",),
        )
        tempo_left = self.bbox("tempo-label")[0]
        visible = [item for item in sections if viewport.start <= item[0] < viewport.end]
        for index, (tick, text) in enumerate(visible):
            section_x = x(tick)
            self.create_line(
                section_x, 2, section_x, bottom, fill=colors.text_primary, tags=("section-line",),
            )
            next_x = x(visible[index + 1][0]) if index + 1 < len(visible) else tempo_left
            label = text_fit.fit(text, self._label_font.measure, min(next_x, tempo_left) - section_x - 8)
            if label:
                self.create_text(
                    section_x + 4, 2, text=label, anchor=tk.NW,
                    fill=colors.text_primary, font=self._label_font, tags=("section-label",),
                )
        for start, _ in timings:
            if viewport.start <= start < viewport.end:
                self.create_line(x(start), top, x(start), bottom, fill=colors.border)
        for index, ((start, duration), notes) in enumerate(zip(timings, midi_notes, strict=True)):
            event = viewport.clip_event(start, duration)
            if event is None:
                continue
            event_left, event_right = event
            x_left = x(event_left)
            x_right = min(right, max(x_left + 1, x(event_right)))
            inset = 1 if x_right - x_left > 3 else 0
            half_height = max(1, lane * 0.38)
            for note_index, note in enumerate(notes):
                selected = index == selected_event
                fill = colors.border_focus if selected else colors.harmonic_minor
                self.create_rectangle(
                    x_left + inset, y(note) - half_height, x_right - inset, y(note) + half_height,
                    fill=fill,
                    outline=colors.text_primary if selected else colors.border_focus,
                    width=2 if selected else 1,
                    tags=("note", f"event:{index}"),
                )
                spelling = note_labels[index][note_index] if note_labels is not None else ""
                min_label_height = self._label_font.metrics("linespace") - 3
                if (
                    spelling
                    and half_height * 2 >= min_label_height
                    and x_right - x_left >= self._label_font.measure(spelling) + 8
                ):
                    self.create_text(
                        x_left + 4, y(note), text=spelling, anchor=tk.W,
                        fill=readable_text(fill), font=self._label_font,
                        tags=("note-label", f"event:{index}"),
                    )

    def draw_empty(self, message: str) -> None:
        self.delete("all")
        if self.winfo_width() < 64 or self.winfo_height() <= 30:
            return
        w, h = self.winfo_width(), self.winfo_height()
        pts = custom_controls.rounded_rect_points(1, 1, w - 1, h - 1, 8)
        self.create_polygon(
            pts, smooth=True, splinesteps=20,
            fill=self._colors.bg_window, outline=self._colors.border, width=1,
            tags=("roll-backdrop",),
        )
        self.create_text(
            w / 2, h / 2, text=message, width=max(1, w - 32),
            fill=self._colors.text_secondary, font=self._label_font,
            tags=("empty-message",),
        )

    def _draw_keyboard(self, low, high, left, right, roll_top, roll_bottom, y, lane, convention):
        colors = self._colors
        line_height = self._label_font.metrics("linespace")
        labels = set(range(low, high + 1)) if lane >= line_height else set(
            pitch_axis_labels(low, high, (high - low) * lane, line_height + 2)
        )
        for note in range(low, high + 1):
            center = y(note)
            top, bottom = center - lane / 2, center + lane / 2
            raised = is_black_key(note)
            self.create_rectangle(left, top, right, bottom,
                                  fill=colors.bg_surface if raised else colors.bg_window, outline="")
            self.create_rectangle(2, top, left, bottom, fill=NATURAL_KEY,
                                  outline=KEY_EDGE if lane >= 4 else "", tags=("piano-key",))
            if raised:
                self.create_rectangle(2, top, left / 2, bottom, fill=RAISED_KEY, outline="")
            if note in labels:
                label_y = min(max(center, roll_top + line_height / 2), roll_bottom - line_height / 2)
                self.create_text(left - 4, label_y, text=piano_note_label(note, convention),
                                 fill=RAISED_KEY, anchor=tk.E, font=self._label_font, tags=("pitch-label",))
            if note % 12 == 0:
                self.create_line(left, bottom, right, bottom, fill=colors.border)
        self.tag_raise("pitch-label")
