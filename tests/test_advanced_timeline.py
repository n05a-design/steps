from fractions import Fraction
import unittest

from src.steps.models.melody_analysis import analyze_melody, transpose_melody
from src.steps.models.rhythm_analysis import analyze_rhythm, repeat_events, retime_events
from src.steps.models.timeline import TimeSignature, Timeline, TimelineEvent
from src.steps.theory.pitch import parse_spelling


def event(identity, kind, start, duration, payload=None, track=None):
    return TimelineEvent(identity, track or kind, kind, start, duration, payload)


class TimelineIntelligenceTests(unittest.TestCase):
    def test_melody_overlaps_and_non_chord_pattern(self):
        notes = [event("a", "NOTE", 0, 160, 60), event("b", "NOTE", 160, 160, 62),
                 event("c", "NOTE", 320, 160, 64), event("d", "NOTE", 480, 480, 67)]
        chords = [event("h1", "CHORD", 0, 720, "C"), event("h2", "CHORD", 720, 160, "Dm")]
        report = analyze_melody(notes, chords)
        self.assertEqual((report.lowest, report.highest), (60, 67))
        self.assertEqual(report.notes[1].movement_candidates, ("PASSING_CANDIDATE",))
        self.assertEqual([label.relation for label in report.notes[3].harmony], ["CHORD_TONE", "NON_CHORD_TONE"])
        self.assertEqual(report.notes[3].covered_ticks, 400)
        self.assertEqual(transpose_melody(notes, 2)[0].payload, 62)
        with self.assertRaises(ValueError):
            analyze_melody(notes + [event("bad", "NOTE", 630, 12, 60)])

    def test_meter_grouping_exact_time_and_swing_grid_observation(self):
        events = [event("a", "NOTE", 0, 80, 60), event("b", "NOTE", 320, 80, 64),
                  event("c", "NOTE", 480, 400, 67), event("d", "NOTE", 720, 80, 60)]
        triplet = analyze_rhythm(Timeline(events[:3], ppq=480, time_signature=TimeSignature(3, 4)))
        self.assertEqual(triplet.paired_eighth_ratios, (("NOTE", Fraction(2)),))
        compound = analyze_rhythm(Timeline(events, ppq=480, time_signature=TimeSignature(6, 8)))
        self.assertEqual((compound.positions[3].beat, compound.positions[3].beat_fraction), (2, 0))
        self.assertEqual(compound.overlapping_event_count, 1)
        self.assertEqual(retime_events(events, scale=Fraction(1, 2))[1].start_tick, 160)
        self.assertEqual(retime_events(events, quantize_onsets=480)[1].start_tick, 480)
        self.assertEqual(repeat_events(events, 2, 1440)[4].start_tick, 1440)
        with self.assertRaises(ValueError):
            retime_events(events, scale=Fraction(1, 3))
        with self.assertRaises(ValueError):
            analyze_rhythm(Timeline(events), grouping=(2, 1))

    def test_written_transposition_retains_spelling(self):
        moved = transpose_melody([event("n", "NOTE", 0, 10, parse_spelling("C4"))], 6, diatonic_steps=4)
        self.assertEqual(moved[0].payload.render("INT"), "Gb4")
