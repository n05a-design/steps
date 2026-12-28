import struct
import unittest

from src.steps.midi.smf import MidiFile, MidiTrack
from src.steps.midi.smf_parser import SMFParser


class MidiBoundaries(unittest.TestCase):
    def test_structure(self):
        for parse in (MidiFile.from_bytes, SMFParser.parse):
            for fmt in (0, 1):
                header = struct.pack(">4sIHHH", b"MThd", 6, fmt, 1, 480)
                with self.assertRaises(ValueError):
                    parse(struct.pack(">4sIHHH", b"MThd", 6, fmt, 0, 480))
                for body in (b"", bytes.fromhex("00904040"), bytes.fromhex("00ff2f0000")):
                    with self.assertRaises(ValueError):
                        parse(header + struct.pack(">4sI", b"MTrk", len(body)) + body)
                parse(header + bytes.fromhex("4d54726b0000000400ff2f00"))

    def test_tick_atomic(self):
        track = MidiTrack()
        for start in (-1, False, 0.5):
            with self.assertRaises(ValueError):
                track.add_note(start, 120, 60)
            self.assertFalse(track._raw_events)
