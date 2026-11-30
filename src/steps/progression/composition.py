"""Bounded continuation search using the session's existing next-chord rules."""

from dataclasses import dataclass
from functools import lru_cache
from fractions import Fraction
from itertools import zip_longest
from typing import Literal

from ..models.rhythm_analysis import retime_events
from ..models.timeline import TempoMap, TempoPoint, TimeSignature, Timeline, TimelineEvent
from ..theory.chord import parse_chord
from ..theory.exceptions import MusicTheoryError
from ..theory.pitch import parse_spelling
from ..theory.scale import ScaleDefinition, construct_scale
from .context import TonalCandidate, analyze_in_context
from .session import ChordRecommendation, ProgressionSession


@dataclass(frozen=True)
class CompositionStep:
    symbol: str
    reasons: tuple[ChordRecommendation, ...]
    common_pitch_classes: tuple[int, ...]
    written_bass_distance: int
    outside_key: tuple[int, ...]


@dataclass(frozen=True)
class Continuation:
    source: tuple[tuple[str, ...], str, bool, str, str]
    steps: tuple[CompositionStep, ...]
    analysis: TonalCandidate


@dataclass(frozen=True)
class ProgressionComparison:
    left: TonalCandidate
    right: TonalCandidate
    left_timing: tuple[tuple[int, int], ...]
    right_timing: tuple[tuple[int, int], ...]
    common_pitch_classes: tuple[int, ...]
    different_symbol_positions: tuple[int, ...]


def _scale(session: ProgressionSession) -> ScaleDefinition:
    return construct_scale(parse_spelling(session.key_root, session.convention),
                           "aeolian" if session.is_minor else "ionian")


def compare_progressions(left: ProgressionSession, right: ProgressionSession) -> ProgressionComparison:
    """Compare each sequence in its stated key and timing, without ranking compositions."""
    def read(session):
        chords = tuple(parse_chord(c, session.convention) for c in session.chords)
        timings = tuple(session.get_chord_event_timing(i) for i in range(len(chords)))
        analysis = analyze_in_context(chords, _scale(session), convention=session.convention,
                                      durations=tuple(duration for _, duration in timings))
        return analysis, timings, set().union(*(ch.pitch_class_set for ch in chords))
    l, lt, lp = read(left)
    r, rt, rp = read(right)
    left_chords, right_chords = ([parse_chord(symbol, session.convention) for symbol in session.chords]
                                  for session in (left, right))
    changed = tuple(i for i, pair in enumerate(zip_longest(left_chords, right_chords)) if pair[0] != pair[1])
    return ProgressionComparison(l, r, lt, rt, tuple(sorted(lp & rp)), changed)


def extend_progression(
    session: ProgressionSession, *, steps: int = 2, width: int = 8,
    goal: Literal["open", "tonic", "authentic"] = "open",
) -> tuple[Continuation, ...]:
    """Return reversible candidate paths. Each edge comes from the existing Next Chord Explorer."""
    if type(steps) is not int or not 1 <= steps <= 4 or type(width) is not int or not 1 <= width <= 24:
        raise ValueError("Continuation search allows 1..4 steps and beam width 1..24.")
    if goal not in ("open", "tonic", "authentic"):
        raise ValueError("Unknown continuation goal.")
    if not session.chords:
        return ()
    if len(session.chords) > 256:
        raise ValueError("Continuation context is limited to 256 original chords.")
    scale = _scale(session)
    pcs = set(map(int, scale.pitch_classes))
    convention = session.convention

    @lru_cache(maxsize=128)
    def parse(symbol):
        return parse_chord(symbol, convention)

    @lru_cache(maxsize=128)
    def expand(symbol):
        scratch = ProgressionSession([symbol], session.key_root, session.is_minor, convention,
                                     voice_leading_style=session.voice_leading_style)
        deduplicated = {}
        for reason in scratch.explore_next_chords(0):
            deduplicated.setdefault(reason.candidate_symbol, []).append(reason)
        start = parse(symbol)
        result = []
        for next_symbol, reasons in deduplicated.items():
            try:
                target = parse(next_symbol)
            except MusicTheoryError:
                continue
            bass_move = int((target.bass or target.root).pitch_class) - int((start.bass or start.root).pitch_class)
            result.append(CompositionStep(next_symbol, tuple(reasons), tuple(sorted(start.pitch_class_set & target.pitch_class_set)),
                                          min(bass_move % 12, -bass_move % 12),
                                          tuple(sorted(target.pitch_class_set - pcs))))
        return tuple(result)

    original = tuple(parse(c) for c in session.chords)
    paths: list[tuple[CompositionStep, ...]] = [()]
    results = []
    for depth in range(steps):
        paths = [path + (edge,) for path in paths
                 for edge in expand(path[-1].symbol if path else session.chords[-1])]

        def cost(path):
            return (sum(len(edge.outside_key) for edge in path),
                    -sum(len(edge.common_pitch_classes) for edge in path),
                    sum(edge.written_bass_distance for edge in path), tuple(edge.symbol for edge in path))

        if depth < steps - 1:
            paths = sorted(paths, key=cost)[:width]
            continue
        for path in sorted(paths, key=cost):
            chords = original + tuple(parse(edge.symbol) for edge in path)
            analysis = analyze_in_context(chords, scale, convention=convention)
            if goal == "tonic" and len(chords) - 1 not in analysis.tonic_events:
                continue
            if goal == "authentic" and not any(c.final and c.kind in {"AUTHENTIC", "MINOR_AUTHENTIC", "II_V_I"}
                                               for c in analysis.cadences):
                continue
            results.append(Continuation(_source(session), path, analysis))
            if len(results) == width:
                break
    return tuple(results)


def _source(session: ProgressionSession) -> tuple[tuple[str, ...], str, bool, str, str]:
    return tuple(session.chords), session.key_root, session.is_minor, session.convention, session.voice_leading_style.value


def apply_continuation(session: ProgressionSession, continuation: Continuation) -> None:
    """Explicitly apply a still-valid candidate through the existing session undo stack."""
    if continuation.source != _source(session):
        raise ValueError("The source progression or analysis context changed.")
    session.append_chords(step.symbol for step in continuation.steps)


def chord_timeline(session: ProgressionSession) -> Timeline:
    """Read the same absolute timings, PPQ and meter used by supported project export."""
    ppq = session.state.ppq
    events = [
        TimelineEvent(f"chord-{index}", "trk_chords", "CHORD", *session.get_chord_event_timing(index),
                      parse_chord(symbol, session.convention))
        for index, symbol in enumerate(session.chords)
    ]
    return Timeline(sorted(events, key=lambda event: event.start_tick), ppq,
                    TempoMap([TempoPoint(0, session.bpm)], ppq), TimeSignature(*session.time_signature))


@dataclass(frozen=True)
class ProgressionVariation:
    source: tuple[tuple[str, ...], str, bool, str, str]
    source_timings: tuple[tuple[int, int], ...]
    symbols: tuple[str, ...]
    timings: tuple[tuple[int, int], ...]
    key_root: str


def propose_variation(
    session: ProgressionSession, *, semitones: int = 0, replacement: tuple[int, str] | None = None,
    time_scale: Fraction = Fraction(1), time_shift: int = 0,
) -> ProgressionVariation:
    """Derive transposed, substituted and retimed alternatives without editing the source."""
    scratch = ProgressionSession(session.chords, session.key_root, session.is_minor, session.convention,
                                 session.bpm, session.voice_leading_style)
    timing = tuple(session.get_chord_event_timing(i) for i in range(len(session.chords)))
    for i, (start, duration) in enumerate(timing):
        scratch.set_chord_event_timing(i, start, duration)
    if replacement is not None:
        scratch.set_chord(*replacement)
    scratch.transpose(semitones)
    # Maintain editor slot order even when events are intentionally entered out of time order.
    events = (TimelineEvent(str(i), "trk_chords", "CHORD", start, duration, symbol)
              for i, (symbol, (start, duration)) in enumerate(zip(scratch.chords, timing, strict=True)))
    transformed = sorted(retime_events(tuple(events), scale=time_scale, shift=time_shift),
                         key=lambda event: int(event.event_id))
    new_times = tuple((event.start_tick, event.duration_ticks) for event in transformed)
    return ProgressionVariation(_source(session), timing, tuple(scratch.chords), new_times, scratch.key_root)


def apply_variation(session: ProgressionSession, variation: ProgressionVariation) -> None:
    """Apply a variation only while its source symbols, key and timings are still current."""
    if variation.source != _source(session) or variation.source_timings != tuple(session.state.chord_event_timings):
        raise ValueError("The source progression or timing changed.")
    session.apply_progression_edit(variation.symbols, variation.timings, variation.key_root)


@dataclass(frozen=True)
class ProgressionTemplate:
    template_id: str
    title: str
    is_minor: bool
    semitone_offsets: tuple[int, ...]
    qualities: tuple[str, ...]
    description: str


COMPOSITION_TEMPLATES: dict[str, ProgressionTemplate] = {
    "ii_V_I_major": ProgressionTemplate(
        "ii_V_I_major", "Jazz ii-V-I (Major)", False, (2, 7, 0), ("m7", "7", "maj7"),
        "Standard major-key ii7-V7-Imaj7 cadence.",
    ),
    "I_V_vi_IV": ProgressionTemplate(
        "I_V_vi_IV", "Axis Progression", False, (0, 7, 9, 5), ("", "", "m", ""),
        "Four-chord diatonic loop I-V-vi-IV.",
    ),
    "i_iv_V_i_minor": ProgressionTemplate(
        "i_iv_V_i_minor", "Minor Authentic Cadence", True, (0, 5, 7, 0), ("m", "m", "7", "m"),
        "Natural/harmonic minor i-iv-V7-i.",
    ),
    "turnaround_I_vi_ii_V": ProgressionTemplate(
        "turnaround_I_vi_ii_V", "Rhythm Turnaround", False, (0, 9, 2, 7), ("maj7", "m7", "m7", "7"),
        "Classic I-vi-ii-V turnaround.",
    ),
}


def list_progression_templates() -> tuple[ProgressionTemplate, ...]:
    """Return all registered reusable composition templates (E06)."""
    return tuple(COMPOSITION_TEMPLATES[k] for k in sorted(COMPOSITION_TEMPLATES))


def instantiate_progression_template(
    template_id: str,
    key_root: str = "C",
    *,
    convention: str = "INT",
    bpm: float = 120.0,
) -> ProgressionSession:
    """Instantiate a reusable composition template as a ProgressionSession in any key."""
    if template_id not in COMPOSITION_TEMPLATES:
        raise ValueError(f"Unknown progression template: {template_id!r}")
    tpl = COMPOSITION_TEMPLATES[template_id]
    root_spelling = parse_spelling(key_root, convention)
    symbols: list[str] = []
    for offset, qual in zip(tpl.semitone_offsets, tpl.qualities, strict=True):
        chord_root = root_spelling.transpose_chromatic(offset)
        pitch_name = chord_root.render(convention).rstrip("0123456789-")
        chord_sym = f"{pitch_name}{qual}"
        parse_chord(chord_sym, convention)
        symbols.append(chord_sym)
    return ProgressionSession(symbols, key_root=key_root, is_minor=tpl.is_minor, convention=convention, bpm=bpm)


def solve_constrained_progression(
    start_symbol: str,
    end_symbol: str,
    *,
    key_root: str = "C",
    is_minor: bool = False,
    convention: str = "INT",
    steps: int = 2,
    max_complexity: int = 5,
    bass_pcs: tuple[int, ...] | None = None,
    width: int = 12,
) -> tuple[Continuation, ...]:
    """Bounded search for continuations from start_symbol ending on end_symbol under constraints (R02)."""
    if type(steps) is not int or not 1 <= steps <= 4:
        raise ValueError("Constrained solver supports 1..4 continuation steps.")
    if type(max_complexity) is not int or max_complexity < 3:
        raise ValueError("max_complexity must be an integer >= 3.")
    target_chord = parse_chord(end_symbol, convention)
    if bass_pcs is not None and len(bass_pcs) != steps:
        raise ValueError("bass_pcs length must match steps.")
    seed_session = ProgressionSession([start_symbol], key_root=key_root, is_minor=is_minor, convention=convention)
    raw = extend_progression(seed_session, steps=steps, width=min(24, max(width * 2, 12)), goal="open")
    matched: list[Continuation] = []
    for cand in raw:
        last_chord = parse_chord(cand.steps[-1].symbol, convention)
        if last_chord.root.pitch_class != target_chord.root.pitch_class or last_chord.quality != target_chord.quality:
            continue
        if any(len(parse_chord(st.symbol, convention).pitch_class_set) > max_complexity for st in cand.steps):
            continue
        if bass_pcs is not None:
            ok_bass = True
            for st, req_pc in zip(cand.steps, bass_pcs, strict=True):
                ch = parse_chord(st.symbol, convention)
                actual_pc = int((ch.bass or ch.root).pitch_class)
                if actual_pc != (req_pc % 12):
                    ok_bass = False
                    break
            if not ok_bass:
                continue
        matched.append(cand)
        if len(matched) >= width:
            break
    return tuple(matched)
