"""Verify that the shared catalogue and contextual links use published data."""

import unittest

from app.knowledge import list_reviewed_progressions, matching_reviewed_progressions
from src.steps.keyboard.chord_catalog import chord_catalog
from src.steps.theory.chord import CHORD_TEMPLATES, parse_chord
from src.steps.theory.keys import tonic_options
from src.steps.theory.pitch import parse_spelling


class FoundationCatalogueTests(unittest.TestCase):
    def test_every_template_round_trips_in_each_tonic_and_convention(self):
        for convention in ("INT", "DE"):
            for tonic in tonic_options(convention):
                with self.subTest(convention=convention, tonic=tonic):
                    root = parse_spelling(tonic, convention)
                    entries = chord_catalog(root, convention)
                    self.assertEqual(len(entries), 31)
                    self.assertEqual({entry.quality for entry in entries}, set(CHORD_TEMPLATES))
                    for entry in entries:
                        chord = parse_chord(entry.symbol, convention)
                        self.assertEqual((chord.root, chord.quality), (root, entry.quality))
                        self.assertEqual(entry.family, CHORD_TEMPLATES[chord.quality]["category"])

    def test_contextual_links_require_key_mode_order_and_chord_identity(self):
        examples = list_reviewed_progressions()
        chords = ["C", "G", "Amin", "F"]
        for convention in ("INT", "DE"):
            matches = matching_reviewed_progressions(examples, "C", False, chords, convention)
            self.assertEqual([x.progression.prog_id for x in matches], ["PROG-001"])
            self.assertTrue(matches[0].claims[0].claim.citations)
            for tonic, minor, sequence in (
                ("D", False, chords), ("C", True, chords),
                ("C", False, chords[::-1]), ("C", False, chords[:-1]),
                ("C", False, ["C/E", *chords[1:]]),
            ):
                self.assertEqual(matching_reviewed_progressions(examples, tonic, minor, sequence, convention), ())
