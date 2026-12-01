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
    if quality.startswith("m"):
        numeral = numeral.lower()
        if seventh and quality == "m7":
            return f"{numeral}7"
        if seventh and quality == "m7b5":
            return f"{numeral}ø7"
    elif quality == "dim":
        return f"{numeral.lower()}°" + ("7" if seventh else "")
    elif quality == "m7b5":
        return f"{numeral.lower()}ø7"
    if seventh:
        if quality == "7":
            return f"{numeral}7"
        if quality == "maj7":
            return f"{numeral}maj7"
        if quality == "m7":
            return f"{numeral.lower()}7"
    return numeral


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
        pitch_classes = tuple(
            (int(note.pitch_class) + interval) % 12
            for interval in (0, 4, 7)
        ) if triad_quality not in ("m", "dim") else tuple(
            (int(note.pitch_class) + interval) % 12
            for interval in (0, 3, 7) if triad_quality == "m"
        ) if triad_quality == "m" else tuple(
            (int(note.pitch_class) + interval) % 12
            for interval in (0, 3, 6)
        )
        relation = "TONIC" if degree == 1 else (
            "DOMINANT_SIDE" if degree in (4, 5) else "DIATONIC"
        )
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
