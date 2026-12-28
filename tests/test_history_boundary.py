import unittest

from src.steps.storage.undo import UndoStack


class HistoryBoundary(unittest.TestCase):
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
