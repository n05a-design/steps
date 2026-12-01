"""Bounded two-hand layouts and progression optimization over canonical voicings."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Sequence

from ..theory.chord import ChordDefinition, Voicing
from ..theory.exceptions import MusicTheoryError
from .voice_motion import VoicingComparison, compare_voicings


@dataclass(frozen=True)
class PianoConstraints:
    low: int = 36
    high: int = 84
    left_span: int = 12
    right_span: int = 12
    max_fingers_per_hand: int = 5
    bass: int | None = None
    soprano: int | None = None

    def __post_init__(self):
        values = (self.low, self.high, self.left_span, self.right_span, self.max_fingers_per_hand)
        if any(type(value) is not int for value in values) or not 21 <= self.low < self.high <= 108:
            raise ValueError("Use an ordered range on the 88-key piano and integer constraints.")
        if not 0 <= self.left_span <= 24 or not 0 <= self.right_span <= 24 or not 1 <= self.max_fingers_per_hand <= 5:
            raise ValueError("Invalid hand span or simultaneous key count.")
        if any(n is not None and (type(n) is not int or not self.low <= n <= self.high) for n in (self.bass, self.soprano)):
            raise ValueError("Requested outer voices must be within the configured keyboard range.")
        if self.bass is not None and self.soprano is not None and self.bass >= self.soprano:
            raise ValueError("Piano bass must be below soprano.")


@dataclass(frozen=True)
class PianoLayout:
    voicing: Voicing
    left: tuple[int, ...]
    right: tuple[int, ...]

    @property
    def left_span(self) -> int:
        return self.left[-1] - self.left[0]

    @property
    def right_span(self) -> int:
        return self.right[-1] - self.right[0]


@dataclass(frozen=True)
class PianoPath:
    layouts: tuple[PianoLayout, ...]
    transitions: tuple[VoicingComparison, ...]
    total_movement: int
    maximum_move: int


@dataclass(frozen=True)
class OuterVoiceCandidate:
    pitches: tuple[int, ...]
    step_motions: tuple[int, ...]
    total_motion: int
    max_leap: int
    contour: tuple[str, ...]


VOICING_CATALOG_PROFILES = ("CLOSE", "DROP2", "SHELL", "ROOTLESS", "SPREAD_OCTAVE")


def piano_layouts(chord: ChordDefinition, constraints: PianoConstraints = PianoConstraints(), *,
                  profile: str = "CLOSE", limit: int = 24) -> tuple[PianoLayout, ...]:
    """Enumerate bounded canonical layouts with contiguous, disjoint hand regions."""
    if profile not in VOICING_CATALOG_PROFILES or type(limit) is not int or not 1 <= limit <= 48:
        raise ValueError("Unknown voicing profile or invalid candidate limit.")
    base_profile = "CLOSE" if profile == "SPREAD_OCTAVE" else profile
    layouts = {}
    for octave in range(constraints.low // 12 - 1, constraints.high // 12):
        try:
            seed = chord.to_voicing(octave, base_profile)
        except MusicTheoryError:
            continue
        for rotation in range(len(seed.notes)) if base_profile == "CLOSE" else (0,):
            try:
                voicing = seed.invert(rotation) if rotation else seed
            except MusicTheoryError:
                continue
            notes = tuple(voicing.midi_notes)
            if profile == "SPREAD_OCTAVE":
                bass_pc = int(chord.bass.pitch_class) if chord.bass is not None else int(chord.root.pitch_class)
                low_bass = notes[0] - 12 if (notes[0] % 12 == bass_pc and notes[0] - 12 >= constraints.low) else None
                if low_bass is None:
                    continue
                notes = (low_bass,) + notes
                voicing = Voicing(notes, "CUSTOM")
            if constraints.soprano is not None and notes[-1] != constraints.soprano:
                top = constraints.soprano
                if top % 12 != notes[-1] % 12 or top <= notes[-2]:
                    continue
                notes = notes[:-1] + (top,)
                voicing = Voicing(notes, "CUSTOM")
            if not constraints.low <= notes[0] < notes[-1] <= constraints.high:
                continue
            if chord.bass is not None and notes[0] % 12 != int(chord.bass.pitch_class):
                continue
            if constraints.bass is not None and notes[0] != constraints.bass:
                continue
            if constraints.soprano is not None and notes[-1] != constraints.soprano:
                continue
            for split in range(1, len(notes)):
                left, right = notes[:split], notes[split:]
                layout = PianoLayout(voicing, left, right)
                if (max(len(left), len(right)) <= constraints.max_fingers_per_hand
                        and layout.left_span <= constraints.left_span and layout.right_span <= constraints.right_span):
                    layouts[notes, split] = layout
    center = (constraints.low + constraints.high) / 2
    return tuple(sorted(layouts.values(), key=lambda item: (
        abs((item.left[0] + item.right[-1]) / 2 - center),
        max(item.left_span, item.right_span), abs(len(item.left) - len(item.right)),
        tuple(item.voicing.midi_notes), len(item.left)))[:limit])


def optimize_piano_path(
    chords: Sequence[ChordDefinition], constraints: PianoConstraints = PianoConstraints(), *,
    profile: str = "CLOSE", per_chord: Sequence[PianoConstraints] | None = None, limit: int = 16,
) -> PianoPath | None:
    """Minimize summed paired MIDI motion then maximum leap over a bounded trellis."""
    if len(chords) > 32 or (per_chord is not None and len(per_chord) != len(chords)):
        raise ValueError("Provide up to 32 chords and one constraint set per chord if supplied.")
    if not chords:
        return PianoPath((), (), 0, 0)
    rows = []
    cache = {}
    for i, chord in enumerate(chords):
        settings = per_chord[i] if per_chord is not None else constraints
        key = (chord, settings)
        if key not in cache:
            cache[key] = piano_layouts(chord, settings, profile=profile, limit=limit)
        rows.append(cache[key])
    @lru_cache(maxsize=2048)
    def edge_cost(first: tuple[int, ...], second: tuple[int, ...]) -> tuple[int, int]:
        distances = tuple(abs(b - a) for a, b in zip(first, second, strict=True))
        return sum(distances), max(distances)

    paths = [(0, 0, (shape,)) for shape in rows[0]]
    for row in rows[1:]:
        next_paths = []
        for shape in row:
            best = None
            notes = shape.voicing.notes
            for total, peak, sequence in paths:
                previous = sequence[-1].voicing.notes
                if len(previous) != len(notes):
                    continue
                movement, biggest = edge_cost(previous, notes)
                candidate = (total + movement, max(peak, biggest), sequence + (shape,))
                if best is None or candidate[:2] < best[:2]:
                    best = candidate
            if best is not None:
                next_paths.append(best)
        paths = next_paths
        if not paths:
            return None
    if not paths:
        return None
    total, peak, sequence = min(paths, key=lambda path: path[:2])
    comparisons = tuple(compare_voicings(a.voicing.notes, b.voicing.notes) for a, b in zip(sequence, sequence[1:]))
    return PianoPath(sequence, comparisons, total, peak)


def _search_outer_voice_lines(
    allowed_pcs_per_chord: Sequence[tuple[int, ...]],
    *,
    low: int,
    high: int,
    max_leap: int,
    limit: int,
    target_final: int | None = None,
) -> tuple[OuterVoiceCandidate, ...]:
    if not 21 <= low < high <= 108 or max_leap < 1 or not 1 <= limit <= 32:
        raise ValueError("Invalid register bounds, leap limit, or candidate limit.")
    if not allowed_pcs_per_chord:
        return ()
    if len(allowed_pcs_per_chord) > 32:
        raise ValueError("Outer-voice search supports at most 32 chords.")

    options_per_step: list[list[int]] = []
    for pcs in allowed_pcs_per_chord:
        pc_set = set(pcs)
        pitches = [m for m in range(low, high + 1) if m % 12 in pc_set]
        if not pitches:
            return ()
        options_per_step.append(pitches)

    if target_final is not None:
        filtered_last = [m for m in options_per_step[-1] if m == target_final]
        if not filtered_last:
            return ()
        options_per_step[-1] = filtered_last

    beam: list[tuple[int, int, tuple[int, ...]]] = [(0, 0, (p,)) for p in options_per_step[0]]
    beam_width = max(32, limit * 4)
    for step_pitches in options_per_step[1:]:
        next_beam: list[tuple[int, int, tuple[int, ...]]] = []
        for total_m, max_l, seq in beam:
            prev = seq[-1]
            for nxt in step_pitches:
                leap = abs(nxt - prev)
                if leap <= max_leap:
                    next_beam.append((total_m + leap, max(max_l, leap), seq + (nxt,)))
        next_beam.sort(key=lambda item: (item[0], item[1], item[2]))
        beam = next_beam[:beam_width]
        if not beam:
            return ()

    results: list[OuterVoiceCandidate] = []
    for total_m, max_l, seq in beam[:limit]:
        motions = tuple(b - a for a, b in zip(seq, seq[1:]))
        contour = tuple("UP" if m > 0 else ("DOWN" if m < 0 else "HOLD") for m in motions)
        results.append(OuterVoiceCandidate(seq, motions, total_m, max_l, contour))
    return tuple(results)


def generate_bassline_candidates(
    chords: Sequence[ChordDefinition],
    *,
    low: int = 36,
    high: int = 60,
    max_leap: int = 7,
    allow_inversions: bool = False,
    limit: int = 8,
) -> tuple[OuterVoiceCandidate, ...]:
    """Generate bounded smooth bassline candidates from declared bass or chord tones."""
    allowed_pcs: list[tuple[int, ...]] = []
    for chord in chords:
        if chord.bass is not None:
            allowed_pcs.append((int(chord.bass.pitch_class),))
        elif allow_inversions:
            allowed_pcs.append(tuple(sorted(chord.pitch_class_set)))
        else:
            allowed_pcs.append((int(chord.root.pitch_class),))
    return _search_outer_voice_lines(allowed_pcs, low=low, high=high, max_leap=max_leap, limit=limit)


def generate_top_voice_candidates(
    chords: Sequence[ChordDefinition],
    *,
    low: int = 60,
    high: int = 84,
    max_leap: int = 5,
    target_final: int | None = None,
    limit: int = 8,
) -> tuple[OuterVoiceCandidate, ...]:
    """Generate bounded smooth soprano/guide-tone lines over chord tones."""
    allowed_pcs = [tuple(sorted(chord.pitch_class_set)) for chord in chords]
    return _search_outer_voice_lines(
        allowed_pcs, low=low, high=high, max_leap=max_leap, limit=limit, target_final=target_final
    )
