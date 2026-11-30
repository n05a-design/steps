"""Tests for E14-E20, R05, R08-R10: assistant depths, provenance, edge cases, scenarios & perf."""

from time import perf_counter
import unittest

from app.music_cli import _decode
from src.steps.assistant import (
    KeyCompareQuery,
    PatternQuery,
    ProjectQuery,
    TheoryQuery,
    WorksheetQuery,
    assist,
)
from src.steps.keyboard.piano_voicing import PianoConstraints, optimize_piano_path
from src.steps.keyboard.recognition import recognize_chord
from src.steps.models.expression import apply_expression_profile, revert_expression_profile
from src.steps.models.project_analysis import analyze_musical_project
from src.steps.models.timeline import TimelineEvent
from src.steps.progression.composition import (
    apply_continuation,
    instantiate_progression_template,
    solve_constrained_progression,
)
from src.steps.theory.chord import parse_chord
from src.steps.theory.pitch import parse_spelling


class AssistantEdgeAndIntegrationTests(unittest.TestCase):
    def test_assistant_multi_depth_and_provenance_tags(self) -> None:
        compact = assist(TheoryQuery("chord", "Cmaj7"), depth="compact")
        detailed = assist(TheoryQuery("chord", "Cmaj7"), depth="detailed")
        self.assertEqual(compact.explanation_depth, "compact")
        self.assertEqual(compact.explanation_steps, ())
        self.assertEqual(detailed.explanation_depth, "detailed")
        self.assertTrue(detailed.explanation_steps)
        self.assertIn("mathematical", detailed.provenance_tags)

    def test_assistant_and_cli_decode_new_requests(self) -> None:
        kc_req = _decode({
            "kind": "key_compare",
            "symbols": ["C", "Am", "D7", "G"],
            "source_scale": "C major",
            "target_scale": "G major",
        })
        self.assertIsInstance(kc_req, KeyCompareQuery)
        self.assertEqual(assist(kc_req).result.transition_kind, "PIVOT_MODULATION_CANDIDATE")

        ws_req = _decode({"kind": "worksheet", "objectives": ["notes", "solfege_degree"], "tonic": "C4"})
        self.assertIsInstance(ws_req, WorksheetQuery)
        self.assertIn("# STEPS Practice Series", assist(ws_req).result["content"])

        pr_req = _decode({"kind": "project", "symbols": ["Dm7", "G7", "Cmaj7"]})
        self.assertIsInstance(pr_req, ProjectQuery)
        self.assertEqual(assist(pr_req).result.chord_count, 3)

        pat_req = _decode({"kind": "patterns", "symbols": ["Dm7", "G7", "Cmaj7", "Dm7", "G7"]})
        self.assertIsInstance(pat_req, PatternQuery)
        self.assertTrue(assist(pat_req).result.harmonic_patterns)

    def test_musical_edge_cases_r08(self) -> None:
        # Enharmonic double accidentals & extreme 88-key registers
        f_double_sharp = parse_spelling("F##4", "INT")
        b_double_flat = parse_spelling("Bbb4", "INT")
        self.assertEqual(int(f_double_sharp.pitch_class), 7)
        self.assertEqual(int(b_double_flat.pitch_class), 9)
        low_a0 = parse_spelling("A0", "INT")
        high_c8 = parse_spelling("C8", "INT")
        self.assertEqual(low_a0.midi_number, 21)
        self.assertEqual(high_c8.midi_number, 108)

        # Unsolvable voicing constraints return None cleanly
        impossible = PianoConstraints(low=60, high=65, left_span=2, right_span=2)
        self.assertIsNone(optimize_piano_path([parse_chord("Cmaj9", "INT")], impossible))

        # Ambiguous pitch set preserves multiple candidates
        rec = recognize_chord([48, 52, 55, 57])
        syms = {c.symbol(convention="INT") if callable(c.symbol) else str(c.symbol) for c in rec.candidates}
        self.assertTrue({"C6", "Am7/C"}.issubset(syms))

    def test_cross_component_end_to_end_scenario_and_perf(self) -> None:
        t0 = perf_counter()
        session = instantiate_progression_template("ii_V_I_major", key_root="C")
        sols = solve_constrained_progression("Cmaj7", "Cmaj7", key_root="C", steps=2)
        if sols:
            # Constrained solver starts from a single chord; append its steps directly
            session.append_chords(st.symbol for st in sols[0].steps)
            session.undo()
        report = analyze_musical_project(session)
        self.assertEqual(report.chord_count, 3)

        ev = TimelineEvent("n1", "mel", "NOTE", 0, 480, 60)
        exp = apply_expression_profile((ev,), "tenuto")
        self.assertEqual(revert_expression_profile(exp), (ev,))
        elapsed = perf_counter() - t0
        self.assertLess(elapsed, 2.0)


if __name__ == "__main__":
    unittest.main()
