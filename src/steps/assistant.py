"""Typed, model-free calls into existing STEPS musical and knowledge interfaces."""

from dataclasses import dataclass
import re
from typing import Literal

from .keyboard.curriculum import assess_task, generate_exercise
from .keyboard.harmony import chord_scale_fit, compare_chords, inspect_chord
from .keyboard.inspection import inspect_keyboard
from .keyboard.piano_voicing import PianoConstraints, optimize_piano_path
from .keyboard.voice_motion import compare_voicings
from .knowledge.adapter import KnowledgeAdapter
from .models.melody_analysis import analyze_melody
from .models.rhythm_analysis import analyze_rhythm
from .models.timeline import Timeline, TimelineEvent
from .progression.composition import extend_progression
from .progression.context import analyze_tonal_context
from .progression.session import ProgressionSession
from .theory.chord import parse_chord
from .theory.exceptions import MusicTheoryError
from .theory.interval import interval_between_spellings
from .theory.pitch import parse_spelling
from .theory.scale import parse_scale
from .theory.scale_analysis import scale_steps

Notation = Literal["INT", "DE"]


@dataclass(frozen=True)
class TheoryQuery:
    action: Literal["note", "interval", "chord", "inversions", "compare_chords", "scale", "chord_scale"]
    value: str
    other: str | None = None
    played: tuple[int, ...] | None = None
    notation: Notation = "INT"


@dataclass(frozen=True)
class KeyboardQuery:
    notes: tuple[int, ...]
    overlay: str | None = None
    notation: Notation = "INT"
    extra_tones: bool = False


@dataclass(frozen=True)
class ProgressionQuery:
    action: Literal["context", "continue", "piano"]
    symbols: tuple[str, ...]
    key: str = "C"
    minor: bool = False
    cyclic: bool = False
    notation: Notation = "INT"
    steps: int = 2
    goal: Literal["open", "tonic", "authentic"] = "open"
    piano: PianoConstraints = PianoConstraints()
    timings: tuple[tuple[int, int], ...] = ()


@dataclass(frozen=True)
class VoicingQuery:
    left: tuple[int, ...]
    right: tuple[int, ...]


@dataclass(frozen=True)
class PracticeQuery:
    objective: str
    tonic: str
    seed: int = 0
    notation: Notation = "INT"
    answer: tuple[int, ...] | str | None = None
    quality: str | None = None
    inversion: int | None = None
    scale: str = "ionian"
    ordered: bool = False


@dataclass(frozen=True)
class TimelineQuery:
    action: Literal["melody", "rhythm"]
    timeline: Timeline
    track: str | None = None
    harmony: tuple[TimelineEvent, ...] = ()
    scale: str | None = None
    notation: Notation = "INT"


@dataclass(frozen=True)
class KnowledgeQuery:
    term: str
    notation: Notation = "INT"


AssistantRequest = TheoryQuery | KeyboardQuery | ProgressionQuery | VoicingQuery | PracticeQuery | TimelineQuery | KnowledgeQuery


@dataclass(frozen=True)
class AssistantResult:
    status: str
    operation: str
    provenance: str
    result: object | None = None


def _theory(request: TheoryQuery) -> object:
    action, value, other, notation = request.action, request.value, request.other, request.notation
    if action == "note":
        note = parse_spelling(value, notation)
        return {"written": note.render(notation), "midi": note.midi_number, "pitch_class": int(note.pitch_class)}
    if action in ("interval", "compare_chords", "chord_scale") and other is None:
        raise ValueError("A second operand is required.")
    if action == "interval":
        interval = interval_between_spellings(parse_spelling(value, notation), parse_spelling(other, notation))
        return {"written_interval": interval, "signed_semitones": interval.signed_semitones}
    if action == "scale":
        scale = parse_scale(value, notation)
        return {"scale": scale, "written": scale.render_text(notation), "steps": scale_steps(scale)}
    first = parse_chord(value, notation)
    if action == "chord":
        inspection = inspect_chord(first, request.played)
        return {"inspection": inspection, "written_tones": [tone.name(notation) for tone in inspection.theoretical_tones]}
    if action == "inversions":
        voicing = first.to_voicing()
        return tuple(inspect_chord(first, voicing.invert(i)) for i in range(len(voicing.notes)))
    if action == "compare_chords":
        return compare_chords(inspect_chord(first), inspect_chord(parse_chord(other, notation)))
    if action == "chord_scale":
        inside, outside = chord_scale_fit(first, parse_scale(other, notation))
        return {"inside": inside, "outside": outside}
    raise ValueError("Unknown music theory operation.")


def _progression(request: ProgressionQuery) -> object:
    if len(request.symbols) > 256:
        raise ValueError("Progression request supports at most 256 chords.")
    if request.timings and len(request.timings) != len(request.symbols):
        raise ValueError("Supply one timing for each chord.")
    chords = tuple(parse_chord(symbol, request.notation) for symbol in request.symbols)
    if request.action == "context":
        return analyze_tonal_context(chords, convention=request.notation, cyclic=request.cyclic,
                                     durations=tuple(d for _, d in request.timings) or None)
    if request.action == "continue":
        session = ProgressionSession(list(request.symbols), request.key, request.minor, request.notation)
        for i, (start, duration) in enumerate(request.timings):
            session.set_chord_event_timing(i, start, duration)
        return extend_progression(session, steps=request.steps, goal=request.goal)
    if request.action == "piano":
        return optimize_piano_path(chords, request.piano)
    raise ValueError("Unknown progression operation.")


def assist(request: AssistantRequest, knowledge: KnowledgeAdapter | None = None) -> AssistantResult:
    """Execute a typed task; unknown context and missing evidence receive explicit statuses."""
    notation = getattr(request, "notation", "INT")
    if notation not in ("INT", "DE"):
        raise ValueError("Notation must be INT or DE.")
    if isinstance(request, KnowledgeQuery):
        lookup = knowledge if knowledge is not None else KnowledgeAdapter()
        answer = lookup.query(request.term, request.notation)
        return AssistantResult(answer.status, "knowledge", "CURATED_ADAPTER", answer if answer.found else None)
    if isinstance(request, TheoryQuery):
        return AssistantResult("OK", request.action, "DETERMINISTIC", _theory(request))
    if isinstance(request, ProgressionQuery):
        value = _progression(request)
        status = getattr(value, "status", "OK" if value else "NO_CANDIDATE")
        return AssistantResult(status, request.action, "ORDINAL_HEURISTIC", value)
    if isinstance(request, KeyboardQuery):
        overlay = parse_scale(request.overlay, request.notation) if request.overlay else None
        result = inspect_keyboard(request.notes, overlay=overlay, key=overlay,
                                  include_extra_tone_readings=request.extra_tones)
        return AssistantResult(result.recognition.status.value, "keyboard", "DETERMINISTIC", result)
    if isinstance(request, VoicingQuery):
        return AssistantResult("OK", "voicing", "DETERMINISTIC", compare_voicings(request.left, request.right))
    if isinstance(request, PracticeQuery):
        task = generate_exercise(request.objective, parse_spelling(request.tonic, request.notation), notation=request.notation,
                                 seed=request.seed, quality=request.quality, inversion=request.inversion,
                                 scale_name=request.scale, ordered=request.ordered)
        value = task if request.answer is None else assess_task(task, request.answer)
        return AssistantResult("OK", "practice", "UNREVIEWED_EXERCISE", value)
    if isinstance(request, TimelineQuery):
        if request.action == "rhythm":
            value = analyze_rhythm(request.timeline, track=request.track)
        elif request.action == "melody":
            source = tuple(e for e in request.timeline.events if e.event_type == "NOTE"
                           and (request.track is None or request.track == e.track_id))
            scale = parse_scale(request.scale, request.notation) if request.scale else None
            value = analyze_melody(source, request.harmony, scale=scale, convention=request.notation)
        else:
            raise ValueError("Unknown timeline operation.")
        return AssistantResult("OK", request.action, "DETERMINISTIC", value)
    raise TypeError("Unsupported music request.")


def assist_text(text: str, *, notation: Notation = "INT") -> AssistantResult:
    """Recognize a small EN/DE grammar over notes, chords, intervals and MIDI input."""
    token = r"[^\s?,;]+"
    rules = (
        (rf"(?:what notes are in|welche töne hat)\s+({token})\??", "chord"),
        (rf"(?:inversions of|zeige die umkehrungen von)\s+({token})\??", "inversions"),
        (rf"(?:interval between|welches intervall liegt zwischen)\s+({token})\s+(?:and|und)\s+({token})\??", "interval"),
        (r"(?:recognize midi|erkenne midi)\s+(\d{1,3}(?:[ ,]+\d{1,3}){0,31})\??", "keyboard"),
    )
    if len(text) <= 256:
        for grammar, kind in rules:
            match = re.fullmatch(grammar, text.strip(), re.IGNORECASE)
            if match is None:
                continue
            try:
                if kind == "keyboard":
                    return assist(KeyboardQuery(tuple(map(int, re.split(r"[ ,]+", match[1]))), notation=notation))
                second = match[2] if kind == "interval" else None
                return assist(TheoryQuery(kind, match[1], second, notation=notation))
            except (MusicTheoryError, ValueError):
                return AssistantResult("INVALID_INPUT", kind, "DETERMINISTIC")
    return AssistantResult("UNSUPPORTED_REQUEST", "text", "DETERMINISTIC")
