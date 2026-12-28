import tempfile
import unittest
from pathlib import Path

from app.ui.session_controller import ProgressionSessionController
from src.steps.models.timeline import TempoPoint
from src.steps.theory.exceptions import MusicTheoryError
from src.steps.midi.export_service import MidiExportService
from src.steps.progression.session import ProgressionSession


class TimingContract(unittest.TestCase):
    def test_noop_preserves_preview_and_revision(self):
        session = ProgressionSession()
        controller = ProgressionSessionController(session)
        before = controller.revision
        controller.set_chord_event_timing(0, *session.state.chord_event_timings[0])
        self.assertEqual(controller.revision, before)
        self.assertFalse(session.can_undo)
        controller.set_chord_event_timing(0, 0, 960)
        self.assertEqual(controller.revision, before + 1)
        self.assertTrue(session.can_undo)

    def test_context(self):
        for args in (dict(bpm=10), dict(bpm=True), dict(is_minor="minor"), dict(key_root="XYZ")):
            with self.subTest(args=args), self.assertRaises(MusicTheoryError if "key_root" in args else ValueError):
                ProgressionSession(**args)

    def test_finite_tempo(self):
        for tick, bpm in ((True, 120), (0, True), (0, float("nan")), (0, float("inf"))):
            with self.subTest(tick=tick, bpm=bpm), self.assertRaises(ValueError):
                TempoPoint(tick, bpm)

    def test_meter_not_silently_substituted(self):
        with tempfile.TemporaryDirectory() as root:
            target = Path(root) / "song.mid"
            target.write_bytes(b"keep")
            for meter in ((4, 3), (0, 4), (True, 4), (4, True)):
                with self.subTest(meter=meter), self.assertRaises(ValueError):
                    MidiExportService.export_progression_adr017(["C"], target, time_signature=meter)
                self.assertEqual(target.read_bytes(), b"keep")
