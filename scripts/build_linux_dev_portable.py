"""Build and smoke-test a local STEPS Linux x86_64 development archive."""

from __future__ import annotations

import argparse
from hashlib import file_digest
from importlib.metadata import version
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.distribution_resources import ROOT, resource_mappings
from scripts.package_license_notices import copy_notices
from src.steps.midi import SMFParser


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def build(output: Path) -> Path:
    if sys.platform != "linux" or platform.machine().lower() not in {"x86_64", "amd64"}:
        raise RuntimeError("The Linux development artifact requires a native Linux x86_64 runner")
    if version("pyinstaller") != "6.22.3":
        raise ValueError("Use PyInstaller 6.22.3 for the Linux development build")
    output = output.resolve()
    if output == ROOT or output.is_relative_to(ROOT):
        raise ValueError("Build outside the source checkout")
    output.mkdir(parents=True, exist_ok=True)
    app_version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    artifact = output / f"STEPS-{app_version}-linux-x86_64.tar.gz"
    report = output / f"STEPS-{app_version}-linux-x86_64-verification.json"
    if artifact.exists() or report.exists():
        raise FileExistsError("Choose a fresh output directory for this artifact version")

    mappings = resource_mappings(include_documents=True)
    with tempfile.TemporaryDirectory(prefix="steps-linux-", dir=output) as temp:
        stage = Path(temp)
        command = [
            sys.executable, "-B", "-m", "PyInstaller", "--noconfirm", "--onedir",
            "--name", "STEPS", "--distpath", str(stage / "dist"),
            "--workpath", str(stage / "work"), "--specpath", str(stage),
            "--paths", str(ROOT),
        ]
        for source, destination in mappings:
            command.extend((
                "--add-data",
                f"{source}{os.pathsep}{destination.parent.as_posix()}",
            ))
        command.append(str(ROOT / "app/main.py"))
        subprocess.run(command, cwd=ROOT, check=True, timeout=240)
        portable = stage / "dist/STEPS"
        resources = portable / "_internal"
        fingerprints = {}
        for source, destination in mappings:
            packaged = resources / destination
            if digest(packaged) != digest(source):
                raise ValueError(f"Packaged resource differs from checkout: {destination}")
            fingerprints[destination.as_posix()] = digest(packaged)

        notice_hashes = copy_notices(portable / "licenses")
        launcher = portable / "run-steps.sh"
        launcher.write_text(
            '#!/bin/sh\nset -eu\nexec "$(dirname -- "$0")/STEPS" "$@"\n',
            encoding="utf-8",
        )
        launcher.chmod(0o755)
        executable = portable / "STEPS"
        environment = os.environ.copy()
        environment.pop("PYTHONPATH", None)
        environment.pop("PYTHONHOME", None)
        environment["STEPS_DATA_DIR"] = str(stage / "profile")
        for language in ("en", "de"):
            subprocess.run(
                [str(executable), "--headless", "--language", language],
                cwd=stage, env=environment, check=True, timeout=40,
            )
        midi = stage / "smoke.mid"
        subprocess.run(
            [str(executable), "--export-midi", str(midi)],
            cwd=stage, env=environment, check=True, timeout=40,
        )
        parsed = SMFParser.parse(midi.read_bytes())
        notes_by_track = [len(track.notes) for track in parsed.tracks]
        if len(notes_by_track) != 3 or notes_by_track[0] or not all(notes_by_track[1:]):
            raise ValueError("Packaged MIDI export did not produce expected tracks")

        (portable / "STEPS.png").write_bytes((Path(__file__).resolve().parents[1] / "app/assets/brand/steps-app-icon-512.png").read_bytes())
        (portable / "STEPS.desktop").write_text(
            "[Desktop Entry]\nType=Application\nName=STEPS\nExec=STEPS\nIcon=STEPS\n", encoding="utf-8")
        temporary = stage / artifact.name
        with tarfile.open(temporary, "w:gz") as archive:
            archive.add(portable, arcname="STEPS")
        with tarfile.open(temporary, "r:gz") as archive:
            if not any(item.name == "STEPS/STEPS" for item in archive.getmembers()):
                raise ValueError("Linux archive is missing the application executable")
        metadata = {
            "stage": "local-development",
            "revision": subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
            ).strip(),
            "resource_sha256": fingerprints,
            "license_notices_sha256": notice_hashes,
            "executable_sha256": digest(executable),
            "artifact_sha256": digest(temporary),
            "headless_languages": ["en", "de"],
            "midi_export": {
                "notes_by_track": notes_by_track,
                "sha256": digest(midi),
            },
            "distribution_license_audit": "pending",
        }
        temporary.replace(artifact)
        report.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return artifact


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(build(args.output))


if __name__ == "__main__":
    main()
