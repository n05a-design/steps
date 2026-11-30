"""Optional contextual readouts for the existing keyboard workbench."""

from dataclasses import dataclass
from itertools import product
from typing import Iterable

from ..theory.exceptions import MusicTheoryError
from ..theory.interval import interval_between_spellings
from ..theory.scale import ScaleDefinition
from ..theory.scale_analysis import ScaleFit, rank_scale_fits
from .model import piano_key, sorted_unique_notes
from .recognition import CandidateKind, ChordCandidate, RecognitionResult, recognize_chord


@dataclass(frozen=True)
class IntervalReading:
    lower: int
    higher: int
    semitones: int
    interval_class: int
    possible_written_names: tuple[str, ...]


@dataclass(frozen=True)
class ExtraToneReading:
    candidate: ChordCandidate
    extra_notes: tuple[int, ...]


@dataclass(frozen=True)
class KeyboardInspection:
    recognition: RecognitionResult
    intervals_from_bass: tuple[IntervalReading, ...]
    outside_overlay: tuple[int, ...] | None
    scale_fits: tuple[ScaleFit, ...]
    extra_tone_readings: tuple[ExtraToneReading, ...]


def _intervals(notes: tuple[int, ...]) -> tuple[IntervalReading, ...]:
    if not notes:
        return ()
    bass = notes[0]
    left = piano_key(bass).enharmonic_spellings()
    result = []
    for midi in notes[1:]:
        names = set()
        for first, last in product(left, piano_key(midi).enharmonic_spellings()):
            try:
                interval = interval_between_spellings(first, last)
            except MusicTheoryError:
                continue
            names.add((interval.number, interval.quality))
        span = midi - bass
        result.append(IntervalReading(bass, midi, span, min(span % 12, -span % 12),
                                      tuple(f"{quality}{number}" for number, quality in sorted(names))))
    return tuple(result)


def inspect_keyboard(
    notes: Iterable[int], *, key: ScaleDefinition | None = None, overlay: ScaleDefinition | None = None,
    include_extra_tone_readings: bool = False,
) -> KeyboardInspection:
    """Preserve canonical recognition and label optional one-extra-tone readings separately."""
    active = sorted_unique_notes(notes)
    base = recognize_chord(active, key)
    scales = rank_scale_fits(base.pitch_classes, limit=8)
    overlay_pcs = set(map(int, overlay.pitch_classes)) if overlay is not None else None
    outside = tuple(midi for midi in active if midi % 12 not in overlay_pcs) if overlay_pcs is not None else None
    alternatives = []
    if include_extra_tone_readings and len(base.pitch_classes) >= 4:
        for pc in base.pitch_classes:
            if pc == active[0] % 12:
                continue
            kept = tuple(n for n in active if n % 12 != pc)
            extra = tuple(n for n in active if n % 12 == pc)
            for candidate in recognize_chord(kept, key, allow_incomplete=False).candidates:
                if candidate.kind is CandidateKind.EXACT:
                    alternatives.append(ExtraToneReading(candidate, extra))
    return KeyboardInspection(base, _intervals(active), outside, scales, tuple(alternatives[:24]))
