"""Whole-project musical analysis summarizing harmony, register, patterns, and voice leading (R06)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from ..keyboard.piano_voicing import PianoConstraints, optimize_piano_path
from ..progression.context import TonalAnalysis, analyze_tonal_context
from ..progression.session import ProgressionSession
from ..theory.chord import parse_chord
from .pattern_analysis import PatternAnalysisResult, analyze_music_patterns
from .timeline import TimelineEvent


@dataclass(frozen=True)
class ProjectAnalysisReport:
    chord_count: int
    total_ticks: int
    harmonic_density_per_bar: float
    tonal_analysis: TonalAnalysis
    pattern_analysis: PatternAnalysisResult
    register_span: tuple[int, int] | None
    voice_leading_total_motion: int | None
    voice_leading_max_leap: int | None
    notable_transitions: tuple[str, ...]


def analyze_musical_project(
    session: ProgressionSession,
    *,
    melody: Sequence[TimelineEvent] = (),
) -> ProjectAnalysisReport:
    """Compute a unified summary of a ProgressionSession and optional melody layer."""
    chords = tuple(parse_chord(sym, session.convention) for sym in session.chords)
    timings = [session.get_chord_event_timing(i) for i in range(len(chords))]
    total_ticks = max((s + d for s, d in timings), default=0)
    ppq = session.state.ppq
    num, den = session.time_signature
    ticks_per_bar = max(1, (ppq * 4 * num) // den)
    bars = max(1.0, total_ticks / ticks_per_bar)
    density = round(len(chords) / bars, 3)

    tonal = analyze_tonal_context(
        chords,
        convention=session.convention,
        durations=tuple(d for _, d in timings) if timings else None,
    )
    patterns = analyze_music_patterns(chords=chords, melody=melody)

    piano_path = optimize_piano_path(chords, PianoConstraints()) if 1 <= len(chords) <= 32 else None
    vl_total = piano_path.total_movement if piano_path is not None else None
    vl_peak = piano_path.maximum_move if piano_path is not None else None
    if piano_path is not None and piano_path.layouts:
        all_pitches = [n for lay in piano_path.layouts for n in lay.voicing.notes]
        reg_span: tuple[int, int] | None = (min(all_pitches), max(all_pitches))
    else:
        reg_span = None

    notable: list[str] = []
    if tonal.candidates:
        for ev_idx, ev in enumerate(tonal.candidates[0].events):
            if ev.outside_pitch_classes:
                notable.append(f"pos={ev_idx}:{session.chords[ev_idx]}:outside_pcs={ev.outside_pitch_classes}")

    return ProjectAnalysisReport(
        chord_count=len(chords),
        total_ticks=total_ticks,
        harmonic_density_per_bar=density,
        tonal_analysis=tonal,
        pattern_analysis=patterns,
        register_span=reg_span,
        voice_leading_total_motion=vl_total,
        voice_leading_max_leap=vl_peak,
        notable_transitions=tuple(notable),
    )
