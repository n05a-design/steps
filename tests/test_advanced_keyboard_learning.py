import unittest

from src.steps.keyboard.curriculum import PracticeProgress, assess_task, generate_exercise
from src.steps.keyboard.inspection import inspect_keyboard
from src.steps.keyboard.practice import Verdict
from src.steps.keyboard.workbench import KeyboardWorkbench
from src.steps.progression.session import ProgressionSession
from src.steps.theory.exceptions import PitchRangeError
from src.steps.theory.pitch import parse_spelling


class KeyboardLearningTests(unittest.TestCase):
    def test_keyboard_preserves_exact_and_explains_extra_tone(self):
        report = inspect_keyboard((48, 52, 55, 61), include_extra_tone_readings=True)
        self.assertTrue(any(r.candidate.symbol() == "C" and r.extra_notes == (61,)
                            for r in report.extra_tone_readings))
        tritone = inspect_keyboard((60, 66)).intervals_from_bass[0]
        self.assertEqual(tritone.semitones, 6)
        self.assertTrue({"A4", "d5"} <= set(tritone.possible_written_names))
        with self.assertRaises(PitchRangeError):
            inspect_keyboard((128,))

    def test_learning_path_advances_and_reports_wrong_bass(self):
        progress = PracticeProgress()
        for seed in (4, 5):
            task = generate_exercise("notes", parse_spelling("B3", "DE"), seed=seed, notation="DE")
            progress.record(assess_task(task, (58,)))
        self.assertEqual(progress.next_objective().objective_id, "intervals")
        task = generate_exercise("inversions", parse_spelling("C4"), quality="m7", inversion=1)
        wrong = assess_task(task, "Cm7")
        self.assertEqual(wrong.feedback.verdict, Verdict.PARTIAL)
        self.assertFalse(wrong.feedback.bass_correct)
        self.assertTrue(assess_task(task, "Cm7/Eb").feedback.is_correct)

    def test_new_task_consumed_by_existing_workbench_and_reset(self):
        workbench = KeyboardWorkbench(lambda: ProgressionSession(["C"]))
        task = generate_exercise("notes", parse_spelling("C4"))
        workbench.input.press(72)
        workbench.start_generated_exercise(task)
        self.assertEqual(workbench.input.active_notes, ())
        workbench.input.press(60)
        self.assertTrue(workbench.check_practice().is_correct)
        self.assertEqual(workbench.inspect_input().recognition.notes, (60,))


    def test_ordered_scale_rhythm_and_application(self):
        scale = generate_exercise("scales", parse_spelling("C4"), ordered=True)
        reversed_scale = (71, 69, 67, 65, 64, 62, 60)
        self.assertFalse(assess_task(scale, reversed_scale).feedback.order_correct)
        self.assertTrue(assess_task(scale, reversed_scale[::-1]).feedback.is_correct)
        rhythm = generate_exercise("rhythm", parse_spelling("C4"), seed=5)
        # Random(5) chooses the third meter, 6/8. At 480 PPQ the compound beats are 720 ticks apart.
        self.assertTrue(assess_task(rhythm, (0, 720)).feedback.is_correct)
        self.assertEqual(assess_task(rhythm, (0, 480)).feedback.missing_onsets, (720,))
        task = generate_exercise("application", parse_spelling("A3"), scale_name="aeolian")
        self.assertTrue(assess_task(task, "Am").feedback.is_correct)
