"""Direct unit and invariant tests for src/steps/progression/harmony_analysis.py.

Tests mathematical invariants, existing verified notation/inversion contracts,
applied-dominant resolution boundaries, and edge cases without altering
musical semantics or introducing unreviewed music-theory claims.
"""
from __future__ import annotations

import unittest

from src.steps.progression.harmony_analysis import (
    format_harmonic_degree,
    has_dominant_quality,
    written_root_interval,
)
from src.steps.theory.chord import parse_chord
from src.steps.theory.pitch import parse_spelling


class TestHarmonyAnalysisInvariants(unittest.TestCase):
    def test_written_root_interval_preserves_diatonic_degree_and_enharmonic_spelling(self):
        c = parse_spelling("C", "INT")
        # F# and Gb share pitch class 6 but have distinct diatonic degrees (3 vs 4)
        self.assertEqual(written_root_interval(parse_spelling("F#", "INT"), c), (3, 6))
        self.assertEqual(written_root_interval(parse_spelling("Gb", "INT"), c), (4, 6))
        # Unison invariant
        self.assertEqual(written_root_interval(c, c), (0, 0))
        # Dominant fifth
        self.assertEqual(written_root_interval(parse_spelling("G", "INT"), c), (4, 7))
        # Flat seventh in C
        self.assertEqual(written_root_interval(parse_spelling("Bb", "INT"), c), (6, 10))
        # Leading tone in C
        self.assertEqual(written_root_interval(parse_spelling("B", "INT"), c), (6, 11))

    def test_has_dominant_quality_contract(self):
        for symbol in ("G", "G7", "G9", "G13", "E7b9"):
            with self.subTest(dominant=symbol):
                self.assertTrue(has_dominant_quality(parse_chord(symbol, "INT")))
        for symbol in ("Cmaj7", "Am7", "Bm7b5", "Bdim7", "Gsus4", "Caug", "Am"):
            with self.subTest(non_dominant=symbol):
                self.assertFalse(has_dominant_quality(parse_chord(symbol, "INT")))

    def test_diatonic_major_and_minor_triads_and_sevenths(self):
        c = parse_spelling("C", "INT")
        expected_major = [
            ("C", "I"), ("Dm", "ii"), ("Em", "iii"), ("F", "IV"),
            ("G", "V"), ("Am", "vi"), ("Bdim", "vii°"),
            ("Cmaj7", "Imaj7"), ("Dm7", "ii7"), ("Em7", "iii7"), ("Fmaj7", "IVmaj7"),
            ("G7", "V7"), ("Am7", "vi7"), ("Bm7b5", "viiø7"),
        ]
        for symbol, expected in expected_major:
            with self.subTest(major=symbol):
                self.assertEqual(
                    format_harmonic_degree(parse_chord(symbol, "INT"), c, False, "INT"),
                    expected,
                )

        a = parse_spelling("A", "INT")
        expected_minor = [
            ("Am", "i"), ("Bdim", "ii°"), ("C", "III"), ("Dm", "iv"),
            ("Em", "v"), ("F", "VI"), ("G", "VII"),
            ("G#dim", "vii°"), ("G#dim7", "vii°7"), ("G#m7b5", "viiø7"),
            ("Am(maj7)", "imaj7"), ("Am6", "i(add6)"), ("C6", "III(add6)"),
        ]
        for symbol, expected in expected_minor:
            with self.subTest(minor=symbol):
                self.assertEqual(
                    format_harmonic_degree(parse_chord(symbol, "INT"), a, True, "INT"),
                    expected,
                )

    def test_inversion_figures_and_non_chord_slash_bass_in_int_and_de(self):
        c = parse_spelling("C", "INT")
        # Triad inversions
        self.assertEqual(format_harmonic_degree(parse_chord("C/E", "INT"), c, False, "INT"), "I6")
        self.assertEqual(format_harmonic_degree(parse_chord("C/G", "INT"), c, False, "INT"), "I64")
        # Root bass repeats return bare numeral
        self.assertEqual(format_harmonic_degree(parse_chord("C/C", "INT"), c, False, "INT"), "I")
        # Seventh inversions with suffix parenthesization
        self.assertEqual(format_harmonic_degree(parse_chord("G7/B", "INT"), c, False, "INT"), "V7(65)")
        self.assertEqual(format_harmonic_degree(parse_chord("G7/D", "INT"), c, False, "INT"), "V7(43)")
        self.assertEqual(format_harmonic_degree(parse_chord("G7/F", "INT"), c, False, "INT"), "V7(42)")
        # Non-chord slash bass preserves notation convention (INT B vs DE H)
        self.assertEqual(format_harmonic_degree(parse_chord("C/B", "INT"), c, False, "INT"), "I/B")
        self.assertEqual(format_harmonic_degree(parse_chord("C/H", "DE"), c, False, "DE"), "I/H")

    def test_applied_dominant_inference_and_guard_conditions(self):
        c = parse_spelling("C", "INT")
        # Direct applied dominants resolving down a fifth to non-tonic chord
        self.assertEqual(
            format_harmonic_degree(parse_chord("A7", "INT"), c, False, "INT", parse_chord("Dm7", "INT")),
            "V7/ii",
        )
        self.assertEqual(
            format_harmonic_degree(parse_chord("D7", "INT"), c, False, "INT", parse_chord("G7", "INT")),
            "V7/V",
        )
        self.assertEqual(
            format_harmonic_degree(parse_chord("E7/G#", "INT"), c, False, "INT", parse_chord("Am", "INT")),
            "V7(65)/vi",
        )
        # Guard 1: Tonic target is NOT an applied dominant
        self.assertEqual(
            format_harmonic_degree(parse_chord("G7", "INT"), c, False, "INT", parse_chord("C", "INT")),
            "V7",
        )
        # Guard 2: Diatonic chord (e.g. G major -> C) is NOT an applied dominant; Em -> Am is non-dominant
        self.assertEqual(
            format_harmonic_degree(parse_chord("Em", "INT"), c, False, "INT", parse_chord("Am", "INT")),
            "iii",
        )
        # Guard 3: Non-chord slash bass blocks applied-dominant rewrite
        self.assertEqual(
            format_harmonic_degree(parse_chord("D7/F", "INT"), c, False, "INT", parse_chord("G7", "INT")),
            "II7/F",
        )
        # Guard 4: Following chord lacking perfect 5th (e.g. Bm7b5) blocks applied-dominant rewrite
        self.assertEqual(
            format_harmonic_degree(parse_chord("F#7", "INT"), c, False, "INT", parse_chord("Bm7b5", "INT")),
            "#IV7",
        )

    def test_dominant_seventh_and_ninth_disambiguation_on_major_seventh_degrees(self):
        c = parse_spelling("C", "INT")
        self.assertEqual(format_harmonic_degree(parse_chord("C7", "INT"), c, False, "INT"), "Idom7")
        self.assertEqual(format_harmonic_degree(parse_chord("F7", "INT"), c, False, "INT"), "IVdom7")
        self.assertEqual(format_harmonic_degree(parse_chord("F9", "INT"), c, False, "INT"), "IVdom9")

        a = parse_spelling("A", "INT")
        self.assertEqual(format_harmonic_degree(parse_chord("C7", "INT"), a, True, "INT"), "IIIdom7")
        self.assertEqual(format_harmonic_degree(parse_chord("F7", "INT"), a, True, "INT"), "VIdom7")


if __name__ == "__main__":
    unittest.main()
