"""Build and smoke-test a local STEPS Windows x64 development ZIP."""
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
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.distribution_resources import ROOT, resource_mappings
from scripts.package_license_notices import copy_notices


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def source_data() -> list[Path]:
    return [
        source.relative_to(ROOT)
        for source, _destination in resource_mappings(include_documents=True)
    ]


def build(output: Path) -> Path:
    if sys.platform != "win32" or platform.machine().lower() not in {"amd64", "x86_64"}:
        raise ValueError("This development artifact requires Windows x64")
    if version("pyinstaller") != "6.22.3":
        raise ValueError("Use the pinned Windows portable build environment")
    output = output.resolve()
    if output == ROOT or output.is_relative_to(ROOT):
        raise ValueError("Build outside the source checkout")
    app_version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    output.mkdir(parents=True, exist_ok=True)
    artifact = output / f"STEPS-{app_version}-windows-x64.zip"
    report = artifact.with_suffix(".json")
    if artifact.exists() or report.exists():
        raise FileExistsError("Choose a fresh output directory for this artifact version")

    data = source_data()
    with tempfile.TemporaryDirectory(prefix="steps-win-", dir=output) as directory:
        stage = Path(directory)
        args = [
            sys.executable, "-B", "-m", "PyInstaller", "--onedir", "--windowed",
            "--name", "STEPS", "--distpath", str(stage / "dist"),
            "--workpath", str(stage / "work"), "--specpath", str(stage),
            "--paths", str(ROOT), "--icon", str(ROOT / "app/assets/brand/steps.ico"),
        ]
        for relative in data:
            args += [
                "--add-data",
                f"{ROOT / relative}{os.pathsep}{relative.parent.as_posix()}",
            ]
        subprocess.run([*args, str(ROOT / "app/main.py")], cwd=stage, check=True, timeout=180)
        portable = stage / "dist/STEPS"
        resources = portable / "_internal"
        fingerprints = {}
        for relative in data:
            bundled = resources / relative
            checksum = digest(bundled)
            if checksum != digest(ROOT / relative):
                raise ValueError(f"Bundled resource differs from checkout: {relative}")
            fingerprints[relative.as_posix()] = checksum
        notice_hashes = copy_notices(portable / "licenses")

        executable = portable / "STEPS.exe"
        environment = os.environ.copy()
        for key in ("PYTHONPATH", "PYTHONHOME"):
            environment.pop(key, None)
        environment["STEPS_DATA_DIR"] = str(stage / "profile")
        for language in ("de", "en"):
            subprocess.run(
                [str(executable), "--headless", "--language", language],
                cwd=stage, env=environment, check=True, timeout=35,
            )
        midi = stage / "isolated.mid"
        subprocess.run(
            [str(executable), "--export-midi", str(midi)],
            cwd=stage, env=environment, check=True, timeout=35,
        )
        if midi.read_bytes()[:4] != b"MThd":
            raise ValueError("Packaged MIDI export is missing its SMF header")

        temporary_zip = stage / artifact.name
        with ZipFile(temporary_zip, "x", ZIP_DEFLATED, compresslevel=6) as archive:
            for path in sorted(portable.rglob("*")):
                if path.is_file():
                    archive.write(path, path.relative_to(portable.parent))
        with ZipFile(temporary_zip) as archive:
            if archive.testzip() is not None:
                raise ValueError("Portable archive failed CRC verification")
        metadata = {
            "stage": "local-development",
            "revision": subprocess.check_output(
                ["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True
            ).strip(),
            "python": platform.python_version(),
            "pyinstaller": version("pyinstaller"),
            "artifact_sha256": digest(temporary_zip),
            "executable_sha256": digest(executable),
            "resource_sha256": fingerprints,
            "license_notices_sha256": notice_hashes,
            "midi_smoke_sha256": digest(midi),
            "headless_languages": ["de", "en"],
            "distribution_license_audit": "pending",
        }
        temporary_zip.rename(artifact)
        report.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    return artifact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(build(args.output))


if __name__ == "__main__":
    main()
