"""Spelling-aware evidence for candidate tonal contexts and structural cadences."""

from dataclasses import dataclass
from typing import Sequence

from ..theory.chord import ChordDefinition
from ..theory.pitch import NoteSpelling
from ..theory.scale import ScaleDefinition, construct_scale
from ..theory.exceptions import MusicTheoryError
from .harmony_analysis import format_harmonic_degree, has_dominant_quality, written_root_interval


@dataclass(frozen=True)
class HarmonicEvent:
    degree: int
    root_offset: int
    roman_numeral: str
    functions: tuple[str, ...]
    outside_pitch_classes: tuple[int, ...]
    tendency_pitch_classes: tuple[int, ...]


@dataclass(frozen=True)
class CadenceCandidate:
    start_index: int
    end_index: int
    kind: str
    final: bool
    root_position_symbols: bool
    melodic_tonic_supplied: bool


@dataclass(frozen=True)
class TonalCandidate:
    scale: ScaleDefinition
    evidence_score: int
    tonic_events: tuple[int, ...]
    events: tuple[HarmonicEvent, ...]
    cadences: tuple[CadenceCandidate, ...]


@dataclass(frozen=True)
class TonalAnalysis:
    status: str
    candidates: tuple[TonalCandidate, ...]
    cyclic: bool


def _pc(note: NoteSpelling) -> int:
    return int(note.pitch_class)


def _triad_size(chord: ChordDefinition, third: int) -> bool:
    return {third, 7} <= set(chord.theoretical_intervals)


def _dominant_to(chord: ChordDefinition, target: ChordDefinition) -> bool:
    return (
        has_dominant_quality(chord)
        and written_root_interval(chord.root, target.root) == (4, 7)
        and any(_triad_size(target, third) for third in (3, 4))
    )


def _leading_to(chord: ChordDefinition, target: ChordDefinition) -> bool:
    return (
        chord.quality in {"dim", "dim7", "m7b5"}
        and written_root_interval(chord.root, target.root) == (6, 11)
        and any(_triad_size(target, third) for third in (3, 4))
    )


def _cadences(
    chords: Sequence[ChordDefinition], degrees: Sequence[tuple[int, int]], tonics: set[int],
    minor: bool, cyclic: bool, melody_end: NoteSpelling | None,
) -> tuple[CadenceCandidate, ...]:
    found = []
    for i in range(1, len(chords)):
        previous, current = chords[i-1:i+1]
        dominant = degrees[i-1] == (4, 7) and has_dominant_quality(previous)
        final = not cyclic and i == len(chords) - 1
        kind = None
        start = i - 1
        if i in tonics:
            if dominant:
                kind = "MINOR_AUTHENTIC" if minor else "AUTHENTIC"
                if i >= 2 and degrees[i-2] == (1, 2):
                    lead_in = set(chords[i-2].theoretical_intervals)
                    expected = {3, 6} if minor else {3, 7}
                    if expected <= lead_in:
                        kind, start = "II_V_I", i - 2
            elif degrees[i-1] == (3, 5) and any(_triad_size(previous, size) for size in (3, 4)):
                kind = "PLAGAL"
            elif degrees[i-1] == (6, 10) and _triad_size(previous, 4):
                kind = "SUBTONIC_TO_TONIC"
        elif dominant and degrees[i] == ((5, 8) if minor else (5, 9)) and _triad_size(current, 4 if minor else 3):
            kind = "DECEPTIVE"
        elif final and degrees[i] == (4, 7) and has_dominant_quality(current) and degrees[i-1] != degrees[i]:
            kind = "HALF_CLOSE"
        if kind is not None:
            root_position = all(c.bass is None or c.bass.pitch_class == c.root.pitch_class
                                for c in chords[i-1:i+1])
            melodic_check = final and i in tonics and melody_end is not None and melody_end.pitch_class == current.root.pitch_class
            found.append(CadenceCandidate(start, i, kind, final, root_position, melodic_check))
    return tuple(found)


def analyze_in_context(
    chords: Sequence[ChordDefinition], scale: ScaleDefinition, *, convention: str = "INT",
    cyclic: bool = False, durations: Sequence[int] | None = None, melody_end: NoteSpelling | None = None,
) -> TonalCandidate:
    """Inspect one stated context. Cadences describe chord patterns and available evidence."""
    if durations is not None and (len(durations) != len(chords) or any(type(d) is not int or d <= 0 for d in durations)):
        raise ValueError("Supply a positive duration for each chord.")
    if convention not in ("INT", "DE"):
        raise ValueError("Convention must be INT or DE.")
    tonic = scale.root
    minor = scale.name != "ionian" and 3 in scale.intervals
    pcs = set(map(int, scale.pitch_classes))
    degree_pairs = [written_root_interval(ch.root, tonic) for ch in chords]
    tonics = {i for i, ch in enumerate(chords) if degree_pairs[i] == (0, 0) and _triad_size(ch, 3 if minor else 4)}
    cadences = _cadences(chords, degree_pairs, tonics, minor, cyclic, melody_end)
    try:
        parallel = construct_scale(tonic, "ionian" if minor else "aeolian")
        parallel_pcs = set(map(int, parallel.pitch_classes))
    except MusicTheoryError:
        parallel_pcs = set()

    score = len(tonics) * 2
    if durations and tonics:
        score += int(sum(durations[i] for i in tonics) * 3 // sum(durations))
    if melody_end is not None and not cyclic and melody_end.pitch_class == tonic.pitch_class:
        score += 2
    events = []
    for i, chord in enumerate(chords):
        degree, offset = degree_pairs[i]
        following = chords[(i+1) % len(chords)] if i+1 < len(chords) or cyclic else None
        functions = []
        outside = chord.pitch_class_set - pcs
        tendencies = set()
        if i in tonics:
            functions.append("TONIC")
        if (degree, offset) == (4, 7) and has_dominant_quality(chord):
            functions.append("DOMINANT")
        if following is not None and _dominant_to(chord, following):
            functions.append("FIFTH_RESOLUTION")
            if written_root_interval(following.root, tonic) != (0, 0) and outside:
                functions.append("APPLIED_DOMINANT")
            tendencies.add((_pc(chord.root) + 4) % 12)
            if 10 in chord.theoretical_intervals:
                tendencies.add((_pc(chord.root) + 10) % 12)
        if following is not None and _leading_to(chord, following):
            functions.append("LEADING_TONE" if written_root_interval(following.root, tonic) == (0, 0)
                             else "APPLIED_LEADING_TONE")
            tendencies.add(_pc(chord.root))
        if outside and chord.pitch_class_set <= parallel_pcs:
            functions.append("PARALLEL_MODE_FIT")
        allowed = {(_pc(tonic) + 11) % 12} if minor and {"DOMINANT", "LEADING_TONE"} & set(functions) else set()
        score += 2 if outside <= allowed else -len(outside - allowed)
        # The modal label is the written degree in the corresponding major/minor reference.
        events.append(HarmonicEvent(degree+1, offset, format_harmonic_degree(chord, tonic, minor, convention, following),
                                    tuple(functions), tuple(sorted(outside)), tuple(sorted(tendencies))))
    score += sum((6 if c.final else 3) for c in cadences if c.kind in {"AUTHENTIC", "MINOR_AUTHENTIC", "II_V_I"})
    score += sum(2 for c in cadences if c.final and c.kind in {"PLAGAL", "SUBTONIC_TO_TONIC"})
    if chords and len(chords) - 1 in tonics and not cyclic:
        score += 2
    return TonalCandidate(scale, score, tuple(sorted(tonics)), tuple(events), cadences)


def analyze_tonal_context(
    chords: Sequence[ChordDefinition], *, convention: str = "INT", cyclic: bool = False,
    durations: Sequence[int] | None = None, melody_end: NoteSpelling | None = None, limit: int = 12,
    modes: tuple[str, ...] = ("ionian", "aeolian", "dorian", "mixolydian"),
) -> TonalAnalysis:
    """Rank observed roots under registered modes using explicit ordinal evidence weights."""
    if not 1 <= limit <= 32 or not 1 <= len(modes) <= 12 or len(chords) > 256:
        raise ValueError("Tonal search requires 1..32 results, 1..12 modes and at most 256 chords.")
    roots = dict.fromkeys(NoteSpelling(c.root.step, c.root.alteration, 4) for c in chords)
    candidates = []
    from ..theory.scale import get_scale_template
    for mode in dict.fromkeys(modes):
        if get_scale_template(mode) is None:
            raise ValueError(f"Unknown scale mode: {mode!r}")
        for root in roots:
            try:
                scale = construct_scale(root, mode)
            except MusicTheoryError:
                continue
            candidate = analyze_in_context(chords, scale, convention=convention, cyclic=cyclic,
                                           durations=durations, melody_end=melody_end)
            if candidate.tonic_events:
                candidates.append(candidate)
    candidates.sort(key=lambda c: (-c.evidence_score, c.scale.root.render("INT"), c.scale.name))
    supported = candidates and any(c.final and c.kind in {"AUTHENTIC", "MINOR_AUTHENTIC", "II_V_I"}
                                   for c in candidates[0].cadences)
    clear_margin = len(candidates) < 2 or candidates[0].evidence_score - candidates[1].evidence_score >= 3
    status = "INSUFFICIENT_CONTEXT" if len(chords) < 2 or not candidates else (
        "SUPPORTED_CANDIDATE" if supported and clear_margin else "AMBIGUOUS"
    )
    return TonalAnalysis(status, tuple(candidates[:limit]), cyclic)


@dataclass(frozen=True)
class PivotChordCandidate:
    index: int
    chord_symbol: str
    roman_in_source: str
    roman_in_target: str
    shared_pitch_classes: tuple[int, ...]
    source_outside_pcs: tuple[int, ...]
    target_outside_pcs: tuple[int, ...]


@dataclass(frozen=True)
class KeyComparisonResult:
    source_scale: ScaleDefinition
    target_scale: ScaleDefinition
    source_score: int
    target_score: int
    shared_scale_pcs: tuple[int, ...]
    pivot_candidates: tuple[PivotChordCandidate, ...]
    transition_kind: str


def compare_keys_and_pivots(
    chords: Sequence[ChordDefinition],
    source_scale: ScaleDefinition,
    target_scale: ScaleDefinition,
    *,
    convention: str = "INT",
    cyclic: bool = False,
) -> KeyComparisonResult:
    """Compare two candidate tonal contexts over a progression and identify pivot chords."""
    if convention not in ("INT", "DE"):
        raise ValueError("Convention must be INT or DE.")
    src_cand = analyze_in_context(chords, source_scale, convention=convention, cyclic=cyclic)
    tgt_cand = analyze_in_context(chords, target_scale, convention=convention, cyclic=cyclic)
    src_pcs = set(map(int, source_scale.pitch_classes))
    tgt_pcs = set(map(int, target_scale.pitch_classes))
    shared_scale = tuple(sorted(src_pcs & tgt_pcs))

    pivots: list[PivotChordCandidate] = []
    for idx, chord in enumerate(chords):
        src_ev = src_cand.events[idx]
        tgt_ev = tgt_cand.events[idx]
        if not src_ev.outside_pitch_classes and not tgt_ev.outside_pitch_classes:
            pivots.append(
                PivotChordCandidate(
                    index=idx,
                    chord_symbol=chord.symbol,
                    roman_in_source=src_ev.roman_numeral,
                    roman_in_target=tgt_ev.roman_numeral,
                    shared_pitch_classes=tuple(sorted(chord.pitch_class_set)),
                    source_outside_pcs=src_ev.outside_pitch_classes,
                    target_outside_pcs=tgt_ev.outside_pitch_classes,
                )
            )

    has_target_cadence = any(
        c.kind in {"AUTHENTIC", "MINOR_AUTHENTIC", "II_V_I"} for c in tgt_cand.cadences
    )
    if source_scale.root.pitch_class == target_scale.root.pitch_class and source_scale.name == target_scale.name:
        transition_kind = "IDENTICAL_CONTEXT"
    elif pivots and has_target_cadence:
        transition_kind = "PIVOT_MODULATION_CANDIDATE"
    elif has_target_cadence and tgt_cand.tonic_events:
        transition_kind = "TONICIZATION_OR_DIRECT_SHIFT"
    elif pivots:
        transition_kind = "SHARED_DIATONIC_AMBIGUOUS"
    else:
        transition_kind = "CHROMATIC_OR_DISTANT"

    return KeyComparisonResult(
        source_scale=source_scale,
        target_scale=target_scale,
        source_score=src_cand.evidence_score,
        target_score=tgt_cand.evidence_score,
        shared_scale_pcs=shared_scale,
        pivot_candidates=tuple(pivots),
        transition_kind=transition_kind,
    )
