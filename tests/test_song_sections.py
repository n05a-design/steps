"""Song sections: editing, chord anchoring, project storage and MIDI markers."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from app.ui.session_controller import ProgressionSessionController
from src.steps.midi import MidiFile, decode_vlq
from src.steps.progression.session import ProgressionSession, SectionMarker
from src.steps.storage.project_io import Project, save_project

BAR = 1920


def sections(session: ProgressionSession) -> list[tuple[int, str]]:
    return [(item.start_tick, item.text) for item in session.sections]


def markers(path: Path) -> list[list[tuple[int, str]]]:
    """Return the marker meta events of every track of an exported file."""
    result = []
    for track in MidiFile.from_bytes(path.read_bytes()).tracks:
        found = []
        for event in track.raw_events:
            if event.msg_bytes[:2] == b"\xFF\x06":
                length, size = decode_vlq(event.msg_bytes, 2)
                found.append((event.abs_tick, event.msg_bytes[2 + size:2 + size + length].decode("utf-8")))
        result.append(found)
    return result


class SectionEditing(unittest.TestCase):
    def setUp(self):
        self.session = ProgressionSession(["C", "G", "Am", "F"])

    def test_set_rename_and_remove_are_single_undo_steps(self):
        self.session.set_section(0, "Vers")
        self.session.set_section(2, "Refrain")
        self.assertEqual(sections(self.session), [(0, "Vers"), (2 * BAR, "Refrain")])
        self.session.set_section(2, "Bridge")
        self.assertEqual(self.session.section_at(2), "Bridge")
        self.session.set_section(0, "  ")
        self.assertEqual(sections(self.session), [(2 * BAR, "Bridge")])
        self.session.undo()
        self.session.undo()
        self.assertEqual(sections(self.session), [(0, "Vers"), (2 * BAR, "Refrain")])
        self.session.redo()
        self.assertEqual(self.session.section_at(2), "Bridge")

    def test_unchanged_name_creates_no_history(self):
        self.session.set_section(1, "")
        self.assertFalse(self.session.can_undo)
        self.session.set_section(1, "Vers")
        self.session.undo()
        self.session.redo()
        self.session.set_section(1, " Vers ")
        self.assertFalse(self.session.can_redo)
        self.session.undo()
        self.assertFalse(self.session.can_undo)

    def test_name_is_one_printable_line(self):
        self.session.set_section(0, "Vers\n1\t\x00\ud800 Ä")
        self.assertEqual(self.session.section_at(0), "Vers 1 Ä")

    def test_invalid_targets_are_rejected(self):
        for index in (-1, 4):
            with self.subTest(index=index), self.assertRaises(IndexError):
                self.session.set_section(index, "Vers")
            with self.subTest(index=index), self.assertRaises(IndexError):
                self.session.section_at(index)
        with self.assertRaises(ValueError):
            self.session.set_section(0, None)
        self.assertFalse(self.session.can_undo)


class SectionAnchoring(unittest.TestCase):
    def setUp(self):
        self.session = ProgressionSession(["C", "G", "Am", "F"])
        self.session.set_section(0, "Vers")
        self.session.set_section(2, "Refrain")

    def test_inserting_a_chord_keeps_the_section_on_its_chord(self):
        self.session.add_chord("Dm", position=1)
        self.assertEqual(sections(self.session), [(0, "Vers"), (3 * BAR, "Refrain")])
        self.session.undo()
        self.assertEqual(sections(self.session), [(0, "Vers"), (2 * BAR, "Refrain")])

    def test_retiming_moves_the_section_with_its_chord(self):
        self.session.set_chord_event_timing(2, 2 * BAR + 480, BAR)
        self.assertEqual(self.session.section_at(2), "Refrain")
        self.assertEqual(sections(self.session), [(0, "Vers"), (2 * BAR + 480, "Refrain")])

    def test_section_stays_while_another_chord_still_starts_there(self):
        self.session.set_chord_event_timing(3, 2 * BAR, BAR)
        self.session.set_chord_event_timing(2, 5 * BAR, BAR)
        self.assertEqual(sections(self.session), [(0, "Vers"), (2 * BAR, "Refrain")])

    def test_variation_edit_of_equal_length_moves_sections(self):
        timings = [(index * 960, 960) for index in range(4)]
        self.session.apply_progression_edit(self.session.chords, timings, "C")
        self.assertEqual(sections(self.session), [(0, "Vers"), (1920, "Refrain")])

    def test_appending_duplicating_splitting_and_transposing_keep_sections(self):
        before = sections(self.session)
        self.session.add_chord("Em")
        self.session.append_chords(["G7"])
        self.session.duplicate_chord_event(3)
        self.session.split_chord_event(2)
        self.session.transpose(2)
        self.session.set_notation_convention("DE")
        self.assertEqual(sections(self.session), before)

    def test_removing_the_first_chord_hands_the_section_to_the_next(self):
        self.session.remove_chord(2)
        self.assertEqual(sections(self.session), [(0, "Vers"), (3 * BAR, "Refrain")])
        self.assertEqual(self.session.section_at(2), "Refrain")

    def test_removing_the_only_chord_of_a_section_removes_it(self):
        self.session.set_section(3, "Outro")
        self.session.remove_chord(2)
        self.assertEqual(sections(self.session), [(0, "Vers"), (3 * BAR, "Outro")])
        self.session.undo()
        self.assertEqual(self.session.section_at(2), "Refrain")

    def test_removing_the_last_chord_removes_its_section(self):
        self.session.set_section(3, "Outro")
        self.session.remove_chord(3)
        self.assertEqual(sections(self.session), [(0, "Vers"), (2 * BAR, "Refrain")])


class SectionStorage(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "song.stepsproj"

    def stored_tracks(self) -> list[dict]:
        return json.loads(self.path.read_text(encoding="utf-8"))["tracks"]

    def external_project(self, events: list[dict]) -> None:
        save_project(Project(title="Extern", tracks=[
            {"track_id": "a", "track_type": "ANNOTATIONS", "name": "Notes", "events": events},
            {"track_id": "c", "track_type": "CHORDS", "name": "Chords", "events": [
                {"start_tick": 0, "duration_ticks": BAR, "payload": "C"},
                {"start_tick": BAR, "duration_ticks": BAR, "payload": "G"},
            ]},
        ]), self.path)

    def test_sections_survive_save_and_reopen(self):
        session = ProgressionSession(["C", "G"])
        session.set_section(1, "Übergang 🎵")
        session.save_to_file(self.path)
        reopened = ProgressionSession()
        reopened.load_from_file(self.path)
        self.assertEqual(sections(reopened), [(BAR, "Übergang 🎵")])
        self.assertFalse(reopened.is_dirty)

    def test_project_without_sections_gets_no_extra_track(self):
        ProgressionSession(["C"]).save_to_file(self.path)
        self.assertEqual([track["track_type"] for track in self.stored_tracks()], ["CHORDS"])

    def test_unchanged_external_annotations_are_preserved_exactly(self):
        events = [
            {"event_id": "x", "start_tick": 0, "duration_ticks": 960, "payload": " Intro ", "color": "red"},
            {"start_tick": 40, "duration_ticks": 1, "payload": {"note": 1}},
            {"start_tick": 50, "duration_ticks": 1, "payload": "  "},
        ]
        self.external_project(events)
        session = ProgressionSession()
        session.load_from_file(self.path)
        self.assertEqual(sections(session), [(0, "Intro")])
        session.set_chord(0, "Am")
        session.save_to_file(self.path)
        self.assertEqual(self.stored_tracks()[0]["events"], events)

    def test_edits_keep_foreign_events_and_event_metadata(self):
        foreign = {"start_tick": 40, "duration_ticks": 1, "payload": {"note": 1}}
        self.external_project([
            {"event_id": "x", "start_tick": 0, "duration_ticks": 960, "payload": "Intro"}, foreign,
        ])
        session = ProgressionSession()
        session.load_from_file(self.path)
        session.set_section(0, "Vers")
        session.set_section(1, "Refrain")
        session.save_to_file(self.path)
        tracks = self.stored_tracks()
        self.assertEqual(len(tracks), 2)
        self.assertEqual(tracks[0]["events"], [
            {"event_id": "x", "start_tick": 0, "duration_ticks": 960, "payload": "Vers"}, foreign,
            {"start_tick": BAR, "duration_ticks": 1, "payload": "Refrain"},
        ])

    def test_moved_section_keeps_its_event_metadata(self):
        self.external_project([{"event_id": "x", "start_tick": BAR, "duration_ticks": 7, "payload": "B"}])
        session = ProgressionSession()
        session.load_from_file(self.path)
        session.set_chord_event_timing(1, 2 * BAR, BAR)
        session.save_to_file(self.path)
        self.assertEqual(self.stored_tracks()[0]["events"], [
            {"event_id": "x", "start_tick": 2 * BAR, "duration_ticks": 7, "payload": "B"},
        ])

    def test_removed_sections_leave_the_file_and_undo_restores_them(self):
        session = ProgressionSession(["C", "G"])
        session.set_section(0, "Vers")
        session.save_to_file(self.path)
        session.set_section(0, "")
        session.save_to_file(self.path)
        self.assertEqual([t["events"] for t in self.stored_tracks() if t["track_type"] == "ANNOTATIONS"], [[]])
        session.undo()
        session.save_to_file(self.path)
        reopened = ProgressionSession()
        reopened.load_from_file(self.path)
        self.assertEqual(sections(reopened), [(0, "Vers")])

    def test_several_external_texts_on_one_tick_are_shown_together(self):
        self.external_project([
            {"start_tick": 0, "duration_ticks": 1, "payload": "A"},
            {"start_tick": 0, "duration_ticks": 1, "payload": "B"},
        ])
        session = ProgressionSession()
        session.load_from_file(self.path)
        self.assertEqual(session.section_at(0), "A / B")
        session.set_section(0, "A / B")
        self.assertFalse(session.can_undo)

    def test_new_project_starts_without_sections(self):
        session = ProgressionSession()
        session.set_section(0, "Vers")
        session.reset_to_defaults()
        self.assertEqual(session.sections, ())


class SectionExport(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "song.mid"

    def test_sections_become_markers_on_the_first_track(self):
        session = ProgressionSession(["C", "G"])
        session.set_section(0, "Vers")
        session.set_section(1, "Refrän")
        for smf_format, tracks in ((0, 1), (1, 3)):
            with self.subTest(format=smf_format):
                session.export_midi_file(self.path, smf_format=smf_format)
                expected = [[(0, "Vers"), (BAR, "Refrän")]] + [[]] * (tracks - 1)
                self.assertEqual(markers(self.path), expected)

    def test_markers_leave_the_notes_unchanged(self):
        session = ProgressionSession(["C", "G"])
        session.export_midi_file(self.path)
        plain = self.path.read_bytes()
        session.set_section(1, "Vers")
        session.export_midi_file(self.path)
        marked = MidiFile.from_bytes(self.path.read_bytes()).tracks
        for before, after in zip(MidiFile.from_bytes(plain).tracks[1:], marked[1:], strict=True):
            self.assertEqual(before.to_bytes(), after.to_bytes())
        session.undo()
        session.export_midi_file(self.path)
        self.assertEqual(self.path.read_bytes(), plain)

    def test_preview_counts_the_exported_markers(self):
        session = ProgressionSession(["C", "G"])
        self.assertEqual(session.midi_export_preview("CLOSE", "FIXED_GAP").markers, 0)
        session.set_section(1, "Vers")
        self.assertEqual(session.midi_export_preview("CLOSE", "FIXED_GAP").markers, 1)


class SectionPositions(unittest.TestCase):
    def setUp(self):
        self.session = ProgressionSession(["C", "G", "Am", "F"])

    def test_section_can_start_between_chords_and_move_as_one_undo_step(self):
        self.session.place_section(960, "Auftakt")
        self.assertEqual(sections(self.session), [(960, "Auftakt")])
        self.session.place_section(2400, "Solo", previous_tick=960)
        self.assertEqual(sections(self.session), [(2400, "Solo")])
        self.session.undo()
        self.assertEqual(sections(self.session), [(960, "Auftakt")])
        self.session.redo()
        self.session.place_section(2400, " ", previous_tick=2400)
        self.assertEqual(sections(self.session), [])

    def test_occupied_or_invalid_positions_change_nothing(self):
        self.session.place_section(0, "Vers")
        self.session.place_section(BAR, "Refrain")
        before = self.session.sections
        for tick, previous in ((BAR, 0), (BAR, None), (-1, 0), (True, 0), (1.5, 0), (5, 7)):
            with self.subTest(tick=tick, previous=previous), self.assertRaises(ValueError):
                self.session.place_section(tick, "Solo", previous_tick=previous)
        self.assertEqual(self.session.sections, before)

    def test_unchanged_section_creates_no_history(self):
        self.session.place_section(960, "Solo")
        self.session.undo()
        self.session.redo()
        before = self.session.state
        self.session.place_section(960, " Solo ", previous_tick=960)
        self.assertEqual(self.session.state, before)
        self.session.undo()
        self.assertEqual(sections(self.session), [])

    def test_moving_keeps_several_texts_on_one_tick_separate(self):
        tracks = [{"track_id": "a", "track_type": "ANNOTATIONS", "events": [
            {"start_tick": 960, "duration_ticks": 1, "payload": "A", "color": "red"},
            {"start_tick": 960, "duration_ticks": 1, "payload": "B"},
        ]}]
        with tempfile.TemporaryDirectory() as folder:
            source, target = Path(folder, "a.stepsproj"), Path(folder, "b.stepsproj")
            save_project(Project(title="x", tracks=tracks), source)
            self.session.load_from_file(source)
            self.session.place_section(1000, "A / B", previous_tick=960)
            self.session.save_to_file(target)
            stored = json.loads(target.read_text(encoding="utf-8"))["tracks"]
        events = next(track for track in stored if track["track_id"] == "a")["events"]
        self.assertEqual([(event["start_tick"], event["payload"]) for event in events], [(1000, "A"), (1000, "B")])
        self.assertEqual(events[0]["color"], "red")

    def test_inserting_a_chord_shifts_later_free_sections(self):
        self.session.place_section(960, "Vers")
        self.session.place_section(BAR + 960, "Solo")
        self.session.place_section(9 * BAR, "Outro")
        self.session.add_chord("Dm", position=1)
        self.assertEqual(
            sections(self.session), [(960, "Vers"), (2 * BAR + 960, "Solo"), (10 * BAR, "Outro")])


class SectionController(unittest.TestCase):
    def test_placing_notifies_only_for_real_changes(self):
        controller = ProgressionSessionController(ProgressionSession(["C", "G"]))
        controller.place_section(960, "Solo")
        revision = controller.revision
        controller.place_section(960, "Solo", previous_tick=960)
        self.assertEqual(controller.revision, revision)
        controller.place_section(970, "Solo", previous_tick=960)
        self.assertEqual(controller.revision, revision + 1)

    def test_only_real_changes_notify(self):
        controller = ProgressionSessionController(ProgressionSession(["C", "G"]))
        revision = controller.revision
        controller.set_section(1, "")
        self.assertEqual(controller.revision, revision)
        controller.set_section(1, "Vers")
        self.assertEqual(controller.revision, revision + 1)
        self.assertEqual(controller.session.sections, (SectionMarker(BAR, "Vers"),))


if __name__ == "__main__":
    unittest.main()
