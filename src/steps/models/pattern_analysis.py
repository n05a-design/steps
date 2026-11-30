"""Recurring harmonic/melodic/rhythmic pattern intelligence and SMF/MIDI analysis (E11, R03)."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Sequence

from ..keyboard.recognition import recognize_chord
from ..midi.smf_parser import SMFParser
from ..theory.chord import ChordDefinition
from .melody_analysis import analyze_melody
from .timeline import TimelineEvent


@dataclass(frozen=True)
class RecurringPattern:
    kind: str
    signature: tuple[object, ...]
    positions: tuple[int, ...]
    count: int


@dataclass(frozen=True)
class PatternAnalysisResult:
    harmonic_patterns: tuple[RecurringPattern, ...]
    melodic_interval_patterns: tuple[RecurringPattern, ...]
    rhythmic_patterns: tuple[RecurringPattern, ...]
    structural_similarity_score: float


def _find_ngrams(seq: Sequence[object], kind: str, min_n: int, max_n: int) -> tuple[RecurringPattern, ...]:
    if len(seq) < min_n:
        return ()
    found: list[RecurringPattern] = []
    for n in range(min_n, min(max_n, len(seq)) + 1):
        buckets: dict[tuple[object, ...], list[int]] = defaultdict(list)
        for i in range(len(seq) - n + 1):
            gram = tuple(seq[i : i + n])
            buckets[gram].append(i)
        for gram, positions in sorted(buckets.items(), key=lambda kv: (-len(kv[1]), kv[1][0])):
            if len(positions) >= 2:
                found.append(RecurringPattern(kind=kind, signature=gram, positions=tuple(positions), count=len(positions)))
    return tuple(found)


def analyze_music_patterns(
    *,
    chords: Sequence[ChordDefinition] = (),
    melody: Sequence[TimelineEvent] = (),
    rhythm: Sequence[TimelineEvent] = (),
    min_ngram: int = 2,
    max_ngram: int = 4,
) -> PatternAnalysisResult:
    """Detect recurring harmonic, transposition-invariant melodic, and rhythmic patterns."""
    if min_ngram < 2 or max_ngram < min_ngram or max_ngram > 8:
        raise ValueError("Use n-gram bounds within 2..8.")

    chord_tokens = tuple((int(c.root.pitch_class), c.quality) for c in chords)
    harm_patterns = _find_ngrams(chord_tokens, "HARMONIC", min_ngram, max_ngram)

    mel_patterns: tuple[RecurringPattern, ...] = ()
    if len(melody) >= min_ngram + 1:
        mel_analysis = analyze_melody(melody)
        intervals = tuple(s.semitones for s in mel_analysis.steps)
        mel_patterns = _find_ngrams(intervals, "MELODIC_INTERVAL", min_ngram, max_ngram)

    rhy_patterns: tuple[RecurringPattern, ...] = ()
    rhy_source = rhythm or melody
    if len(rhy_source) >= min_ngram:
        ordered = sorted(rhy_source, key=lambda e: e.start_tick)
        durs = tuple(e.duration_ticks for e in ordered)
        rhy_patterns = _find_ngrams(durs, "RHYTHMIC_DURATION", min_ngram, max_ngram)

    total_items = max(1, len(chords) + len(melody) + len(rhythm))
    covered = sum(p.count for p in (harm_patterns + mel_patterns + rhy_patterns))
    similarity = round(min(1.0, covered / total_items), 3)
    return PatternAnalysisResult(harm_patterns, mel_patterns, rhy_patterns, similarity)


@dataclass(frozen=True)
class SMFChordWindow:
    start_tick: int
    end_tick: int
    midi_notes: tuple[int, ...]
    candidate_symbols: tuple[str, ...]


@dataclass(frozen=True)
class SMFAnalysisSummary:
    format: int
    division: int
    track_count: int
    note_count: int
    tempos: tuple[tuple[int, float], ...]
    time_signatures: tuple[tuple[int, int, int], ...]
    pitch_range: tuple[int, int] | None
    active_pitch_classes: tuple[int, ...]
    chord_windows: tuple[SMFChordWindow, ...]


def analyze_smf_bytes(
    data: bytes,
    *,
    window_ticks: int | None = None,
    convention: str = "INT",
    max_windows: int = 128,
) -> SMFAnalysisSummary:
    """Parse SMF bytes via SMFParser and extract harmonic, pitch, and meter/tempo summaries."""
    if convention not in ("INT", "DE"):
        raise ValueError("Convention must be INT or DE.")
    parsed = SMFParser.parse(data)
    notes = parsed.all_notes
    if not notes:
        return SMFAnalysisSummary(
            format=parsed.format,
            division=parsed.division,
            track_count=parsed.num_tracks,
            note_count=0,
            tempos=tuple(parsed.tempos),
            time_signatures=tuple(parsed.time_signatures),
            pitch_range=None,
            active_pitch_classes=(),
            chord_windows=(),
        )

    step = window_ticks if (window_ticks is not None and window_ticks > 0) else parsed.division
    max_end = max(n.end_tick for n in notes)
    windows: list[SMFChordWindow] = []
    for start in range(0, max_end, step):
        if len(windows) >= max_windows:
            break
        end = start + step
        active_pitches = sorted({n.pitch for n in notes if n.start_tick < end and n.end_tick > start})
        if len(active_pitches) >= 3:
            rec = recognize_chord(active_pitches)
            syms = tuple(c.symbol(convention=convention) if callable(c.symbol) else str(c.symbol) for c in rec.candidates)
            windows.append(SMFChordWindow(start, end, tuple(active_pitches), syms))

    pitches = [n.pitch for n in notes]
    return SMFAnalysisSummary(
        format=parsed.format,
        division=parsed.division,
        track_count=parsed.num_tracks,
        note_count=len(notes),
        tempos=tuple(parsed.tempos),
        time_signatures=tuple(parsed.time_signatures),
        pitch_range=(min(pitches), max(pitches)),
        active_pitch_classes=tuple(sorted({p % 12 for p in pitches})),
        chord_windows=tuple(windows),
    )
