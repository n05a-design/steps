"""Canonical key-picker data (E11-B1)."""

import unittest

from src.steps.theory.exceptions import MusicTheoryError
from src.steps.theory.keys import TONIC_OPTIONS_DE, TONIC_OPTIONS_INT, KeySelection, tonic_options


class KeySelectionTest(unittest.TestCase):
    def test_both_conventions_offer_twelve_distinct_pitch_classes(self):
        from src.steps.theory.pitch import parse_spelling
        for convention, options in (("INT", TONIC_OPTIONS_INT), ("DE", TONIC_OPTIONS_DE)):
            with self.subTest(convention=convention):
                classes = {int(parse_spelling(name, convention=convention).pitch_class) for name in options}
                self.assertEqual(len(options), 12)
                self.assertEqual(classes, set(range(12)))

    def test_german_b_and_h_are_explicit(self):
        self.assertIn("H", TONIC_OPTIONS_DE)
        self.assertIn("B", TONIC_OPTIONS_DE)
        self.assertNotIn("H", TONIC_OPTIONS_INT)

    def test_current_enharmonic_spelling_is_preserved(self):
        self.assertEqual(tonic_options("INT", "Gb")[-1], "Gb")
        self.assertEqual(tonic_options("INT", "Eb"), TONIC_OPTIONS_INT)
        with self.assertRaises((MusicTheoryError, ValueError)):
            tonic_options("INT", "X#")

    def test_selection_compares_with_project_key(self):
        self.assertFalse(KeySelection("C", False).differs_from("C", False))
        self.assertTrue(KeySelection("C", True).differs_from("C", False))
        self.assertTrue(KeySelection("G", False).differs_from("C", False))


if __name__ == "__main__":
    unittest.main()
