"""Regression coverage for the UI-independent Harmonic Map domain and controller."""

from __future__ import annotations

import unittest

from app.ui.session_controller import ProgressionSessionController
from src.steps.progression.harmonic_map import (
    HARMONIC_MAP_MODES,
    build_harmonic_map,
)
from src.steps.progression.session import ProgressionSession
from src.steps.theory.chord import parse_chord
from src.steps.theory.pitch import parse_spelling
from src.steps.theory.scale import SCALE_TEMPLATES, construct_scale


class HarmonicMapDomainTests(unittest.TestCase):
    TONICS = ("C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B")

    def test_c_major_diatonic_triad_and_seventh_symbols(self):
        harmonic_map = build_harmonic_map("C", "ionian", "INT")
        self.assertEqual(
            tuple(node.symbol for node in harmonic_map.nodes),
            ("C", "Dm", "Em", "F", "G", "Am", "Bdim"),
        )
        self.assertEqual(
            tuple(node.seventh_symbol for node in harmonic_map.nodes),
            ("Cmaj7", "Dm7", "Em7", "Fmaj7", "G7", "Am7", "Bm7b5"),
        )

    def test_supported_modes_are_explicit_and_deterministic(self):
        first = build_harmonic_map("D", "dorian", "INT")
        second = build_harmonic_map("D", "dorian", "INT")
        self.assertEqual(first, second)
        self.assertIn("dorian", HARMONIC_MAP_MODES)
        self.assertEqual(tuple(node.degree for node in first.nodes), (1, 2, 3, 4, 5, 6, 7))

    def test_unsupported_mode_is_rejected(self):
        with self.assertRaises(ValueError):
            build_harmonic_map("C", "artificial_mode", "INT")

    def test_all_84_tonic_mode_combinations_are_complete_and_diatonic(self):
        for tonic in self.TONICS:
            for mode in HARMONIC_MAP_MODES:
                with self.subTest(tonic=tonic, mode=mode):
                    result = build_harmonic_map(tonic, mode, "INT")
                    template = SCALE_TEMPLATES[mode]
                    scale = construct_scale(parse_spelling(tonic, convention="INT"), template)
                    self.assertEqual(len(result.nodes), 7)
                    self.assertEqual(len(result.scale_notes), 7)
                    scale_pcs = {int(pc) for pc in scale.pitch_classes}
                    for degree, node in enumerate(result.nodes, start=1):
                        chord = parse_chord(node.symbol, convention="INT")
                        seventh = parse_chord(node.seventh_symbol, convention="INT")
                        self.assertLessEqual(chord.pitch_class_set, scale_pcs)
                        self.assertLessEqual(seventh.pitch_class_set, scale_pcs)
                        self.assertEqual(node.degree, degree)
                        self.assertEqual(
                            tuple(sorted(node.pitch_classes)),
                            tuple(sorted(seventh.pitch_class_set)),
                        )

    def test_requested_musical_golden_cases(self):
        cases = (
            ("C", "ionian", ("C", "Dm", "Em", "F", "G", "Am", "Bdim")),
            ("A", "aeolian", ("Am", "Bdim", "C", "Dm", "Em", "F", "G")),
            ("D", "dorian", ("Dm", "Em", "F", "G", "Am", "Bdim", "C")),
            ("E", "phrygian", ("Em", "F", "G", "Am", "Bdim", "C", "Dm")),
            ("F", "lydian", ("F", "G", "Am", "Bdim", "C", "Dm", "Em")),
            ("G", "mixolydian", ("G", "Am", "Bdim", "C", "Dm", "Em", "F")),
            ("B", "locrian", ("Bdim", "C", "Dm", "Em", "F", "G", "Am")),
        )
        for tonic, mode, expected in cases:
            with self.subTest(tonic=tonic, mode=mode):
                result = build_harmonic_map(tonic, mode, "INT")
                self.assertEqual(tuple(node.symbol for node in result.nodes), expected)


class HarmonicMapControllerTests(unittest.TestCase):
    def test_preview_does_not_mutate_progression_and_apply_is_explicit(self):
        session = ProgressionSession(initial_chords=["C"], key_root="C")
        controller = ProgressionSessionController(session)
        controller.set_harmonic_preview_context("C", "ionian")
        harmonic_map = controller.get_harmonic_map()
        controller.set_preview_chord(harmonic_map.nodes[4].seventh_symbol)
        self.assertEqual(controller.session.chords, ["C"])
        controller.apply_harmonic_chord()
        self.assertEqual(controller.session.chords, ["C", "G7"])
        self.assertTrue(controller.session.can_undo)


if __name__ == "__main__":
    unittest.main()
