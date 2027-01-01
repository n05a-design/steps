"""The official glide_layout_qa module is loaded fail-closed and really used."""
from __future__ import annotations

import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from tests import glide_qa_adapter


class TestGlideQaAdapter(unittest.TestCase):
    def test_missing_tampered_or_incompatible_module_fails_closed(self):
        official = (glide_qa_adapter.ROOT / glide_qa_adapter.OFFICIAL_QA_NAME).read_text(encoding="utf-8")
        old = official.replace('QA_CONTRACT_VERSION = "1.2.0"', 'QA_CONTRACT_VERSION = "1.1.9"')
        unversioned = official.replace("QA_CONTRACT_VERSION = ", "OTHER_VERSION = ")
        reduced = official.replace("def assert_workspace_geometry(", "def _removed(")
        self.assertEqual(len({official, old, unversioned, reduced}), 4, "precondition: every variant differs")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "glide_layout_qa.py"
            with self.assertRaisesRegex(RuntimeError, "module missing"):
                glide_qa_adapter.load_official_glide_qa(path, expected_sha256="0" * 64)
            for source, message in ((old, "version"), (unversioned, "Invalid"), (reduced, "missing required exports")):
                with self.subTest(expected=message):
                    path.write_bytes(source.encode("utf-8"))
                    with self.assertRaisesRegex(RuntimeError, message):
                        glide_qa_adapter.load_official_glide_qa(
                            path, expected_sha256=hashlib.sha256(source.encode("utf-8")).hexdigest())
            with self.assertRaisesRegex(RuntimeError, "SHA-256 mismatch"):
                glide_qa_adapter.load_official_glide_qa(
                    path, expected_sha256=glide_qa_adapter.checkpoint_qa_sha256())

    def test_checks_run_in_the_module_of_the_adopted_checkpoint(self):
        qa = glide_qa_adapter.official_qa()
        self.assertEqual(qa.QA_CONTRACT_VERSION, "1.2.0")
        with mock.patch.object(qa, "assert_workspace_geometry") as outer, \
                mock.patch.object(qa, "assert_vertical_alignment") as vertical:
            glide_qa_adapter.assert_outer_alignment(label="outer")
            glide_qa_adapter.assert_vertical_outer_alignment(label="vertical")
        outer.assert_called_once_with(label="outer")
        vertical.assert_called_once_with(label="vertical")


if __name__ == "__main__":
    unittest.main()
