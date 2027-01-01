"""
STEPS UI Presenter: Progression Session Controller.

Decouples UI views (Tkinter/Desktop) from pure music logic in src/steps/progression/session.py.
Follows AGENTS.md Rule 4 (Domain boundary separation).
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Literal, Optional, Tuple, Union

from src.steps.midi.export_service import Adr017ExportPreview, Adr017NoteDuration, Adr017Voicing
from src.steps.progression.session import (
    ChordRecommendation,
    DegreeAnalysis,
    ProgressionSession,
    VoiceLeadingStyle,
)
from src.steps.progression.harmonic_map import HarmonicMap, build_harmonic_map
from src.steps.progression.composition import (
    ProgressionComparison,
    ProgressionVariation,
    apply_variation,
    compare_progressions,
    propose_variation,
)
from src.steps.progression.engine import ReviewedProgression
from fractions import Fraction

logger = logging.getLogger(__name__)


def reviewed_practice_session(
    reviewed: ReviewedProgression, semitones: int = 0, convention: Literal["INT", "DE"] = "INT",
) -> ProgressionSession:
    """Create a clean practice copy with the catalog's original harmonic spelling."""
    progression = reviewed.progression
    original = ProgressionSession(
        initial_chords=[symbol.strip() for symbol in progression.chords_str.split(" - ")],
        key_root=progression.default_key.removesuffix("m"),
        is_minor=progression.default_key.endswith("m"), convention="INT", title=progression.name,
    )
    if type(semitones) is not int or not -6 <= semitones <= 6:
        raise ValueError("Practice transposition must be between -6 and +6 semitones.")
    if semitones == 0 and convention == "INT":
        return original
    original.transpose(semitones)
    original.set_notation_convention(convention)
    return ProgressionSession(
        initial_chords=original.chords, key_root=original.key_root, is_minor=original.is_minor,
        convention=original.convention, title=original.state.title,
    )


@dataclass(frozen=True)
class VoiceLeadingStyleProfile:
    """Non-mutating summary of one style's progression analysis."""

    style: VoiceLeadingStyle
    transitions: Tuple[DegreeAnalysis, ...]
    total_movement: int
    midi_notes: Tuple[Tuple[int, ...], ...]


@dataclass(frozen=True)
class MusicalPreviewContext:
    """Typed transient state for harmonic and instrument previews."""

    tonic: str
    mode: str
    chord_type: Literal["triad", "seventh"]
    selected_symbol: str | None
    source: Literal["project", "harmonic_map", "keyboard", "free_input"]


@dataclass(frozen=True)
class CreativeVariationContext:
    """Typed transient alternative progression; never mutates the session."""

    variation: ProgressionVariation | None


class ProgressionSessionController:
    """
    Observable controller mediating between desktop views and progression session.
    Headless-testable without graphical display server.
    """

    def __init__(self, session: Optional[ProgressionSession] = None):
        self._session = session or ProgressionSession()
        self._listeners: List[Callable[[], None]] = []
        self._preview_listeners: List[Callable[[], None]] = []
        self._revision = 0
        self._harmonic_tonic = self._session.key_root
        self._harmonic_mode = "aeolian" if self._session.is_minor else "ionian"
        self._preview_chord: str | None = None
        self._preview_chord_type: Literal["triad", "seventh"] = "seventh"
        self._preview_source: Literal["project", "harmonic_map", "keyboard", "free_input"] = "project"
        self._variation: ProgressionVariation | None = None

    @property
    def session(self) -> ProgressionSession:
        return self._session

    @property
    def revision(self) -> int:
        """Version of the last project notification."""
        return self._revision

    def add_listener(self, callback: Callable[[], None]) -> None:
        """Subscribes view listener for state changes."""
        self._listeners.append(callback)

    def remove_listener(self, callback: Callable[[], None]) -> None:
        """Unsubscribes a view listener (no-op if it was not registered)."""
        if callback in self._listeners:
            self._listeners.remove(callback)

    def add_preview_listener(self, callback: Callable[[], None]) -> None:
        if callback not in self._preview_listeners:
            self._preview_listeners.append(callback)

    def remove_preview_listener(self, callback: Callable[[], None]) -> None:
        if callback in self._preview_listeners:
            self._preview_listeners.remove(callback)

    def _notify(self) -> None:
        """Notifies registered listeners."""
        self._revision += 1
        for cb in list(self._listeners):
            try:
                cb()
            except Exception:
                logger.exception("Progression session listener callback failed")

    def _notify_preview(self) -> None:
        for cb in list(self._preview_listeners):
            try:
                cb()
            except Exception:
                logger.exception("Musical preview listener callback failed")

    @property
    def musical_preview(self) -> MusicalPreviewContext:
        return MusicalPreviewContext(
            tonic=self._harmonic_tonic,
            mode=self._harmonic_mode,
            chord_type=self._preview_chord_type,
            selected_symbol=self._preview_chord,
            source=self._preview_source,
        )

    def invalidate_musical_preview(self) -> None:
        """Reset transient exploration without touching progression, dirty state or undo history."""
        self._harmonic_tonic = self._session.key_root
        self._harmonic_mode = "aeolian" if self._session.is_minor else "ionian"
        self._preview_chord = None
        self._preview_chord_type = "seventh"
        self._preview_source = "project"
        self._variation = None
        self._notify_preview()

    def _mutate_project(
        self,
        operation: Callable[[], Any],
        *,
        preserve_harmonic_preview: bool = False,
    ) -> Any:
        """Run a project mutation once and invalidate transient musical previews consistently."""
        result = operation()
        if preserve_harmonic_preview:
            self._variation = None
            self._preview_source = "project"
            self._notify_preview()
        else:
            self.invalidate_musical_preview()
        self._notify()
        return result

    @property
    def creative_variation(self) -> CreativeVariationContext:
        return CreativeVariationContext(self._variation)

    def create_variation(
        self,
        *,
        semitones: int = 0,
        replacement: tuple[int, str] | None = None,
        time_scale: Fraction = Fraction(1),
        time_shift: int = 0,
    ) -> ProgressionVariation:
        """Create an immutable variation preview without mutating or notifying project listeners."""
        variation = propose_variation(
            self._session,
            semitones=semitones,
            replacement=replacement,
            time_scale=time_scale,
            time_shift=time_shift,
        )
        self._variation = variation
        self._notify_preview()
        return variation

    def discard_variation(self) -> None:
        self._variation = None
        self._notify_preview()

    def compare_variation(self) -> ProgressionComparison | None:
        if self._variation is None:
            return None
        right = ProgressionSession(
            list(self._variation.symbols),
            self._variation.key_root,
            self._session.is_minor,
            self._session.convention,
            self._session.bpm,
            self._session.voice_leading_style,
            title=self._session.state.title,
        )
        for index, timing in enumerate(self._variation.timings):
            right.set_chord_event_timing(index, *timing)
        return compare_progressions(self._session, right)

    def apply_variation(self) -> ProgressionVariation:
        if self._variation is None:
            raise ValueError("Create a progression variation first.")
        variation = self._variation
        apply_variation(self._session, variation)
        self._variation = None
        self._notify()
        self._notify_preview()
        return variation

    def get_view_model(self) -> Dict[str, Any]:
        """Produces a structured view-model dictionary ready for GUI rendering."""
        analysis = self._session.analyze_progression()
        beginner_data = self._session.get_beginner_voicings().to_dict()
        return {
            "title": self._session.state.title,
            "chords": self._session.chords,
            "key_root": self._session.key_root,
            "is_minor": self._session.is_minor,
            "convention": self._session.convention,
            "bpm": self._session.bpm,
            "voice_leading_style": self._session.voice_leading_style.value,
            "is_dirty": self._session.is_dirty,
            "can_undo": self._session.can_undo,
            "can_redo": self._session.can_redo,
            "beginner_voicings": beginner_data,
            "analysis": [
                {
                    "index": a.index,
                    "symbol": a.symbol,
                    "roman": a.roman_numeral,
                    "distance_to_next": a.semitone_distance_to_next,
                    "warnings": list(a.voice_leading_warnings)
                }
                for a in analysis
            ]
        }

    def harmonic_degree_at(self, index: int) -> str:
        return self._session.harmonic_degree_at(index)

    def analyze_voice_leading_style(
        self,
        style: Union[str, VoiceLeadingStyle],
    ) -> VoiceLeadingStyleProfile:
        """Analyze a style without changing the project's selected style."""
        resolved = (
            style
            if isinstance(style, VoiceLeadingStyle)
            else VoiceLeadingStyle(str(style).upper())
        )
        transitions, voicings = self._session.analyze_progression_with_voicings(
            style=resolved,
            voicing_style=resolved,
        )
        total_movement = sum(
            item.semitone_distance_to_next or 0 for item in transitions
        )
        return VoiceLeadingStyleProfile(
            style=resolved,
            transitions=tuple(transitions),
            total_movement=total_movement,
            midi_notes=tuple(tuple(voicing.midi_notes) for voicing in voicings),
        )

    def get_state_summary(self) -> Dict[str, Any]:
        """Summary dictionary for status bars, logs and headless runners."""
        return {
            "title": self._session.state.title,
            "chords": list(self._session.chords),
            "key": f"{self._session.key_root} {'m' if self._session.is_minor else ''}".strip(),
            "key_root": self._session.key_root,
            "is_minor": self._session.is_minor,
            "bpm": self._session.bpm,
            "time_signature": self._session.time_signature,
            "voice_leading_style": self._session.voice_leading_style.value,
            "can_undo": self._session.can_undo,
            "can_redo": self._session.can_redo,
        }

    def get_beginner_voicings(self, starting_inversion: Optional[str] = None) -> Dict[str, Any]:
        """Provides beginner keyboard voicings and pedagogical guidance for UI rendering (OA-0024)."""
        return self._session.get_beginner_voicings(starting_inversion).to_dict()

    def set_chord(self, index: int, symbol: str) -> None:
        self._mutate_project(lambda: self._session.set_chord(index, symbol))

    def add_chord(self, symbol: str) -> None:
        self._mutate_project(lambda: self._session.add_chord(symbol))

    def duplicate_chord_event(self, index: int) -> int:
        return self._mutate_project(lambda: self._session.duplicate_chord_event(index))

    def split_chord_event(self, index: int) -> int:
        return self._mutate_project(lambda: self._session.split_chord_event(index))

    def remove_chord(self, index: int) -> None:
        self._mutate_project(lambda: self._session.remove_chord(index))

    def move_chord(self, index: int, direction: Literal[-1, 1]) -> None:
        self._mutate_project(lambda: self._session.move_chord(index, direction))

    def set_context(
        self,
        key_root: str,
        is_minor: bool,
        bpm: float,
        time_signature: Optional[Tuple[int, int]] = None,
        title: Optional[str] = None,
    ) -> None:
        previous = self._session.state
        self._session.set_context(key_root, is_minor, bpm, time_signature, title)
        if self._session.state == previous:
            # An unchanged context is no project mutation: keep previews, history and revision.
            return
        self._mutate_project(lambda: None)

    def set_harmonic_preview_context(self, tonic: str, mode: str) -> HarmonicMap:
        """Updates only the transient Harmonic Map context; it never mutates chords."""
        harmonic_map = build_harmonic_map(
            tonic,
            mode,
            convention=self._session.convention,
        )
        self._harmonic_tonic = harmonic_map.tonic
        self._harmonic_mode = harmonic_map.mode
        self._preview_chord = None
        self._preview_source = "harmonic_map"
        self._notify_preview()
        return harmonic_map

    def get_harmonic_map(self) -> HarmonicMap:
        return build_harmonic_map(
            self._harmonic_tonic,
            self._harmonic_mode,
            convention=self._session.convention,
        )

    def set_preview_chord(
        self,
        symbol: str,
        *,
        chord_type: Literal["triad", "seventh"] = "seventh",
        source: Literal["project", "harmonic_map", "keyboard", "free_input"] = "harmonic_map",
    ) -> str:
        """Stores a transient preview selection without changing the progression."""
        if not isinstance(symbol, str) or not symbol.strip():
            raise ValueError("A valid chord symbol is required.")
        self._preview_chord = symbol
        self._preview_chord_type = chord_type
        self._preview_source = source
        self._notify_preview()
        return symbol

    def apply_harmonic_chord(self, position: int | None = None) -> str:
        """Explicitly adds the selected preview chord through the undoable session command."""
        if self._preview_chord is None:
            raise ValueError("Select a chord in the Harmonic Map before applying it.")
        symbol = self._preview_chord
        self._mutate_project(
            lambda: self._session.add_chord(symbol, position=position),
            preserve_harmonic_preview=True,
        )
        return symbol

    def insert_harmonic_chord(self, position: int) -> str:
        """Insert the preview at an explicit position and preserve existing event data."""
        if type(position) is not int or position < 0:
            raise ValueError("An explicit insertion position is required.")
        return self.apply_harmonic_chord(position)

    def replace_harmonic_chord(self, index: int) -> str:
        """Replace one selected progression event with the preview without changing timing."""
        if type(index) is not int:
            raise ValueError("A valid progression event index is required.")
        if not 0 <= index < len(self._session.chords):
            raise IndexError(f"Chord index {index} out of range")
        if self._preview_chord is None:
            raise ValueError("Select a chord in the Harmonic Map before replacing it.")
        symbol = self._preview_chord
        self._mutate_project(
            lambda: self._session.set_chord(index, symbol),
            preserve_harmonic_preview=True,
        )
        return symbol

    def set_chord_event_timing(self, index: int, start_tick: int, duration_ticks: int) -> None:
        previous = self._session.state.chord_event_timings
        self._session.set_chord_event_timing(index, start_tick, duration_ticks)
        if previous != self._session.state.chord_event_timings:
            self._mutate_project(lambda: None)

    def set_section(self, index: int, name: str) -> None:
        previous = self._session.sections
        self._session.set_section(index, name)
        if previous != self._session.sections:
            self._mutate_project(lambda: None)

    def place_section(self, start_tick: int, name: str, *, previous_tick: int | None = None) -> None:
        previous = self._session.sections
        self._session.place_section(start_tick, name, previous_tick=previous_tick)
        if previous != self._session.sections:
            self._mutate_project(lambda: None)

    def transpose(self, semitones: int) -> None:
        self._mutate_project(lambda: self._session.transpose(semitones))

    def set_voice_leading_style(self, style: Union[str, VoiceLeadingStyle]) -> None:
        """Sets the voice leading evaluation style (e.g. CONTEMPORARY_POP vs STRICT_CLASSICAL)."""
        self._session.set_voice_leading_style(style)
        self._notify()

    def set_notation_convention(self, convention: Literal["INT", "DE"]) -> bool:
        """Explicitly converts and notifies views when musical notation convention changes."""
        changed = self._session.set_notation_convention(convention)
        if changed:
            self.invalidate_musical_preview()
            self._notify()
        return changed

    def undo(self) -> None:
        self._session.undo()
        self.invalidate_musical_preview()
        self._notify()

    def redo(self) -> None:
        self._session.redo()
        self.invalidate_musical_preview()
        self._notify()

    def save(self, file_path: Path | str) -> Path:
        out = self._session.save_to_file(file_path)
        self._notify()
        return out

    def load(self, file_path: Path | str) -> None:
        self._session.load_from_file(file_path)
        self.invalidate_musical_preview()
        self._notify()

    def new_project(self) -> None:
        self._session.reset_to_defaults()
        self.invalidate_musical_preview()
        self._notify()

    def new_reviewed_project(
        self, reviewed: ReviewedProgression, semitones: int = 0, convention: Literal["INT", "DE"] = "INT",
    ) -> None:
        """Replaces the active session with an independent copy of a published example."""
        self._session = reviewed_practice_session(reviewed, semitones, convention)
        self.invalidate_musical_preview()
        self._notify()

    def midi_voicing_failures(self) -> dict[Adr017Voicing, str]:
        return self._session.midi_voicing_failures()

    def midi_export_preview(
        self, voicing_type: Adr017Voicing, note_duration_mode: Adr017NoteDuration,
    ) -> Adr017ExportPreview:
        return self._session.midi_export_preview(voicing_type, note_duration_mode)

    def midi_overlap_summary(
        self, voicing_type: Adr017Voicing, note_duration_mode: Adr017NoteDuration,
    ) -> tuple[int, int | None]:
        return self._session.midi_overlap_summary(voicing_type, note_duration_mode)

    def export_midi(
        self,
        file_path: Path | str,
        *,
        voicing_type: Literal["CLOSE", "DROP2", "ROOTLESS"] = "CLOSE",
        note_duration_mode: Literal["FIXED_GAP", "PERCENT_95"] = "FIXED_GAP",
        smf_format: Literal[0, 1] = 1,
    ) -> Path:
        return self._session.export_midi_file(
            file_path,
            voicing_type=voicing_type,
            note_duration_mode=note_duration_mode,
            smf_format=smf_format,
        )

    def explore_next(self, index: int) -> List[ChordRecommendation]:
        return self._session.explore_next_chords(index)

    def apply_next_recommendation(
        self,
        index: int,
        candidate_symbol: str,
        *,
        selected: ChordRecommendation | None = None,
        expected_revision: int | None = None,
    ) -> ChordRecommendation:
        """Validates and inserts one recommendation after the selected chord."""
        if not isinstance(candidate_symbol, str) or not candidate_symbol.strip():
            raise ValueError("A valid recommendation symbol is required.")
        if expected_revision is not None and expected_revision != self.revision:
            raise ValueError("The progression has changed since the recommendation was generated.")
        recommendations = self._session.explore_next_chords(index)
        candidate = next(
            (
                recommendation
                for recommendation in recommendations
                if recommendation.candidate_symbol == candidate_symbol
                and (selected is None or selected == recommendation)
            ),
            None,
        )
        if candidate is None:
            raise ValueError("The selected chord is not a valid recommendation for this context.")
        if not (0 <= index < len(self._session.chords)):
            raise IndexError(f"Index {index} out of range")
        self._mutate_project(
            lambda: self._session.add_chord(
                candidate.candidate_symbol, position=index + 1
            )
        )
        return candidate
