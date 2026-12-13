"""
STEPS Vertical Slice End-to-End Verification Test Suite (Phase P1.3 / Prompt 09).

Validates the complete 4-chord user vertical slice across:
  Core (src/steps/theory, src/steps/progression)
  UI Presenter (app/ui/session_controller)
  Storage (src/steps/storage)
  MIDI (src/steps/midi)

User Workflow Tested:
  1. Initialize progression with 4 chords (C - G - Am - F) in C-Major
  2. Analyze Roman numerals (I - V - vi - IV) and adjacent voice leading
  3. Edit chord 4 to Fm (modal interchange)
  4. Transpose progression by +2 semitones to D-Major (D - A - Bm - Gm)
  5. Explore next harmonic continuations from dominant A
  6. Save project atomically to .stepsproj file
  7. Mutate and test Undo/Redo with dirty flag tracking
  8. Reload project from file and verify round-trip identity
  9. Export progression to SMF Format 1 MIDI file and verify SMF envelope
  10. UI Controller observable event listeners triggered on actions
"""

import json
import shutil
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from app.ui.session_controller import ProgressionSessionController
from scripts.audit_midi_files import envelope
from src.steps.midi import MidiFile
from src.steps.progression.session import ProgressionSession
from src.steps.storage import CorruptedProjectError, Project, save_project


class TestVerticalSliceProgression(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp(prefix="steps_vertikalschnitt_test_")
        self.project_file = Path(self.temp_dir) / "test_progression.stepsproj"
        self.midi_file = Path(self.temp_dir) / "test_progression.mid"

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_repeated_saves_preserve_new_project_identity_and_recovery(self):
        session = ProgressionSession(initial_chords=["Cmaj7", "Am7", "Dm7", "G7"])
        session.save_to_file(self.project_file)
        first = json.loads(self.project_file.read_text(encoding="utf-8"))
        session.set_chord(0, "Cmaj7/E")
        session.save_to_file(self.project_file)
        second = json.loads(self.project_file.read_text(encoding="utf-8"))
        self.assertEqual(second["project_id"], first["project_id"])
        self.assertEqual(second["metadata"]["created_at"], first["metadata"]["created_at"])

        # A readable but musically invalid primary file must accept its own backup.
        second["tracks"][0]["events"][0]["payload"] = "invalid chord"
        self.project_file.write_text(json.dumps(second), encoding="utf-8")
        session.load_from_file(self.project_file)
        self.assertTrue(session.last_load_recovered_from_backup)
        self.assertEqual(session.chords, ["Cmaj7", "Am7", "Dm7", "G7"])
        self.assertFalse(session.is_dirty)

    def test_duplicate_copies_written_symbol_and_duration_without_shifting_overlap(self):
        session = ProgressionSession(initial_chords=["Bmaj7", "H"], convention="DE")
        controller = ProgressionSessionController(session)
        session.set_chord_event_timing(0, 120, 721)
        session.set_chord_event_timing(1, 920, 480)
        before = session.state

        self.assertEqual(controller.duplicate_chord_event(0), 1)

        self.assertEqual(session.chords, ["Bmaj7", "Bmaj7", "H"])
        self.assertEqual(session.state.chord_event_timings, [(120, 721), (841, 721), (920, 480)])
        duplicated = session.state
        self.assertEqual(controller.revision, 1)
        controller.undo()
        self.assertEqual(session.state, before)
        controller.redo()
        self.assertEqual(session.state, duplicated)

    def test_split_preserves_original_span_and_roundtrips_odd_duration(self):
        session = ProgressionSession(initial_chords=["C", "G"])
        controller = ProgressionSessionController(session)
        session.set_chord_event_timing(1, 0, 961)
        before = session.state

        self.assertEqual(controller.split_chord_event(1), 2)

        self.assertEqual(session.chords, ["C", "G", "G"])
        self.assertEqual(session.state.chord_event_timings, [(0, 1920), (0, 480), (480, 481)])
        split = session.state
        self.assertEqual(controller.revision, 1)
        controller.undo()
        self.assertEqual(session.state, before)
        controller.redo()
        self.assertEqual(session.state, split)
        controller.save(self.project_file)
        reopened = ProgressionSessionController()
        reopened.load(self.project_file)
        self.assertEqual(reopened.session.state, split)

    def test_rejected_event_edits_preserve_revision_and_undo(self):
        session = ProgressionSession(initial_chords=["C"])
        session.set_chord_event_timing(0, 60, 1)
        controller = ProgressionSessionController(session)
        before = session.state

        with self.assertRaises(ValueError):
            controller.split_chord_event(0)
        with self.assertRaises(IndexError):
            controller.duplicate_chord_event(-1)

        self.assertEqual(session.state, before)
        self.assertEqual(controller.revision, 0)
        controller.undo()
        self.assertEqual(session.get_chord_event_timing(0), (0, 1920))

    def test_export_emits_separate_attacks_after_split_and_duplicate(self):
        session = ProgressionSession(initial_chords=["C", "G"])
        controller = ProgressionSessionController(session)
        controller.split_chord_event(0)
        controller.duplicate_chord_event(1)

        controller.export_midi(self.midi_file)

        midi = MidiFile.from_bytes(self.midi_file.read_bytes())
        chord_events = midi.tracks[1].raw_events
        attacks = [
            event.abs_tick for event in chord_events
            if event.msg_bytes[0] & 0xF0 == 0x90 and event.msg_bytes[2] > 0
        ]
        self.assertEqual(sorted(set(attacks)), [0, 960, 1920])
        self.assertEqual(attacks.count(0), 4)
        self.assertEqual(attacks.count(960), 4)
        self.assertEqual(attacks.count(1920), 8)

    def test_session_midi_export_forwards_options_and_preserves_defaults(self):
        session = ProgressionSession(
            initial_chords=["C", "G", "Am", "F"],
            key_root="C",
            is_minor=False,
            convention="INT",
        )
        controller = ProgressionSessionController(session)
        output = self.midi_file
        with patch(
            "src.steps.progression.session.MidiExportService.export_progression_adr017",
            return_value=output,
        ) as export:
            result = controller.export_midi(
                output,
                voicing_type="ROOTLESS",
                note_duration_mode="PERCENT_95",
                smf_format=0,
            )

        self.assertEqual(result, output)
        self.assertEqual(export.call_args.kwargs["voicing_type"], "ROOTLESS")
        self.assertEqual(export.call_args.kwargs["note_duration_mode"], "PERCENT_95")
        self.assertEqual(export.call_args.kwargs["smf_format"], 0)

        with patch(
            "src.steps.progression.session.MidiExportService.export_progression_adr017",
            return_value=output,
        ) as export:
            session.export_midi_file(output)

        self.assertEqual(export.call_args.kwargs["voicing_type"], "CLOSE")
        self.assertEqual(export.call_args.kwargs["note_duration_mode"], "FIXED_GAP")
        self.assertEqual(export.call_args.kwargs["smf_format"], 1)

    def test_next_chord_controller_accepts_apply_rejects_invalid_and_undoes(self):
        session = ProgressionSession(
            initial_chords=["C", "G", "Am", "F"],
            key_root="C",
            is_minor=False,
            convention="INT",
        )
        controller = ProgressionSessionController(session)

        recommendations = controller.explore_next(1)
        candidate = next(r for r in recommendations if r.candidate_symbol == "C")

        applied = controller.apply_next_recommendation(1, candidate.candidate_symbol)

        self.assertEqual(applied.candidate_symbol, "C")
        self.assertEqual(session.chords, ["C", "G", "C", "Am", "F"])
        for index, (start, duration) in enumerate(session.state.chord_event_timings):
            self.assertGreaterEqual(start, 0)
            self.assertGreater(duration, 0)
            if index:
                previous_start, previous_duration = session.state.chord_event_timings[index - 1]
                self.assertGreaterEqual(start, previous_start + previous_duration)

        controller.undo()
        self.assertEqual(session.chords, ["C", "G", "Am", "F"])
        controller.redo()
        self.assertEqual(session.chords, ["C", "G", "C", "Am", "F"])

        with self.assertRaises(IndexError):
            controller.explore_next(-1)
        with self.assertRaises(IndexError):
            controller.explore_next(len(session.chords))
        with self.assertRaises(ValueError):
            controller.apply_next_recommendation(1, "NotARecommendation")

    def test_next_chord_distinguishes_duplicate_symbols_and_rejects_stale_context(self):
        controller = ProgressionSessionController()
        initial = controller.explore_next(1)[0]
        duplicate = replace(initial, source_id="other-source")
        previous_revision = controller.revision
        controller.set_context("C", True, 120)
        with patch.object(controller.session, "explore_next_chords", return_value=[initial, duplicate]):
            with self.assertRaisesRegex(ValueError, "changed"):
                controller.apply_next_recommendation(
                    1, duplicate.candidate_symbol, selected=duplicate,
                    expected_revision=previous_revision,
                )
            self.assertEqual(len(controller.session.chords), 4)
            applied = controller.apply_next_recommendation(
                1, duplicate.candidate_symbol, selected=duplicate,
                expected_revision=controller.revision,
            )
        self.assertEqual(applied, duplicate)

    def test_e2e_four_chord_vertical_slice(self):
        # 1. Initialize session with 4 chords (C - G - Am - F) in C-Major
        session = ProgressionSession(
            initial_chords=["C", "G", "Am", "F"],
            key_root="C",
            is_minor=False,
            convention="INT",
            bpm=120.0
        )
        controller = ProgressionSessionController(session)
        
        # Setup listener to verify observable UI notifications
        notifications = []
        controller.add_listener(lambda: notifications.append(1))

        vm0 = controller.get_view_model()
        self.assertEqual(vm0["chords"], ["C", "G", "Am", "F"])
        self.assertEqual(vm0["key_root"], "C")
        self.assertFalse(vm0["is_dirty"])

        # 2. Analyze Roman numerals (I - V - vi - IV) and adjacent voice leading
        analysis0 = vm0["analysis"]
        self.assertEqual(len(analysis0), 4)
        self.assertEqual(analysis0[0]["roman"], "I")
        self.assertEqual(analysis0[1]["roman"], "V")
        self.assertEqual(analysis0[2]["roman"], "vi")
        self.assertEqual(analysis0[3]["roman"], "IV")
        
        # Verify voice leading semitone distances are populated
        self.assertIsNotNone(analysis0[0]["distance_to_next"])
        self.assertIsNotNone(analysis0[1]["distance_to_next"])
        self.assertIsNotNone(analysis0[2]["distance_to_next"])

        # 3. Edit chord 4 to Fm (modal interchange iv in C)
        controller.set_chord(3, "Fm")
        self.assertEqual(len(notifications), 1)
        self.assertEqual(controller.session.chords[3], "Fm")
        self.assertTrue(controller.session.is_dirty)

        analysis1 = controller.get_view_model()["analysis"]
        self.assertEqual(analysis1[3]["roman"], "iv")  # Minor iv

        # 4. Transpose progression by +2 semitones to D-Major (D - A - Bm - Gm)
        controller.transpose(2)
        self.assertEqual(len(notifications), 2)
        self.assertEqual(controller.session.key_root, "D")
        self.assertEqual(controller.session.chords, ["D", "A", "Bm", "Gm"])

        analysis2 = controller.get_view_model()["analysis"]
        self.assertEqual(analysis2[0]["roman"], "I")   # D is now I
        self.assertEqual(analysis2[1]["roman"], "V")   # A is now V
        self.assertEqual(analysis2[2]["roman"], "vi")  # Bm is now vi
        self.assertEqual(analysis2[3]["roman"], "iv")  # Gm is now iv

        # 5. Explore next harmonic continuations from chord index 1 (Dominant A)
        recs = controller.explore_next(1)
        rec_symbols = [r.candidate_symbol for r in recs]
        # Must recommend dominant resolution to D
        self.assertIn("D", rec_symbols)
        # Verify relation types
        relations = {r.relation_type for r in recs}
        self.assertIn("RESOLVES_TO", relations)
        self.assertIn("DOMINANT_OF", relations)

        # 6. Save project atomically to .stepsproj file
        saved_path = controller.save(self.project_file)
        self.assertTrue(saved_path.exists())
        self.assertFalse(controller.session.is_dirty)  # Saved state is clean

        # 7. Mutate state, verify dirty, then Undo back to saved state
        controller.add_chord("Em")
        self.assertEqual(len(controller.session.chords), 5)
        self.assertTrue(controller.session.is_dirty)

        controller.undo()
        self.assertEqual(len(controller.session.chords), 4)
        self.assertFalse(controller.session.is_dirty)  # Restored to clean save point!

        # 8. Reload project from file and verify round-trip identity
        fresh_session = ProgressionSession()
        fresh_controller = ProgressionSessionController(fresh_session)
        fresh_controller.load(self.project_file)

        self.assertEqual(fresh_controller.session.chords, ["D", "A", "Bm", "Gm"])
        self.assertFalse(fresh_controller.session.is_dirty)

        # 9. Export progression to SMF Format 1 MIDI file and verify SMF envelope
        midi_path = fresh_controller.export_midi(self.midi_file)
        self.assertTrue(midi_path.exists())
        self.assertGreater(midi_path.stat().st_size, 100)

        # Verify SMF envelope with independent audit function
        env = envelope(midi_path.read_bytes())
        self.assertEqual(env["format"], 1)
        self.assertEqual(env["tracks"], 3)  # Conductor + Chords + Bass
        self.assertEqual(env["division"], 480)

        # 10. Notifications check
        self.assertGreaterEqual(len(notifications), 5)

    def test_project_roundtrip_preserves_key_notation_and_mode(self):
        session = ProgressionSession(
            initial_chords=["H7", "Em"],
            key_root="E",
            is_minor=True,
            convention="DE",
            bpm=96.0,
            voice_leading_style="POWER_CHORDS",
        )
        session.save_to_file(self.project_file)

        reopened = ProgressionSession()
        reopened.load_from_file(self.project_file)

        self.assertEqual(reopened.chords, ["H7", "Em"])
        self.assertEqual(reopened.key_root, "E")
        self.assertTrue(reopened.is_minor)
        self.assertEqual(reopened.convention, "DE")
        self.assertEqual(reopened.bpm, 96.0)
        self.assertEqual(reopened.voice_leading_style, "POWER_CHORDS")
        self.assertFalse(reopened.is_dirty)

    def test_project_without_new_key_metadata_uses_legacy_defaults(self):
        project = Project(metadata={})
        save_project(project, self.project_file)

        reopened = ProgressionSession()
        reopened.load_from_file(self.project_file)

        self.assertEqual(reopened.key_root, "C")
        self.assertFalse(reopened.is_minor)
        self.assertEqual(reopened.voice_leading_style, "CONTEMPORARY_POP")

    def test_invalid_project_chord_does_not_replace_current_session(self):
        invalid_project = Project(
            tracks=[
                {
                    "track_id": "trk_chords",
                    "track_type": "CHORDS",
                    "name": "Invalid Chords",
                    "channel": 0,
                    "events": [
                        {"start_tick": 0, "duration_ticks": 480, "payload": "not-a-chord"}
                    ],
                }
            ]
        )
        save_project(invalid_project, self.project_file)
        session = ProgressionSession(initial_chords=["Am", "F"], key_root="A", is_minor=True)

        with self.assertRaises(CorruptedProjectError):
            session.load_from_file(self.project_file)

        self.assertEqual(session.chords, ["Am", "F"])
        self.assertEqual(session.key_root, "A")
        self.assertTrue(session.is_minor)


if __name__ == "__main__":
    unittest.main()
