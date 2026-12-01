"""Build and smoke-test a local STEPS Windows x64 development ZIP."""
from __future__ import annotations

import argparse
from hashlib import file_digest
from importlib.metadata import distribution, version
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]


def digest(path: Path) -> str:
    with path.open("rb") as handle:
        return file_digest(handle, "sha256").hexdigest()


def source_data() -> list[Path]:
    return [
        Path("LICENSE"), Path("README.md"), Path("README.de.md"),
        Path("design/tokens/tokens.json"), Path("knowledge/sources/registry.yaml"),
        Path("glide_shell/LICENSE"),
        *(path.relative_to(ROOT) for pattern in (
            "app/assets/brand/*", "app/locales/*.json", "glide_shell/*.json",
            "glide_shell/*.md", "glide_shell/brand_assets/*", "glide_bento/*.json",
            "glide_bento/*.md", "src/steps/progression/*.json",
        ) for path in sorted(ROOT.glob(pattern)) if path.is_file()),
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
            args += ["--add-data", f"{ROOT / relative}:{relative.parent.as_posix()}"]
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
        notices = portable / "licenses"
        notices.mkdir()
        shutil.copyfile(ROOT / "LICENSE", notices / "STEPS-MPL-2.0.txt")
        shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", notices / "Python-LICENSE.txt")
        pyinstaller = distribution("pyinstaller")
        for path in pyinstaller.files or ():
            if path.name.upper().startswith(("COPYING", "LICENSE")) and "dist-info" in str(path):
                name = "PyInstaller-" + path.name
                shutil.copyfile(pyinstaller.locate_file(path), notices / name)
        tk_license = next(Path(sys.base_prefix).glob("tcl/tk*/demos/license.terms"), None)
        if tk_license is not None:
            shutil.copyfile(tk_license, notices / "Tk-license.terms")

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
            "pyinstaller": pyinstaller.version,
            "artifact_sha256": digest(temporary_zip),
            "executable_sha256": digest(executable),
            "resource_sha256": fingerprints,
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
