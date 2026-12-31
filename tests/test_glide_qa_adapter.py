"""Tests for fail-closed official glide_layout_qa loading and delegation."""
from __future__ import annotations

import hashlib
from pathlib import Path
import tempfile
import textwrap
import unittest

from tests import glide_qa_adapter


class TestGlideQaAdapter(unittest.TestCase):
    def test_require_official_fails_closed_on_missing_tampered_or_incompatible_module(self):
        with tempfile.TemporaryDirectory() as tmp:
            qa_path = Path(tmp) / "glide_layout_qa.py"
            with self.assertRaises(RuntimeError):
                glide_qa_adapter.load_official_glide_qa(qa_path, require_official=True)

            # 1. Version mismatch
            qa_path.write_text(
                textwrap.dedent("""\
                    QA_VERSION = "0.9.0"
                    def assert_outer_alignment(*_a, **_kw): pass
                    def assert_empty_rows(*_a, **_kw): pass
                    def _visible_surface_bounds(*_a, **_kw): return (0, 0, 10, 10)
                """),
                encoding="utf-8",
            )
            with self.assertRaises(RuntimeError) as ctx:
                glide_qa_adapter.load_official_glide_qa(qa_path, require_official=True, min_version=(1, 0, 0))
            self.assertIn("version", str(ctx.exception))

            # 2. Missing required export
            qa_path.write_text('QA_VERSION = "1.1.0"\n', encoding="utf-8")
            with self.assertRaises(RuntimeError) as ctx:
                glide_qa_adapter.load_official_glide_qa(qa_path, require_official=True)
            self.assertIn("missing required exports", str(ctx.exception))

            # 3. Valid module + SHA-256 tamper detection
            valid_src = textwrap.dedent("""\
                QA_VERSION = "1.1.0"
                CALLS = []
                def assert_outer_alignment(*args, **kwargs):
                    CALLS.append(("outer", kwargs.get("label")))
                def assert_empty_rows(*args, **kwargs):
                    CALLS.append(("empty", kwargs.get("label")))
                def _visible_surface_bounds(_widget):
                    return (1, 2, 3, 4)
            """)
            qa_path.write_text(valid_src, encoding="utf-8")
            good_sha = hashlib.sha256(valid_src.encode("utf-8")).hexdigest()
            with self.assertRaises(RuntimeError) as ctx:
                glide_qa_adapter.load_official_glide_qa(
                    qa_path, require_official=True, expected_sha256="0" * 64,
                )
            self.assertIn("SHA-256 mismatch", str(ctx.exception))

            mod = glide_qa_adapter.load_official_glide_qa(
                qa_path, require_official=True, min_version=(1, 0, 0), expected_sha256=good_sha,
            )
            glide_qa_adapter.assert_outer_alignment(
                self,
                container_x=0, container_y=0, container_w=100, container_h=100,
                canvas_w=100, canvas_inset=2, card_left=16, card_right=84,
                expected_margin=16, label="delegated", official_qa=mod,
            )
            glide_qa_adapter.assert_empty_rows_collapsed(self, label="empty-delegated", official_qa=mod)
            self.assertEqual(glide_qa_adapter.visible_surface_bounds(object(), official_qa=mod), (1, 2, 3, 4))
            self.assertEqual(mod.CALLS, [("outer", "delegated"), ("empty", "empty-delegated")])


if __name__ == "__main__":
    unittest.main()
