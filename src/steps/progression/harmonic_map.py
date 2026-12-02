"""Deterministic, UI-independent diatonic harmonic map data."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ..theory.chord import parse_chord
from ..theory.exceptions import MusicTheoryError
from ..theory.pitch import parse_spelling
from ..theory.scale import SCALE_TEMPLATES, construct_scale


HARMONIC_MAP_MODES = (
    "ionian",
    "dorian",
    "phrygian",
    "lydian",
    "mixolydian",
    "aeolian",
    "locrian",
)


@dataclass(frozen=True)
class HarmonicMapNode:
    degree: int
    roman_triad: str
    roman_seventh: str
    symbol: str
    seventh_symbol: str
    pitch_classes: tuple[int, ...]
    relation: str


@dataclass(frozen=True)
class HarmonicMap:
    tonic: str
    mode: str
    convention: Literal["INT", "DE"]
    scale_notes: tuple[str, ...]
    nodes: tuple[HarmonicMapNode, ...]


def _roman(degree: int, quality: str, *, seventh: bool) -> str:
    major = ("I", "II", "III", "IV", "V", "VI", "VII")
    numeral = major[degree - 1]
    triads = {
        "": numeral,
        "m": numeral.lower(),
        "dim": f"{numeral.lower()}°",
    }
    sevenths = {
        "maj7": f"{numeral}maj7",
        "m7": f"{numeral.lower()}7",
        "7": f"{numeral}7",
        "m7b5": f"{numeral.lower()}ø7",
        "dim": f"{numeral.lower()}°7",
    }
    if seventh:
        if quality not in sevenths:
            raise ValueError(f"Unsupported seventh-chord quality: {quality}")
        return sevenths[quality]
    if quality not in triads:
        raise ValueError(f"Unsupported triad quality: {quality}")
    return triads[quality]


@dataclass(frozen=True)
class HarmonicRelationship:
    from_degree: int
    to_degree: int
    shared_pitch_classes: tuple[int, ...]
    shared_count: int


def harmonic_relationships(
    harmonic_map: HarmonicMap,
    selected_degree: int,
    *,
    chord_type: Literal["triad", "seventh"] = "seventh",
) -> tuple[HarmonicRelationship, ...]:
    """Return deterministic common-tone relationships for one selected map node."""
    if not 1 <= selected_degree <= len(harmonic_map.nodes):
        raise ValueError("Selected degree is outside the harmonic map.")
    selected = harmonic_map.nodes[selected_degree - 1]
    selected_symbol = selected.seventh_symbol if chord_type == "seventh" else selected.symbol
    selected_chord = parse_chord(selected_symbol, convention=harmonic_map.convention)
    relationships: list[HarmonicRelationship] = []
    for node in harmonic_map.nodes:
        if node.degree == selected_degree:
            continue
        symbol = node.seventh_symbol if chord_type == "seventh" else node.symbol
        chord = parse_chord(symbol, convention=harmonic_map.convention)
        shared = tuple(sorted(selected_chord.pitch_class_set & chord.pitch_class_set))
        relationships.append(HarmonicRelationship(
            from_degree=selected_degree,
            to_degree=node.degree,
            shared_pitch_classes=shared,
            shared_count=len(shared),
        ))
    return tuple(relationships)


def build_harmonic_map(
    tonic: str,
    mode: str,
    convention: Literal["INT", "DE"] = "INT",
) -> HarmonicMap:
    """Build a deterministic diatonic map for a supported heptatonic mode."""
    if mode not in HARMONIC_MAP_MODES:
        raise ValueError(f"Unsupported harmonic map mode: {mode}")
    root = parse_spelling(tonic, convention=convention)
    template = SCALE_TEMPLATES[mode]
    scale = construct_scale(root, template)
    nodes: list[HarmonicMapNode] = []
    for degree, (triad_quality, seventh_quality) in enumerate(
        zip(template.triad_qualities, template.seventh_qualities, strict=True),
        start=1,
    ):
        note = scale.spellings[degree - 1]
        symbol = note.render(convention=convention, unicode_accidental=False).removesuffix(str(note.octave)) + triad_quality
        seventh_symbol = note.render(convention=convention, unicode_accidental=False).removesuffix(str(note.octave)) + seventh_quality
        parse_chord(symbol, convention=convention)
        parse_chord(seventh_symbol, convention=convention)
        seventh_chord = parse_chord(seventh_symbol, convention=convention)
        pitch_classes = tuple(sorted(seventh_chord.pitch_class_set))
        relation = "TONIC" if degree == 1 else "DIATONIC"
        if degree == 5 and template.category.value == "DIATONIC_MAJOR":
            relation = "DOMINANT_SIDE"
        nodes.append(HarmonicMapNode(
            degree=degree,
            roman_triad=_roman(degree, triad_quality, seventh=False),
            roman_seventh=_roman(degree, seventh_quality, seventh=True),
            symbol=symbol,
            seventh_symbol=seventh_symbol,
            pitch_classes=pitch_classes,
            relation=relation,
        ))
    return HarmonicMap(
        tonic=root.render(convention=convention, unicode_accidental=False).removesuffix(str(root.octave)),
        mode=mode,
        convention=convention,
        scale_notes=tuple(
            note.render(convention=convention, unicode_accidental=False).removesuffix(str(note.octave))
            for note in scale.spellings
        ),
        nodes=tuple(nodes),
    )
