"""Regression coverage for progression-session tempo-map fidelity."""

from __future__ import annotations

import tempfile
import unittest
from dataclasses import asdict
from pathlib import Path

from src.steps.midi.smf_parser import SMFParser
from src.steps.models.timeline import TempoPoint
from src.steps.progression.session import ProgressionSession
from src.steps.storage.project_io import Project, load_project_with_status, save_project


class ProgressionTempoIntegrityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.root = Path(self.temp_dir.name)

    def _project(self, *, time_settings: dict | None = None) -> Project:
        return Project(
            title="Tempo map round-trip",
            metadata={
                "key_root": "C",
                "is_minor": False,
                "voice_leading_style": "CONTEMPORARY_POP",
            },
            time_settings=time_settings or {
                "ppq": 480,
                "time_signature": {"numerator": 4, "denominator": 4},
                "tempo_bpm": 120.0,
                "tempo_points": [{"start_tick": 0, "bpm": 120.0}],
            },
            tracks=[{
                "track_id": "trk_chords",
                "track_type": "CHORDS",
                "name": "Chords",
                "channel": 0,
                "events": [
                    {"start_tick": 3600, "duration_ticks": 960, "payload": "C"},
                ],
            }],
        )

    def _save_source(self, project: Project, name: str = "source.stepsproj") -> Path:
        path = self.root / name
        save_project(project, path)
        return path

    def _session_with_map(self, points: list[tuple[int, float]]) -> ProgressionSession:
        source = self._save_source(self._project(time_settings={
            "ppq": 480,
            "time_signature": {"numerator": 4, "denominator": 4},
            "tempo_bpm": points[0][1],
            "tempo_points": [
                {"start_tick": tick, "bpm": bpm} for tick, bpm in points
            ],
        }))
        session = ProgressionSession()
        session.load_from_file(source)
        return session

    def test_legacy_scalar_tempo_becomes_zero_tick_map(self):
        source = self._save_source(self._project(time_settings={
            "ppq": 480,
            "time_signature": {"numerator": 4, "denominator": 4},
            "tempo_bpm": 96.5,
        }))

        session = ProgressionSession()
        session.load_from_file(source)

        self.assertEqual(session.bpm, 96.5)
        self.assertEqual(session.state.tempo_points, (TempoPoint(0, 96.5),))

    def test_one_point_map_round_trips_and_remains_consistent_with_scalar(self):
        session = self._session_with_map([(0, 96.5)])
        destination = self.root / "one-point-roundtrip.stepsproj"

        session.save_to_file(destination)
        saved = load_project_with_status(destination).project

        self.assertEqual(saved.time_settings["tempo_bpm"], 96.5)
        self.assertEqual(saved.time_settings["tempo_points"], [{"start_tick": 0, "bpm": 96.5}])
        self.assertEqual(saved.tracks[0]["events"][0]["start_tick"], 3600)
        self.assertEqual(saved.tracks[0]["events"][0]["duration_ticks"], 960)

    def test_multi_point_map_and_event_timing_survive_load_save_reopen(self):
        expected = [(0, 120.0), (3840, 60.0), (7680, 90.0)]
        session = self._session_with_map(expected)
        destination = self.root / "multi-point-roundtrip.stepsproj"

        session.save_to_file(destination)
        saved = load_project_with_status(destination).project
        reopened = ProgressionSession()
        reopened.load_from_file(destination)

        self.assertEqual(
            [(point.start_tick, point.bpm) for point in session.state.tempo_points],
            expected,
        )
        self.assertEqual(
            [(point["start_tick"], point["bpm"]) for point in saved.time_settings["tempo_points"]],
            expected,
        )
        self.assertEqual(
            asdict(session.state)["tempo_points"],
            tuple({"start_tick": tick, "bpm": bpm} for tick, bpm in expected),
        )
        self.assertEqual(reopened.state.tempo_points, session.state.tempo_points)
        self.assertEqual(reopened.bpm, 120.0)
        self.assertEqual(reopened.state.chord_event_timings, [(3600, 960)])
        self.assertEqual(reopened.state.ppq, 480)
        self.assertEqual(reopened.time_signature, (4, 4))

    def test_save_preserves_project_identity_metadata_and_non_chord_tracks(self):
        project = self._project(time_settings={
            "ppq": 480,
            "time_signature": {"numerator": 4, "denominator": 4},
            "tempo_bpm": 120.0,
            "tempo_points": [{"start_tick": 0, "bpm": 120.0}],
        })
        project.project_id = "preserve-project-id"
        project.metadata["author"] = "Original author"
        project.metadata["description"] = "Keep this project context"
        project.metadata["custom_metadata"] = {"source": "owner"}
        project.tracks.append({
            "track_id": "trk_melody",
            "track_type": "MELODY",
            "name": "Melody",
            "channel": 1,
            "custom_track_value": "preserve",
            "events": [
                {"start_tick": 240, "duration_ticks": 120, "payload": 72},
            ],
        })
        source = self._save_source(project)
        session = ProgressionSession()
        session.load_from_file(source)
        destination = self.root / "preserve-project-context.stepsproj"

        session.save_to_file(destination)
        saved = load_project_with_status(destination).project

        self.assertEqual(saved.project_id, "preserve-project-id")
        self.assertEqual(saved.metadata["author"], "Original author")
        self.assertEqual(saved.metadata["description"], "Keep this project context")
        self.assertEqual(saved.metadata["custom_metadata"], {"source": "owner"})
        self.assertEqual(len(saved.tracks), 2)
        self.assertEqual(saved.tracks[1]["custom_track_value"], "preserve")
        self.assertEqual(
            saved.tracks[1]["events"],
            [{"start_tick": 240, "duration_ticks": 120, "payload": 72}],
        )

    def test_tick_zero_map_value_is_authoritative_over_legacy_scalar(self):
        source = self.root / "mismatched-scalar.stepsproj"
        project = self._project(time_settings={
            "ppq": 480,
            "time_signature": {"numerator": 4, "denominator": 4},
            "tempo_bpm": 120.0,
            "tempo_points": [
                {"start_tick": 0, "bpm": 90.0},
                {"start_tick": 1920, "bpm": 60.0},
            ],
        })
        save_project(project, source)
        session = ProgressionSession()
        session.load_from_file(source)
        destination = self.root / "consistent-scalar.stepsproj"

        session.save_to_file(destination)
        saved_time = load_project_with_status(destination).project.time_settings

        self.assertEqual(session.bpm, 90.0)
        self.assertEqual(saved_time["tempo_bpm"], 90.0)
        self.assertEqual(saved_time["tempo_points"][0], {"start_tick": 0, "bpm": 90.0})

    def test_invalid_storage_tempo_map_uses_storage_contract_fallback(self):
        source = self._save_source(self._project(time_settings={
            "ppq": 480,
            "time_signature": {"numerator": 4, "denominator": 4},
            "tempo_bpm": 110.0,
            "tempo_points": [
                {"start_tick": 0, "bpm": 110.0},
                {"start_tick": 1920, "bpm": 401.0},
            ],
        }))
        loaded = load_project_with_status(source)
        session = ProgressionSession()
        session.load_from_file(source)

        self.assertIn("MIG-006 normalize-time-settings", loaded.migrations)
        self.assertEqual(session.bpm, 110.0)
        self.assertEqual(session.state.tempo_points, (TempoPoint(0, 110.0),))

    def test_global_bpm_change_scales_map_and_undo_redo_restores_full_map(self):
        session = self._session_with_map([(0, 120.0), (3840, 60.0), (7680, 90.0)])

        session.set_context("C", False, 90.0)
        self.assertEqual(
            [(point.start_tick, point.bpm) for point in session.state.tempo_points],
            [(0, 90.0), (3840, 45.0), (7680, 67.5)],
        )
        session.undo()
        self.assertEqual(
            [(point.start_tick, point.bpm) for point in session.state.tempo_points],
            [(0, 120.0), (3840, 60.0), (7680, 90.0)],
        )
        session.redo()
        self.assertEqual(session.bpm, 90.0)
        self.assertEqual(
            [(point.start_tick, point.bpm) for point in session.state.tempo_points],
            [(0, 90.0), (3840, 45.0), (7680, 67.5)],
        )

    def test_out_of_range_scaled_point_rejects_bpm_change_atomically(self):
        session = self._session_with_map([(0, 120.0), (3840, 300.0)])
        before = session.state

        with self.assertRaisesRegex(ValueError, "20–400 BPM"):
            session.set_context("D", True, 200.0)

        self.assertEqual(session.state, before)
        self.assertIsNot(session.state, before)
        self.assertEqual(session.bpm, 120.0)
        self.assertEqual(
            [(point.start_tick, point.bpm) for point in session.state.tempo_points],
            [(0, 120.0), (3840, 300.0)],
        )
        self.assertFalse(session.can_undo)
        self.assertFalse(session.is_dirty)

    def test_session_midi_export_writes_the_full_tempo_map(self):
        expected = [(0, 120.0), (3840, 60.0), (7680, 90.0)]
        session = self._session_with_map(expected)
        output = self.root / "session-export.mid"

        session.export_midi_file(output)
        parsed = SMFParser.parse(output.read_bytes())

        self.assertEqual(parsed.division, 480)
        self.assertEqual(parsed.tempos, expected)


if __name__ == "__main__":
    unittest.main()
