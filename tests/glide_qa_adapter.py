"""STEPS binding of the official Glide layout QA oracle.

`tools/glide_layout_qa.py` is the byte-identical module of the adopted checkpoint. It is
loaded fail-closed: a missing, altered or incompatible module raises, there is no local
replacement for its checks. This adapter only maps STEPS call sites to the official ones.
"""
from __future__ import annotations

import functools
import hashlib
import importlib.util
import json
from pathlib import Path
import re
from typing import Any, Callable, Iterable

ROOT = Path(__file__).resolve().parents[1]
OFFICIAL_QA_NAME = "tools/glide_layout_qa.py"
OFFICIAL_QA_MIN_VERSION = (1, 2, 0)
REQUIRED_OFFICIAL_QA_EXPORTS: tuple[str, ...] = (
    "assert_empty_rows",
    "assert_no_content_clipping",
    "assert_no_layout_jump",
    "assert_outer_alignment",
    "assert_vertical_alignment",
    "assert_workspace_geometry",
    "visible_surface_bounds",
)


def _parse_semver(raw: object) -> tuple[int, ...]:
    text = str(raw or "").strip()
    match = re.match(r"^(\d+)\.(\d+)(?:\.(\d+))?", text)
    if not match:
        raise RuntimeError(f"Invalid official glide_layout_qa version: {raw!r}")
    return tuple(int(part or 0) for part in match.groups())


def checkpoint_qa_sha256(root: Path = ROOT) -> str:
    """SHA-256 of the QA module as recorded in the adopted checkpoint."""
    checkpoint = json.loads((root / "manifests/glide/CHECKPOINT.json").read_bytes())
    return next(entry["sha256"] for entry in checkpoint["files"] if entry["path"] == OFFICIAL_QA_NAME)


def load_official_glide_qa(
    path: Path,
    *,
    expected_sha256: str,
    min_version: tuple[int, ...] = OFFICIAL_QA_MIN_VERSION,
) -> Any:
    """Load and strictly verify an official ``glide_layout_qa.py`` module."""
    if not path.is_file():
        raise RuntimeError(f"Official glide_layout_qa module missing: {path}")
    actual_sha = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual_sha != expected_sha256:
        raise RuntimeError(f"Official glide_layout_qa SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}")

    spec = importlib.util.spec_from_file_location("glide_layout_qa", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module spec from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    version = _parse_semver(getattr(module, "QA_CONTRACT_VERSION", None))
    if version < min_version:
        raise RuntimeError(f"Official glide_layout_qa version {version} < required {min_version}")
    missing = [name for name in REQUIRED_OFFICIAL_QA_EXPORTS if not callable(getattr(module, name, None))]
    if missing:
        raise RuntimeError(f"Official glide_layout_qa missing required exports: {', '.join(missing)}")
    return module


@functools.cache
def official_qa() -> Any:
    """The verified module of the adopted checkpoint."""
    return load_official_glide_qa(ROOT / OFFICIAL_QA_NAME, expected_sha256=checkpoint_qa_sha256())


def assert_outer_alignment(**geometry: Any) -> None:
    """Outer edges, scrollbar lane, focus ring and empty actionbar from plain coordinates."""
    official_qa().assert_workspace_geometry(**geometry)


def assert_vertical_outer_alignment(**geometry: Any) -> None:
    """Viewport edge, logical content origin, scroll offset and card top from plain coordinates."""
    official_qa().assert_vertical_alignment(**geometry)


def assert_no_content_clipping(container: Any, widgets: Iterable[Any], *, label: str = "") -> None:
    """Mapped children stay inside `container` and get their requested size."""
    official_qa().assert_no_content_clipping(container, list(widgets), label=label)


def assert_scrollability_stability(
    viewport: Any,
    surface: Any,
    toggle_fn: Callable[[], None],
    *,
    update_fn: Callable[[], None],
    label: str = "",
) -> None:
    """Canvas width and the right surface edge stay put when scrollability toggles."""
    def measure():
        update_fn()
        return viewport.canvas.winfo_width(), surface.winfo_rootx() + surface.winfo_width()

    canvas_before, right_before = measure()
    toggle_fn()
    canvas_after, right_after = measure()
    qa = official_qa()
    qa.assert_no_layout_jump(canvas_before, canvas_after, label=f"{label}/canvas")
    qa.assert_no_layout_jump(right_before, right_after, label=f"{label}/surface-right")
