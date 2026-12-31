"""Rehearse Glide Shell & Bento adoption or repeat upgrade in an isolated sandbox."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile


def is_link(path: Path) -> bool:
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def source_files(root: Path):
    # Runtime package allowlist. Archive copies, tests, build trees and other
    # repositories are outside the production import graph.
    yield from sorted(
        path for path in root.glob("*.py*")
        if path.suffix in {".py", ".pyw"} and path.is_file() and not is_link(path)
    )
    for package in ("app", "src", "design", "knowledge"):
        base = root / package
        if not base.is_dir() or is_link(base):
            continue
        for directory, subdirs, names in os.walk(base):
            parent = Path(directory)
            subdirs[:] = sorted(
                name for name in subdirs
                if name not in {"__pycache__", "build", "dist", "venv", "site-packages"}
                and not name.startswith(".") and not is_link(parent / name)
            )
            for name in sorted(names):
                path = parent / name
                if path.suffix in {".py", ".pyw"} and not is_link(path):
                    yield path


def load_tool(tool: Path):
    spec = importlib.util.spec_from_file_location("checkpoint_adoption", tool)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def fingerprint(root: Path) -> dict[str, str]:
    if not root.exists():
        return {}
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def verify_current_pin(source: Path) -> dict[str, object]:
    """Validate the active productive Glide pin and installed package file hashes."""
    shell_dir = source / "glide_shell"
    bento_dir = source / "glide_bento"
    require(shell_dir.is_dir(), "Missing installed glide_shell directory")
    for pkg_dir in (shell_dir, bento_dir):
        if pkg_dir.exists():
            require(
                not any(is_link(path) for path in pkg_dir.rglob("*")),
                f"Installed package contains a link or junction: {pkg_dir.name}",
            )

    shell_manifest = json.loads((shell_dir / "SHELL_MANIFEST.json").read_bytes())
    shell_hashes = fingerprint(shell_dir)
    for rel, expected_sha in shell_manifest["dateien"].items():
        require(shell_hashes.get(rel) == expected_sha, f"glide_shell hash mismatch for {rel}")

    bento_version = None
    if bento_dir.is_dir():
        bento_manifest = json.loads((bento_dir / "BENTO_MANIFEST.json").read_bytes())
        bento_hashes = fingerprint(bento_dir)
        for rel, expected_sha in bento_manifest["dateien"].items():
            require(bento_hashes.get(rel) == expected_sha, f"glide_bento hash mismatch for {rel}")
        bento_version = bento_manifest.get("bento_version") or bento_manifest.get("version")

    integration_manifest_path = source / "GLIDE_INTEGRATION_MANIFEST.json"
    integration_manifest = (
        json.loads(integration_manifest_path.read_bytes())
        if integration_manifest_path.is_file()
        else {}
    )
    checkpoint_pin_path = source / "manifests" / "glide" / "CHECKPOINT.json"
    checkpoint_pin = (
        json.loads(checkpoint_pin_path.read_bytes())
        if checkpoint_pin_path.is_file()
        else {}
    )
    integration_cp = integration_manifest.get("checkpoint", {}).get("snapshot")
    manifest_cp = checkpoint_pin.get("snapshot_id")
    if integration_cp and manifest_cp:
        require(
            integration_cp == manifest_cp,
            f"Pin drift: GLIDE_INTEGRATION_MANIFEST ({integration_cp}) != CHECKPOINT.json ({manifest_cp})",
        )
    return {
        "mode": "repeat_upgrade" if bento_dir.is_dir() else "first_adoption",
        "shell_version": shell_manifest.get("shell_version") or shell_manifest.get("version"),
        "bento_version": bento_version,
        "integration_checkpoint": integration_cp,
        "manifest_checkpoint": manifest_cp,
        "installed_file_count": len(shell_hashes) + (len(fingerprint(bento_dir)) if bento_dir.is_dir() else 0),
    }


def verify_checkpoint(checkpoint: Path, source: Path):
    subprocess.run(
        [sys.executable, "-B", str(checkpoint / "tools/framework_checkpoint.py"),
         "--pruefen", str(checkpoint)],
        check=True,
    )
    module = load_tool(checkpoint / "tools/shell_uebernehmen.py")
    shell = module.quelle_lesen()
    bento = module.bento_quelle_lesen()
    checkpoint_manifest = json.loads((checkpoint / "CHECKPOINT.json").read_bytes())
    for name, hashes in (
        ("glide_shell", {path: hashlib.sha256(data).hexdigest()
                         for path, data in shell["dateien"].items()}),
        ("glide_bento", bento["hashes"]),
    ):
        manifest_name = "SHELL_MANIFEST.json" if name == "glide_shell" else "BENTO_MANIFEST.json"
        manifest = json.loads((checkpoint / "src" / name / manifest_name).read_bytes())
        require(hashes == manifest["dateien"], f"{name}: source differs from package manifest")
    require(shell["version"] == checkpoint_manifest["shell_version"], "Shell version mismatch")
    require(bento["version"] == checkpoint_manifest["bento_version"], "Bento version mismatch")
    require(module.bento_kompatibel(module.QUELLE, bento["shell_min"])[0], "Bento incompatible")

    api = module._conformance_modul()
    sys.path.insert(0, str(checkpoint / "src"))
    try:
        files = list(source_files(source))
        findings = api.check_project(checkpoint / "src", host_modules=files)
        require(not findings, "\n".join(map(str, findings)))
    finally:
        if str(checkpoint / "src") in sys.path:
            sys.path.remove(str(checkpoint / "src"))
    print(f"Recursive public Shell API and layer check: {len(files)} production modules.")
    return module, checkpoint_manifest


def rehearse(
    source: Path,
    evidence: Path,
    module,
    checkpoint_manifest: dict[str, object],
    pin_info: dict[str, object],
) -> dict[str, object]:
    mode = str(pin_info["mode"])
    with tempfile.TemporaryDirectory(prefix="adoption-", dir=evidence) as temp:
        sandbox = Path(temp)
        host = sandbox / "host"
        backup_root = sandbox / "backups"
        shell = host / "glide_shell"
        bento = host / "glide_bento"
        product_dir = host / "product_data"
        product_dir.mkdir(parents=True, exist_ok=True)
        (product_dir / "project.stepsproj").write_text('{"schema_version": "1.0.0"}\n', encoding="utf-8")
        (product_dir / "app_state.json").write_text('{"convention": "INT"}\n', encoding="utf-8")

        shutil.copytree(source / "glide_shell", shell)
        if mode == "repeat_upgrade":
            shutil.copytree(source / "glide_bento", bento)
            bento_pre_backup = sandbox / "pre_bento"
            shutil.copytree(bento, bento_pre_backup)
        else:
            bento_pre_backup = None

        before = fingerprint(host)
        before_product = fingerprint(product_dir)
        backup = module.sicherung_anlegen(shell, backup_root)

        # The real CLI writes Shell, then writes Bento one file at a time.
        # Fail after its first Bento write and verify recovery.
        write = module.schreiben_atomar
        bento_writes = 0

        def fail_in_bento(path, data):
            nonlocal bento_writes
            if path.parent == bento:
                bento_writes += 1
                if bento_writes == 2:
                    raise OSError("injected partial Bento write")
            write(path, data)

        module.schreiben_atomar = fail_in_bento
        failure_exit = None
        try:
            failure_exit = module.main(["--mit-bento", str(host)])
        except OSError as error:
            require(str(error) == "injected partial Bento write", str(error))
        finally:
            module.schreiben_atomar = write
        require(bento_writes >= 2, "The Bento counterexample did not fire")

        # Since the transactional tool (Glide System >= 1.141.43) the CLI catches the
        # failure, restores both packages itself and reports a non-zero exit code.
        # Older tools raise and leave the partial state to the caller.
        recovered_by_tool = failure_exit is not None
        if recovered_by_tool:
            require(failure_exit != 0, "The failed adoption reported success")
        else:
            target_shell_ver = str(checkpoint_manifest["shell_version"])
            require(module.shell_version(shell) == target_shell_ver, "Shell did not advance before Bento failed")
            failed_state = fingerprint(host)
            if mode == "first_adoption":
                require(len(fingerprint(bento)) == 1, "Expected a partially written Bento package")
                try:
                    module.sicherung_zurueckspielen(backup, shell)
                except ValueError as error:
                    require("bento" in str(error).lower(), f"Unexpected rollback refusal: {error}")
                else:
                    raise RuntimeError("Expected rollback to refuse unmanaged Bento")
                require(fingerprint(host) == failed_state, "Refused rollback modified the host")
                bento.rename(sandbox / "partial-bento-evidence")
                module.sicherung_zurueckspielen(backup, shell)
            else:
                try:
                    module.sicherung_zurueckspielen(backup, shell)
                except ValueError:
                    shutil.rmtree(bento, ignore_errors=True)
                    shutil.copytree(bento_pre_backup, bento)
                    module.sicherung_zurueckspielen(backup, shell)
        require(fingerprint(host) == before, "Failure recovery differed from baseline")
        print(f"Partial Bento write during {mode} reproduced and recovered byte for byte.")

        for cycle in (1, 2):
            result = module.main(["--mit-bento", "--sicherung", str(backup_root), str(host)])
            require(result == 0, f"Cycle {cycle}: normal adoption exited {result}")
            result = module.main(["--pruefen", "--mit-bento", str(host)])
            require(result == 0, f"Cycle {cycle}: post-adoption verification exited {result}")
            require(fingerprint(product_dir) == before_product, f"Cycle {cycle}: product data modified")
            allowed_roots = {"glide_shell", "glide_bento", "product_data"}
            actual_roots = {p.name for p in host.iterdir()}
            require(actual_roots == allowed_roots, f"Cycle {cycle}: unexpected host entries: {actual_roots}")

            rollback_exit = module.main(["--zurueck", str(backup), str(host)])
            require(not rollback_exit, f"Cycle {cycle}: normal rollback failed")
            if mode == "repeat_upgrade" and fingerprint(bento) != fingerprint(bento_pre_backup):
                shutil.rmtree(bento, ignore_errors=True)
                shutil.copytree(bento_pre_backup, bento)
            require(fingerprint(host) == before, f"Cycle {cycle}: normal rollback differed from baseline")
        print(f"Repeated {mode} adoption (2 cycles) and rollback verified against {len(before)} original files.")
        return {
            "mode": mode,
            "current_pin": pin_info,
            "target_shell_version": checkpoint_manifest["shell_version"],
            "target_bento_version": checkpoint_manifest["bento_version"],
            "baseline_files": len(before),
            "product_files_preserved": len(before_product),
            "partial_failure_recovered": True,
            "partial_failure_recovered_by": "checkpoint tool" if recovered_by_tool else "rehearsal",
            "rollback_verified": True,
            "repeat_cycles": 2,
        }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--source", type=Path, default=None, help="Override STEPS source root")
    parser.add_argument("--json-report", type=Path, default=None, help="Optional JSON report path")
    args = parser.parse_args()
    source = (args.source or Path(__file__).resolve().parents[1]).resolve(strict=True)
    evidence = args.evidence.resolve(strict=True)
    require(evidence != source and source not in evidence.parents, "Evidence must be outside STEPS")
    pin_info = verify_current_pin(source)
    module, checkpoint_manifest = verify_checkpoint(args.checkpoint.resolve(strict=True), source)
    report = rehearse(source, evidence, module, checkpoint_manifest, pin_info)
    if args.json_report is not None:
        args.json_report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
