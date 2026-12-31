"""Comprehensive tests for Standard MIDI File import (MidiImportService & ProgressionSession)."""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

from src.steps.midi import (
    MidiExportService,
    MidiFile,
    MidiImportService,
    MidiParseError,
    MidiTrack,
)
from src.steps.models.timeline import TempoPoint
from src.steps.progression.session import ProgressionSession


class TestMidiImportService(unittest.TestCase):
    def test_pure_domain_isolation(self):
        forbidden = {"tkinter", "glide_shell", "glide_bento", "app"}
        for name in list(sys.modules):
            top = name.split(".")[0]
            if top in forbidden and name == "src.steps.midi.import_service":
                self.fail(f"Forbidden UI module loaded: {name}")
        source = (Path(__file__).resolve().parents[1] / "src" / "steps" / "midi" / "import_service.py").read_text(
            encoding="utf-8"
        )
        for token in ("import tkinter", "from tkinter", "glide_shell", "glide_bento", "from app", "import app"):
            self.assertNotIn(token, source)

    def test_roundtrip_adr017_voicings_and_formats(self):
        for smf_format in (0, 1):
            for voicing, chords in (
                ("CLOSE", ["Cmaj7", "Am7", "Dm7", "G7"]),
                ("DROP2", ["Cmaj7", "Am7", "Dm7", "G7"]),
                ("ROOTLESS", ["C13"]),
            ):
                with self.subTest(smf_format=smf_format, voicing=voicing):
                    with tempfile.TemporaryDirectory() as tmp:
                        midi_path = Path(tmp) / f"prog_{smf_format}_{voicing}.mid"
                        MidiExportService.export_progression_adr017(
                            chords=chords,
                            output_path=midi_path,
                            bpm=96.0,
                            ppq=480,
                            time_signature=(3, 4),
                            key_accidentals=0,
                            is_minor_key=False,
                            convention="INT",
                            voicing_type=voicing,
                            smf_format=smf_format,
                            tempo_points=(TempoPoint(0, 96.0), TempoPoint(1920, 112.0)),
                        )
                        report = MidiImportService.import_file(
                            midi_path, convention="INT", key_root="C", is_minor=False,
                        )
                        self.assertEqual(report.source_format, smf_format)
                        self.assertEqual(report.source_ppq, 480)
                        self.assertEqual(report.target_ppq, 480)
                        self.assertEqual(report.time_signature, (3, 4))
                        self.assertAlmostEqual(report.bpm, 96.0, places=2)
                        self.assertEqual(len(report.tempo_points), 2)
                        self.assertEqual(list(report.chords), chords)

    def test_de_and_int_notation_conventions_preserved(self):
        with tempfile.TemporaryDirectory() as tmp:
            de_path = Path(tmp) / "de_prog.mid"
            MidiExportService.export_progression_adr017(
                chords=["Hm7", "Bmaj7", "C7", "F"],
                output_path=de_path,
                convention="DE",
                key_accidentals=-1,
                is_minor_key=False,
            )
            de_report = MidiImportService.import_file(de_path, convention="DE")
            self.assertEqual(de_report.convention, "DE")
            self.assertIn("Hm7", de_report.chords)
            self.assertIn("Bmaj7", de_report.chords)

            int_report = MidiImportService.import_file(de_path, convention="INT")
            self.assertEqual(int_report.convention, "INT")
            self.assertIn("Bm7", int_report.chords)
            self.assertIn("Bbmaj7", int_report.chords)

    def test_ppq_scaling_and_non_uniform_timings(self):
        for source_ppq in (96, 240, 960):
            with self.subTest(ppq=source_ppq):
                mf = MidiFile(smf_format=0, division=source_ppq)
                trk = MidiTrack()
                trk.add_tempo(0, 108.0)
                trk.add_time_signature(0, 4, 4)
                # C major for 1 quarter, G major for 2 quarters
                for pitch in (60, 64, 67):
                    trk.add_note(0, source_ppq, pitch, velocity=80, channel=0)
                for pitch in (55, 59, 62):
                    trk.add_note(source_ppq, source_ppq * 2, pitch, velocity=80, channel=0)
                mf.add_track(trk)

                report = MidiImportService.import_bytes(mf.to_bytes(), convention="INT")
                self.assertEqual(report.source_ppq, source_ppq)
                self.assertEqual(report.target_ppq, 480)
                self.assertEqual(report.chords, ("C", "G"))
                self.assertEqual(report.chord_event_timings, ((0, 480), (480, 960)))

    def test_ambiguity_preservation_c6_and_am7_over_c(self):
        mf = MidiFile(smf_format=0, division=480)
        trk = MidiTrack()
        # C4-E4-G4-A4 simultaneously
        for pitch in (60, 64, 67, 69):
            trk.add_note(0, 960, pitch, velocity=90, channel=0)
        mf.add_track(trk)

        report = MidiImportService.import_bytes(mf.to_bytes(), convention="INT")
        self.assertEqual(len(report.slices), 1)
        sl = report.slices[0]
        self.assertTrue(sl.is_ambiguous)
        symbols = {c.chord.symbol for c in sl.candidates}
        self.assertIn("C6", symbols)
        self.assertIn("Am7/C", symbols)

    def test_percussion_single_notes_and_error_guards(self):
        # 1. Percussion-only channel 9
        mf = MidiFile(smf_format=0, division=480)
        trk = MidiTrack()
        trk.add_note(0, 480, 36, velocity=100, channel=9)
        mf.add_track(trk)
        perc_report = MidiImportService.import_bytes(mf.to_bytes())
        self.assertEqual(perc_report.chords, ())
        self.assertIn("PERCUSSION_CHANNEL_IGNORED", perc_report.warnings)
        self.assertIn("NO_HARMONIC_NOTES", perc_report.warnings)

        # 2. Single-note melody never fabricates a chord
        mf2 = MidiFile(smf_format=0, division=480)
        trk2 = MidiTrack()
        trk2.add_note(0, 480, 60, velocity=80, channel=0)
        mf2.add_track(trk2)
        mel_report = MidiImportService.import_bytes(mf2.to_bytes())
        self.assertEqual(mel_report.chords, ())
        self.assertEqual(mel_report.skipped_slices, 1)
        self.assertEqual(mel_report.slices[0].warning, "SINGLE_NOTE")

        # 3. Corrupt bytes & oversized payload
        with self.assertRaises(MidiParseError):
            MidiImportService.import_bytes(b"NOT_A_MIDI_FILE")
        with self.assertRaises(MidiParseError):
            MidiImportService.import_bytes(b"MThd" + b"\x00" * MidiImportService.MAX_FILE_BYTES)

    def test_progression_session_import_and_undo_safety(self):
        with tempfile.TemporaryDirectory() as tmp:
            midi_path = Path(tmp) / "session_import.mid"
            MidiExportService.export_progression_adr017(
                chords=["Dm7", "G7", "Cmaj7"],
                output_path=midi_path,
                bpm=110.0,
                convention="INT",
            )
            session, report = ProgressionSession.from_midi_bytes(midi_path.read_bytes(), key_root="C")
            self.assertEqual(session.chords, ["Dm7", "G7", "Cmaj7"])
            self.assertAlmostEqual(session.bpm, 110.0, places=2)
            self.assertEqual(report.chords, ("Dm7", "G7", "Cmaj7"))

            # Undoable import into an existing session
            host_session = ProgressionSession(["C", "F", "G"], key_root="C", convention="INT")
            host_session.import_midi_file(midi_path)
            self.assertEqual(host_session.chords, ["Dm7", "G7", "Cmaj7"])
            self.assertTrue(host_session.can_undo)
            host_session.undo()
            self.assertEqual(host_session.chords, ["C", "F", "G"])

            # Empty/single-note MIDI leaves active session untouched
            empty_path = Path(tmp) / "single.mid"
            mf = MidiFile(smf_format=0, division=480)
            trk = MidiTrack()
            trk.add_note(0, 480, 60, velocity=80, channel=0)
            mf.add_track(trk)
            empty_path.write_bytes(mf.to_bytes())
            with self.assertRaises(ValueError):
                host_session.import_midi_file(empty_path)
            self.assertEqual(host_session.chords, ["C", "F", "G"])


if __name__ == "__main__":
    unittest.main()
