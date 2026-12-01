"""Rehearse the E07 first adoption without writing to the STEPS checkout."""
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
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in root.rglob("*")
        if path.is_file()
    }


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def verify_checkpoint(checkpoint: Path, source: Path):
    subprocess.run(
        [sys.executable, "-B", checkpoint / "tools/framework_checkpoint.py",
         "--pruefen", checkpoint], check=True,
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
    files = list(source_files(source))
    findings = api.check_project(checkpoint / "src", host_modules=files)
    require(not findings, "\n".join(map(str, findings)))
    print(f"Recursive public Shell API and layer check: {len(files)} production modules.")
    return module


def rehearse(source: Path, evidence: Path, module) -> None:
    with tempfile.TemporaryDirectory(prefix="adoption-", dir=evidence) as temp:
        sandbox = Path(temp)
        host = sandbox / "host"
        backup_root = sandbox / "backups"
        shell = host / "glide_shell"
        bento = host / "glide_bento"
        require(not (source / "glide_bento").exists(), "Expected first Bento adoption")
        require(not any(is_link(path) for path in (source / "glide_shell").rglob("*")),
                "Source Shell contains a link or junction")
        shutil.copytree(source / "glide_shell", shell)
        before = fingerprint(host)
        backup = module.sicherung_anlegen(shell, backup_root)

        # The real CLI writes Shell, then writes Bento one file at a time.
        # Fail after its first Bento write and leave the incomplete package.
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
        try:
            module.main(["--mit-bento", str(host)])
        except OSError as error:
            require(str(error) == "injected partial Bento write", str(error))
        else:
            raise RuntimeError("The Bento counterexample did not fire")
        finally:
            module.schreiben_atomar = write

        require(module.shell_version(shell) == "0.12.0", "Shell did not advance before Bento failed")
        require(len(fingerprint(bento)) == 1, "Expected a partially written Bento package")
        failed_state = fingerprint(host)
        try:
            module.sicherung_zurueckspielen(backup, shell)
        except ValueError as error:
            require("Bento" in str(error), f"Unexpected rollback refusal: {error}")
        else:
            raise RuntimeError("Expected rollback to refuse unmanaged Bento")
        require(fingerprint(host) == failed_state, "Refused rollback modified the host")

        # Only the disposable staging tree was written. Preserve the partial
        # Bento directory outside the host while the supplied tool restores Shell.
        bento.rename(sandbox / "partial-bento-evidence")
        module.sicherung_zurueckspielen(backup, shell)
        require(fingerprint(host) == before, "Failure recovery differed from baseline")
        print("Partial Bento write after Shell success reproduced and recovered byte for byte.")

        result = module.main(["--mit-bento", "--sicherung", str(backup_root), str(host)])
        require(result == 0, f"Normal adoption exited {result}")
        result = module.main(["--pruefen", "--mit-bento", str(host)])
        require(result == 0, f"Post-adoption verification exited {result}")
        require(not module.main(["--zurueck", str(backup), str(host)]), "Normal rollback failed")
        require(fingerprint(host) == before, "Normal rollback differed from baseline")
        print(f"Normal combined adoption and rollback verified against {len(before)} original files.")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("evidence", type=Path)
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1]
    evidence = args.evidence.resolve(strict=True)
    require(evidence != source and source not in evidence.parents, "Evidence must be outside STEPS")
    module = verify_checkpoint(args.checkpoint.resolve(strict=True), source)
    rehearse(source, evidence, module)


if __name__ == "__main__":
    main()
