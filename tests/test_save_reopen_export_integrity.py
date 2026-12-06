"""E11-B7 regressions for saving, reopening and exporting a STEPS project.

The cases cover the integrated path behind the desktop actions: a session is
saved, reopened in a fresh session and exported as MIDI. They also pin the
failure paths that must not lose data: backups of other projects, backup
ordering, failed serialization or publication, file permissions, and note-on
events without a matching note-off.

Results are automated evidence on artificial data. The native export and DAW
import stay with the manual MIDI protocol and the owner acceptance.
"""

from __future__ import annotations

import errno
import json
import os
import shutil
import stat
import tempfile
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

from src.steps.midi.export_service import ADR017_VOICINGS, MidiExportService
from src.steps.midi.smf_parser import ParsedSMF, SMFParser
from src.steps.models.timeline import TempoPoint
from src.steps.progression.session import ProgressionSession
from src.steps.storage import (
    CorruptedProjectError,
    Project,
    StorageError,
    list_backups,
    load_project_with_status,
    save_project,
)
from src.steps.storage.atomic import BACKUP_DIR_NAME, atomic_write_json


def _note_balance(smf: ParsedSMF) -> dict[str, list]:
    """Replay every track and report note-offs without a note-on and notes left sounding."""
    report: dict[str, list] = {"orphan_offs": [], "hanging": [], "eot_before_off": []}
    for track in smf.tracks:
        sounding: Counter[tuple[int, int]] = Counter()
        last_note_tick = 0
        end_of_track_tick = None
        for event in track.events:
            if event.event_type == "meta" and event.meta_type == 0x2F:
                end_of_track_tick = event.abs_tick
                continue
            is_on = event.event_type == "note_on" and event.data2
            is_off = event.event_type == "note_off" or (
                event.event_type == "note_on" and not event.data2
            )
            if not (is_on or is_off):
                continue
            key = (event.channel, event.data1)
            last_note_tick = max(last_note_tick, event.abs_tick)
            if is_on:
                sounding[key] += 1
            elif sounding[key]:
                sounding[key] -= 1
            else:
                report["orphan_offs"].append((track.track_index, event.abs_tick, key))
        report["hanging"].extend(
            (track.track_index, key) for key, count in sounding.items() if count
        )
        if end_of_track_tick is not None and end_of_track_tick < last_note_tick:
            report["eot_before_off"].append((track.track_index, end_of_track_tick))
    return report


class _TempDirTestCase(unittest.TestCase):
    def setUp(self) -> None:
        temp_dir = tempfile.TemporaryDirectory(prefix="steps_b7_")
        self.addCleanup(temp_dir.cleanup)
        self.root = Path(temp_dir.name)

    def assert_balanced(self, path: Path) -> ParsedSMF:
        smf = SMFParser.parse(path.read_bytes())
        report = _note_balance(smf)
        self.assertEqual(report, {"orphan_offs": [], "hanging": [], "eot_before_off": []})
        return smf


class BackupIsolationTests(_TempDirTestCase):
    """Backups belong to exactly one project file."""

    def test_recovery_never_loads_a_backup_of_a_project_with_a_dotted_name(self):
        song = self.root / "song.stepsproj"
        sibling = self.root / "song.v2.stepsproj"
        save_project(Project(title="Song"), song)
        save_project(Project(title="Song"), song)
        for index in range(3):
            save_project(Project(title=f"Sibling {index}"), sibling)

        song.write_text('{"truncated', encoding="utf-8")
        result = load_project_with_status(song)

        self.assertTrue(result.recovered_from_backup)
        self.assertEqual(result.project.title, "Song")
        self.assertTrue(result.backup_path.name.startswith("song.stepsproj."))

    def test_recovery_fails_instead_of_using_another_projects_backup(self):
        song = self.root / "song.stepsproj"
        sibling = self.root / "song.v2.stepsproj"
        save_project(Project(title="Song"), song)
        save_project(Project(title="Sibling"), sibling)
        save_project(Project(title="Sibling"), sibling)

        song.write_text("", encoding="utf-8")

        with self.assertRaises(CorruptedProjectError):
            load_project_with_status(song)

    def test_projects_sharing_a_stem_keep_separate_backups(self):
        project_file = self.root / "song.stepsproj"
        json_file = self.root / "song.json"
        save_project(Project(title="Project"), project_file)
        save_project(Project(title="Project"), project_file)
        for index in range(4):
            save_project(Project(title=f"JSON {index}"), json_file, max_backups=2)

        self.assertEqual(len(list_backups(project_file)), 1)
        self.assertEqual(len(list_backups(json_file)), 2)
        project_file.write_text("{", encoding="utf-8")
        self.assertEqual(load_project_with_status(project_file).project.title, "Project")

    def test_rotation_keeps_other_projects_backups(self):
        song = self.root / "song.stepsproj"
        sibling = self.root / "song.v2.stepsproj"
        save_project(Project(title="Sibling"), sibling)
        save_project(Project(title="Sibling"), sibling)
        sibling_backups = list_backups(sibling)

        for index in range(6):
            save_project(Project(title=f"Song {index}"), song, max_backups=2)

        self.assertEqual(list_backups(sibling), sibling_backups)
        self.assertEqual(len(list_backups(song)), 2)

    def test_rotation_orders_by_backup_name_not_modification_time(self):
        song = self.root / "song.stepsproj"
        for index in range(4):
            save_project(Project(title=f"Version {index}"), song, max_backups=5)
        # copy2 keeps the source mtime; make the newest backup look oldest.
        backups = list_backups(song)
        for offset, backup in enumerate(backups):
            os.utime(backup, (1_000_000 + offset, 1_000_000 + offset))

        save_project(Project(title="Version 4"), song, max_backups=2)

        remaining = list_backups(song)
        self.assertEqual(len(remaining), 2)
        titles = [json.loads(path.read_text(encoding="utf-8"))["title"] for path in remaining]
        self.assertEqual(titles, ["Version 3", "Version 2"])

    def test_ambiguous_legacy_backups_require_explicit_recovery(self):
        song = self.root / "song.stepsproj"
        backup_dir = self.root / BACKUP_DIR_NAME
        backup_dir.mkdir()
        legacy = backup_dir / "song.20200101_000000_000000.bak"
        legacy.write_text(json.dumps(Project(title="Legacy").to_dict()), encoding="utf-8")
        # A legacy backup of song.stepsproj.json can look like a current
        # backup of song.stepsproj if both formats share a directory.
        unrelated = backup_dir / "song.stepsproj.20200101_000000_000000.bak"
        unrelated.write_text(json.dumps(Project(title="Other").to_dict()), encoding="utf-8")

        song.write_text("{", encoding="utf-8")
        for path in (song, self.root / "song.json"):
            path.write_text("{", encoding="utf-8")
            with self.assertRaises(CorruptedProjectError):
                load_project_with_status(path)
            self.assertEqual(list_backups(path), [])

        manual_copy = self.root / "legacy-recovered.stepsproj"
        shutil.copyfile(legacy, manual_copy)
        session = ProgressionSession()
        session.load_from_file(manual_copy)
        self.assertEqual(session.state.title, "Legacy")

        for index in range(4):
            save_project(Project(title=f"New {index}"), song, max_backups=1)
        self.assertTrue(legacy.exists())
        self.assertTrue(unrelated.exists())
        self.assertNotIn(unrelated, list_backups(song))

    def test_session_recovers_only_a_valid_backup_with_the_same_id(self):
        song = self.root / "song.stepsproj"
        project = Project(title="Expected", project_id="original")
        project.tracks[0]["events"] = [{"payload": "C"}]
        save_project(project, song)
        project.tracks[0]["events"][0]["payload"] = "Broken"
        save_project(project, song)
        save_project(Project(title="Unrelated"), song)
        save_project(project, song)
        corrupt_bytes = song.read_bytes()

        session = ProgressionSession()
        session.load_from_file(song)

        self.assertTrue(session.last_load_recovered_from_backup)
        self.assertEqual(session.last_loaded_backup_path, list_backups(song.resolve())[-1])
        self.assertEqual(session.chords, ["C"])
        self.assertEqual(song.read_bytes(), corrupt_bytes)

    def test_session_rejects_mismatched_backup_and_keeps_current_state(self):
        song = self.root / "song.stepsproj"
        save_project(Project(title="Unrelated"), song)
        damaged = Project(title="Damaged")
        damaged.tracks[0]["events"] = [{"payload": "Broken"}]
        save_project(damaged, song)
        session = ProgressionSession(initial_chords=["Am"], title="Open")

        with self.assertRaises(CorruptedProjectError):
            session.load_from_file(song)
        self.assertEqual(session.chords, ["Am"])
        self.assertFalse(session.last_load_recovered_from_backup)


class FailedSaveTests(_TempDirTestCase):
    """A failed save leaves the previous file and its backup history untouched."""

    def _snapshot(self, path: Path) -> tuple[bytes, list[tuple[str, bytes]]]:
        return path.read_bytes(), [(b.name, b.read_bytes()) for b in list_backups(path)]

    def test_unserializable_data_neither_writes_nor_rotates_backups(self):
        song = self.root / "song.stepsproj"
        for index in range(3):
            save_project(Project(title=f"Version {index}"), song, max_backups=2)
        before = self._snapshot(song)

        for bad in ({"tempo": float("nan")}, {"value": object()}):
            with self.subTest(bad=bad):
                for _attempt in range(3):
                    with self.assertRaises(StorageError):
                        atomic_write_json(song, bad, max_backups=2)
                self.assertEqual(self._snapshot(song), before)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()),
                         sorted([".song.stepsproj.lock.guard", BACKUP_DIR_NAME, "song.stepsproj"]))

    def test_failed_publish_keeps_previous_file_and_removes_temp_file(self):
        song = self.root / "song.stepsproj"
        save_project(Project(title="Kept"), song)
        original = song.read_bytes()

        for operation in ("fsync", "replace"):
            with self.subTest(operation=operation), patch(
                f"src.steps.storage.atomic.os.{operation}",
                side_effect=OSError(errno.ENOSPC, "injected failure"),
            ), self.assertRaises(StorageError) as raised:
                save_project(Project(title="Lost"), song)
            self.assertIsInstance(raised.exception.__cause__, OSError)
            self.assertEqual(song.read_bytes(), original)
            self.assertFalse(list(self.root.glob(".song.stepsproj.*.tmp")))

        self.assertEqual(load_project_with_status(song).project.title, "Kept")

    def test_repeated_failures_preserve_full_history_until_successful_retry(self):
        song = self.root / "song.stepsproj"
        for index in range(4):
            save_project(Project(title=f"Version {index}"), song, max_backups=3)
        before = self._snapshot(song)
        replace = os.replace

        def fail_target_replace(source, destination):
            if Path(destination) == song.resolve():
                raise OSError(errno.ENOSPC, "injected project replacement failure")
            return replace(source, destination)

        for module, operation, failure in (
            ("os", "fsync", OSError(errno.ENOSPC, "injected fsync failure")),
            ("os", "replace", fail_target_replace),
            ("tempfile", "mkstemp", OSError(errno.ENOSPC, "injected creation failure")),
        ):
            with self.subTest(operation=operation), patch(
                f"src.steps.storage.atomic.{module}.{operation}", side_effect=failure,
            ):
                for _attempt in range(3):
                    with self.assertRaises(StorageError):
                        save_project(Project(title="Candidate"), song, max_backups=3)
                    self.assertEqual(self._snapshot(song), before)
                    self.assertFalse(list(self.root.rglob("*.tmp")))
        save_project(Project(title="Committed"), song, max_backups=3)
        self.assertEqual(load_project_with_status(song).project.title, "Committed")
        _, after = self._snapshot(song)
        self.assertEqual(after[0][1], before[0])
        self.assertEqual(after[1:], before[1][:-1])

    def test_session_save_failure_keeps_session_dirty_and_file_intact(self):
        path = self.root / "session.stepsproj"
        session = ProgressionSession(initial_chords=["C", "F"], title="Session")
        session.save_to_file(path)
        original = path.read_bytes()
        session.add_chord("G")
        self.assertTrue(session.is_dirty)

        with patch(
            "src.steps.storage.atomic.os.replace",
            side_effect=OSError(errno.EACCES, "injected failure"),
        ), self.assertRaises(StorageError):
            session.save_to_file(path)

        self.assertTrue(session.is_dirty)
        self.assertEqual(path.read_bytes(), original)
        session.save_to_file(path)
        self.assertFalse(session.is_dirty)
        reopened = ProgressionSession()
        reopened.load_from_file(path)
        self.assertEqual(reopened.chords, ["C", "F", "G"])

    @unittest.skipIf(os.name == "nt", "POSIX permission bits")
    def test_save_keeps_existing_file_permissions(self):
        song = self.root / "song.stepsproj"
        save_project(Project(title="First"), song)
        song.chmod(0o644)

        save_project(Project(title="Second"), song)

        self.assertEqual(stat.S_IMODE(song.stat().st_mode), 0o644)

    def test_completed_save_syncs_the_parent_directory(self):
        song = self.root / "song.stepsproj"
        with patch("src.steps.storage.atomic._fsync_directory") as sync:
            save_project(Project(title="Durable"), song)
        sync.assert_called_once_with(song.resolve().parent)


class SaveReopenExportTests(_TempDirTestCase):
    """Integrated save → reopen → MIDI export on the session used by the desktop app."""

    TEMPO_MAP = [(0, 96.0), (3840, 132.0), (7680, 72.5)]

    def _authored_session(self, convention: str = "INT") -> ProgressionSession:
        chords = ["C", "Am7", "Fmaj7", "G7"] if convention == "INT" else ["C", "Am7", "Fmaj7", "H7"]
        events = [
            {"start_tick": 0, "duration_ticks": 1920, "payload": chords[0]},
            {"start_tick": 1920, "duration_ticks": 960, "payload": chords[1]},
            {"start_tick": 2880, "duration_ticks": 2880, "payload": chords[2]},
            {"start_tick": 7680, "duration_ticks": 1920, "payload": chords[3]},
        ]
        source = self.root / f"authored_{convention}.stepsproj"
        save_project(Project(
            title="Größe & Tempo – E11-B7",
            notation_convention=convention,
            metadata={"key_root": "E" if convention == "INT" else "E", "is_minor": True,
                      "voice_leading_style": "CONTEMPORARY_POP"},
            time_settings={
                "ppq": 480,
                "time_signature": {"numerator": 3, "denominator": 4},
                "tempo_bpm": self.TEMPO_MAP[0][1],
                "tempo_points": [{"start_tick": t, "bpm": b} for t, b in self.TEMPO_MAP],
            },
            tracks=[{"track_id": "trk_chords", "track_type": "CHORDS", "name": "Chords",
                     "channel": 0, "events": events}],
        ), source)
        session = ProgressionSession()
        session.load_from_file(source)
        return session

    def test_reopened_session_matches_saved_state_in_both_notations(self):
        for convention in ("INT", "DE"):
            with self.subTest(convention=convention):
                session = self._authored_session(convention)
                path = self.root / f"saved_{convention}.stepsproj"
                session.save_to_file(path)
                reopened = ProgressionSession()
                reopened.load_from_file(path)

                self.assertEqual(reopened.chords, session.chords)
                self.assertEqual(reopened.convention, convention)
                self.assertEqual(reopened.state.chord_event_timings,
                                 session.state.chord_event_timings)
                self.assertEqual(reopened.state.tempo_points, session.state.tempo_points)
                self.assertEqual(reopened.time_signature, (3, 4))
                self.assertEqual((reopened.key_root, reopened.is_minor), ("E", True))
                self.assertEqual(reopened.state.title, "Größe & Tempo – E11-B7")
                self.assertFalse(reopened.is_dirty)
                self.assertFalse(reopened.last_load_recovered_from_backup)

    def test_export_after_reopen_carries_tempo_map_timing_and_balanced_notes(self):
        session = self._authored_session()
        path = self.root / "roundtrip.stepsproj"
        session.save_to_file(path)
        reopened = ProgressionSession()
        reopened.load_from_file(path)

        for smf_format in (1, 0):
            with self.subTest(smf_format=smf_format):
                before = reopened.export_midi_file(self.root / f"before_{smf_format}.mid",
                                                   smf_format=smf_format)
                again = ProgressionSession()
                again.load_from_file(path)
                after = again.export_midi_file(self.root / f"after_{smf_format}.mid",
                                               smf_format=smf_format)
                # Reopening must not change a single exported byte.
                self.assertEqual(before.read_bytes(), after.read_bytes())

                smf = self.assert_balanced(after)
                self.assertEqual(smf.division, 480)
                self.assertEqual([(t, round(b, 3)) for t, b in smf.tempos],
                                 [(t, b) for t, b in self.TEMPO_MAP])
                self.assertEqual([sig[:3] for sig in smf.time_signatures][0], (0, 3, 4))
                chord_starts = sorted({n.start_tick for n in smf.all_notes if n.channel == 0})
                self.assertEqual(chord_starts, [0, 1920, 2880, 7680])
                bass = sorted((n.start_tick, n.duration_ticks) for n in smf.all_notes
                              if n.channel == 1)
                self.assertEqual(bass, [(0, 1910), (1920, 950), (2880, 2870), (7680, 1910)])
                self.assertEqual(len(smf.all_notes), 4 * 5)

    def test_tempo_edits_survive_save_reopen_and_export(self):
        session = self._authored_session()
        session.set_context(
            key_root=session.key_root, is_minor=session.is_minor, bpm=120.0,
            time_signature=session.time_signature,
        )
        scaled = [(p.start_tick, p.bpm) for p in session.state.tempo_points]
        self.assertEqual(scaled[0], (0, 120.0))
        path = self.root / "tempo_edit.stepsproj"
        session.save_to_file(path)

        reopened = ProgressionSession()
        reopened.load_from_file(path)
        exported = reopened.export_midi_file(self.root / "tempo_edit.mid")

        self.assertEqual([(p.start_tick, p.bpm) for p in reopened.state.tempo_points], scaled)
        self.assertEqual([(t, round(b, 3)) for t, b in SMFParser.parse(exported.read_bytes()).tempos],
                         [(t, round(b, 3)) for t, b in scaled])


class HangingNoteTests(_TempDirTestCase):
    """Every exported note-on is closed by a note-off on the same channel and pitch."""

    PROGRESSIONS = {
        "adjacent": (["C", "Am7", "Dm7", "G7"], None),
        "gapped": (["Cmaj7", "F", "G"], [(0, 960), (1920, 480), (4000, 1920)]),
        # ADR-017 keeps overlapping same-pitch attacks; they must still balance.
        "overlapping": (["C", "C", "Am"], [(0, 1920), (960, 1920), (1500, 1920)]),
        "same_start": (["C", "Am"], [(0, 1920), (0, 960)]),
        "short": (["C", "F"], [(0, 1), (1, 11)]),
    }

    def test_adr017_matrix_has_no_hanging_or_orphan_notes(self):
        for name, (chords, timings) in self.PROGRESSIONS.items():
            for voicing in ADR017_VOICINGS:
                failures = MidiExportService.adr017_voicing_failures(chords)
                if voicing in failures:
                    continue
                for duration in ("FIXED_GAP", "PERCENT_95"):
                    for smf_format in (0, 1):
                        with self.subTest(case=name, voicing=voicing, duration=duration,
                                          smf_format=smf_format):
                            path = MidiExportService.export_progression_adr017(
                                chords, self.root / "matrix.mid",
                                event_timings=timings, voicing_type=voicing,
                                note_duration_mode=duration, smf_format=smf_format,
                                tempo_points=[TempoPoint(0, 90.0), TempoPoint(960, 150.0)],
                            )
                            smf = self.assert_balanced(path)
                            preview = MidiExportService.adr017_export_preview(
                                chords, timings or [(i * 1920, 1920) for i in range(len(chords))],
                                voicing_type=voicing, note_duration_mode=duration,
                            )
                            self.assertEqual(len(smf.all_notes),
                                             preview.chord_notes + preview.bass_notes)

    def test_project_export_of_every_payload_kind_is_balanced(self):
        project = Project(title="Payloads", tracks=[
            {"track_type": "CHORDS", "name": "Chords", "channel": 0, "events": [
                {"start_tick": 0, "duration_ticks": 960, "payload": "C"},
                {"start_tick": 480, "duration_ticks": 960, "payload": "C"},
            ]},
            {"track_type": "MELODY", "name": "Melody", "channel": 2, "events": [
                {"start_tick": 0, "duration_ticks": 240, "payload": 72},
                {"start_tick": 120, "duration_ticks": 240, "payload": [72, 76]},
            ]},
        ])
        project.time_settings["tempo_points"] = [
            {"start_tick": 0, "bpm": 100.0}, {"start_tick": 960, "bpm": 80.0}]
        for smf_format in (0, 1):
            with self.subTest(smf_format=smf_format):
                path = MidiExportService.export_project_to_smf(
                    project, self.root / "payloads.mid", smf_format=smf_format)
                smf = self.assert_balanced(path)
                self.assertEqual(smf.tempos, [(0, 100.0), (960, 80.0)])

    def test_failed_export_leaves_no_partial_or_staging_files(self):
        target = self.root / "export.mid"
        target.write_bytes(b"previous")
        with patch("src.steps.midi.smf.os.replace",
                   side_effect=OSError(errno.ENOSPC, "injected failure")), \
                self.assertRaises(OSError):
            ProgressionSession(initial_chords=["C", "G"]).export_midi_file(target)
        self.assertEqual(target.read_bytes(), b"previous")
        self.assertEqual([p.name for p in self.root.iterdir()], ["export.mid"])

        directory = self.root / "folder.mid"
        directory.mkdir()
        with self.assertRaises(IsADirectoryError):
            ProgressionSession(initial_chords=["C"]).export_midi_file(directory)
        self.assertEqual(list(directory.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
