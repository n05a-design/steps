import unittest

from src.steps.progression.context import analyze_in_context, analyze_tonal_context
from src.steps.theory.chord import parse_chord
from src.steps.theory.pitch import parse_spelling
from src.steps.theory.scale import parse_scale


def chords(*symbols):
    return tuple(parse_chord(s, "INT") for s in symbols)


class AdvancedContextTests(unittest.TestCase):
    def test_axis_loop_keeps_relative_candidates(self):
        report = analyze_tonal_context(chords("C", "G", "Am", "F"), cyclic=True)
        self.assertEqual(report.status, "AMBIGUOUS")
        candidates = {(c.scale.root.step, c.scale.name) for c in report.candidates}
        self.assertTrue({("C", "ionian"), ("A", "aeolian")} <= candidates)
        self.assertFalse(any(cad.final for c in report.candidates for cad in c.cadences))

    def test_target_differs_from_written_root_degree(self):
        progression = chords("C", "E7", "Am", "Bdim7", "C")
        report = analyze_in_context(progression, parse_scale("C major"))
        self.assertEqual(report.events[1].degree, 3)
        self.assertEqual(report.events[1].roman_numeral, "V7/vi")
        self.assertIn("APPLIED_DOMINANT", report.events[1].functions)
        self.assertIn("LEADING_TONE", report.events[3].functions)

    def test_cadence_keeps_bass_and_melody_evidence(self):
        report = analyze_tonal_context(chords("Dm7", "G7/B", "Cmaj7"), melody_end=parse_spelling("C5"))
        candidate = next(c for c in report.candidates if c.scale.root.step == "C" and c.scale.name == "ionian")
        ending = candidate.cadences[-1]
        self.assertEqual((ending.kind, ending.start_index, ending.end_index), ("II_V_I", 0, 2))
        self.assertTrue(ending.melodic_tonic_supplied)
        self.assertFalse(ending.root_position_symbols)
        self.assertEqual(analyze_tonal_context(chords("C")).status, "INSUFFICIENT_CONTEXT")
        with self.assertRaises(ValueError):
            analyze_in_context(chords("C", "G"), parse_scale("C major"), durations=[480])
