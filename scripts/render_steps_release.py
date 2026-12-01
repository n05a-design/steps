"""Render a local STEPS release draft from real, versioned artifacts."""
from __future__ import annotations

import argparse
from hashlib import file_digest
from html import escape
from pathlib import Path
import re
from string import Template
import subprocess
import tomllib

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/n05a-design/steps"
RAW = "https://raw.githubusercontent.com/n05a-design/steps"
ASSETS = {
    "wheel": ("Python wheel", "steps_music-{package}-py3-none-any.whl"),
    "source": ("Source archive", "steps_music-{package}.tar.gz"),
    "portable": ("Windows portable", "STEPS-{version}-windows-x64.zip"),
    "installer": ("Windows installer", "STEPS-{version}-windows-x64.exe"),
    "dmg": ("macOS Apple Silicon", "STEPS-{version}-macos-arm64.dmg"),
    "macos-tar": ("macOS Apple Silicon archive", "STEPS-{version}-macos-arm64.tar.gz"),
}
INSTALL = {
    "wheel": "Install the local wheel using `python -m pip install <wheel>`, then run `steps-desktop`.",
    "source": "Extract the source archive, then run `python -m app` from the extracted source tree.",
    "portable": "Extract the ZIP and open the STEPS application inside.",
    "installer": "Run the STEPS installer and follow its instructions.",
    "dmg": "Open the disk image and copy the app to Applications.",
    "macos-tar": "Extract the archive before launching the bundled app.",
}


def render(root: Path, revision: str, artifacts: dict[str, Path]) -> str:
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Expected a complete source revision")
    app_version = (root / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+-dev", app_version):
        raise ValueError("Expected a STEPS development version")
    package = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    if package["version"] != app_version.removesuffix("-dev") + ".dev0":
        raise ValueError("STEPS app and package versions disagree")
    if package["name"] != "steps-music" or package["license"]["text"] != "MPL-2.0":
        raise ValueError("Unexpected product or license")
    for path in ("LICENSE", *(f"glide_shell/brand_assets/{key}.png"
                              for key in ("steps", "glide", "chess-and-chains"))):
        if not (root / path).is_file():
            raise ValueError(f"Missing release resource: {path}")
    if not artifacts or artifacts.keys() - ASSETS.keys():
        raise ValueError("Supply at least one asset of a supported kind")

    downloads, checksums, installation = [], [], []
    expected_digests = {}
    for kind, (label, pattern) in ASSETS.items():
        if kind not in artifacts:
            continue
        path = artifacts[kind]
        expected = pattern.format(package=package["version"], version=app_version)
        if path.name != expected or path.is_symlink() or not path.is_file() or path.stat().st_size == 0:
            raise ValueError(f"Missing, empty or incorrectly named artifact; expected {expected}")
        with path.open("rb") as handle:
            digest = file_digest(handle, "sha256").hexdigest()
        expected_digests[path.name] = digest
        downloads.append(f"| {label} | [`{path.name}`]({REPO}/releases/download/v{app_version}/{path.name}) |")
        checksums.append(f"| `{path.name}` | `{digest}` |")
        installation.append(f"- {INSTALL[kind]}")
    change = (root / "CHANGELOG.md").read_text(encoding="utf-8").split("\n## ", 2)[1]
    if not change.startswith(f"Unreleased – {app_version} "):
        raise ValueError("Current version is missing from the technical changelog")
    ref = f"{REPO}/blob/{revision}"
    raw = f"{RAW}/{revision}/glide_shell/brand_assets"
    values = {
        "version": app_version, "revision": revision, "logo": f"{raw}/steps.png",
        "glide_logo": f"{raw}/glide.png", "chess_logo": f"{raw}/chess-and-chains.png",
        "documentation": f"{ref}/README.md", "roadmap": f"{ref}/docs/roadmap/ROADMAP_AND_RESOURCE_PLAN.md",
        "status": f"{ref}/docs/IMPLEMENTATION.md", "license": f"{ref}/LICENSE",
        "evidence": f"{ref}/docs/governance/glide/VALIDATION.md",
        "downloads": "\n".join(downloads), "checksums": "\n".join(checksums),
        "installation": "\n".join(installation),
        "highlights": "- Open the new Home view to continue a progression or reach the keyboard, harmony tools and reviewed library.\n"
                      "- Explore the local software portfolio from Help.",
        "technical_changelog": "<pre>" + escape(change) + "</pre>", "screenshot": "",
    }
    template = Template((root / "templates/steps_release.md.in").read_text(encoding="utf-8"))
    body = template.substitute(values)
    if re.search(r"\$\{?[A-Za-z_]\w*|\b(?:TODO|TBD)\b|\b(?:signed|notarized)\b", body, re.I):
        raise ValueError("Release draft contains a placeholder or unverified signing claim")
    if f'<h1 align="center">STEPS {app_version}</h1>' not in body:
        raise ValueError("Release draft has the wrong product or version title")
    if f"[Mozilla Public License 2.0]({ref}/LICENSE)" not in body:
        raise ValueError("Release draft is missing the STEPS license link")
    download_links = re.findall(r"https://github\.com/[^\s)<>]+/releases/download/[^\s)<>]+", body)
    expected_links = [f"{REPO}/releases/download/v{app_version}/{name}" for name in expected_digests]
    if download_links != expected_links:
        raise ValueError("Release draft has unexpected or missing download URLs")
    for name, digest in expected_digests.items():
        if f"| `{name}` | `{digest}` |" not in body:
            raise ValueError(f"Release draft is missing the checksum for {name}")
    return body


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--asset", action="append", required=True, metavar="KIND=PATH")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    artifacts = {}
    for specification in args.asset:
        kind, separator, path = specification.partition("=")
        if not separator or not path or kind in artifacts:
            parser.error(f"Invalid or duplicate asset specification: {specification}")
        artifacts[kind] = Path(path)
    revision = subprocess.check_output(["git", "-C", ROOT, "rev-parse", "HEAD"], text=True).strip()
    try:
        body = render(ROOT, revision, artifacts)
        with args.output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(body)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(1, f"Release draft generation failed: {error}\n")


if __name__ == "__main__":
    main()
