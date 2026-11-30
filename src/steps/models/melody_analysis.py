"""Analyse monophonic melody events and their time overlap with harmony."""

from collections import Counter
from dataclasses import dataclass, replace
from typing import Sequence

from ..theory.chord import ChordDefinition, parse_chord
from ..theory.exceptions import MusicTheoryError
from ..theory.interval import DiatonicInterval, interval_between_spellings
from ..theory.pitch import NoteSpelling, midi_to_pitch_class
from ..theory.scale import ScaleDefinition
from .timeline import TimelineEvent


@dataclass(frozen=True)
class MelodyStep:
    start_midi: int
    end_midi: int
    semitones: int
    written: DiatonicInterval | None
    movement: str


@dataclass(frozen=True)
class HarmonicOverlap:
    chord_id: str
    start_tick: int
    end_tick: int
    relation: str


@dataclass(frozen=True)
class MelodyNoteAnalysis:
    event_id: str
    midi: int
    harmony: tuple[HarmonicOverlap, ...]
    covered_ticks: int
    movement_candidates: tuple[str, ...]


@dataclass(frozen=True)
class MelodyAnalysis:
    lowest: int | None
    highest: int | None
    steps: tuple[MelodyStep, ...]
    pitch_class_counts: tuple[tuple[int, int], ...]
    gaps: tuple[tuple[int, int], ...]
    notes: tuple[MelodyNoteAnalysis, ...]
    contour: tuple[str, ...]


def _midi(pitch: NoteSpelling | int) -> int:
    if isinstance(pitch, NoteSpelling):
        return pitch.midi_number
    midi_to_pitch_class(pitch)
    return pitch


def analyze_melody(
    notes: Sequence[TimelineEvent], harmony: Sequence[TimelineEvent] = (), *,
    scale: ScaleDefinition | None = None, convention: str = "INT",
) -> MelodyAnalysis:
    """Use NOTE payloads (MIDI or spelling) and CHORD payloads (definition or symbol)."""
    if len(notes) > 4096 or len(harmony) > 4096:
        raise ValueError("Analysis window supports at most 4096 events per layer.")
    if any(e.event_type != "NOTE" for e in notes) or any(e.event_type != "CHORD" for e in harmony):
        raise ValueError("Pass NOTE events as melody and CHORD events as harmony.")
    ordered = sorted(notes, key=lambda event: event.start_tick)
    if len({e.track_id for e in ordered}) > 1 or any(a.end_tick > b.start_tick for a,b in zip(ordered, ordered[1:])):
        raise ValueError("Select a single monophonic melody track.")
    written = [e.payload for e in ordered]
    midi = [_midi(p) for p in written]
    changes = []
    steps = []
    for i, (a,b) in enumerate(zip(midi, midi[1:])):
        step = b-a
        changes.append('UP' if step > 0 else 'DOWN' if step < 0 else 'NONE')
        try:
            diatonic = interval_between_spellings(written[i], written[i+1]) if all(
                isinstance(p, NoteSpelling) for p in written[i:i+2]) else None
        except MusicTheoryError:
            diatonic = None
        steps.append(MelodyStep(a, b, step, diatonic, "REPEAT" if not step else "STEP" if abs(step) <= 2 else "LEAP"))
    chords = [(h, h.payload if isinstance(h.payload, ChordDefinition) else parse_chord(h.payload, convention))
              for h in sorted(harmony, key=lambda event: event.start_tick)]
    layers = [(event, chord.pitch_class_set) for event, chord in chords]
    scale_pcs = set(map(int, scale.pitch_classes)) if scale is not None else None
    results = []
    position = 0
    active = []
    for ev, pitch in zip(ordered, midi):
        active = [(h, pcs) for h, pcs in active if h.end_tick > ev.start_tick]
        while position < len(layers) and layers[position][0].start_tick < ev.end_tick:
            h, pcs = layers[position]
            position += 1
            if h.end_tick > ev.start_tick:
                active.append((h, pcs))
        if len(active) > 128:
            raise ValueError("Analysis window intersects more than 128 harmony events on one note.")
        labels = []
        covered = 0
        last = ev.start_tick
        pc = pitch % 12
        for h, pcs in active:
            start, end = max(ev.start_tick, h.start_tick), min(ev.end_tick, h.end_tick)
            relation = ("CHORD_TONE" if pc in pcs else "NON_CHORD_TONE" if scale_pcs is None else
                        "DIATONIC_NON_CHORD_TONE" if pc in scale_pcs else "CHROMATIC_NON_CHORD_TONE")
            labels.append(HarmonicOverlap(h.event_id, start, end, relation))
            covered += max(0, end - max(start, last))
            last = max(last, end)
        results.append(MelodyNoteAnalysis(ev.event_id, pitch, tuple(labels), covered, ()))

    for i in range(1, len(results)-1):
        before, during, after = results[i-1:i+2]
        if not during.harmony or not (ordered[i-1].end_tick == ordered[i].start_tick
                                      and ordered[i].end_tick == ordered[i+1].start_tick):
            continue
        fits_before = {cut.chord_id for cut in before.harmony if cut.relation == "CHORD_TONE"}
        outside = {cut.chord_id for cut in during.harmony if cut.relation != "CHORD_TONE"}
        fits_after = {cut.chord_id for cut in after.harmony if cut.relation == "CHORD_TONE"}
        inbound = during.midi - before.midi
        outbound = after.midi - during.midi
        roles = []
        if fits_before & outside & fits_after and 0 < abs(inbound) <= 2 and 0 < abs(outbound) <= 2:
            if inbound * outbound > 0:
                roles.append("PASSING_CANDIDATE")
            elif before.midi == after.midi:
                roles.append("NEIGHBOR_CANDIDATE")
        if inbound == 0 and -2 <= outbound < 0 and fits_before - outside and outside & fits_after:
            roles.append("SUSPENSION_CANDIDATE")
        if outbound == 0 and fits_after - outside and outside & fits_before:
            roles.append("ANTICIPATION_CANDIDATE")
        results[i] = replace(during, movement_candidates=tuple(roles))
    gaps = tuple((a.end_tick,b.start_tick) for a,b in zip(ordered, ordered[1:]) if a.end_tick < b.start_tick)
    return MelodyAnalysis(min(midi, default=None), max(midi, default=None), tuple(steps),
                          tuple(sorted(Counter(n % 12 for n in midi).items())), gaps, tuple(results), tuple(changes))


def transpose_melody(
    notes: Sequence[TimelineEvent], semitones: int, *, diatonic_steps: int | None = None,
) -> tuple[TimelineEvent, ...]:
    """Transpose NOTE payloads and retain all timeline positions."""
    if type(semitones) is not int or (diatonic_steps is not None and type(diatonic_steps) is not int):
        raise ValueError("Transposition requires whole steps.")
    result = []
    for event in notes:
        if event.event_type != "NOTE":
            raise ValueError("Only NOTE events can be transposed as melody.")
        pitch = event.payload
        if isinstance(pitch, NoteSpelling):
            moved = (pitch.transpose_chromatic(semitones) if diatonic_steps is None
                     else pitch.transpose_diatonic(diatonic_steps, semitones))
            _midi(moved)
        else:
            if diatonic_steps is not None:
                raise ValueError("A written transposition requires note spellings.")
            moved = _midi(pitch) + semitones
            _midi(moved)
        result.append(replace(event, payload=moved))
    return tuple(result)


def melodic_targets(
    harmony: Sequence[TimelineEvent], tick: int, near_midi: int, *,
    low: int = 48, high: int = 84, convention: str = "INT",
) -> tuple[tuple[int, tuple[str, ...]], ...]:
    """Offer playable chord tones nearest the given pitch at a specified instant."""
    if type(tick) is not int or tick < 0 or any(type(v) is not int for v in (low, high)) or not 0 <= low <= high <= 127:
        raise ValueError("Use a nonnegative tick and an ordered MIDI range in 0..127.")
    _midi(near_midi)
    if len(harmony) > 4096 or any(e.event_type != "CHORD" for e in harmony):
        raise ValueError("Use a bounded sequence of CHORD events.")
    at_tick = [(e.event_id, (e.payload if isinstance(e.payload, ChordDefinition) else parse_chord(e.payload, convention)).pitch_class_set)
               for e in harmony if e.start_tick <= tick < e.end_tick]
    candidates = ((midi, tuple(identity for identity, pcs in at_tick if midi % 12 in pcs))
                  for midi in sorted(range(low, high + 1), key=lambda n: (abs(n - near_midi), n)))
    return tuple((midi, positions) for midi, positions in candidates if positions)


def compare_motifs(left: Sequence[TimelineEvent], right: Sequence[TimelineEvent]) -> tuple[bool, bool, bool]:
    """Compare signed intervals, relative onsets and durations for transposition-aware motifs."""
    a, b = (sorted(events, key=lambda event: event.start_tick) for events in (left, right))
    la, lb = analyze_melody(a), analyze_melody(b)
    if not a or not b:
        raise ValueError("Supply two nonempty monophonic motifs.")
    return (
        tuple(step.semitones for step in la.steps) == tuple(step.semitones for step in lb.steps),
        tuple((e.start_tick-a[0].start_tick, e.duration_ticks) for e in a)
        == tuple((e.start_tick-b[0].start_tick, e.duration_ticks) for e in b),
        la.contour == lb.contour,
    )
