"""Tests for E01-E04: tonal pivot/key comparison, bassline, top-voice & extended voicing catalog."""

import unittest

from src.steps.keyboard.piano_voicing import (
    PianoConstraints,
    VOICING_CATALOG_PROFILES,
    generate_bassline_candidates,
    generate_top_voice_candidates,
    piano_layouts,
)
from src.steps.progression.context import compare_keys_and_pivots
from src.steps.theory.chord import parse_chord
from src.steps.theory.scale import parse_scale


def chords(*symbols: str):
    return tuple(parse_chord(s, "INT") for s in symbols)


class TonalAndVoicingExtensionsTests(unittest.TestCase):
    def test_compare_keys_and_pivots_identifies_pivot_modulation_candidate(self) -> None:
        prog = chords("C", "Am", "D7", "G")
        c_major = parse_scale("C major")
        g_major = parse_scale("G major")
        res = compare_keys_and_pivots(prog, c_major, g_major)
        self.assertEqual(res.transition_kind, "PIVOT_MODULATION_CANDIDATE")
        pivot_indices = [p.index for p in res.pivot_candidates]
        self.assertIn(1, pivot_indices)  # Am is vi in C and ii in G
        am_pivot = next(p for p in res.pivot_candidates if p.index == 1)
        self.assertEqual(am_pivot.roman_in_source, "vi")
        self.assertEqual(am_pivot.roman_in_target, "ii")

    def test_compare_keys_and_pivots_preserves_shared_diatonic_ambiguity(self) -> None:
        prog = chords("C", "Am")
        c_major = parse_scale("C major")
        a_minor = parse_scale("A minor")
        res = compare_keys_and_pivots(prog, c_major, a_minor)
        self.assertEqual(res.transition_kind, "SHARED_DIATONIC_AMBIGUOUS")
        self.assertEqual(len(res.pivot_candidates), 2)

    def test_extended_voicing_catalog_includes_spread_octave(self) -> None:
        self.assertIn("SPREAD_OCTAVE", VOICING_CATALOG_PROFILES)
        chord = parse_chord("Cmaj7", "INT")
        layouts = piano_layouts(chord, PianoConstraints(low=36, high=84), profile="SPREAD_OCTAVE")
        self.assertTrue(layouts)
        self.assertEqual(len(layouts[0].voicing.notes), 5)
        self.assertEqual(layouts[0].voicing.notes[0] % 12, 0)

    def test_bassline_and_top_voice_candidates_respect_bounds_and_targets(self) -> None:
        prog = chords("Dm7", "G7", "Cmaj7")
        basslines = generate_bassline_candidates(prog, low=36, high=55, max_leap=7, limit=4)
        self.assertTrue(basslines)
        self.assertEqual([p % 12 for p in basslines[0].pitches], [2, 7, 0])
        self.assertTrue(all(36 <= p <= 55 for p in basslines[0].pitches))

        top_lines = generate_top_voice_candidates(prog, low=60, high=79, max_leap=3, target_final=71, limit=4)
        self.assertTrue(top_lines)
        self.assertEqual(top_lines[0].pitches[-1], 71)
        self.assertLessEqual(top_lines[0].max_leap, 3)


if __name__ == "__main__":
    unittest.main()
