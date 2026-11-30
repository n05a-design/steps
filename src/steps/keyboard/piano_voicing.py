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


def piano_layouts(chord: ChordDefinition, constraints: PianoConstraints = PianoConstraints(), *,
                  profile: str = "CLOSE", limit: int = 24) -> tuple[PianoLayout, ...]:
    """Enumerate bounded canonical layouts with contiguous, disjoint hand regions."""
    if profile not in {"CLOSE", "DROP2", "SHELL", "ROOTLESS"} or type(limit) is not int or not 1 <= limit <= 48:
        raise ValueError("Unknown voicing profile or invalid candidate limit.")
    layouts = {}
    for octave in range(constraints.low // 12 - 1, constraints.high // 12):
        try:
            seed = chord.to_voicing(octave, profile)
        except MusicTheoryError:
            continue
        for rotation in range(len(seed.notes)) if profile == "CLOSE" else (0,):
            try:
                voicing = seed.invert(rotation) if rotation else seed
            except MusicTheoryError:
                continue
            notes = tuple(voicing.midi_notes)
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
