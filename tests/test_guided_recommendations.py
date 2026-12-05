"""Pitch-class categories for guided next-chord recommendations (E11-B3)."""

import unittest

from src.steps.progression.guidance import CATEGORIES, categorize, guided_recommendations
from src.steps.progression.session import ChordRecommendation, ProgressionSession


def rec(symbol, relation="ROOT_MOTION"):
    return ChordRecommendation(symbol, relation, "", "Root Motion", reason_key="whole_step", source_symbol="C")


class CategorizeTest(unittest.TestCase):
    def test_major_key_categories(self):
        cases = {"Dm": "diatonic", "G7": "diatonic", "Bdim": "diatonic", "A7": "dominant",
                 "D7": "dominant", "Bb": "borrowed", "Fm": "borrowed", "Ab": "borrowed",
                 "Db7": "chromatic", "F#dim": "chromatic", "D": "dominant", "E": "dominant", "Eb": "borrowed", "Db": "chromatic"}
        for symbol, expected in cases.items():
            with self.subTest(symbol=symbol):
                self.assertEqual(categorize(symbol, "C", False, "INT"), expected)

    def test_minor_key_dominant_is_not_mislabelled_as_borrowed(self):
        self.assertEqual(categorize("E7", "A", True, "INT"), "dominant")
        self.assertEqual(categorize("G", "A", True, "INT"), "diatonic")
        self.assertEqual(categorize("D", "A", True, "INT"), "borrowed")
        self.assertEqual(categorize("E", "A", True, "INT"), "dominant")

    def test_enharmonic_spellings_share_a_category(self):
        self.assertEqual(categorize("C#7", "F#", False, "INT"), categorize("Db7", "Gb", False, "INT"))

    def test_german_convention(self):
        self.assertEqual(categorize("H7", "E", False, "DE"), "diatonic")
        self.assertEqual(categorize("B", "F", False, "DE"), "diatonic")
        self.assertEqual(categorize("Fis7", "C", False, "DE"), "dominant")


class GuidedRecommendationsTest(unittest.TestCase):
    def test_deduplicates_keeps_order_and_limits(self):
        result = guided_recommendations([rec("Dm"), rec("A7"), rec("Dm"), rec("Bb"), rec("Em")], "C", False, "INT")
        self.assertEqual([item.symbol for item in result], ["Dm", "A7", "Bb"])
        self.assertEqual([item.category for item in result], ["diatonic", "dominant", "borrowed"])

    def test_unparseable_candidates_are_left_out(self):
        result = guided_recommendations([rec("not-a-chord"), rec("F")], "C", False, "INT")
        self.assertEqual([item.symbol for item in result], ["F"])

    def test_rejects_non_positive_limit(self):
        with self.assertRaises(ValueError):
            guided_recommendations([], "C", False, "INT", limit=0)

    def test_every_session_recommendation_gets_a_known_category(self):
        for tonic, minor in (("C", False), ("A", True), ("Eb", False), ("F#", True)):
            session = ProgressionSession()
            session.set_context(tonic, minor, 100.0)
            for index in range(len(session.chords)):
                with self.subTest(tonic=tonic, minor=minor, index=index):
                    items = guided_recommendations(session.explore_next_chords(index), tonic, minor, "INT")
                    self.assertTrue(items)
                    self.assertTrue(all(item.category in CATEGORIES for item in items))


if __name__ == "__main__":
    unittest.main()
