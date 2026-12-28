import unittest

from src.steps.storage.undo import UndoStack


class HistoryBoundary(unittest.TestCase):
    def test_read_only_properties_do_not_clone_unrelated_data(self):
        from unittest.mock import patch
        from src.steps.progression.session import ProgressionSession, SessionState

        session = ProgressionSession(["C", "G"])
        with patch.object(SessionState, "__deepcopy__", create=True, side_effect=AssertionError):
            session.chords.clear()
            self.assertEqual(session.chords, ["C", "G"])
            self.assertEqual((session.key_root, session.is_minor, session.bpm), ("C", False, 120))
            self.assertEqual(session.get_chord_event_timing(0), (0, 1920))

    def test_isolation_and_failed_branch(self):
        class Broken:
            def __deepcopy__(self, memo):
                raise ValueError

        history = UndoStack([[1]], max_depth=2)
        history.push([[2]])
        history.mark_clean()
        history.undo()[0].clear()
        history.current_state[0].clear()
        with self.assertRaises(ValueError):
            history.push(Broken())
        self.assertEqual(history.current_state, [[1]])
        self.assertTrue(history.is_dirty)
        history.redo()[0].clear()
        self.assertEqual(history.current_state, [[2]])
        self.assertFalse(history.is_dirty)
        history.undo()
        history.push([[3]])
        self.assertFalse(history.can_redo)
        self.assertTrue(history.is_dirty)
