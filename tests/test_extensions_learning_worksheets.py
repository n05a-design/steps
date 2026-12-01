"""Tests for E07, E08, E12, E13, R04, R07: solfege, worksheets, series, analytics & theory drills."""

import json
import unittest

from src.steps.keyboard.curriculum import (
    EXTENDED_THEORY_EXERCISE_KINDS,
    PracticeProgress,
    analyze_practice_history,
    assess_task,
    export_offline_worksheet,
    generate_exercise,
    generate_exercise_series,
    generate_extended_theory_exercise,
)
from src.steps.theory.pitch import parse_spelling


class LearningWorksheetsAnalyticsTests(unittest.TestCase):
    def test_solfege_degree_objective_evaluates_scale_degree(self) -> None:
        c4 = parse_spelling("C4", "INT")
        task = generate_exercise("solfege_degree", c4, seed=2)
        self.assertEqual(task.objective.objective_id, "solfege_degree")
        attempt = assess_task(task, task.exercise.expected_pitches)
        self.assertEqual(attempt.feedback.verdict.value, "CORRECT")

    def test_exercise_series_and_offline_worksheet_export(self) -> None:
        c4 = parse_spelling("C4", "INT")
        series = generate_exercise_series(("notes", "intervals", "solfege_degree", "triads"), c4, seed=5)
        self.assertEqual(len(series.tasks), 4)
        md = export_offline_worksheet(series, fmt="markdown", include_answer_key=True)
        self.assertIn("# STEPS Practice Series", md)
        self.assertIn("Answer key:", md)
        js = json.loads(export_offline_worksheet(series, fmt="json", include_answer_key=False))
        self.assertEqual(len(js["items"]), 4)
        self.assertNotIn("expected_pitches", js["items"][0])

    def test_practice_analytics_clusters_errors_and_recommends_retries(self) -> None:
        c4 = parse_spelling("C4", "INT")
        progress = PracticeProgress()
        t_triad = generate_exercise("triads", c4, seed=1)
        t_notes = generate_exercise("notes", c4, seed=1)
        progress.record(assess_task(t_triad, (60, 61, 62)))  # wrong
        progress.record(assess_task(t_triad, (60, 61, 63)))  # wrong
        progress.record(assess_task(t_notes, t_notes.exercise.expected_pitches))  # correct
        analytics = analyze_practice_history(progress)
        self.assertEqual(analytics.total_attempts, 3)
        self.assertEqual(analytics.correct_count, 1)
        self.assertEqual(analytics.recommended_retry_objectives[0], "triads")

    def test_extended_theory_exercises_cover_all_six_kinds(self) -> None:
        c4 = parse_spelling("C4", "INT")
        for kind in EXTENDED_THEORY_EXERCISE_KINDS:
            item = generate_extended_theory_exercise(kind, c4)
            self.assertEqual(item.kind, kind)
            self.assertTrue(item.expected_answer)


if __name__ == "__main__":
    unittest.main()
