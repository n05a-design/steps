"""Build a local macOS STEPS development bundle from the active environment."""

from __future__ import annotations

import argparse
from pathlib import Path
import platform
import plistlib
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.brand import MACOS_ICON_SHARE
from scripts.distribution_resources import resource_mappings
from scripts.package_license_notices import copy_notices


def build(output: Path) -> Path:
    if sys.platform != "darwin":
        raise RuntimeError("The macOS bundle must be built on macOS")
    if platform.machine().lower() not in {"arm64", "aarch64"}:
        raise RuntimeError("The macOS development bundle requires Apple Silicon (arm64)")
    output = output.resolve()
    if output == ROOT or output.is_relative_to(ROOT):
        raise ValueError("Build outside the source checkout")
    output.mkdir(parents=True, exist_ok=True)

    assets = ROOT / "app/assets/brand"
    iconset = output / "STEPS.iconset"
    iconset.mkdir()
    # Match the visible footprint of Glide's dedicated macOS icon master.
    master = output / "STEPS-macos-1024.png"
    footprint = str(round(1024 * MACOS_ICON_SHARE))
    subprocess.run(
        ["sips", "-z", footprint, footprint, "-p", "1024", "1024",
         str(assets / "steps-app-icon-512.png"), "--out", str(master)],
        check=True, capture_output=True,
    )
    for size in (16, 32, 128, 256, 512):
        for factor, suffix in ((1, ""), (2, "@2x")):
            pixels = str(size * factor)
            subprocess.run(
                ["sips", "-z", pixels, pixels, str(master),
                 "--out", str(iconset / f"icon_{size}x{size}{suffix}.png")],
                check=True, capture_output=True,
            )
    icon = output / "STEPS.icns"
    subprocess.run(
        ["iconutil", "-c", "icns", str(iconset), "-o", str(icon)],
        check=True,
    )

    command = [
        sys.executable, "-B", "-m", "PyInstaller", "--noconfirm", "--onedir",
        "--windowed", "--name", "STEPS-Dev",
        "--osx-bundle-identifier", "de.n05a.steps.dev", "--icon", str(icon),
        "--distpath", str(output / "dist"), "--workpath", str(output / "work"),
        "--specpath", str(output), "--paths", str(ROOT),
    ]
    for source, destination in resource_mappings():
        command.extend(("--add-data", f"{source}:{destination.parent.as_posix()}"))
    command.append(str(ROOT / "app/main.py"))
    subprocess.run(command, cwd=ROOT, check=True)

    bundle = output / "dist/STEPS-Dev.app"
    plist = bundle / "Contents/Info.plist"
    metadata = plistlib.loads(plist.read_bytes())
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    metadata["CFBundleShortVersionString"] = version.split("-", 1)[0]
    metadata["CFBundleVersion"] = metadata["CFBundleShortVersionString"]
    metadata["STEPSDevelopmentVersion"] = version
    plist.write_bytes(plistlib.dumps(metadata))
    copy_notices(bundle / "Contents/Resources/licenses")
    subprocess.run(
        ["codesign", "--force", "--deep", "--sign", "-", str(bundle)],
        check=True,
    )
    verification = subprocess.run(
        [
            sys.executable, "-B", str(ROOT / "scripts/verify_macos_dev_app.py"),
            str(bundle),
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    (output / "STEPS-Dev-verification.json").write_text(
        verification.stdout,
        encoding="utf-8",
    )
    return bundle


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(build(args.output))


if __name__ == "__main__":
    main()
