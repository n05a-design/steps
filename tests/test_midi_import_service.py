"""Comprehensive tests for Standard MIDI File import (MidiImportService & ProgressionSession)."""
from __future__ import annotations

import importlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from scripts.audit_midi_files import envelope
from src.steps.midi import (
    MidiExportService,
    MidiFile,
    MidiImportService,
    MidiParseError,
    MidiTrack,
)
from src.steps.models.timeline import TempoPoint
from src.steps.progression.session import ProgressionSession
from tests.test_midi_golden_fixtures import GOLDEN_PROGRESSIONS

REPO_ROOT = Path(__file__).resolve().parents[1]


class TestMidiImportService(unittest.TestCase):
    def test_pure_domain_isolation_and_no_circular_imports(self):
        source = (REPO_ROOT / "src" / "steps" / "midi" / "import_service.py").read_text(encoding="utf-8")
        for token in ("import tkinter", "from tkinter", "glide_shell", "glide_bento", "from app", "import app"):
            self.assertNotIn(token, source)

        # Verify all entry-point import orders in clean subprocesses (zero circular ImportError).
        for stmt in (
            "import src.steps.progression.session",
            "import src.steps.keyboard",
            "import src.steps.midi",
            "import src.steps.midi.import_service; import src.steps.progression",
        ):
            with self.subTest(stmt=stmt):
                proc = subprocess.run(
                    [sys.executable, "-B", "-c", stmt],
                    cwd=str(REPO_ROOT),
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)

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
                        self.assertFalse(report.is_lossless_chord_reconstruction)
                        self.assertEqual(report.source_format, smf_format)
                        self.assertEqual(report.source_ppq, 480)
                        self.assertEqual(report.target_ppq, 480)
                        self.assertEqual(report.time_signature, (3, 4))
                        self.assertAlmostEqual(report.bpm, 96.0, places=2)
                        self.assertEqual(len(report.tempo_points), 2)
                        self.assertEqual(list(report.chords), chords)
                        self.assertGreater(report.event_summary.harmonic_notes, 0)

    def test_cross_check_all_10_golden_progressions_and_envelope_oracle(self):
        for spec in GOLDEN_PROGRESSIONS:
            for smf_format in (0, 1):
                with self.subTest(golden=spec["id"], smf_format=smf_format):
                    with tempfile.TemporaryDirectory() as tmp:
                        midi_path = Path(tmp) / f"{spec['id']}_{smf_format}.mid"
                        if "events" in spec:
                            expected_chords = [ev["payload"] for ev in spec["events"]]
                            event_timings = [(ev["start_tick"], ev["duration_ticks"]) for ev in spec["events"]]
                            tempo_points = tuple(
                                TempoPoint(tp["start_tick"], float(tp["bpm"]))
                                for tp in spec["tempo_points"]
                            )
                            bpm = tempo_points[0].bpm
                            dur_q = 4.0
                        else:
                            expected_chords = spec["chords"]
                            event_timings = None
                            tempo_points = None
                            bpm = spec["tempo_bpm"]
                            dur_q = spec["chord_duration_quarters"]

                        MidiExportService.export_progression_adr017(
                            chords=expected_chords,
                            output_path=midi_path,
                            bpm=bpm,
                            ppq=480,
                            chord_duration_quarters=dur_q,
                            time_signature=spec["meter"],
                            convention="INT",
                            event_timings=event_timings,
                            voicing_type="CLOSE",
                            smf_format=smf_format,
                            tempo_points=tempo_points,
                        )
                        env = envelope(midi_path.read_bytes())
                        self.assertEqual(env["format"], smf_format)
                        self.assertEqual(env["division"], 480)

                        report = MidiImportService.import_file(midi_path, convention="INT")
                        self.assertEqual(report.source_format, smf_format)
                        self.assertEqual(report.time_signature, spec["meter"])
                        self.assertEqual(len(report.slices), len(expected_chords))
                        self.assertEqual(len(report.chords), len(expected_chords))
                        self.assertEqual(report.event_summary.percussion_notes, 0)
                        self.assertEqual(report.event_summary.track_count, env["tracks"])
                        for expected_sym, sl in zip(expected_chords, report.slices):
                            candidate_syms = {c.chord.symbol for c in sl.candidates}
                            self.assertIn(expected_sym, candidate_syms, (spec["id"], expected_sym, candidate_syms))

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

    def test_ppq_scaling_rounding_rests_and_multiple_time_signatures(self):
        # source_ppq=100 does not divide 480 evenly -> triggers PPQ_SCALING_ROUNDED
        mf = MidiFile(smf_format=1, division=100)
        meta_trk = MidiTrack("Meta")
        meta_trk.add_tempo(0, 108.0)
        meta_trk.add_time_signature(0, 4, 4)
        meta_trk.add_time_signature(400, 3, 4)
        mf.add_track(meta_trk)

        ch_trk = MidiTrack("Chords")
        # C major for 1 quarter (100 ticks -> 480), then a 1-quarter rest, then G major at tick 200 (960)
        for pitch in (60, 64, 67):
            ch_trk.add_note(0, 100, pitch, velocity=80, channel=0)
        for pitch in (55, 59, 62):
            ch_trk.add_note(201, 133, pitch, velocity=80, channel=1)
        mf.add_track(ch_trk)

        report = MidiImportService.import_bytes(mf.to_bytes(), convention="INT")
        self.assertEqual(report.chords, ("C", "G"))
        self.assertIn("PPQ_SCALING_ROUNDED", report.warnings)
        self.assertIn("REST_GAPS_DETECTED", report.warnings)
        self.assertIn("MULTIPLE_TIME_SIGNATURES_TRUNCATED_TO_FIRST", report.warnings)
        self.assertEqual(report.event_summary.channels_used, (0, 1))
        self.assertEqual(report.event_summary.rest_gap_count, 1)
        self.assertGreater(report.event_summary.ppq_rounding_events, 0)

    def test_ambiguity_and_incomplete_chord_diagnostics(self):
        mf = MidiFile(smf_format=0, division=480)
        trk = MidiTrack()
        # C4-E4-G4-A4 simultaneously -> C6 and Am7/C
        for pitch in (60, 64, 67, 69):
            trk.add_note(0, 960, pitch, velocity=90, channel=0)
        # C4-E4-Bb4 (C7 omitting fifth) -> incomplete chord
        for pitch in (60, 64, 70):
            trk.add_note(960, 960, pitch, velocity=90, channel=0)
        mf.add_track(trk)

        report = MidiImportService.import_bytes(mf.to_bytes(), convention="INT")
        self.assertEqual(len(report.slices), 2)
        self.assertTrue(report.slices[0].is_ambiguous)
        symbols = {c.chord.symbol for c in report.slices[0].candidates}
        self.assertIn("C6", symbols)
        self.assertIn("Am7/C", symbols)
        self.assertEqual(report.ambiguous_slices, 1)
        self.assertEqual(report.incomplete_slices, 1)
        self.assertIn("INCOMPLETE_CHORD_SLICES:1", report.warnings)

    def test_percussion_single_notes_resource_caps_and_error_guards(self):
        # 1. Percussion-only channel 9
        mf = MidiFile(smf_format=0, division=480)
        trk = MidiTrack()
        trk.add_note(0, 480, 36, velocity=100, channel=9)
        mf.add_track(trk)
        perc_report = MidiImportService.import_bytes(mf.to_bytes())
        self.assertEqual(perc_report.chords, ())
        self.assertIn("PERCUSSION_CHANNEL_IGNORED", perc_report.warnings)
        self.assertIn("NO_HARMONIC_NOTES", perc_report.warnings)
        self.assertEqual(perc_report.event_summary.percussion_notes, 1)

        # 2. Single-note melody never fabricates a chord
        mf2 = MidiFile(smf_format=0, division=480)
        trk2 = MidiTrack()
        trk2.add_note(0, 480, 60, velocity=80, channel=0)
        mf2.add_track(trk2)
        mel_report = MidiImportService.import_bytes(mf2.to_bytes())
        self.assertEqual(mel_report.chords, ())
        self.assertEqual(mel_report.skipped_slices, 1)
        self.assertEqual(mel_report.slices[0].warning, "SINGLE_NOTE")

        # 3. Corrupt bytes, oversized payload, and track-count cap
        with self.assertRaises(MidiParseError):
            MidiImportService.import_bytes(b"NOT_A_MIDI_FILE")
        with self.assertRaises(MidiParseError):
            MidiImportService.import_bytes(b"MThd" + b"\x00" * MidiImportService.MAX_FILE_BYTES)
        many_tracks = MidiFile(smf_format=1, division=480)
        for _ in range(MidiImportService.MAX_TRACKS + 1):
            many_tracks.add_track(MidiTrack())
        with self.assertRaises(MidiParseError):
            MidiImportService.import_bytes(many_tracks.to_bytes())

    def test_progression_session_import_undo_redo_and_atomic_failure(self):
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

            # Undoable AND redoable import into an existing session
            host_session = ProgressionSession(["C", "F", "G"], key_root="C", convention="INT")
            host_session.import_midi_file(midi_path)
            self.assertEqual(host_session.chords, ["Dm7", "G7", "Cmaj7"])
            self.assertTrue(host_session.can_undo)
            host_session.undo()
            self.assertEqual(host_session.chords, ["C", "F", "G"])
            self.assertTrue(host_session.can_redo)
            host_session.redo()
            self.assertEqual(host_session.chords, ["Dm7", "G7", "Cmaj7"])

            # Empty/single-note MIDI leaves active session untouched
            empty_path = Path(tmp) / "single.mid"
            mf = MidiFile(smf_format=0, division=480)
            trk = MidiTrack()
            trk.add_note(0, 480, 60, velocity=80, channel=0)
            mf.add_track(trk)
            empty_path.write_bytes(mf.to_bytes())
            with self.assertRaises(ValueError):
                host_session.import_midi_file(empty_path)
            self.assertEqual(host_session.chords, ["Dm7", "G7", "Cmaj7"])


if __name__ == "__main__":
    unittest.main()
