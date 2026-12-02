"""Write a source-bound receipt for a verified native development artifact."""

from __future__ import annotations

import argparse
from hashlib import file_digest
import json
import platform
from pathlib import Path
import subprocess
import sys
import tomllib
from importlib.metadata import version

import tkinter

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.distribution_resources import ROOT, resource_mappings


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def create_receipt(artifact: Path, verification: Path) -> dict:
    artifact = artifact.resolve(strict=True)
    evidence = json.loads(verification.read_text(encoding="utf-8"))
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "GLIDE_INTEGRATION_MANIFEST.json").read_text(encoding="utf-8"))
    status = subprocess.check_output(
        ["git", "-C", str(ROOT), "status", "--porcelain"],
        text=True,
    )
    source_files = {target.as_posix(): sha256(source) for source, target in resource_mappings()}
    return {
        "schema_version": 1,
        "source": {
            "commit": subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
            ).strip(),
            "tree": subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", "HEAD^{tree}"], text=True
            ).strip(),
            "dirty": bool(status),
        },
        "application_version": (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        "package_version": project["project"]["version"],
        "platform": platform.platform(),
        "architecture": platform.machine(),
        "python": platform.python_version(),
        "tcl_tk": tkinter.Tcl().eval("info patchlevel"),
        "packaging_tool": {"name": "PyInstaller", "version": version("pyinstaller")},
        "framework_versions": {
            "glide_shell": manifest["checkpoint"]["shell"],
            "glide_bento": manifest["checkpoint"]["bento"],
            "glide_system": manifest["checkpoint"]["glide_system"],
        },
        "resource_manifest_sha256": sha256(ROOT / "distribution_resources.json"),
        "resource_sha256": source_files,
        "artifact": {
            "path": artifact.name,
            "size_bytes": artifact.stat().st_size,
            "sha256": sha256(artifact),
        },
        "signing_status": (
            "ad-hoc-development-signature"
            if sys.platform == "darwin"
            else "unsigned-development-artifact"
        ),
        "verification": evidence,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--verification", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    receipt = create_receipt(args.artifact, args.verification)
    args.output.write_text(
        json.dumps(receipt, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
