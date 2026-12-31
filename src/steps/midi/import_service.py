"""STEPS MIDI Core: Standard MIDI File Import Service.

Parses Standard MIDI Files (Format 0 and Format 1), normalizes timing to
STEPS canonical 480 PPQ, extracts tempo and meter metadata, segments harmonic
slices, and applies ambiguity-aware chord recognition without fabricating
chords or importing any UI/framework modules.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Literal, Optional, Sequence

from ..keyboard.recognition import ChordCandidate, RecognitionStatus, recognize_chord
from ..models.timeline import TempoPoint
from ..storage.project_io import Project
from ..theory.chord import ChordDefinition
from ..theory.pitch import parse_spelling
from ..theory.scale import ScaleDefinition, construct_scale
from .smf_parser import MidiParseError, ParsedMidiNote, ParsedSMF, SMFParser

CANONICAL_PPQ = 480
MAX_IMPORT_BYTES = 5 * 1024 * 1024  # 5 MiB safety guard
_MIN_BPM = 20.0
_MAX_BPM = 400.0
_PERCUSSION_CHANNEL = 9


@dataclass(frozen=True)
class ImportedChordSlice:
    """One chronological harmonic slice extracted from an imported MIDI stream."""

    index: int
    start_tick: int
    duration_ticks: int
    midi_notes: tuple[int, ...]
    selected_symbol: Optional[str]
    candidates: tuple[ChordCandidate, ...]
    is_ambiguous: bool
    warning: Optional[str] = None


@dataclass(frozen=True)
class MidiImportReport:
    """Structured result of importing a Standard MIDI File into STEPS."""

    title: str
    source_format: int
    source_ppq: int
    target_ppq: int
    convention: Literal["INT", "DE"]
    key_root: str
    is_minor: bool
    bpm: float
    tempo_points: tuple[TempoPoint, ...]
    time_signature: tuple[int, int]
    slices: tuple[ImportedChordSlice, ...]
    chords: tuple[str, ...]
    chord_event_timings: tuple[tuple[int, int], ...]
    skipped_slices: int
    warnings: tuple[str, ...]
    project: Project


def _scale_tick(tick: int, source_ppq: int, target_ppq: int) -> int:
    if source_ppq == target_ppq:
        return tick
    return round(Fraction(tick * target_ppq, source_ppq))


def _format_chord_symbol(chord: ChordDefinition, convention: Literal["INT", "DE"]) -> str:
    if convention == "INT":
        return chord.symbol
    int_root = chord.root.render("INT").removesuffix(str(chord.root.octave))
    de_root = chord.root.render("DE").removesuffix(str(chord.root.octave))
    suffix = chord.symbol[len(int_root):]
    if chord.bass is not None:
        base, _slash, _bass = suffix.partition("/")
        de_bass = chord.bass.render("DE").removesuffix(str(chord.bass.octave))
        return f"{de_root}{base}/{de_bass}"
    return f"{de_root}{suffix}"


def _extract_tempo_points(
    parsed: ParsedSMF,
    source_ppq: int,
    target_ppq: int,
    warnings: list[str],
) -> tuple[TempoPoint, ...]:
    raw_tempos = parsed.tempos
    if not raw_tempos:
        return (TempoPoint(0, 120.0),)

    by_tick: dict[int, float] = {}
    clamped = False
    for raw_tick, raw_bpm in raw_tempos:
        scaled_tick = max(0, _scale_tick(raw_tick, source_ppq, target_ppq))
        bpm = float(raw_bpm)
        if bpm < _MIN_BPM:
            bpm = _MIN_BPM
            clamped = True
        elif bpm > _MAX_BPM:
            bpm = _MAX_BPM
            clamped = True
        by_tick[scaled_tick] = round(bpm, 3)

    if clamped:
        warnings.append("TEMPO_CLAMPED_TO_SESSION_BOUNDS")
    if 0 not in by_tick:
        first_tick = min(by_tick)
        by_tick[0] = by_tick[first_tick]
    return tuple(TempoPoint(tick, by_tick[tick]) for tick in sorted(by_tick))


def _extract_time_signature(parsed: ParsedSMF) -> tuple[int, int]:
    sigs = parsed.time_signatures
    if not sigs:
        return (4, 4)
    _, num, denom = sigs[0]
    if num <= 0 or denom <= 0:
        return (4, 4)
    return (int(num), int(denom))


def _segment_notes(
    notes: Sequence[ParsedMidiNote],
    source_ppq: int,
    target_ppq: int,
    tolerance_ticks: int,
) -> list[tuple[int, int, tuple[int, ...]]]:
    """Group chronologically sorted MIDI notes into harmonic slices."""
    scaled: list[tuple[int, int, int]] = []
    for note in notes:
        start = max(0, _scale_tick(note.start_tick, source_ppq, target_ppq))
        dur = max(1, _scale_tick(note.duration_ticks, source_ppq, target_ppq))
        scaled.append((start, start + dur, note.pitch))
    scaled.sort(key=lambda item: (item[0], item[2]))

    groups: list[tuple[int, list[tuple[int, int, int]]]] = []
    for item in scaled:
        if not groups or item[0] - groups[-1][0] > tolerance_ticks:
            groups.append((item[0], [item]))
        else:
            groups[-1][1].append(item)

    slices: list[tuple[int, int, tuple[int, ...]]] = []
    for idx, (anchor_start, group_notes) in enumerate(groups):
        pitches = {p for _s, _e, p in group_notes}
        probe_tick = anchor_start + tolerance_ticks
        # Include already-sounding sustained notes (e.g., held bass pedal/root).
        for prev_start, prev_end, prev_pitch in scaled:
            if prev_start < anchor_start and prev_end > probe_tick:
                pitches.add(prev_pitch)

        max_end = max(end for _s, end, _p in group_notes)
        if idx + 1 < len(groups):
            next_start = groups[idx + 1][0]
            duration = max(1, min(next_start - anchor_start, max_end - anchor_start) if next_start > max_end else next_start - anchor_start)
        else:
            duration = max(1, max_end - anchor_start)
        slices.append((anchor_start, duration, tuple(sorted(pitches))))
    return slices


def _pick_candidate(
    candidates: tuple[ChordCandidate, ...],
    key_scale: Optional[ScaleDefinition],
) -> ChordCandidate:
    if key_scale is None or len(candidates) <= 1:
        return candidates[0]
    key_pcs = {int(s.pitch_class) for s in key_scale.spellings}
    for candidate in candidates:
        if int(candidate.chord.root.pitch_class) in key_pcs and candidate.chord.pitch_class_set <= key_pcs:
            return candidate
    for candidate in candidates:
        if int(candidate.chord.root.pitch_class) in key_pcs:
            return candidate
    return candidates[0]


class MidiImportService:
    """Service for importing Standard MIDI Files into STEPS chord progressions."""

    MAX_FILE_BYTES = MAX_IMPORT_BYTES

    @classmethod
    def import_bytes(
        cls,
        data: bytes,
        *,
        convention: Literal["INT", "DE"] = "INT",
        key_root: Optional[str] = None,
        is_minor: bool = False,
        title: str = "Imported MIDI",
        onset_tolerance_ticks: Optional[int] = None,
        target_ppq: int = CANONICAL_PPQ,
    ) -> MidiImportReport:
        """Parse SMF bytes and recognize harmonic chord slices without inventing chords."""
        if convention not in ("INT", "DE"):
            raise ValueError(f"Unsupported notation convention: {convention!r}")
        if not isinstance(is_minor, bool):
            raise ValueError("Minor-mode selection must be a boolean.")
        if target_ppq <= 0:
            raise ValueError("target_ppq must be a positive integer.")
        if len(data) > cls.MAX_FILE_BYTES:
            raise MidiParseError(
                f"MIDI payload ({len(data)} bytes) exceeds maximum supported size ({cls.MAX_FILE_BYTES} bytes)."
            )

        resolved_key_root = "C" if key_root is None else key_root
        key_spelling = parse_spelling(resolved_key_root, convention=convention)
        key_scale = (
            construct_scale(key_spelling, "natural_minor" if is_minor else "major")
            if key_root is not None
            else None
        )

        parsed = SMFParser.parse(data)
        warnings: list[str] = []
        tempo_points = _extract_tempo_points(parsed, parsed.division, target_ppq, warnings)
        time_signature = _extract_time_signature(parsed)

        all_notes = parsed.all_notes
        percussion_notes = [n for n in all_notes if n.channel == _PERCUSSION_CHANNEL]
        harmonic_notes = [n for n in all_notes if n.channel != _PERCUSSION_CHANNEL]
        if percussion_notes:
            warnings.append("PERCUSSION_CHANNEL_IGNORED")

        if not harmonic_notes:
            warnings.append("NO_HARMONIC_NOTES")
            project = cls._build_project(
                title=title,
                convention=convention,
                key_root=key_spelling.render(convention).removesuffix(str(key_spelling.octave)),
                is_minor=is_minor,
                ppq=target_ppq,
                time_signature=time_signature,
                tempo_points=tempo_points,
                chords=(),
                timings=(),
            )
            return MidiImportReport(
                title=title,
                source_format=parsed.format,
                source_ppq=parsed.division,
                target_ppq=target_ppq,
                convention=convention,
                key_root=key_spelling.render(convention).removesuffix(str(key_spelling.octave)),
                is_minor=is_minor,
                bpm=tempo_points[0].bpm,
                tempo_points=tempo_points,
                time_signature=time_signature,
                slices=(),
                chords=(),
                chord_event_timings=(),
                skipped_slices=0,
                warnings=tuple(warnings),
                project=project,
            )

        tolerance = onset_tolerance_ticks if onset_tolerance_ticks is not None else max(1, target_ppq // 8)
        raw_slices = _segment_notes(harmonic_notes, parsed.division, target_ppq, tolerance)

        slices: list[ImportedChordSlice] = []
        chords: list[str] = []
        timings: list[tuple[int, int]] = []
        skipped = 0

        for idx, (start_tick, duration_ticks, pitches) in enumerate(raw_slices):
            recognition = recognize_chord(pitches, key=key_scale)
            warning: Optional[str] = None
            selected_symbol: Optional[str] = None

            if recognition.status is RecognitionStatus.SINGLE_NOTE:
                warning = "SINGLE_NOTE"
                skipped += 1
            elif recognition.status is RecognitionStatus.INTERVAL:
                warning = "DYAD_ONLY"
                skipped += 1
            elif not recognition.candidates:
                warning = "UNRECOGNIZED_SLICE"
                skipped += 1
            else:
                chosen = _pick_candidate(recognition.candidates, key_scale)
                selected_symbol = _format_chord_symbol(chosen.chord, convention)
                chords.append(selected_symbol)
                timings.append((start_tick, duration_ticks))

            slices.append(
                ImportedChordSlice(
                    index=idx,
                    start_tick=start_tick,
                    duration_ticks=duration_ticks,
                    midi_notes=pitches,
                    selected_symbol=selected_symbol,
                    candidates=recognition.candidates,
                    is_ambiguous=len(recognition.candidates) > 1,
                    warning=warning,
                )
            )

        if skipped > 0:
            warnings.append(f"SKIPPED_UNRECOGNIZED_SLICES:{skipped}")

        rendered_key = key_spelling.render(convention).removesuffix(str(key_spelling.octave))
        project = cls._build_project(
            title=title,
            convention=convention,
            key_root=rendered_key,
            is_minor=is_minor,
            ppq=target_ppq,
            time_signature=time_signature,
            tempo_points=tempo_points,
            chords=tuple(chords),
            timings=tuple(timings),
        )
        return MidiImportReport(
            title=title,
            source_format=parsed.format,
            source_ppq=parsed.division,
            target_ppq=target_ppq,
            convention=convention,
            key_root=rendered_key,
            is_minor=is_minor,
            bpm=tempo_points[0].bpm,
            tempo_points=tempo_points,
            time_signature=time_signature,
            slices=tuple(slices),
            chords=tuple(chords),
            chord_event_timings=tuple(timings),
            skipped_slices=skipped,
            warnings=tuple(warnings),
            project=project,
        )

    @classmethod
    def import_file(
        cls,
        file_path: Path | str,
        *,
        convention: Literal["INT", "DE"] = "INT",
        key_root: Optional[str] = None,
        is_minor: bool = False,
        title: Optional[str] = None,
        onset_tolerance_ticks: Optional[int] = None,
        target_ppq: int = CANONICAL_PPQ,
    ) -> MidiImportReport:
        """Read a Standard MIDI File from disk with size validation and import it."""
        path = Path(file_path)
        size = path.stat().st_size
        if size > cls.MAX_FILE_BYTES:
            raise MidiParseError(
                f"MIDI file ({size} bytes) exceeds maximum supported size ({cls.MAX_FILE_BYTES} bytes)."
            )
        data = path.read_bytes()
        resolved_title = title if title is not None else (path.stem or "Imported MIDI")
        return cls.import_bytes(
            data,
            convention=convention,
            key_root=key_root,
            is_minor=is_minor,
            title=resolved_title,
            onset_tolerance_ticks=onset_tolerance_ticks,
            target_ppq=target_ppq,
        )

    @staticmethod
    def _build_project(
        *,
        title: str,
        convention: Literal["INT", "DE"],
        key_root: str,
        is_minor: bool,
        ppq: int,
        time_signature: tuple[int, int],
        tempo_points: tuple[TempoPoint, ...],
        chords: tuple[str, ...],
        timings: tuple[tuple[int, int], ...],
    ) -> Project:
        project = Project(title=title or "Imported MIDI", notation_convention=convention)
        project.metadata.update({
            "key_root": key_root,
            "is_minor": is_minor,
            "voice_leading_style": "CONTEMPORARY_POP",
        })
        project.time_settings = {
            "ppq": ppq,
            "time_signature": {"numerator": time_signature[0], "denominator": time_signature[1]},
            "tempo_bpm": tempo_points[0].bpm,
            "tempo_points": [
                {"start_tick": point.start_tick, "bpm": point.bpm}
                for point in tempo_points
            ],
        }
        project.tracks = [
            {
                "track_id": "trk_chords",
                "track_type": "CHORDS",
                "name": "Chords Track",
                "channel": 0,
                "events": [
                    {"start_tick": start, "duration_ticks": dur, "payload": sym}
                    for sym, (start, dur) in zip(chords, timings)
                ],
            }
        ]
        return project


__all__ = [
    "CANONICAL_PPQ",
    "ImportedChordSlice",
    "MAX_IMPORT_BYTES",
    "MidiImportReport",
    "MidiImportService",
]
