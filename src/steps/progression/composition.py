"""Bounded continuation search using the session's existing next-chord rules."""

from dataclasses import dataclass
from functools import lru_cache
from itertools import zip_longest
from typing import Literal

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
