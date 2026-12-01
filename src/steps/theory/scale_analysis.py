"""Deterministic pitch-material comparisons for registered scales."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Iterable

from .exceptions import MusicTheoryError
from .pitch import NoteSpelling, parse_spelling
from .scale import SCALE_TEMPLATES, ScaleDefinition, construct_scale


@dataclass(frozen=True)
class ScaleFit:
    scale: ScaleDefinition
    present: tuple[int, ...]
    outside: tuple[int, ...]
    unobserved: tuple[int, ...]


@dataclass(frozen=True)
class ScaleComparison:
    common: tuple[int, ...]
    left_only: tuple[int, ...]
    right_only: tuple[int, ...]
    same_tonic_pitch_class: bool


def compare_scales(left: ScaleDefinition, right: ScaleDefinition) -> ScaleComparison:
    """Compare sounding pitch classes while keeping the two written scales independent."""
    lpcs, rpcs = set(map(int, left.pitch_classes)), set(map(int, right.pitch_classes))
    return ScaleComparison(tuple(sorted(lpcs & rpcs)), tuple(sorted(lpcs - rpcs)),
                           tuple(sorted(rpcs - lpcs)), left.root.pitch_class == right.root.pitch_class)


def scale_steps(scale: ScaleDefinition) -> tuple[int, ...]:
    """Successive semitone steps including the wrap to the next octave."""
    intervals = scale.intervals + (12,)
    return tuple(b - a for a, b in zip(intervals, intervals[1:]))


@lru_cache(maxsize=1)
def _catalog() -> tuple[tuple[ScaleDefinition, frozenset[int]], ...]:
    # Conventional single-accidental spellings; preserve distinct enharmonic names.
    roots = "C C# Db D D# Eb E F F# Gb G G# Ab A A# Bb B".split()
    results = []
    for template in SCALE_TEMPLATES.values():
        for root in roots:
            try:
                scale = construct_scale(parse_spelling(root, "INT"), template)
            except MusicTheoryError:
                # A written variant can exceed the existing accidental limits.
                continue
            results.append((scale, frozenset(map(int, scale.pitch_classes))))
    return tuple(results)


def rank_scale_fits(
    pitch_classes: Iterable[int], *, tonic: NoteSpelling | None = None, limit: int = 24,
) -> tuple[ScaleFit, ...]:
    """Order by outside tones, then unobserved tones. This is set fit, independent of tonality."""
    notes = set()
    for note in pitch_classes:
        if type(note) is not int or not 0 <= note <= 11:
            raise ValueError("Expected integer pitch classes in 0..11.")
        notes.add(note)
    if type(limit) is not int or not 1 <= limit <= 128:
        raise ValueError("Scale candidate limit must be in 1..128.")
    if not notes:
        return ()
    # Preserve the caller's spelling and normalize to a representative register for scale construction.
    if tonic is None:
        catalog = _catalog()
    else:
        written_root = NoteSpelling(tonic.step, tonic.alteration, 4)
        candidates = []
        for template in SCALE_TEMPLATES.values():
            try:
                scale = construct_scale(written_root, template)
            except MusicTheoryError:
                continue
            candidates.append((scale, frozenset(map(int, scale.pitch_classes))))
        catalog = candidates
    fits = (ScaleFit(scale, tuple(sorted(notes & pcs)), tuple(sorted(notes - pcs)),
                     tuple(sorted(pcs - notes))) for scale, pcs in catalog)
    return tuple(sorted(fits, key=lambda f: (len(f.outside), len(f.unobserved), f.scale.name,
                                            f.scale.root.render("INT")))[:limit])
