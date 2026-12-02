"""UI-independent diagnostic reports for existing chord voicing domains."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from ..progression.session import ProgressionSession
from ..theory.chord import parse_chord
from ..theory.exceptions import MusicTheoryError
from .chord_tones import label_voicing, strip_octave
from .voice_motion import compare_voicings


VoicingType = Literal["CLOSE", "DROP2", "SHELL", "ROOTLESS"]
SUPPORTED_VOICING_TYPES: tuple[VoicingType, ...] = ("CLOSE", "DROP2", "ROOTLESS")


@dataclass(frozen=True)
class VoicingInspection:
    symbol: str
    quality: str
    theoretical_intervals: tuple[int, ...]
    root: str
    bass: str
    inversion: str
    figured_bass: str
    bass_factor: str
    voice_count: int
    midi_notes: tuple[int, ...]
    register_low: int
    register_high: int
    voicing_type: str
    slash_bass: bool
    rotation: int


@dataclass(frozen=True)
class VoicingVariantComparison:
    voicing_type: str
    midi_notes: tuple[int, ...]
    held_pitches: tuple[int, ...]
    voice_movement: tuple[int, ...]
    total_movement: int | None
    paired: bool


def inspect_voicing(
    session: ProgressionSession,
    *,
    index: int | None = None,
    symbol: str | None = None,
    voicing_type: VoicingType = "CLOSE",
    rotation: int = 0,
) -> VoicingInspection:
    """Describe a project event or preview symbol using the existing voicing engine."""
    if symbol is None:
        if index is None or not 0 <= index < len(session.chords):
            raise IndexError("A project chord event or preview symbol is required.")
        symbol = session.chords[index]
    if voicing_type not in SUPPORTED_VOICING_TYPES:
        raise ValueError(f"Unsupported Voicing Inspector type: {voicing_type}")

    chord = parse_chord(symbol, convention=session.convention)
    voicing = chord.to_voicing(bass_octave=3, voicing_type=voicing_type)
    if rotation:
        voicing = voicing.invert(rotation)
    labeled = label_voicing(chord, voicing)
    if labeled.inversion is None:
        inversion = "SLASH_OR_NON_CHORD_BASS"
        figured_bass = "slash"
        bass_factor = "SLASH_BASS" if chord.bass is not None else "NON_CHORD_TONE"
    else:
        inversion = labeled.inversion.inversion.value
        figured_bass = labeled.inversion.figured_bass
        bass_factor = labeled.inversion.bass_factor

    midi_notes = tuple(labeled.midi_notes)
    root = strip_octave(chord.root.render(session.convention))
    bass = strip_octave(labeled.bass.name(session.convention))
    return VoicingInspection(
        symbol=symbol,
        quality=chord.quality,
        theoretical_intervals=tuple(chord.theoretical_intervals),
        root=root,
        bass=bass,
        inversion=inversion,
        figured_bass=figured_bass,
        bass_factor=bass_factor,
        voice_count=len(midi_notes),
        midi_notes=midi_notes,
        register_low=min(midi_notes),
        register_high=max(midi_notes),
        voicing_type=voicing_type,
        slash_bass=chord.bass is not None,
        rotation=rotation,
    )


def compare_voicing_variants(
    session: ProgressionSession,
    *,
    index: int,
    reference_type: VoicingType = "CLOSE",
) -> tuple[VoicingVariantComparison, ...]:
    """Compare diagnostic concrete variants without changing project voicings."""
    if not 0 <= index < len(session.chords):
        raise IndexError("A project chord event is required.")
    symbol = session.chords[index]
    chord = parse_chord(symbol, convention=session.convention)
    reference = chord.to_voicing(bass_octave=3, voicing_type=reference_type)
    result: list[VoicingVariantComparison] = []
    for voicing_type in SUPPORTED_VOICING_TYPES:
        try:
            candidate = chord.to_voicing(bass_octave=3, voicing_type=voicing_type)
        except (MusicTheoryError, ValueError):
            continue
        comparison = compare_voicings(reference.midi_notes, candidate.midi_notes)
        movements = tuple(motion.semitones for motion in comparison.motions)
        result.append(VoicingVariantComparison(
            voicing_type=voicing_type,
            midi_notes=candidate.midi_notes,
            held_pitches=comparison.held_pitches,
            voice_movement=movements,
            total_movement=comparison.total_movement,
            paired=comparison.paired,
        ))
    return tuple(result)


__all__ = [
    "SUPPORTED_VOICING_TYPES",
    "VoicingInspection",
    "VoicingVariantComparison",
    "inspect_voicing",
    "compare_voicing_variants",
]
