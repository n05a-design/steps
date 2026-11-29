"""Structured harmony inspection over the canonical chord and scale models."""

from dataclasses import dataclass
from typing import Iterable

from ..theory.chord import ChordDefinition, Voicing
from ..theory.pitch import NoteSpelling
from ..theory.scale import ScaleDefinition
from .chord_tones import ChordTone, LabeledVoicing, chord_tones, label_voicing


@dataclass(frozen=True)
class ChordInspection:
    chord: ChordDefinition
    theoretical_tones: tuple[ChordTone, ...]
    default_voiced_intervals: tuple[int, ...]
    sounding: LabeledVoicing | None
    declared_bass_matches: bool | None


def inspect_chord(
    chord: ChordDefinition, played: Iterable[int] | Voicing | None = None,
) -> ChordInspection:
    """Describe a written chord and, when provided, separately inspect its realization."""
    sounding = label_voicing(chord, played) if played is not None else None
    matches = (
        sounding.bass.midi % 12 == int(chord.bass.pitch_class)
        if sounding is not None and chord.bass is not None else None
    )
    return ChordInspection(chord, chord_tones(chord), chord.default_voiced_intervals, sounding, matches)


def _spelling(note: NoteSpelling) -> tuple[str, int]:
    return note.step, note.alteration


@dataclass(frozen=True)
class ChordRelationship:
    common_pitch_classes: tuple[int, ...]
    left_only: tuple[int, ...]
    right_only: tuple[int, ...]
    same_written_root: bool
    same_root_pitch_class: bool
    same_quality: bool
    same_effective_bass_pitch_class: bool
    extension_of: str | None
    enharmonic_common_tones: tuple[int, ...]
    common_sounding_midi: tuple[int, ...] | None


def compare_chords(left: ChordInspection, right: ChordInspection) -> ChordRelationship:
    """Report concrete overlaps and differences without imputing harmonic function."""
    lch, rch = left.chord, right.chord
    lp, rp = lch.pitch_class_set, rch.pitch_class_set
    same_root = _spelling(lch.root) == _spelling(rch.root)
    # Compare full compound intervals: e.g., an added ninth is not a suspension.
    li, ri = set(lch.theoretical_intervals), set(rch.theoretical_intervals)
    extension_of = "left" if same_root and li < ri else "right" if same_root and ri < li else None
    spellings = [{t.pitch_class: _spelling(t.spelling) for t in x.theoretical_tones if t.spelling}
                 for x in (left, right)]
    common_sounding = None
    if left.sounding is not None and right.sounding is not None:
        common_sounding = tuple(sorted(set(left.sounding.midi_notes) & set(right.sounding.midi_notes)))
    return ChordRelationship(
        tuple(sorted(lp & rp)), tuple(sorted(lp - rp)), tuple(sorted(rp - lp)), same_root,
        lch.root.pitch_class == rch.root.pitch_class, lch.quality == rch.quality,
        (lch.bass or lch.root).pitch_class == (rch.bass or rch.root).pitch_class,
        extension_of,
        tuple(pc for pc in sorted(lp & rp) if all(pc in x for x in spellings)
              and spellings[0][pc] != spellings[1][pc]),
        common_sounding,
    )


def chord_scale_fit(chord: ChordDefinition, scale: ScaleDefinition) -> tuple[tuple[ChordTone, ...], tuple[ChordTone, ...]]:
    """Partition the theoretical chord tones by sounding scale membership; retain spellings."""
    scale_pcs = set(map(int, scale.pitch_classes))
    tones = chord_tones(chord)
    return (tuple(t for t in tones if t.pitch_class in scale_pcs),
            tuple(t for t in tones if t.pitch_class not in scale_pcs))
