"""UI-independent projections for secondary-dominant and modal-interchange exploration."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from .engine import resolve_roman_degree
from .harmonic_map import HARMONIC_MAP_MODES, build_harmonic_map
from ..theory.pitch import parse_spelling
from ..theory.scale import SCALE_TEMPLATES, construct_scale


AdvancedRelation = Literal["secondary_dominants", "modal_interchange"]
AdvancedChordType = Literal["triad", "seventh"]


@dataclass(frozen=True)
class AdvancedHarmonyCandidate:
    relation_type: AdvancedRelation
    symbol: str
    roman: str
    target_symbol: str | None
    origin_mode: str | None
    chord_type: AdvancedChordType
    pitch_classes: tuple[int, ...]
    outside_pitch_classes: tuple[int, ...]
    common_pitch_classes: tuple[int, ...]
    explanation_key: str


def _render_symbol(chord, convention: Literal["INT", "DE"]) -> str:
    root = re.sub(r"-?\d+$", "", chord.root.render(convention=convention, unicode_accidental=False))
    quality = {
        "m(maj7)": "m(maj7)",
        "7#11": "7(#11)",
        "7b9": "7(b9)",
        "7#9": "7(#9)",
        "7b13": "7(b13)",
    }.get(chord.quality, chord.quality)
    symbol = root + quality
    if chord.bass is not None:
        bass = re.sub(r"-?\d+$", "", chord.bass.render(convention=convention, unicode_accidental=False))
        symbol += "/" + bass
    return symbol


def _target_token(roman: str) -> str:
    for suffix in ("maj7", "m7b5", "ø7", "°7", "m7", "7", "°"):
        if roman.endswith(suffix):
            return roman[: -len(suffix)]
    return roman


def build_secondary_dominants(
    tonic: str,
    mode: str,
    convention: Literal["INT", "DE"] = "INT",
    *,
    chord_type: AdvancedChordType = "seventh",
) -> tuple[AdvancedHarmonyCandidate, ...]:
    """Build applied dominants for diatonic scale degrees without asserting resolution."""
    if mode not in HARMONIC_MAP_MODES:
        raise ValueError(f"Unsupported harmonic map mode: {mode}")
    harmonic_map = build_harmonic_map(tonic, mode, convention)
    root = parse_spelling(tonic, convention=convention)
    scale = construct_scale(root, SCALE_TEMPLATES[mode])
    active_pcs = frozenset(int(pc) for pc in scale.pitch_classes)
    regular = resolve_roman_degree(
        "V7" if chord_type == "seventh" else "V",
        tonic,
        is_minor_key=mode not in ("ionian", "lydian", "mixolydian"),
        convention=convention,
    )
    regular_symbol = _render_symbol(regular, convention)
    candidates: list[AdvancedHarmonyCandidate] = []
    for node in harmonic_map.nodes:
        if node.degree == 1:
            continue
        target_symbol = node.seventh_symbol if chord_type == "seventh" else node.symbol
        target_roman = node.roman_seventh if chord_type == "seventh" else node.roman_triad
        target_token = _target_token(target_roman)
        degree_token = f"V7/{target_token}" if chord_type == "seventh" else f"V/{target_token}"
        try:
            dominant = resolve_roman_degree(
                degree_token,
                tonic,
                is_minor_key=mode not in ("ionian", "lydian", "mixolydian"),
                convention=convention,
            )
        except Exception:
            continue
        symbol = _render_symbol(dominant, convention)
        if symbol == regular_symbol:
            continue
        pitch_classes = tuple(sorted(dominant.pitch_class_set))
        candidates.append(AdvancedHarmonyCandidate(
            relation_type="secondary_dominants",
            symbol=symbol,
            roman=f"V7/{target_token}" if chord_type == "seventh" else f"V/{target_token}",
            target_symbol=target_symbol,
            origin_mode=None,
            chord_type=chord_type,
            pitch_classes=pitch_classes,
            outside_pitch_classes=tuple(pc for pc in pitch_classes if pc not in active_pcs),
            common_pitch_classes=tuple(pc for pc in pitch_classes if pc in active_pcs),
            explanation_key="harmony.advanced.secondary",
        ))
    return tuple(candidates)


def _borrowed_roman(chord, tonic_root: int, chord_type: AdvancedChordType) -> str:
    interval = (int(chord.root.pitch_class) - tonic_root) % 12
    labels = {
        0: "I", 1: "bII", 2: "ii", 3: "bIII", 4: "iii",
        5: "IV", 6: "bV", 7: "V", 8: "bVI", 9: "vi",
        10: "bVII", 11: "#I",
    }
    roman = labels[interval]
    if chord_type == "triad":
        if chord.quality == "m":
            return roman.lower()
        if chord.quality == "dim":
            return f"{roman.lower()}°"
        return roman
    if chord.quality == "maj7":
        return f"{roman}maj7"
    if chord.quality == "m7":
        return f"{roman.lower()}7"
    if chord.quality == "m7b5":
        return f"{roman.lower()}ø7"
    if chord.quality == "7":
        return f"{roman}7"
    if chord.quality == "dim7":
        return f"{roman.lower()}°7"
    return f"{roman}{chord.quality}"


def build_modal_interchange(
    tonic: str,
    active_mode: str,
    origin_mode: str,
    convention: Literal["INT", "DE"] = "INT",
    *,
    chord_type: AdvancedChordType = "seventh",
) -> tuple[AdvancedHarmonyCandidate, ...]:
    """Build borrowed chords from a parallel origin mode that differ from the active scale."""
    if active_mode not in HARMONIC_MAP_MODES:
        raise ValueError(f"Unsupported active harmonic mode: {active_mode}")
    if origin_mode not in HARMONIC_MAP_MODES:
        raise ValueError(f"Unsupported origin mode: {origin_mode}")
    root = parse_spelling(tonic, convention=convention)
    active_scale = construct_scale(root, active_mode)
    origin_scale = construct_scale(root, origin_mode)
    active_pcs = frozenset(int(pc) for pc in active_scale.pitch_classes)
    candidates: list[AdvancedHarmonyCandidate] = []
    active_symbols = {
        _render_symbol(
            active_scale.get_diatonic_seventh(degree) if chord_type == "seventh"
            else active_scale.get_diatonic_triad(degree),
            convention,
        )
        for degree in range(1, 8)
    }
    for degree in range(1, 8):
        chord = (
            origin_scale.get_diatonic_seventh(degree)
            if chord_type == "seventh"
            else origin_scale.get_diatonic_triad(degree)
        )
        symbol = _render_symbol(chord, convention)
        if symbol in active_symbols:
            continue
        pitch_classes = tuple(sorted(chord.pitch_class_set))
        candidates.append(AdvancedHarmonyCandidate(
            relation_type="modal_interchange",
            symbol=symbol,
            roman=_borrowed_roman(chord, int(root.pitch_class), chord_type),
            target_symbol=None,
            origin_mode=origin_mode,
            chord_type=chord_type,
            pitch_classes=pitch_classes,
            outside_pitch_classes=tuple(pc for pc in pitch_classes if pc not in active_pcs),
            common_pitch_classes=tuple(pc for pc in pitch_classes if pc in active_pcs),
            explanation_key="harmony.advanced.borrowed",
        ))
    return tuple(candidates)


def build_advanced_harmony_candidates(
    tonic: str,
    active_mode: str,
    relation_type: AdvancedRelation,
    convention: Literal["INT", "DE"] = "INT",
    *,
    chord_type: AdvancedChordType = "seventh",
    origin_mode: str = "aeolian",
) -> tuple[AdvancedHarmonyCandidate, ...]:
    if relation_type == "secondary_dominants":
        return build_secondary_dominants(tonic, active_mode, convention, chord_type=chord_type)
    if relation_type == "modal_interchange":
        return build_modal_interchange(
            tonic, active_mode, origin_mode, convention, chord_type=chord_type,
        )
    raise ValueError(f"Unsupported advanced relation: {relation_type}")


__all__ = [
    "AdvancedChordType",
    "AdvancedHarmonyCandidate",
    "AdvancedRelation",
    "build_advanced_harmony_candidates",
    "build_modal_interchange",
    "build_secondary_dominants",
]
