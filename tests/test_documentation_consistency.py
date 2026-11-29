"""Tests for immutable documentation snapshot, version consistency, and AST code-docs traceability."""

import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import check_documentation_consistency as doc_check

ROOT = Path(__file__).resolve().parents[1]


class TestDocumentationConsistency(unittest.TestCase):
    def test_release_consistency_check_passes_without_creating_artifacts(self):
        result = subprocess.run(
            [sys.executable, "-B", "scripts/check_release_consistency.py", "--check"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("RELEASE CONSISTENCY PASS", result.stdout)

    def test_checker_accepts_current_checkout_and_version_axes(self):
        result = subprocess.run(
            [
                sys.executable,
                "-B",
                "scripts/check_documentation_consistency.py",
                "--check",
            ],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("DOCUMENTATION CONSISTENCY PASS", result.stdout)
        self.assertIn("Traceability registry & AST/CLI parity: PASS", result.stdout)

    def test_status_policy_documents_snapshot_not_head_semantics(self):
        policy = (
            ROOT / "docs/governance/DOCUMENTATION_STATUS_POLICY.md"
        ).read_text(encoding="utf-8")
        self.assertIn("immutable evidence snapshot", policy)
        self.assertIn("not an assertion that every later merge", policy)
        self.assertIn("does not require a historical snapshot", policy)


class DocumentationConsistencyTraceabilityTest(unittest.TestCase):
    def test_canonical_repository_passes_all_checks(self):
        self.assertEqual(doc_check.check_traceability_registry(doc_check.ROOT), [])
        self.assertEqual(doc_check.check(), 0)

    def test_negative_missing_symbol_missing_doc_invalid_status_and_unregistered_pkg(self):
        orig = json.loads((doc_check.ROOT / doc_check.REGISTRY_PATH).read_text(encoding="utf-8"))
        with TemporaryDirectory() as tmp:
            tp = Path(tmp)

            # 1) Nonexistent public symbol referenced -> FAIL
            bad_sym = json.loads(json.dumps(orig))
            bad_sym["components"][0]["public_symbols"].append("nonexistent_phantom_function_xyz")
            p1 = tp / "bad_sym.json"
            p1.write_text(json.dumps(bad_sym), encoding="utf-8")
            errs1 = doc_check.check_traceability_registry(doc_check.ROOT, registry_path=p1)
            self.assertTrue(any("nonexistent_phantom_function_xyz" in e for e in errs1))

            # 2) Missing canonical doc target -> FAIL
            bad_doc = json.loads(json.dumps(orig))
            bad_doc["components"][0]["canonical_docs"].append("docs/DOES_NOT_EXIST_999.md")
            p2 = tp / "bad_doc.json"
            p2.write_text(json.dumps(bad_doc), encoding="utf-8")
            errs2 = doc_check.check_traceability_registry(doc_check.ROOT, registry_path=p2)
            self.assertTrue(any("DOES_NOT_EXIST_999.md" in e for e in errs2))

            # 3) Invalid status value -> FAIL
            bad_st = json.loads(json.dumps(orig))
            bad_st["components"][0]["technical_status"] = "MAGICALLY_PERFECT_100"
            p3 = tp / "bad_st.json"
            p3.write_text(json.dumps(bad_st), encoding="utf-8")
            errs3 = doc_check.check_traceability_registry(doc_check.ROOT, registry_path=p3)
            self.assertTrue(any("MAGICALLY_PERFECT_100" in e for e in errs3))

            # 4) Unregistered productive src/steps package -> FAIL
            bad_pkg = json.loads(json.dumps(orig))
            bad_pkg["components"] = [c for c in bad_pkg["components"] if c["package_root"] != "src/steps/models"]
            p4 = tp / "bad_pkg.json"
            p4.write_text(json.dumps(bad_pkg), encoding="utf-8")
            errs4 = doc_check.check_traceability_registry(doc_check.ROOT, registry_path=p4)
            self.assertTrue(any("unregistered productive package: src/steps/models" in e for e in errs4))

            # 5) DOC-GAP-001 regression: missing forwarded CLI flag in PowerShell wrapper -> FAIL
            ps1_broken = tp / "broken.ps1"
            ps1_orig = (doc_check.ROOT / "scripts/local_ai_benchmark.ps1").read_text(encoding="utf-8")
            ps1_broken.write_text(ps1_orig.replace("--manual-weight-verification", "--removed-flag"), encoding="utf-8")
            errs5 = doc_check.check_traceability_registry(doc_check.ROOT, ps1_path=ps1_broken)
            self.assertTrue(any("--manual-weight-verification" in e for e in errs5))


if __name__ == "__main__":
    unittest.main()
