"""Small, spelled chord palettes for guided composition."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ..keyboard.chord_tones import render_chord_symbol
from ..theory.chord import ChordDefinition, parse_chord
from ..theory.pitch import parse_spelling
from ..theory.scale import construct_scale
from .advanced_harmony import build_advanced_harmony_candidates
from .engine import resolve_roman_degree
from .harmonic_map import build_harmonic_map


@dataclass(frozen=True)
class GuidedChord:
    symbol: str
    scale_mode: str
    target: str | None = None


def chord_choices(
    tonic: str,
    minor: bool,
    chord_type: Literal["triad", "seventh"],
    group: str,
    convention: Literal["INT", "DE"],
) -> tuple[GuidedChord, ...]:
    mode = "aeolian" if minor else "ionian"
    seventh = chord_type == "seventh"
    harmonic_map = build_harmonic_map(tonic, mode, convention)
    if group == "main":
        return tuple(GuidedChord(node.seventh_symbol if seventh else node.symbol, mode)
                     for node in harmonic_map.nodes)
    if group == "secondary_dominants":
        targets = {node.seventh_symbol: node.symbol for node in harmonic_map.nodes}
        candidates = build_advanced_harmony_candidates(tonic, mode, group, convention)
        return tuple(GuidedChord(c.symbol, mode, c.target_symbol if seventh else targets.get(c.target_symbol))
                     for c in candidates)
    if group == "modal_interchange":
        candidates = build_advanced_harmony_candidates(
            tonic, mode, group, convention, chord_type=chord_type,
            origin_mode="ionian" if minor else "aeolian",
        )
        return tuple(GuidedChord(c.symbol, c.origin_mode or mode, c.target_symbol) for c in candidates)
    if group == "harmonic_minor":
        scale = construct_scale(parse_spelling(tonic, convention=convention), "harmonic_minor")
        qualities = scale.template.seventh_qualities if seventh else scale.template.triad_qualities
        return tuple(GuidedChord(render_chord_symbol(ChordDefinition(note, quality), convention), "harmonic_minor")
                     for note, quality in zip(scale.spellings, qualities, strict=True))
    if group == "secondary_diminished":
        choices = []
        for node in harmonic_map.nodes:
            if node.degree == 1 or node.symbol.endswith("dim"):
                continue
            target = parse_chord(node.symbol, convention=convention).root
            root = target.transpose_diatonic(6, 11)
            symbol = render_chord_symbol(ChordDefinition(root, "dim7" if seventh else "dim"), convention)
            choices.append(GuidedChord(symbol, mode, node.seventh_symbol if seventh else node.symbol))
        return tuple(choices)
    if group == "neapolitan":
        chord = resolve_roman_degree("bII6", tonic, minor, convention=convention)
        dominant = resolve_roman_degree("V7" if seventh else "V", tonic, minor, convention=convention)
        return (GuidedChord(render_chord_symbol(chord, convention), mode, render_chord_symbol(dominant, convention)),)
    raise ValueError(f"Unknown chord group: {group}")
