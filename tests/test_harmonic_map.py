"""Regression coverage for the UI-independent Harmonic Map domain and controller."""

from __future__ import annotations

import unittest

from app.ui.session_controller import ProgressionSessionController
from src.steps.progression.harmonic_map import (
    HARMONIC_MAP_MODES,
    build_harmonic_map,
)
from src.steps.progression.session import ProgressionSession


class HarmonicMapDomainTests(unittest.TestCase):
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
