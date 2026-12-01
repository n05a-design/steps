"""Tests for E06, E09, R01, R02, R06: templates, constrained solver, expression, and project analysis."""

import unittest

from src.steps.models.expression import apply_expression_profile, revert_expression_profile
from src.steps.models.project_analysis import analyze_musical_project
from src.steps.models.timeline import TimelineEvent
from src.steps.progression.composition import (
    instantiate_progression_template,
    list_progression_templates,
    solve_constrained_progression,
)


class CompositionExpressionProjectTests(unittest.TestCase):
    def test_progression_templates_instantiate_cleanly(self) -> None:
        tpls = list_progression_templates()
        self.assertGreaterEqual(len(tpls), 4)
        session = instantiate_progression_template("ii_V_I_major", key_root="F", convention="INT")
        self.assertEqual(tuple(session.chords), ("Gm7", "C7", "Fmaj7"))

    def test_solve_constrained_progression_reaches_target_with_constraints(self) -> None:
        sols = solve_constrained_progression("Dm7", "Cmaj7", key_root="C", steps=2, max_complexity=4)
        self.assertTrue(sols)
        for sol in sols:
            self.assertEqual(sol.steps[-1].symbol, "Cmaj7")

    def test_expression_profile_is_reversible(self) -> None:
        ev1 = TimelineEvent("e1", "mel", "NOTE", 0, 480, 60)
        ev2 = TimelineEvent("e2", "mel", "NOTE", 480, 480, 62)
        expressed = apply_expression_profile((ev1, ev2), "staccato")
        self.assertEqual(expressed[0].interpreted.duration_ticks, 240)
        self.assertEqual(expressed[0].velocity, 96)
        self.assertEqual(expressed[1].velocity, 72)
        reverted = revert_expression_profile(expressed)
        self.assertEqual(reverted, (ev1, ev2))

    def test_analyze_musical_project_summarizes_session(self) -> None:
        session = instantiate_progression_template("turnaround_I_vi_ii_V", key_root="C")
        report = analyze_musical_project(session)
        self.assertEqual(report.chord_count, 4)
        self.assertGreater(report.harmonic_density_per_bar, 0.0)
        self.assertTrue(report.tonal_analysis.candidates)
        self.assertIsNotNone(report.register_span)


if __name__ == "__main__":
    unittest.main()
