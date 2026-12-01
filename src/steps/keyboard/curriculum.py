"""Seeded learning tasks using the existing Exercise evaluator and piano workbench."""

from dataclasses import dataclass, field
from random import Random
from typing import Iterable

from ..theory.chord import parse_chord
from ..theory.interval import DiatonicInterval, transpose_spelling
from ..theory.pitch import NoteSpelling
from ..theory.scale import construct_scale
from .chord_tones import render_chord_symbol
from .practice import EvaluationPolicy, Exercise, PracticeFeedback, Verdict, evaluate


@dataclass(frozen=True)
class LearningObjective:
    objective_id: str
    stage: int
    prerequisites: tuple[str, ...]
    evidence: str


OBJECTIVES = (
    LearningObjective("notes", 1, (), "EXACT_KEY"),
    LearningObjective("intervals", 2, ("notes",), "WRITTEN_INTERVAL"),
    LearningObjective("scales", 3, ("intervals",), "SCALE_PITCH_CLASSES"),
    LearningObjective("solfege_degree", 3, ("scales",), "SOLFEGE_SCALE_DEGREE"),
    LearningObjective("triads", 4, ("intervals",), "TRIAD_PITCH_CLASSES"),
    LearningObjective("sevenths", 5, ("triads",), "SEVENTH_PITCH_CLASSES"),
    LearningObjective("inversions", 6, ("sevenths",), "CHORD_AND_BASS"),
    LearningObjective("voice_leading", 7, ("inversions",), "GUIDE_TONE_RESOLUTION"),
    LearningObjective("extensions", 8, ("sevenths",), "EXTENSION_PITCH_CLASSES"),
    LearningObjective("rhythm", 9, ("intervals",), "ONSET_TICKS"),
    LearningObjective("application", 10, ("voice_leading", "rhythm"), "TONIC_AFTER_DOMINANT"),
)
_BY_ID = {objective.objective_id: objective for objective in OBJECTIVES}


@dataclass(frozen=True)
class PracticeTask:
    objective: LearningObjective
    exercise: Exercise
    prompt_parameters: tuple[tuple[str, str], ...]
    seed: int
    notation: str


@dataclass(frozen=True)
class PracticeAttempt:
    task: PracticeTask
    feedback: PracticeFeedback
    written_answer_matches: bool | None = None


def generate_exercise(
    objective_id: str, tonic: NoteSpelling, *, notation: str = "INT", seed: int = 0,
    scale_name: str = "ionian", quality: str | None = None, inversion: int | None = None,
    ordered: bool = False,
) -> PracticeTask:
    """Build a local, unreviewed keyboard task from the core pitch, scale and chord contracts."""
    objective = _BY_ID.get(objective_id)
    if objective is None or notation not in ("INT", "DE") or type(seed) is not int:
        raise ValueError("Unknown practice objective, notation or seed.")
    rng = Random(seed)
    policy = EvaluationPolicy.EXACT_PITCHES
    pitches = ()
    onsets = ()
    pcs = ()
    bass = None
    symbol = None
    root = tonic.render(notation)
    parameters = {"note": root}
    if objective_id == "notes":
        pitches = (tonic.midi_number,)
    elif objective_id == "intervals":
        interval = rng.choice((DiatonicInterval(2, "M"), DiatonicInterval(3, "m"),
                               DiatonicInterval(4, "P"), DiatonicInterval(5, "P"), DiatonicInterval(8, "P")))
        pitches = (transpose_spelling(tonic, interval).midi_number,)
        parameters["interval"] = f"{interval.quality}{interval.number}"
    elif objective_id == "scales":
        scale = construct_scale(tonic, scale_name)
        pcs = tuple(map(int, scale.pitch_classes))
        policy = EvaluationPolicy.ORDERED_PITCH_CLASSES if ordered else EvaluationPolicy.PITCH_CLASSES
        parameters["scale"] = scale.name
    elif objective_id == "solfege_degree":
        solfege_syllables = ("do", "re", "mi", "fa", "sol", "la", "ti")
        scale = construct_scale(tonic, scale_name)
        degree_idx = rng.randrange(0, 7)
        target_note = tonic.transpose_diatonic(degree_idx, scale.intervals[degree_idx])
        pitches = (target_note.midi_number,)
        parameters.update(scale=scale.name, degree=str(degree_idx + 1), solfege=solfege_syllables[degree_idx])
    elif objective_id == "voice_leading":
        # Exact written leading-tone exercise: degree seven to tonic in a fixed register.
        target = tonic.transpose_diatonic(7, 12)
        leading = target.transpose_diatonic(-1, -1)
        pitches = (target.midi_number,)
        parameters.update(note=leading.render(notation))
    elif objective_id == "rhythm":
        from ..models.timeline import DEFAULT_PPQ, TimeSignature
        meter = rng.choice((TimeSignature(3, 4), TimeSignature(4, 4), TimeSignature(6, 8)))
        pulse = meter.ticks_per_beat(DEFAULT_PPQ) * (3 if meter.denominator == 8 else 1)
        onsets = tuple(range(0, meter.ticks_per_bar(DEFAULT_PPQ), pulse))
        policy = EvaluationPolicy.ONSET_TICKS
        parameters.update(meter=f"{meter.numerator}/{meter.denominator}", ppq=str(DEFAULT_PPQ))
    elif objective_id == "application":
        from ..theory.chord import ChordDefinition
        chosen_scale = construct_scale(tonic, scale_name)
        chord = chosen_scale.get_diatonic_triad(1)
        dominant = ChordDefinition(tonic.transpose_diatonic(4, 7), "7")
        symbol = render_chord_symbol(chord, notation)
        pcs = tuple(sorted(chord.pitch_class_set))
        policy = EvaluationPolicy.PITCH_CLASSES
        parameters.update(dominant=render_chord_symbol(dominant, notation))
    else:
        options = {
            "triads": ("", "m", "dim", "aug", "sus2", "sus4"),
            "sevenths": ("maj7", "m7", "7", "m7b5", "dim7"),
            "inversions": ("", "m", "maj7", "m7", "7"),
            "extensions": ("maj9", "m9", "9", "13"),
        }[objective_id]
        selected = rng.choice(options) if quality is None else quality
        from ..theory.chord import ChordDefinition
        chord = ChordDefinition(tonic, selected)
        if chord.quality not in options:
            raise ValueError("The selected chord quality does not belong to this objective.")
        symbol = render_chord_symbol(chord, notation)
        pcs = tuple(sorted(chord.pitch_class_set))
        policy = EvaluationPolicy.PITCH_CLASSES
        parameters["chord"] = symbol
        if objective_id == "inversions":
            count = len(chord.theoretical_intervals)
            chosen = rng.randrange(1, count) if inversion is None else inversion
            if type(chosen) is not int or not 1 <= chosen < count:
                raise ValueError("Inversion is outside the chord's member range.")
            bass = (int(tonic.pitch_class) + chord.theoretical_intervals[chosen]) % 12
            parameters["inversion"] = str(chosen)
            policy = EvaluationPolicy.PITCH_CLASSES_WITH_BASS
    difficulty = min(5, (objective.stage + 1) // 2)
    exercise = Exercise(f"GEN-{objective_id}-{root}-{seed}-{parameters}", objective_id,
                        f"practice.generated.{objective_id}", f"practice.generated.{objective_id}", difficulty,
                        policy, pitches, pcs, bass, symbol, expected_onsets=onsets)
    return PracticeTask(objective, exercise, tuple(parameters.items()), seed, notation)


def assess_task(task: PracticeTask, answer: Iterable[int] | str) -> PracticeAttempt:
    if not isinstance(answer, str):
        return PracticeAttempt(task, evaluate(task.exercise, answer))
    if task.exercise.chord_symbol is None:
        raise ValueError("This task expects numeric input.")
    parsed = parse_chord(answer, task.notation)
    written = parse_chord(task.exercise.chord_symbol, task.notation)
    bass_pc = int((parsed.bass or parsed.root).pitch_class)
    midi = (48 + bass_pc, *(60 + pc for pc in sorted(parsed.pitch_class_set) if pc != bass_pc))
    spelling_matches = ((parsed.root.step, parsed.root.alteration, parsed.quality)
                        == (written.root.step, written.root.alteration, written.quality))
    return PracticeAttempt(task, evaluate(task.exercise, midi), spelling_matches)


@dataclass
class PracticeProgress:
    """Session-local evidence and next-task selection, independent of project storage."""
    history: list[PracticeAttempt] = field(default_factory=list)

    def record(self, attempt: PracticeAttempt) -> None:
        if attempt.feedback.exercise_id != attempt.task.exercise.exercise_id:
            raise ValueError("Feedback belongs to another exercise.")
        self.history.append(attempt)
        del self.history[:-256]

    def next_objective(self) -> LearningObjective:
        outcomes = {}
        for attempt in self.history:
            outcomes.setdefault(attempt.task.objective.objective_id, []).append(
                attempt.feedback.verdict is Verdict.CORRECT and attempt.written_answer_matches is not False)
        passed = {name for name, results in outcomes.items() if all(results[-2:]) and len(results) >= 2}
        eligible = [objective for objective in OBJECTIVES if set(objective.prerequisites) <= passed]
        stalled = [o for o in eligible if outcomes.get(o.objective_id, [])[-2:] == [False, False]]
        if stalled:
            return _BY_ID[stalled[0].prerequisites[-1]] if stalled[0].prerequisites else stalled[0]
        return next((o for o in eligible if o.objective_id not in passed), eligible[-1])


@dataclass(frozen=True)
class ExerciseSeries:
    series_id: str
    title: str
    notation: str
    tasks: tuple[PracticeTask, ...]


def generate_exercise_series(
    objective_ids: Iterable[str],
    tonic: NoteSpelling,
    *,
    notation: str = "INT",
    seed: int = 0,
    title: str = "STEPS Practice Series",
) -> ExerciseSeries:
    """Build a reproducible chained sequence of practice tasks (E13)."""
    ids = tuple(objective_ids)
    if not ids or len(ids) > 24:
        raise ValueError("Exercise series requires 1..24 objectives.")
    tasks = tuple(
        generate_exercise(obj_id, tonic, notation=notation, seed=seed + idx)
        for idx, obj_id in enumerate(ids)
    )
    return ExerciseSeries(series_id=f"SERIES-{tonic.render(notation)}-{seed}", title=title, notation=notation, tasks=tasks)


def export_offline_worksheet(
    series: ExerciseSeries,
    *,
    fmt: str = "markdown",
    include_answer_key: bool = False,
) -> str:
    """Export an offline deterministic music theory worksheet in Markdown or JSON (E12)."""
    if fmt not in ("markdown", "json"):
        raise ValueError("Worksheet format must be 'markdown' or 'json'.")
    if fmt == "json":
        import json
        rows = []
        for idx, task in enumerate(series.tasks, start=1):
            row = {
                "item": idx,
                "objective": task.objective.objective_id,
                "difficulty": task.exercise.difficulty,
                "notation": task.notation,
                "parameters": dict(task.prompt_parameters),
                "policy": task.exercise.policy.value,
            }
            if include_answer_key:
                row["expected_pitches"] = list(task.exercise.expected_pitches)
                row["expected_pitch_classes"] = list(task.exercise.expected_pitch_classes)
                row["expected_bass_pitch_class"] = task.exercise.expected_bass_pitch_class
                row["expected_onsets"] = list(task.exercise.expected_onsets)
            rows.append(row)
        return json.dumps({"series_id": series.series_id, "title": series.title, "items": rows}, indent=2)

    lines = [f"# {series.title} (`{series.series_id}`)", "", f"- Notation: `{series.notation}`", f"- Items: {len(series.tasks)}", ""]
    for idx, task in enumerate(series.tasks, start=1):
        params = ", ".join(f"{k}={v}" for k, v in task.prompt_parameters)
        lines.append(f"{idx}. **{task.objective.objective_id}** (difficulty {task.exercise.difficulty}): {params}")
        if include_answer_key:
            lines.append(
                f"   - Answer key: pitches={task.exercise.expected_pitches}, "
                f"pcs={task.exercise.expected_pitch_classes}, bass_pc={task.exercise.expected_bass_pitch_class}, "
                f"onsets={task.exercise.expected_onsets}"
            )
    return "\n".join(lines) + "\n"


@dataclass(frozen=True)
class PracticeAnalyticsSummary:
    total_attempts: int
    correct_count: int
    partial_count: int
    wrong_count: int
    error_by_objective: tuple[tuple[str, int], ...]
    recommended_retry_objectives: tuple[str, ...]


def analyze_practice_history(progress: PracticeProgress) -> PracticeAnalyticsSummary:
    """Cluster errors and suggest explainable error-oriented retry objectives (E08, R04)."""
    from collections import Counter
    correct = sum(1 for a in progress.history if a.feedback.verdict is Verdict.CORRECT and a.written_answer_matches is not False)
    partial = sum(1 for a in progress.history if a.feedback.verdict is Verdict.PARTIAL)
    wrong = len(progress.history) - correct - partial
    err_counts: Counter[str] = Counter()
    for a in progress.history:
        if a.feedback.verdict is not Verdict.CORRECT or a.written_answer_matches is False:
            err_counts[a.task.objective.objective_id] += 1
    ranked_errors = tuple(sorted(err_counts.items(), key=lambda kv: (-kv[1], kv[0])))
    retries = tuple(obj for obj, _ in ranked_errors[:3])
    return PracticeAnalyticsSummary(
        total_attempts=len(progress.history),
        correct_count=correct,
        partial_count=partial,
        wrong_count=wrong,
        error_by_objective=ranked_errors,
        recommended_retry_objectives=retries,
    )


@dataclass(frozen=True)
class TheoryExerciseItem:
    kind: str
    notation: str
    prompt_data: dict[str, object]
    expected_answer: dict[str, object]


EXTENDED_THEORY_EXERCISE_KINDS = (
    "repair_chord_symbol",
    "complete_chord_tones",
    "distinguish_ambiguous_chord",
    "compare_roman_numerals",
    "bass_vs_root",
    "evaluate_voice_leading",
)


def generate_extended_theory_exercise(
    kind: str,
    tonic: NoteSpelling,
    *,
    notation: str = "INT",
    seed: int = 0,
) -> TheoryExerciseItem:
    """Generate deterministic extended theory exercises (R07)."""
    if kind not in EXTENDED_THEORY_EXERCISE_KINDS or notation not in ("INT", "DE"):
        raise ValueError(f"Unsupported extended theory exercise kind or notation: {kind!r}, {notation!r}")
    root = tonic.render(notation).rstrip("0123456789-")
    if kind == "repair_chord_symbol":
        return TheoryExerciseItem(
            kind=kind,
            notation=notation,
            prompt_data={"faulty_symbol": f"{root}maj7b3", "midi_notes": [48, 52, 55, 59]},
            expected_answer={"repaired_symbol": "Cmaj7" if notation == "INT" else f"{root}maj7"},
        )
    if kind == "complete_chord_tones":
        ch = parse_chord(f"{root}m7", notation)
        pcs = sorted(ch.pitch_class_set)
        return TheoryExerciseItem(
            kind=kind,
            notation=notation,
            prompt_data={"chord": ch.symbol, "given_pitch_classes": pcs[:-1]},
            expected_answer={"missing_pitch_class": pcs[-1], "all_pitch_classes": pcs},
        )
    if kind == "distinguish_ambiguous_chord":
        return TheoryExerciseItem(
            kind=kind,
            notation=notation,
            prompt_data={"midi_notes": [48, 52, 55, 57]},
            expected_answer={"candidates": ["C6", "Am7/C"], "actual_bass_midi": 48},
        )
    if kind == "compare_roman_numerals":
        return TheoryExerciseItem(
            kind=kind,
            notation=notation,
            prompt_data={"chord": "Am", "contexts": ["C major", "G major"]},
            expected_answer={"C major": "vi", "G major": "ii"},
        )
    if kind == "bass_vs_root":
        ch = parse_chord(f"{root}maj7", notation)
        third_pc = (int(ch.root.pitch_class) + 4) % 12
        return TheoryExerciseItem(
            kind=kind,
            notation=notation,
            prompt_data={"chord_root_pc": int(ch.root.pitch_class), "actual_bass_pc": third_pc},
            expected_answer={"bass_is_root": False, "inversion": "first_inversion"},
        )
    return TheoryExerciseItem(
        kind="evaluate_voice_leading",
        notation=notation,
        prompt_data={"from_voicing": [48, 52, 55, 59], "to_voicing_a": [47, 52, 55, 60], "to_voicing_b": [60, 64, 67, 71]},
        expected_answer={"smoother_voicing": "to_voicing_a", "total_motion_a": 2, "total_motion_b": 48},
    )
