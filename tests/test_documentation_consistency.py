"""Tests for immutable documentation snapshot, version consistency, and AST code-docs traceability."""

import json
import shutil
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


    def test_unclassified_cli_comment_only_and_unknown_revision(self):
        registry = json.loads((ROOT / doc_check.REGISTRY_PATH).read_text(encoding="utf-8"))
        registry["components"][0]["last_tested_revision"] = "f" * 40
        with TemporaryDirectory() as tmp:
            scratch = Path(tmp)
            reg = scratch / "registry.json"
            reg.write_text(json.dumps(registry), encoding="utf-8")
            runner = scratch / "runner.py"
            original_runner = (ROOT / "scripts/run_skill_benchmark_pilot.py").read_text(encoding="utf-8")
            runner.write_text(original_runner + '\nparser.add_argument("--unknown-option")\n', encoding="utf-8")
            wrapper = scratch / "wrapper.ps1"
            original_ps = (ROOT / "scripts/local_ai_benchmark.ps1").read_text(encoding="utf-8")
            wrapper.write_text(original_ps.replace("--manual-weight-verification", "--wrong") +
                               "\n# --manual-weight-verification\n", encoding="utf-8")
            errors = doc_check.check_traceability_registry(ROOT, reg, ps1_path=wrapper, runner_path=runner)
        self.assertTrue(any("unclassified CLI flag '--unknown-option'" in e for e in errors), errors)
        self.assertTrue(any("parity flag '--manual-weight-verification' missing" in e for e in errors), errors)
        self.assertTrue(any("unknown last_tested_revision" in e for e in errors), errors)

    def test_reverse_diff_detects_added_public_definitions(self):
        with TemporaryDirectory() as tmp:
            scratch = Path(tmp)
            module = scratch / "src" / "steps" / "example.py"
            module.parent.mkdir(parents=True)
            module.write_text("def existing(): pass\n", encoding="utf-8")
            doc_check.git("init", "-q", root=scratch)
            doc_check.git("add", "--", "src/steps/example.py", root=scratch)
            doc_check.git("-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                          "commit", "-qm", "baseline", root=scratch)
            baseline = doc_check.git("rev-parse", "HEAD", root=scratch)
            module.write_text("def existing(): pass\nasync def added(): pass\nclass _Internal: pass\n", encoding="utf-8")
            module.with_name("untracked.py").write_text("class AddedClass: pass\n", encoding="utf-8")
            self.assertEqual(doc_check.new_public_definitions(scratch, baseline), {
                "src/steps/example.py": {"added"}, "src/steps/untracked.py": {"AddedClass"},
            })

    @unittest.skipUnless(shutil.which("powershell.exe"), "Windows PowerShell unavailable")
    def test_powershell_51_forwards_arguments_to_python_entry_point(self):
        with TemporaryDirectory() as tmp:
            scratch = Path(tmp)
            spy = scratch / "arg recorder.ps1"
            spy.write_text("[Console]::WriteLine((ConvertTo-Json -InputObject @($args) -Compress)); exit 17", encoding="utf-8")
            driver = scratch / "drive.ps1"
            driver.write_text(
                'param($Wrapper,$Spy,$Action)\n'
                '& $Wrapper -Action $Action -Python $Spy -Model "synthetic-model" '
                '-QuestionsPath "synthetic q.json" -VerifyKeyFile "synthetic key.json" '
                '-OutDir "synthetic output" -GgufPaths @("one shard.gguf","two shard.gguf") '
                '-GpuOffload "21" -ChatTemplate "template" -CpuThreads "8" '
                '-ManualWeightVerification "manual evidence" -Seed "42" -ReasoningEffort "low"\n'
                'exit $LASTEXITCODE\n', encoding="utf-8",
            )
            registry = json.loads((ROOT / doc_check.REGISTRY_PATH).read_text(encoding="utf-8"))
            seen = set()
            actions = {"check-server": "--check-server", "preflight": "--preflight", "dry-run": "--dry-run",
                       "run-local-pilot": "--strict-pilot", "score-reviews": "--score-reviews"}
            for action, expected in actions.items():
                with self.subTest(action=action):
                    result = subprocess.run(
                        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(driver),
                         str(ROOT / "scripts/local_ai_benchmark.ps1"), str(spy), action],
                        capture_output=True, text=True, cwd=scratch, timeout=30,
                    )
                    self.assertEqual(result.returncode, 17, result.stdout + result.stderr)
                    argv = [str(arg) for arg in json.loads(result.stdout)]
                    self.assertEqual(Path(argv[1]), ROOT / "scripts/run_skill_benchmark_pilot.py")
                    self.assertIn(expected, argv)
                    seen.update(arg for arg in argv if arg.startswith("--"))
                    if action in {"dry-run", "run-local-pilot"}:
                        self.assertIn("--verify-key-file", argv)
                        self.assertEqual(argv[argv.index("--out-dir") + 1], "synthetic output")
                        self.assertEqual([argv[i + 1] for i, arg in enumerate(argv) if arg == "--gguf-path"],
                                         ["one shard.gguf", "two shard.gguf"])
                        self.assertEqual("--dry-run" in argv, action == "dry-run")
            self.assertEqual(seen, set(registry["required_cli_flags_ps1_parity"]))



# Fixture paths are assembled at runtime so this file passes its own guard.
MAC_HOME = "/" + "Users/"
LINUX_HOME = "/" + "home/"
WIN_HOME = "C:" + "\\Users\\"


class TestPrivatePathGuard(unittest.TestCase):
    def findings(self, files):
        return doc_check.private_path_findings(list(files), files.__getitem__)

    def test_inserted_local_user_paths_fail(self):
        files = {
            "docs/note.md": f"Bundle: `{MAC_HOME}alice/Library/STEPS/app`\n",
            "scripts/tool.py": f'ROOT = r"{WIN_HOME}Bob\\OneDrive"\n',
            "docs/linux.md": f"see {LINUX_HOME}carol/steps\n",
        }
        findings = self.findings(files)
        self.assertEqual(len(findings), 3)
        self.assertTrue(all("absolute local user path" in item for item in findings))

    def test_placeholders_and_preserved_history_pass(self):
        files = {
            "docs/note.md": f"`~/Library/Application Support/STEPS/` and `{MAC_HOME}<name>/` and {LINUX_HOME}runner/work\n",
            "tests/test_paths.py": f'Path("{WIN_HOME}test/AppData") ; Path("{LINUX_HOME}tester")\n',
            "archive/old.md": f"{MAC_HOME}alice/steps\n",
            "docs/audits/2026-11-19-reconciliation/01-local-git-inventory.txt": f"{MAC_HOME}alice/x\n",
            "assets/logo.png": f"{MAC_HOME}alice/binary\n",
        }
        self.assertEqual(self.findings(files), [])

    def test_current_checkout_has_no_private_paths(self):
        self.assertEqual(doc_check.check_private_paths(ROOT), [])

if __name__ == "__main__":
    unittest.main()
