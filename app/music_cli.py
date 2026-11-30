"""JSON boundary for the existing STEPS headless entry point."""

from dataclasses import asdict, is_dataclass
from fractions import Fraction
import json
from pathlib import Path

from src.steps.assistant import (
    KeyCompareQuery, KeyboardQuery, KnowledgeQuery, PatternQuery, PracticeQuery,
    ProgressionQuery, ProjectQuery, TheoryQuery, TimelineQuery, VoicingQuery,
    WorksheetQuery, assist, assist_text,
)
from src.steps.keyboard.piano_voicing import PianoConstraints
from src.steps.models.timeline import TimeSignature, Timeline, TimelineEvent
from src.steps.theory.pitch import parse_spelling


_MAX_BYTES = 512 * 1024


def _tuple_fields(values, *fields):
    for field in fields:
        if field in values and values[field] is not None:
            if not isinstance(values[field], list):
                raise ValueError(f"Expected a JSON array for {field}.")
            values[field] = tuple(values[field])


def _event(data, notation):
    event = TimelineEvent(**data)
    if event.event_type == "NOTE" and isinstance(event.payload, str):
        return TimelineEvent(event.event_id, event.track_id, event.event_type, event.start_tick,
                             event.duration_ticks, parse_spelling(event.payload, notation), event.source_id)
    return event


def _decode(payload):
    if not isinstance(payload, dict):
        raise ValueError("Music request must be an object.")
    values = dict(payload)
    kind = values.pop("kind")
    if kind == "theory":
        _tuple_fields(values, "played")
        return TheoryQuery(**values)
    if kind == "keyboard":
        _tuple_fields(values, "notes")
        return KeyboardQuery(**values)
    if kind == "progression":
        _tuple_fields(values, "symbols", "timings")
        if "piano" in values:
            values["piano"] = PianoConstraints(**values["piano"])
        if "timings" in values:
            values["timings"] = tuple(tuple(timing) for timing in values["timings"])
        return ProgressionQuery(**values)
    if kind == "voicing":
        _tuple_fields(values, "left", "right")
        return VoicingQuery(**values)
    if kind == "practice":
        if isinstance(values.get("answer"), list):
            _tuple_fields(values, "answer")
        return PracticeQuery(**values)
    if kind == "timeline":
        notation = values.get("notation", "INT")
        settings = dict(values.pop("timeline"))
        events = [_event(event, notation) for event in settings.pop("events", [])]
        if "time_signature" in settings:
            settings["time_signature"] = TimeSignature(**settings["time_signature"])
        if "harmony" in values:
            values["harmony"] = tuple(_event(event, notation) for event in values["harmony"])
        return TimelineQuery(timeline=Timeline(events=events, **settings), **values)
    if kind == "knowledge":
        return KnowledgeQuery(**values)
    if kind == "key_compare":
        _tuple_fields(values, "symbols")
        return KeyCompareQuery(**values)
    if kind == "project":
        _tuple_fields(values, "symbols")
        return ProjectQuery(**values)
    if kind == "worksheet":
        _tuple_fields(values, "objectives")
        return WorksheetQuery(**values)
    if kind == "patterns":
        _tuple_fields(values, "symbols")
        return PatternQuery(**values)
    raise ValueError("Unsupported request kind.")


def _json_default(value):
    if is_dataclass(value):
        return asdict(value)
    if isinstance(value, Fraction):
        return {"numerator": value.numerator, "denominator": value.denominator}
    raise TypeError(f"Unsupported result value: {type(value).__name__}")


def run_music_request(i18n, *, path=None, phrase=None, notation="INT") -> int:
    from src.steps.theory.exceptions import MusicTheoryError
    try:
        if phrase is not None:
            result = assist_text(phrase, notation=notation)
        else:
            with Path(path).open("rb") as fh:
                raw = fh.read(_MAX_BYTES + 1)
            if len(raw) > _MAX_BYTES:
                raise ValueError("Request file exceeds maximum size.")
            payload = json.loads(raw.decode("utf-8-sig"))
            depth = payload.pop("depth", "standard") if isinstance(payload, dict) else "standard"
            result = assist(_decode(payload), depth=depth)
    except (OSError, ValueError, TypeError, AttributeError, KeyError, MusicTheoryError) as exc:
        # Do not include arbitrary input text or local file paths in the public error response.
        print(json.dumps({"status": "INVALID_INPUT", "message": i18n.translate("cli.music.invalid"),
                          "error_type": type(exc).__name__}))
        return 2
    report = asdict(result)
    report["message"] = i18n.translate("cli.music.result" if result.result is not None else "cli.music.no_result")
    print(json.dumps(report, default=_json_default))
    return 2 if result.status in {"INVALID_INPUT", "UNSUPPORTED_REQUEST"} else 0
