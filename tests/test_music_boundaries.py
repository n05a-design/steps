import unittest

from src.steps.keyboard.practice import EvaluationPolicy, Exercise, Verdict, evaluate
from src.steps.progression.engine import resolve_roman_degree
from src.steps.progression.harmony_analysis import format_harmonic_degree
from src.steps.theory.chord import CHORD_TEMPLATES, parse_chord
from src.steps.theory.voice_leading import evaluate_voice_leading_transition


class MusicBoundary(unittest.TestCase):
    def test_templates(self):
        for quality, template in CHORD_TEMPLATES.items():
            with self.assertRaises(TypeError):
                template["aliases"][0] = "broken"
            with self.assertRaises(TypeError):
                CHORD_TEMPLATES[quality] = {}

    def test_minor(self):
        for quality in ("dim", "dim7", "m7b5"):
            for name in ("G", "G#"):
                chord = parse_chord(name + quality, "INT")
                key = parse_chord("Am", "INT").root
                label = format_harmonic_degree(chord, key, True, "INT")
                self.assertEqual(resolve_roman_degree(label, key, True, convention="INT",
                                 minor_accidentals="natural_minor").symbol, chord.symbol)

    def test_crossings(self):
        result = evaluate_voice_leading_transition([48, 52, 55, 60], [48, 60, 55, 52])
        self.assertEqual({v.voice_indices for v in result.violations if v.rule_name == "VOICE_CROSSING"},
                         {(1, 2), (1, 3), (2, 3)})

    def test_order(self):
        for root in range(12):
            pcs = tuple((root + i) % 12 for i in (0, 2, 4, 5, 7, 9, 11, 12))
            exercise = Exercise("scale", "notes", "key", "prompt", 1,
                                EvaluationPolicy.ORDERED_PITCH_CLASSES, expected_pitch_classes=pcs)
            self.assertEqual(evaluate(exercise, exercise.reference_notes).verdict, Verdict.CORRECT)
