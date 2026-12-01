from itertools import product
import unittest

from src.steps.keyboard.piano_voicing import PianoConstraints, optimize_piano_path, piano_layouts
from src.steps.progression.composition import apply_continuation, compare_progressions, extend_progression
from src.steps.progression.session import ProgressionSession
from src.steps.theory.chord import parse_chord


class CompositionTests(unittest.TestCase):
    def test_multistep_uses_existing_rule_and_does_not_edit_session(self):
        session = ProgressionSession(["Dm7"])
        paths = extend_progression(session, steps=2, goal="authentic")
        self.assertIn(("G7", "Cmaj7"), [tuple(s.symbol for s in p.steps) for p in paths])
        self.assertTrue(all(p.analysis.cadences[-1].final for p in paths))
        self.assertEqual(session.chords, ["Dm7"])
        apply_continuation(session, paths[0])
        self.assertEqual(len(session.chords), 3)
        session.undo()
        self.assertEqual(session.chords, ["Dm7"])
        session.redo()
        self.assertEqual(len(session.chords), 3)
        with self.assertRaises(ValueError):
            apply_continuation(session, paths[0])
        with self.assertRaises(ValueError):
            extend_progression(session, steps=5)

    def test_compare_preserves_distinct_rhythm(self):
        left = ProgressionSession(["C", "G7"])
        right = ProgressionSession(["C", "F"])
        right.set_chord_event_timing(1, 1600, 320)
        comparison = compare_progressions(left, right)
        self.assertEqual(comparison.different_symbol_positions, (1,))
        self.assertEqual(comparison.right_timing[1], (1600, 320))


class PianoTests(unittest.TestCase):
    def test_explicit_bass_top_and_impossible_configuration(self):
        c = parse_chord("Cmaj7/E")
        layouts = piano_layouts(c, PianoConstraints(low=48, high=72, bass=52, soprano=72))
        self.assertTrue(layouts)
        self.assertTrue(all(layout.left[0] == 52 and layout.right[-1] == 72 for layout in layouts))
        self.assertFalse(piano_layouts(c, PianoConstraints(bass=48)))
        with self.assertRaises(ValueError):
            PianoConstraints(bass=60, soprano=60)

    def test_globally_minimal_path_against_small_exhaustive_oracle(self):
        sequence = tuple(parse_chord(s) for s in ("Dm7", "G7", "Cmaj7"))
        limit = 4
        choices = [piano_layouts(chord, limit=limit) for chord in sequence]

        def oracle(path):
            moves = [abs(b-a) for previous, current in zip(path, path[1:])
                     for a, b in zip(sorted(previous.voicing.notes), sorted(current.voicing.notes), strict=True)]
            return sum(moves), max(moves)

        best = optimize_piano_path(sequence, limit=limit)
        self.assertEqual((best.total_movement, best.maximum_move), min(map(oracle, product(*choices))))
        self.assertIsNone(optimize_piano_path(sequence, PianoConstraints(soprano=61)))
