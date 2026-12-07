"""Verify that the shared catalogue and contextual links use published data."""

import unittest

from app.knowledge import list_reviewed_progressions, matching_reviewed_progressions
from src.steps.keyboard.chord_catalog import chord_catalog
from src.steps.keyboard.piano_voicing import PianoConstraints, optimize_piano_path, piano_layouts
from src.steps.keyboard.voicing_inspector import compare_voicing_variants, inspect_voicing
from src.steps.progression.session import ProgressionSession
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

    def test_reference_voicings_stay_bounded_deterministic_and_diagnostic(self):
        chords = ["Cmaj7", "Am7", "Dm7", "G7"]
        session = ProgressionSession(initial_chords=chords)
        definitions = [parse_chord(symbol, "INT") for symbol in chords]
        constraints = PianoConstraints(low=43, high=84)
        path = optimize_piano_path(definitions, constraints)
        self.assertIsNotNone(path)
        self.assertEqual(path, optimize_piano_path(definitions, constraints))
        for index, layout in enumerate(path.layouts):
            self.assertTrue(all(43 <= pitch <= 84 for pitch in layout.voicing.notes))
            self.assertLess(layout.left[-1], layout.right[0])
            self.assertLessEqual(layout.left_span, constraints.left_span)
            self.assertLessEqual(layout.right_span, constraints.right_span)
            inspection = inspect_voicing(session, index=index)
            variants = compare_voicing_variants(session, index=index)
            self.assertEqual(inspection.midi_notes, variants[0].midi_notes)
        for convention, symbol in (("INT", "G/B"), ("DE", "G/H")):
            chord = parse_chord(symbol, convention)
            layouts = piano_layouts(chord, PianoConstraints(low=43, high=84, bass=47))
            self.assertTrue(layouts)
            self.assertTrue(all(layout.voicing.notes[0] == 47 for layout in layouts))
            self.assertEqual(piano_layouts(chord, PianoConstraints(low=43, high=84, bass=48)), ())
        self.assertEqual(session.chords, chords)
        self.assertFalse(session.is_dirty)
        self.assertFalse(session.can_undo)
