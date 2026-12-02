"""Resolve the reviewed runtime-resource allowlist used by desktop builders."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "distribution_resources.json"


def resource_mappings(
    *,
    root: Path = ROOT,
    include_documents: bool = False,
) -> list[tuple[Path, Path]]:
    """Return source and bundle-relative destination pairs from the allowlist."""
    manifest_path = root / MANIFEST.name
    data = json.loads(manifest_path.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1:
        raise ValueError("Unsupported distribution-resource manifest schema")

    mappings: list[tuple[Path, Path]] = []
    seen: set[Path] = set()
    sections = ["runtime_resources"]
    if include_documents:
        sections.append("distribution_documents")
    for section in sections:
        entries = data.get(section)
        if not isinstance(entries, list):
            raise ValueError(f"Invalid resource section: {section}")
        for entry in entries:
            pattern = entry.get("pattern")
            destination = Path(entry.get("destination", ""))
            if not isinstance(pattern, str) or not pattern or destination.is_absolute():
                raise ValueError(f"Invalid resource entry in {section}")
            if ".." in destination.parts:
                raise ValueError(f"Resource destination escapes bundle: {destination}")
            matches = sorted(root.glob(pattern))
            if not matches:
                raise FileNotFoundError(f"Resource pattern matched no files: {pattern}")
            for source in matches:
                if source.is_symlink() or not source.is_file() or not source.resolve().is_relative_to(root.resolve()):
                    raise ValueError(f"Resource is not a regular in-tree file: {source}")
                target = destination / source.name
                if target in seen:
                    raise ValueError(f"Duplicate packaged resource destination: {target}")
                seen.add(target)
                mappings.append((source, target))
    return mappings
