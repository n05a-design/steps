import unittest

from src.steps.keyboard.harmony import chord_scale_fit, compare_chords, inspect_chord
from src.steps.theory.chord import parse_chord
from src.steps.theory.interval import interval_between_spellings
from src.steps.theory.pitch import parse_spelling
from src.steps.theory.scale import parse_scale
from src.steps.theory.scale_analysis import compare_scales, rank_scale_fits, scale_steps


class AdvancedTheoryTests(unittest.TestCase):
    def test_chord_roles_and_played_omission(self):
        report = inspect_chord(parse_chord("Cmaj7/E", "INT"), (52, 59, 60))
        roles = {tone.pitch_class: tone.role.value for tone in report.theoretical_tones}
        self.assertEqual(roles[11], "MAJOR_SEVENTH")
        self.assertEqual(report.sounding.bass.midi, 52)
        self.assertEqual(report.sounding.root_midis, (60,))
        self.assertTrue(report.declared_bass_matches)
        self.assertEqual([role.value for role in report.sounding.omitted_roles], ["PERFECT_FIFTH"])
        self.assertFalse(inspect_chord(report.chord, (48, 52, 55, 59)).declared_bass_matches)

    def test_pitch_class_overlap_is_separate_from_voicing_and_root(self):
        left = inspect_chord(parse_chord("C6", "INT"), (48, 52, 55, 57))
        right = inspect_chord(parse_chord("Am7/C", "INT"), (48, 57, 64, 67))
        rel = compare_chords(left, right)
        self.assertEqual(rel.common_pitch_classes, (0, 4, 7, 9))
        self.assertEqual(rel.common_sounding_midi, (48, 57))
        self.assertFalse(rel.same_root_pitch_class)
        self.assertTrue(rel.same_effective_bass_pitch_class)
        g = inspect_chord(parse_chord("G7", "INT"))
        db = inspect_chord(parse_chord("Db7", "INT"))
        self.assertEqual(compare_chords(g, db).enharmonic_common_tones, (11,))
        self.assertEqual(compare_chords(inspect_chord(parse_chord("C")), inspect_chord(parse_chord("Cmaj7"))).extension_of, "left")

    def test_scale_ambiguity_steps_and_written_interval(self):
        c = parse_scale("C major", "INT")
        d = parse_scale("D dorian", "INT")
        self.assertEqual(scale_steps(d), (2, 1, 2, 2, 2, 1, 2))
        self.assertFalse(compare_scales(c, d).left_only or compare_scales(c, d).right_only)
        fits = rank_scale_fits((0, 2, 4, 5, 7, 9, 11))
        exact = {(x.scale.root.step, x.scale.name) for x in fits if not x.outside and not x.unobserved}
        self.assertTrue({("C", "ionian"), ("D", "dorian"), ("A", "aeolian")} <= exact)
        self.assertEqual(rank_scale_fits(()), ())
        with self.assertRaises(ValueError):
            rank_scale_fits((12,))
        c4 = parse_spelling("C4")
        tritones = [interval_between_spellings(c4, parse_spelling(other)) for other in ("F#4", "Gb4")]
        self.assertEqual([(i.number, i.quality, i.semitones) for i in tritones], [(4, "A", 6), (5, "d", 6)])
        _, outside = chord_scale_fit(parse_chord("E7"), c)
        self.assertEqual([tone.pitch_class for tone in outside], [8])
