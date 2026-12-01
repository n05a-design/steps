"""Executable synthetic workflows across project, keyboard, timeline, practice and CLI."""

from contextlib import redirect_stdout
from fractions import Fraction
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from app.main import main
from src.steps.keyboard.curriculum import PracticeProgress, assess_task, generate_exercise
from src.steps.keyboard.piano_voicing import optimize_piano_path
from src.steps.midi import SMFParser
from src.steps.models.drums import DrumPad, DrumPattern
from src.steps.models.melody_analysis import analyze_melody, compare_motifs, melodic_targets, transpose_melody
from src.steps.models.rhythm_analysis import analyze_drum_pattern, analyze_rhythm, retime_events
from src.steps.models.timeline import TimelineEvent
from src.steps.progression.composition import apply_continuation, apply_variation, chord_timeline, extend_progression, propose_variation
from src.steps.progression.session import ProgressionSession
from src.steps.theory.pitch import parse_spelling


class AdvancedWorkflowTests(unittest.TestCase):
    def test_project_continuation_undo_save_load_and_parse_export(self):
        origin = ProgressionSession(["Dm7"])
        origin.set_chord_event_timing(0, 240, 960)
        plan = next(p for p in extend_progression(origin, goal="authentic")
                    if tuple(step.symbol for step in p.steps) == ("G7", "Cmaj7"))
        apply_continuation(origin, plan)
        self.assertEqual(origin.get_chord_event_timing(1)[0], 1200)
        origin.undo()
        self.assertEqual(origin.chords, ["Dm7"])
        origin.redo()
        with TemporaryDirectory() as directory:
            root = Path(directory)
            saved = origin.save_to_file(root / "exercise.steps")
            session = ProgressionSession()
            session.load_from_file(saved)
            self.assertEqual(session.chords, ["Dm7", "G7", "Cmaj7"])
            harmony = chord_timeline(session)
            self.assertEqual(harmony.events[0].start_tick, 240)
            self.assertEqual(harmony.events[1].start_tick, 1200)
            self.assertIsNotNone(optimize_piano_path([e.payload for e in harmony.events]))
            melody = (TimelineEvent("guide", "voice", "NOTE", 216, 72, 65),)
            self.assertEqual(analyze_melody(melody, harmony.events).notes[0].covered_ticks, 48)
            self.assertEqual(analyze_rhythm(harmony).positions[0].beat_fraction.numerator, 1)
            self.assertEqual(retime_events(harmony.events, shift=240)[0].start_tick, 480)
            midi = session.export_midi_file(root / "cadence.mid")
            parsed = SMFParser.parse(midi.read_bytes())
            self.assertEqual(parsed.division, 480)
            self.assertEqual(sorted({n.start_tick for n in parsed.all_notes}), [240, 1200, 3120])

    def test_synthetic_drum_metrics_use_existing_rendering(self):
        pattern = DrumPattern("local", "Synthetic pulse")
        kick = pattern.add_track(DrumPad("kick", "Kick", 36))
        kick.set_step(0, velocity=108)
        kick.set_step(4, velocity=80, microtiming_offset=8)
        harmony = chord_timeline(ProgressionSession(["C"])).events
        metrics = analyze_drum_pattern(pattern, harmony=harmony)
        self.assertEqual(metrics[0].onset_ticks, (0, 488))
        self.assertEqual(metrics[0].velocities, (108, 80))
        self.assertEqual(metrics[0].nearest_grid_errors, (0, 8))
        self.assertEqual(metrics[0].coincident_harmony, ("chord-0",))

    def test_cli_synthetic_cases(self):
        cases = (
            ({"kind":"theory","action":"chord","value":"Cmaj7/E","played":[52,55,59,60]}, "chord", "OK"),
            ({"kind":"progression","action":"context","symbols":["C","G","Am","F"],"cyclic":True}, "context", "AMBIGUOUS"),
            ({"kind":"progression","action":"continue","symbols":["Dm7"],"goal":"authentic"}, "continue", "OK"),
            ({"kind":"progression","action":"piano","symbols":["Dm7","G7","Cmaj7"]}, "piano", "OK"),
            ({"kind":"voicing","left":[48,52,55],"right":[47,53,55]}, "voicing", "OK"),
            ({"kind":"keyboard","notes":[53,57,60,62]}, "keyboard", "AMBIGUOUS"),
            ({"kind":"practice","objective":"inversions","tonic":"C4","quality":"m7","inversion":1,"answer":"Cm7/Eb"}, "practice", "OK"),
            ({"kind":"timeline","action":"melody","timeline":{"events":[{"event_id":"a","track_id":"mel","event_type":"NOTE","start_tick":0,"duration_ticks":61,"payload":"E4"}]},
              "harmony":[{"event_id":"h","track_id":"ch","event_type":"CHORD","start_tick":60,"duration_ticks":120,"payload":"C"}]}, "melody", "OK"),
            ({"kind":"timeline","action":"rhythm","timeline":{"events":[{"event_id":"h","track_id":"ch","event_type":"CHORD","start_tick":60,"duration_ticks":120,"payload":"C"}]}}, "rhythm", "OK"),
            ({"kind":"knowledge","term":"PROG-003-VOICE-V-I"}, "knowledge", "GROUNDED"),
        )
        with TemporaryDirectory() as directory:
            path = Path(directory) / "request.json"
            for request, operation, expected in cases:
                with self.subTest(operation=operation):
                    path.write_text(json.dumps(request), encoding="utf-8")
                    with redirect_stdout(StringIO()) as stream:
                        exit_code = main(["--music-request", str(path)])
                    result = json.loads(stream.getvalue())
                    self.assertEqual(exit_code, 0, result)
                    self.assertEqual((result["operation"], result["status"]), (operation, expected))
                    self.assertTrue(result["result"])

    def test_adaptive_played_answer_advance(self):
        progress = PracticeProgress()
        for seed in (1, 2):
            objective = progress.next_objective()
            exercise = generate_exercise(objective.objective_id, parse_spelling("C4"), seed=seed)
            progress.record(assess_task(exercise, [60]))
        self.assertEqual(progress.next_objective().objective_id, "intervals")


    def test_explicit_variation_and_transposed_motif(self):
        session = ProgressionSession(["C", "G7"])
        variation = propose_variation(session, semitones=2, replacement=(1, "F"), time_scale=Fraction(1, 2))
        self.assertEqual(session.chords, ["C", "G7"])
        self.assertEqual((variation.symbols, variation.key_root), (("D", "G"), "D"))
        apply_variation(session, variation)
        self.assertEqual(session.get_chord_event_timing(1), (960, 960))
        with self.assertRaises(ValueError):
            apply_variation(session, variation)
        melody = (TimelineEvent("n0", "mel", "NOTE", 0, 120, 62),
                  TimelineEvent("n1", "mel", "NOTE", 120, 120, 66))
        shifted = retime_events(transpose_melody(melody, 7), shift=480)
        self.assertEqual(compare_motifs(melody, shifted), (True, True, True))
        self.assertEqual(melodic_targets(chord_timeline(session).events, 960, 66)[0], (67, ("chord-1",)))
        session.undo()
        self.assertEqual(session.chords, ["C", "G7"])
