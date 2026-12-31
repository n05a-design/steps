"""Tests for scripts/rehearse_glide_adoption.py using STEPS's pinned checkpoint bytes."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import textwrap
import unittest

from scripts import rehearse_glide_adoption as rga

REPO_ROOT = Path(__file__).resolve().parents[1]


def _build_fixture_checkpoint(checkpoint_dir: Path) -> None:
    """Create a self-contained checkpoint fixture from STEPS's own pinned 0.24.1/0.12.0 files."""
    src = checkpoint_dir / "src"
    tools = checkpoint_dir / "tools"
    src.mkdir(parents=True, exist_ok=True)
    tools.mkdir(parents=True, exist_ok=True)

    shutil.copytree(REPO_ROOT / "glide_shell", src / "glide_shell")
    shutil.copytree(REPO_ROOT / "glide_bento", src / "glide_bento")

    shell_manifest = json.loads((src / "glide_shell" / "SHELL_MANIFEST.json").read_text(encoding="utf-8"))
    bento_manifest = json.loads((src / "glide_bento" / "BENTO_MANIFEST.json").read_text(encoding="utf-8"))
    checkpoint_manifest = {
        "shell_version": shell_manifest["shell_version"],
        "bento_version": bento_manifest["bento_version"],
    }
    (checkpoint_dir / "CHECKPOINT.json").write_text(json.dumps(checkpoint_manifest), encoding="utf-8")

    (tools / "framework_checkpoint.py").write_text(
        textwrap.dedent("""\
            import sys
            from pathlib import Path
            assert "--pruefen" in sys.argv
            cp = Path(sys.argv[-1])
            assert (cp / "CHECKPOINT.json").is_file()
        """),
        encoding="utf-8",
    )

    (tools / "shell_uebernehmen.py").write_text(
        textwrap.dedent("""\
            import hashlib
            import importlib
            import json
            from pathlib import Path
            import shutil

            SRC = Path(__file__).resolve().parents[1] / "src"
            SHELL_MANIFEST = json.loads((SRC / "glide_shell" / "SHELL_MANIFEST.json").read_text(encoding="utf-8"))
            BENTO_MANIFEST = json.loads((SRC / "glide_bento" / "BENTO_MANIFEST.json").read_text(encoding="utf-8"))
            QUELLE = SHELL_MANIFEST["shell_version"]

            def _read_tree(root: Path, manifest_name: str) -> dict[str, bytes]:
                return {
                    p.relative_to(root).as_posix(): p.read_bytes()
                    for p in sorted(root.rglob("*"))
                    if p.is_file() and p.name != manifest_name and "__pycache__" not in p.parts
                }

            def quelle_lesen():
                return {"version": SHELL_MANIFEST["shell_version"], "dateien": _read_tree(SRC / "glide_shell", "SHELL_MANIFEST.json")}

            def bento_quelle_lesen():
                files = _read_tree(SRC / "glide_bento", "BENTO_MANIFEST.json")
                return {
                    "version": BENTO_MANIFEST["bento_version"],
                    "shell_min": BENTO_MANIFEST.get("shell_min_version", SHELL_MANIFEST["shell_version"]),
                    "hashes": {k: hashlib.sha256(v).hexdigest() for k, v in files.items()},
                    "dateien": files,
                }

            def bento_kompatibel(shell_ver, shell_min):
                return (True, "")

            def _conformance_modul():
                import sys
                sys.path.insert(0, str(SRC))
                return importlib.import_module("glide_shell.conformance")

            def shell_version(shell_dir: Path) -> str:
                m = json.loads((shell_dir / "SHELL_MANIFEST.json").read_text(encoding="utf-8"))
                return m["shell_version"]

            def schreiben_atomar(path: Path, data: bytes) -> None:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(data)

            def sure_copy(src_dir: Path, dst_dir: Path) -> None:
                if dst_dir.exists():
                    shutil.rmtree(dst_dir)
                shutil.copytree(src_dir, dst_dir)

            def sicherung_anlegen(shell_dir: Path, backup_root: Path) -> Path:
                backup_root.mkdir(parents=True, exist_ok=True)
                snap = backup_root / "snap_0"
                sure_copy(shell_dir, snap / "glide_shell")
                bento_dir = shell_dir.parent / "glide_bento"
                if bento_dir.exists():
                    sure_copy(bento_dir, snap / "glide_bento")
                return snap

            def sicherung_zurueckspielen(backup: Path, shell_dir: Path) -> None:
                bento_dir = shell_dir.parent / "glide_bento"
                if bento_dir.exists() and not (backup / "glide_bento").exists():
                    raise ValueError("Refusing rollback: unmanaged glide_bento present")
                sure_copy(backup / "glide_shell", shell_dir)
                if (backup / "glide_bento").exists():
                    sure_copy(backup / "glide_bento", bento_dir)

            def main(argv):
                if argv[0] == "--pruefen":
                    host = Path(argv[-1])
                    assert (host / "glide_shell" / "SHELL_MANIFEST.json").is_file()
                    assert (host / "glide_bento" / "BENTO_MANIFEST.json").is_file()
                    return 0
                if argv[0] == "--zurueck":
                    backup, host = Path(argv[1]), Path(argv[2])
                    bento_dir = host / "glide_bento"
                    if bento_dir.exists() and not (backup / "glide_bento").exists():
                        shutil.rmtree(bento_dir)
                    sicherung_zurueckspielen(backup, host / "glide_shell")
                    return 0
                host = Path(argv[-1])
                if "--sicherung" in argv:
                    idx = argv.index("--sicherung")
                    sicherung_anlegen(host / "glide_shell", Path(argv[idx + 1]))
                for rel, data in quelle_lesen()["dateien"].items():
                    schreiben_atomar(host / "glide_shell" / rel, data)
                schreiben_atomar(
                    host / "glide_shell" / "SHELL_MANIFEST.json",
                    (SRC / "glide_shell" / "SHELL_MANIFEST.json").read_bytes(),
                )
                bento_dir = host / "glide_bento"
                if not bento_dir.exists():
                    bento_dir.mkdir(parents=True, exist_ok=True)
                for rel, data in bento_quelle_lesen()["dateien"].items():
                    schreiben_atomar(bento_dir / rel, data)
                schreiben_atomar(
                    bento_dir / "BENTO_MANIFEST.json",
                    (SRC / "glide_bento" / "BENTO_MANIFEST.json").read_bytes(),
                )
                return 0
        """),
        encoding="utf-8",
    )


class TestRehearseGlideAdoption(unittest.TestCase):
    def test_verify_current_pin_passes_and_detects_tampering(self):
        info = rga.verify_current_pin(REPO_ROOT)
        self.assertEqual(info["mode"], "repeat_upgrade")
        self.assertEqual(info["shell_version"], "0.24.1")
        self.assertEqual(info["bento_version"], "0.12.0")

        with tempfile.TemporaryDirectory() as tmp:
            fake_src = Path(tmp) / "src"
            shutil.copytree(REPO_ROOT / "glide_shell", fake_src / "glide_shell")
            shutil.copytree(REPO_ROOT / "glide_bento", fake_src / "glide_bento")
            (fake_src / "glide_bento" / "card.py").write_bytes(b"# tampered\n")
            with self.assertRaises(RuntimeError) as ctx:
                rga.verify_current_pin(fake_src)
            self.assertIn("glide_bento hash mismatch", str(ctx.exception))

    def test_repeat_upgrade_and_first_adoption_rehearsal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            checkpoint = root / "checkpoint"
            evidence = root / "evidence"
            evidence.mkdir()
            _build_fixture_checkpoint(checkpoint)

            # 1. Repeat upgrade on real pinned STEPS source
            pin_info = rga.verify_current_pin(REPO_ROOT)
            module, cp_manifest = rga.verify_checkpoint(checkpoint, REPO_ROOT)
            report = rga.rehearse(REPO_ROOT, evidence, module, cp_manifest, pin_info)
            self.assertEqual(report["mode"], "repeat_upgrade")
            self.assertTrue(report["partial_failure_recovered"])
            self.assertTrue(report["rollback_verified"])
            self.assertEqual(report["repeat_cycles"], 2)
            self.assertEqual(report["product_files_preserved"], 2)

            # 2. First adoption mode when glide_bento is absent in source
            first_src = root / "first_src"
            shutil.copytree(REPO_ROOT / "glide_shell", first_src / "glide_shell")
            first_pin = rga.verify_current_pin(first_src)
            self.assertEqual(first_pin["mode"], "first_adoption")
            first_report = rga.rehearse(first_src, evidence, module, cp_manifest, first_pin)
            self.assertEqual(first_report["mode"], "first_adoption")
            self.assertTrue(first_report["rollback_verified"])

    def test_verify_checkpoint_rejects_tampered_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            checkpoint = Path(tmp) / "checkpoint"
            _build_fixture_checkpoint(checkpoint)
            (checkpoint / "src" / "glide_shell" / "controls.py").write_bytes(b"# corrupted\n")
            with self.assertRaises(RuntimeError) as ctx:
                rga.verify_checkpoint(checkpoint, REPO_ROOT)
            self.assertIn("source differs from package manifest", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
