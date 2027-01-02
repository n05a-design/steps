"""Seal the current host's development packages outside the checkout."""
import hashlib
import json
import os
import platform
import shutil
import subprocess
import tarfile
import zipfile
from pathlib import Path


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inventory(archive):
    """Fingerprint actual portable files, including native dependencies and notices."""
    entries = []
    def add(name, stream):
        with stream:
            checksum = hashlib.file_digest(stream, "sha256").hexdigest()
        entries.append({"type": "file", "name": name, "hashes": [{"alg": "SHA-256", "content": checksum}]})
    if archive.suffix == ".zip":
        with zipfile.ZipFile(archive) as package:
            for info in package.infolist():
                if not info.is_dir():
                    add(info.filename, package.open(info))
    else:
        with tarfile.open(archive, "r|gz") as package:
            for member in package:
                if member.isfile():
                    add(member.name, package.extractfile(member))
    if not any("license" in entry["name"].lower() for entry in entries):
        raise ValueError("Missing portable license notices")
    return entries


def seal():
    temp = Path(os.environ["RUNNER_TEMP"])
    host = os.environ["RUNNER_OS"]
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    if commit != os.environ["GITHUB_SHA"]:
        raise ValueError("Wrong checkout")
    dest = temp / "delivery"
    dest.mkdir()
    chess = Path("packaging/core20k.zip").exists()
    source = temp / ("cc-native" if chess else "steps-windows") if chess or host == "Windows" else temp
    for item in source.iterdir():
        if item.is_file() and (chess or item.name.startswith("STEPS-")) and item.name.endswith(
            (".exe", ".zip", ".dmg", ".json", ".tar.gz")
        ):
            shutil.copyfile(item, dest / item.name)
    required = {"Windows": [".exe", ".zip"], "Linux": [".tar.gz"], "macOS": [".dmg", ".zip"]}
    for suffix in required[host]:
        if len(list(dest.glob("*" + suffix))) != 1:
            raise ValueError(f"Expected one {suffix} in {dest}")
    receipt, = dest.glob("*receipt.json")
    data = json.loads(receipt.read_text(encoding="utf-8"))
    if data["source"]["commit"] != commit or data["source"]["dirty"]:
        raise ValueError("Dirty or mismatched build")
    version = data["application_version"]
    product = "ChessAndChains" if chess else "STEPS"
    prefix = f"{product}-{version}-{host}-{commit[:12]}"
    shutil.copyfile("LICENSE", dest / "LICENSE.txt")
    shutil.copyfile("BUILD.md", dest / "START.md")
    shutil.copyfile("GLIDE_INTEGRATION_MANIFEST.json", dest / "framework.json")
    archive = dest / f"{prefix}-python.zip"
    subprocess.run(["git", "archive", "--format=zip", "-o", str(archive), "HEAD"], check=True)
    with zipfile.ZipFile(archive, "a", compression=8) as package:
        if chess:
            key = data["offline_bundle"]["platform"]
            for item in (temp / "offline").rglob("*"):
                if item.is_file():
                    package.write(item, Path("build/offline-bundle") / key / item.relative_to(temp / "offline"))
        module = "chess_and_chains" if chess else "app.main"
        package.writestr("Start.cmd", f'@cd /d "%~dp0"\r\n@set PYTHONPATH=src\r\n@python -m {module} %*\r\n')
        extra = "chmod +x build/offline-bundle/*/engine/stockfish/stockfish\n" if chess else ""
        package.writestr("Start.sh", '#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\n' + extra +
                         f'PYTHONPATH=src exec python3 -m {module} "$@"\n')
    with zipfile.ZipFile(archive) as sealed:
        bad = sealed.testzip()
        if bad is not None:
            raise ValueError(f"Python archive CRC failure: {bad}")
    components = [(product, version), ("Python", data["python"]), ("PyInstaller", data["packaging_tool"]["version"])]
    if chess:
        components.extend([("Stockfish", "19"), ("NNUE", "1a298aa575a0"),
                           ("lichess-core-20k", data["offline_bundle"]["puzzle_pack"]["version"])])
    versions = data.get("framework_versions") or data["frameworks"]
    components.extend(versions.items())
    portable, = [f for f in dest.iterdir() if f != archive and f.name.endswith((".zip", ".tar.gz"))]
    sbom = {"bomFormat": "CycloneDX", "specVersion": "1.5", "version": 1,
            "components": [{"type": "application", "name": n, "version": v} for n, v in components]}
    sbom["components"].extend(inventory(portable))
    (dest / "sbom.cdx.json").write_text(json.dumps(sbom, indent=2), encoding="utf-8")
    files = {f.name: digest(f) for f in sorted(dest.iterdir())}
    proof = dict(commit=commit, version=version, platform=host, machine=platform.machine(),
                 run=os.environ["GITHUB_RUN_ID"], sha256=files)
    (dest / "build.json").write_text(json.dumps(proof, indent=2), encoding="utf-8")
    files["build.json"] = digest(dest / "build.json")
    (dest / "SHA256SUMS").write_text("".join(f"{h}  {n}\n" for n, h in files.items()), encoding="utf-8")
    with Path(os.environ["GITHUB_ENV"]).open("a", encoding="utf-8") as env:
        print("DELIVERY=" + prefix, file=env)


if __name__ == "__main__":
    seal()
