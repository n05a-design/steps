"""Metric analysis and exact transformations of existing absolute-tick events."""

from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass, replace
from fractions import Fraction
from typing import TYPE_CHECKING, Sequence

from .timeline import Timeline, TimelineEvent

if TYPE_CHECKING:
    from .drums import DrumPattern


@dataclass(frozen=True)
class MetricPosition:
    event_id: str
    track_id: str
    start_tick: int
    duration_ticks: int
    bar: int
    beat: int
    beat_fraction: Fraction
    crosses_bar: bool


@dataclass(frozen=True)
class RhythmAnalysis:
    positions: tuple[MetricPosition, ...]
    onsets: tuple[int, ...]
    onset_intervals: tuple[int, ...]
    gaps: tuple[tuple[int, int], ...]
    overlapping_event_count: int
    pattern_counts: tuple[tuple[tuple[Fraction, ...], int], ...]
    offbeat_count: int
    density_per_quarter: Fraction
    paired_eighth_ratios: tuple[tuple[str, Fraction], ...]


def _check_events(events: Sequence[TimelineEvent]) -> None:
    if len(events) > 8192:
        raise ValueError("A rhythm analysis window supports at most 8192 events.")
    if any(type(e.start_tick) is not int or type(e.duration_ticks) is not int for e in events):
        raise ValueError("Timeline positions require integer ticks.")


def analyze_rhythm(timeline: Timeline, *, track: str | None = None,
                   event_type: str | None = None, grouping: tuple[int, ...] | None = None) -> RhythmAnalysis:
    """Analyze events in a metric grid. An implicit count-in or accent is never inferred."""
    source = [e for e in timeline.events if (track is None or track == e.track_id)
              and (event_type is None or event_type == e.event_type) and e.event_type != "REST"]
    _check_events(source)
    ppq = timeline.ppq
    meter = timeline.time_signature
    if type(ppq) is not int or ppq <= 0 or meter.numerator > 128:
        raise ValueError("Use positive integral PPQ and at most 128 meter denominator units.")
    if grouping is None:
        group = 3 if meter.numerator >= 6 and meter.numerator % 3 == 0 and meter.denominator >= 8 else 1
        grouping = (group,) * (meter.numerator // group)
    if any(type(value) is not int or value <= 0 for value in grouping) or sum(grouping) != meter.numerator:
        raise ValueError("Beat groups must be positive and add up to the meter numerator.")
    unit = Fraction(4 * ppq, meter.denominator)
    bar_ticks = unit * meter.numerator
    stops = tuple(unit * sum(grouping[:i]) for i in range(len(grouping) + 1))
    positions = []
    patterns = {}
    grouped_onsets = {}
    gaps = []
    last_end = 0
    overlaps = 0
    for e in sorted(source, key=lambda item: (item.start_tick, item.track_id, item.event_id)):
        bar, offset = divmod(e.start_tick, bar_ticks)
        beat = bisect_right(stops, offset) - 1
        phase = (offset - stops[beat]) / (stops[beat+1] - stops[beat])
        positions.append(MetricPosition(e.event_id, e.track_id, e.start_tick, e.duration_ticks,
                                        bar + 1, beat + 1, phase, offset + e.duration_ticks > bar_ticks))
        patterns.setdefault((e.track_id, bar), set()).add(offset)
        grouped_onsets.setdefault(e.track_id, set()).add(e.start_tick)
        if e.start_tick > last_end:
            gaps.append((last_end, e.start_tick))
        elif e.start_tick < last_end:
            overlaps += 1
        last_end = max(last_end, e.end_tick)
    onsets = tuple(sorted({position.start_tick for position in positions}))
    pattern_counts = Counter(tuple(sorted(p)) for p in patterns.values())
    ratios = []
    # A ratio is observable only with one intermediate onset between quarter-grid neighbors.
    for track_id, onsets_in_track in sorted(grouped_onsets.items()):
        ordered = sorted(onsets_in_track)
        for a, b, c in zip(ordered, ordered[1:], ordered[2:]):
            if a % ppq == 0 and c-a == ppq:
                ratios.append((track_id, Fraction(b-a, c-b)))
    return RhythmAnalysis(tuple(positions), onsets, tuple(b-a for a,b in zip(onsets, onsets[1:])),
                          tuple(gaps), overlaps, tuple(sorted(pattern_counts.items())),
                          sum(p.beat_fraction != 0 for p in positions),
                          Fraction(len(positions)*ppq, last_end) if last_end else Fraction(0), tuple(ratios))


def retime_events(
    events: Sequence[TimelineEvent], *, scale: Fraction = Fraction(1), shift: int = 0,
    quantize_onsets: int | None = None,
) -> tuple[TimelineEvent, ...]:
    """Scale absolute endpoints exactly, shift, then optionally round onsets to a grid (half up)."""
    _check_events(events)
    if not isinstance(scale, (int, Fraction)) or isinstance(scale, bool) or scale <= 0 or type(shift) is not int:
        raise ValueError("Provide positive rational time scaling and an integer shift.")
    if quantize_onsets is not None and (type(quantize_onsets) is not int or quantize_onsets <= 0):
        raise ValueError("Quantization grid must be a positive integer.")
    result = []
    for event in events:
        start = Fraction(event.start_tick) * scale + shift
        duration = Fraction(event.duration_ticks) * scale
        if quantize_onsets is not None:
            start = ((start / quantize_onsets + Fraction(1, 2)) // 1) * quantize_onsets
        if start < 0 or Fraction(start).denominator != 1 or duration.denominator != 1:
            raise ValueError("Transformation requires nonnegative integral onsets and exact duration ticks.")
        result.append(replace(event, start_tick=int(start), duration_ticks=int(duration)))
    return tuple(sorted(result, key=lambda e: e.start_tick))


def repeat_events(events: Sequence[TimelineEvent], count: int, period: int) -> tuple[TimelineEvent, ...]:
    """Repeat an event pattern at explicit tick offsets; mint unique copy IDs."""
    _check_events(events)
    if type(count) is not int or not 1 <= count <= 64 or type(period) is not int or period <= 0:
        raise ValueError("Repetition requires 1..64 copies and a positive integer period.")
    if len(events) * count > 8192 or any(event.end_tick > period for event in events):
        raise ValueError("Pattern extends outside the loop or exceeds the event limit.")
    if len({(event.track_id, event.event_id) for event in events}) != len(events):
        raise ValueError("Duplicate event IDs in an input track.")
    return tuple(replace(e, event_id=f"{i+1}:{e.event_id}", start_tick=e.start_tick+i*period)
                 for i in range(count) for e in sorted(events, key=lambda item: item.start_tick))


@dataclass(frozen=True)
class DrumTrackMetrics:
    track_id: str
    onset_ticks: tuple[int, ...]
    velocities: tuple[int, ...]
    nearest_grid_errors: tuple[int, ...]
    coincident_harmony: tuple[str, ...]


def analyze_drum_pattern(
    pattern: "DrumPattern", *, ppq: int = 480, seed: int = 42,
    harmony: Sequence[TimelineEvent] = (),
) -> tuple[DrumTrackMetrics, ...]:
    """Describe the headless pattern's rendered hits, velocities and harmonic alignment."""
    if type(ppq) is not int or ppq <= 0 or len(harmony) > 8192:
        raise ValueError("Invalid PPQ or harmonic window.")
    if any(e.event_type != "CHORD" for e in harmony):
        raise ValueError("Expected harmony events.")
    hits = pattern.to_timeline_events(ppq=ppq, seed=seed)
    _check_events(hits)
    changes = {}
    for chord in harmony:
        changes.setdefault(chord.start_tick, []).append(chord.event_id)
    tracks = {}
    for hit in hits:
        tracks.setdefault(hit.track_id, []).append(hit)
    grid = pattern.step_resolution_ticks
    result = []
    for identity, events in sorted(tracks.items()):
        ticks = tuple(hit.start_tick for hit in events)
        errors = tuple(tick - ((tick + grid // 2) // grid) * grid for tick in ticks)
        matches = tuple(event_id for tick in dict.fromkeys(ticks) for event_id in changes.get(tick, ()))
        result.append(DrumTrackMetrics(identity, ticks, tuple(e.payload["velocity"] for e in events), errors, matches))
    return tuple(result)
