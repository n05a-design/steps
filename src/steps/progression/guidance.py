"""Tk-free grouping of next-chord recommendations for the guided workflow (E11-B3).

The categories describe pitch-class membership only; they make no stylistic or
historical claim. A recommendation is

* ``diatonic`` when every chord tone belongs to the project key's scale,
* ``dominant`` when it lies outside the scale and its root falls a fifth to a
  root of the key's scale as a chord with major third and minor seventh, or as
  a major triad that is not part of the parallel scale; the major triad on the
  key's fifth degree also counts,
* ``borrowed`` when every chord tone belongs to the parallel major/minor scale,
* ``chromatic`` otherwise.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Literal

from ..theory.chord import parse_chord
from ..theory.exceptions import MusicTheoryError
from ..theory.pitch import parse_spelling
from ..theory.scale import construct_scale
from .session import ChordRecommendation

GuidedCategory = Literal["diatonic", "dominant", "borrowed", "chromatic"]
CATEGORIES: tuple[GuidedCategory, ...] = ("diatonic", "dominant", "borrowed", "chromatic")


@dataclass(frozen=True)
class GuidedRecommendation:
    """One recommendation with its category for display in the guided view."""

    recommendation: ChordRecommendation
    category: GuidedCategory

    @property
    def symbol(self) -> str:
        return self.recommendation.candidate_symbol


def _scale_pitch_classes(tonic: str, mode: str, convention: str) -> frozenset[int]:
    scale = construct_scale(parse_spelling(tonic, convention=convention), mode)
    return frozenset(int(pc) for pc in scale.pitch_classes)


def categorize(symbol: str, tonic: str, minor: bool, convention: Literal["INT", "DE"]) -> GuidedCategory:
    """Return the pitch-class category of ``symbol`` in the given major or minor key."""
    chord = parse_chord(symbol, convention=convention)
    tones = frozenset(int(pc) for pc in chord.pitch_class_set)
    home = _scale_pitch_classes(tonic, "aeolian" if minor else "ionian", convention)
    if tones <= home:
        return "diatonic"
    root = int(chord.root.pitch_class)
    intervals = set(chord.theoretical_intervals)
    tonic_pc = int(parse_spelling(tonic, convention=convention).pitch_class)
    parallel = _scale_pitch_classes(tonic, "ionian" if minor else "aeolian", convention)
    falls_to_scale_root = (root + 5) % 12 in home
    seventh_type = {4, 10} <= intervals and falls_to_scale_root
    major_triad = {4, 7} <= intervals and 10 not in intervals
    applied_triad = major_triad and falls_to_scale_root and not tones <= parallel
    major_fifth_degree = major_triad and root == (tonic_pc + 7) % 12
    if seventh_type or applied_triad or major_fifth_degree:
        return "dominant"
    if tones <= parallel:
        return "borrowed"
    return "chromatic"


def guided_recommendations(
    recommendations: Iterable[ChordRecommendation],
    tonic: str,
    minor: bool,
    convention: Literal["INT", "DE"],
    *,
    limit: int = 3,
) -> tuple[GuidedRecommendation, ...]:
    """Deduplicate by symbol, keep the recommender's order and attach categories.

    Candidates whose symbol cannot be parsed in the current notation are left
    out instead of being shown with a guessed category.
    """
    if limit < 1:
        raise ValueError("limit must be positive")
    result: list[GuidedRecommendation] = []
    seen: set[str] = set()
    for recommendation in recommendations:
        symbol = recommendation.candidate_symbol
        if symbol in seen:
            continue
        seen.add(symbol)
        try:
            category = categorize(symbol, tonic, minor, convention)
        except (MusicTheoryError, ValueError):
            continue
        result.append(GuidedRecommendation(recommendation, category))
        if len(result) == limit:
            break
    return tuple(result)
