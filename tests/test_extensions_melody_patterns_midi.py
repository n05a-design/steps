"""Tests for E05, E10, E11, R03: phrase segmentation, motif transforms, pattern intelligence, and SMF analysis."""

import unittest

from src.steps.midi.smf import MidiFile, MidiTrack
from src.steps.models.melody_analysis import segment_phrases, transform_motif
from src.steps.models.pattern_analysis import analyze_music_patterns, analyze_smf_bytes
from src.steps.models.timeline import TimelineEvent
from src.steps.theory.chord import parse_chord


def _note(eid: str, start: int, dur: int, midi: int) -> TimelineEvent:
    return TimelineEvent(eid, "melody", "NOTE", start, dur, midi)


class MelodyPatternsMidiTests(unittest.TestCase):
    def test_segment_phrases_splits_on_rest_and_large_leap(self) -> None:
        events = [
            _note("n1", 0, 480, 60),
            _note("n2", 480, 480, 62),
            _note("n3", 1440, 480, 64),  # 480-tick rest gap before n3
            _note("n4", 1920, 480, 76),  # 12-semitone leap
        ]
        phrases = segment_phrases(events, rest_threshold_ticks=480, max_leap_break=10)
        self.assertEqual(len(phrases), 3)
        self.assertEqual(phrases[0].boundary_reason, "REST_GAP")
        self.assertEqual(phrases[1].boundary_reason, "LARGE_LEAP")
        self.assertEqual(phrases[2].boundary_reason, "END_OF_MELODY")

    def test_transform_motif_invert_retrograde_augment(self) -> None:
        motif = [_note("m1", 0, 240, 60), _note("m2", 240, 240, 64), _note("m3", 480, 240, 67)]
        inv = transform_motif(motif, "invert")
        self.assertEqual([e.payload for e in inv], [60, 56, 53])

        ret = transform_motif(motif, "retrograde")
        self.assertEqual([e.payload for e in ret], [67, 64, 60])
        self.assertEqual([e.start_tick for e in ret], [0, 240, 480])

        aug = transform_motif(motif, "augment", factor_num=2, factor_den=1)
        self.assertEqual([e.duration_ticks for e in aug], [480, 480, 480])
        self.assertEqual([e.start_tick for e in aug], [0, 480, 960])

    def test_analyze_music_patterns_detects_recurring_motifs_and_chords(self) -> None:
        prog = tuple(parse_chord(s, "INT") for s in ("Dm7", "G7", "Cmaj7", "Dm7", "G7"))
        mel = [
            _note("a1", 0, 240, 60), _note("a2", 240, 240, 62), _note("a3", 480, 240, 64),
            _note("b1", 720, 240, 65), _note("b2", 960, 240, 67), _note("b3", 1200, 240, 69),
        ]
        res = analyze_music_patterns(chords=prog, melody=mel)
        self.assertTrue(any(p.count >= 2 for p in res.harmonic_patterns))
        self.assertTrue(any(p.signature == (2, 2) for p in res.melodic_interval_patterns))
        self.assertTrue(any(p.signature == (240, 240) for p in res.rhythmic_patterns))

    def test_analyze_smf_bytes_parses_and_recognizes_chords(self) -> None:
        track = MidiTrack()
        track.add_tempo(0, 120.0)
        track.add_time_signature(0, 4, 4)
        for pitch in (60, 64, 67):
            track.add_note(0, 480, pitch, 80, 0)
        mf = MidiFile(smf_format=0, division=480)
        mf.tracks.append(track)
        raw = mf.to_bytes()
        summary = analyze_smf_bytes(raw)
        self.assertEqual(summary.note_count, 3)
        self.assertEqual(summary.pitch_range, (60, 67))
        self.assertTrue(summary.chord_windows)
        self.assertIn("C", summary.chord_windows[0].candidate_symbols)


if __name__ == "__main__":
    unittest.main()
