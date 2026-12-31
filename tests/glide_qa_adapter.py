"""Lean STEPS Consumer-QA Adapter for Glide layout and geometry verification.

While STEPS remains on the active productive pin (``glide_shell 0.24.1`` /
``glide_bento 0.12.0``), ``PRE_ADOPTION_BASELINE_ONLY`` baseline helpers keep
existing STEPS geometry checks runnable without importing unreleased Glide code.

Once the consolidated Glide checkpoint is adopted, the official ``glide_layout_qa``
module MUST be loaded with ``require_official=True`` so missing, tampered, or
version-incompatible QA modules fail closed without silent fallback.
"""
from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path
import re
from typing import Any, Callable, Iterable
import unittest

PRE_ADOPTION_BASELINE_ONLY = True
REQUIRED_OFFICIAL_QA_EXPORTS: tuple[str, ...] = (
    "assert_outer_alignment",
    "assert_empty_rows",
)


def _parse_semver(raw: object) -> tuple[int, ...]:
    text = str(raw or "").strip()
    match = re.match(r"^(\d+)\.(\d+)(?:\.(\d+))?", text)
    if not match:
        raise RuntimeError(f"Invalid official glide_layout_qa version: {raw!r}")
    return tuple(int(part or 0) for part in match.groups())


def verify_official_glide_qa(
    path: Path,
    *,
    min_version: tuple[int, ...] = (1, 0, 0),
    expected_sha256: str | None = None,
) -> Any:
    """Load and strictly verify an official ``glide_layout_qa.py`` module."""
    if not path.is_file():
        raise RuntimeError(f"Official glide_layout_qa module not found: {path}")
    raw_bytes = path.read_bytes()
    if expected_sha256 is not None:
        actual_sha = hashlib.sha256(raw_bytes).hexdigest()
        if actual_sha != expected_sha256:
            raise RuntimeError(
                f"Official glide_layout_qa SHA-256 mismatch: expected {expected_sha256}, got {actual_sha}"
            )

    spec = importlib.util.spec_from_file_location("glide_layout_qa", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load module spec from {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)

    raw_version = getattr(module, "QA_VERSION", getattr(module, "__version__", None))
    parsed_version = _parse_semver(raw_version)
    if parsed_version < min_version:
        raise RuntimeError(
            f"Official glide_layout_qa version {parsed_version} < required {min_version}"
        )

    missing = [name for name in REQUIRED_OFFICIAL_QA_EXPORTS if not callable(getattr(module, name, None))]
    has_bounds = callable(getattr(module, "visible_surface_bounds", None)) or callable(
        getattr(module, "_visible_surface_bounds", None)
    )
    if not has_bounds:
        missing.append("visible_surface_bounds/_visible_surface_bounds")
    if missing:
        raise RuntimeError(f"Official glide_layout_qa missing required exports: {', '.join(missing)}")
    return module


def load_official_glide_qa(
    path: Path | None = None,
    *,
    require_official: bool = False,
    min_version: tuple[int, ...] = (1, 0, 0),
    expected_sha256: str | None = None,
) -> Any | None:
    """Return the verified official ``glide_layout_qa`` module.

    When ``require_official=True``, missing, tampered, or incompatible modules
    raise ``RuntimeError`` instead of silently falling back to baseline checks.
    """
    candidate = path or (Path(__file__).resolve().parents[1] / "tools" / "glide_layout_qa.py")
    if not candidate.is_file():
        if require_official:
            raise RuntimeError(f"Required official glide_layout_qa module missing: {candidate}")
        return None
    return verify_official_glide_qa(
        candidate,
        min_version=min_version,
        expected_sha256=expected_sha256,
    )


def visible_surface_bounds(widget: Any, *, official_qa: Any | None = None) -> tuple[int, int, int, int]:
    """Return ``(left, top, right, bottom)`` in root coordinates for a painted surface."""
    if official_qa is not None:
        fn = getattr(official_qa, "visible_surface_bounds", None) or getattr(
            official_qa, "_visible_surface_bounds", None
        )
        if callable(fn):
            return tuple(fn(widget))
    wx = widget.winfo_rootx()
    wy = widget.winfo_rooty()
    ww = widget.winfo_width()
    wh = widget.winfo_height()
    canvas = getattr(widget, "canvas", None)
    if canvas is not None and hasattr(canvas, "bbox"):
        bbox = canvas.bbox("all")
        if bbox is not None:
            cx, cy = canvas.winfo_rootx(), canvas.winfo_rooty()
            return (cx + bbox[0], cy + bbox[1], cx + bbox[2], cy + bbox[3])
    return (wx, wy, wx + ww, wy + wh)


def assert_outer_alignment(
    case: unittest.TestCase,
    *,
    container_x: int,
    container_y: int,
    container_w: int,
    container_h: int,
    canvas_w: int,
    canvas_inset: int,
    card_left: int,
    card_right: int,
    expected_margin: int,
    scrollbar_box: tuple[int, int, int, int] | None = None,
    actionbar_box: tuple[int, int, int, int] | tuple[int, int, bool] | None = None,
    tolerance: int = 0,
    label: str = "",
    official_qa: Any | None = None,
) -> None:
    """Verify outer alignment, delegating to ``official_qa`` when supplied."""
    if official_qa is not None:
        official_qa.assert_outer_alignment(
            case,
            container_x=container_x,
            container_y=container_y,
            container_w=container_w,
            container_h=container_h,
            canvas_w=canvas_w,
            canvas_inset=canvas_inset,
            card_left=card_left,
            card_right=card_right,
            expected_margin=expected_margin,
            scrollbar_box=scrollbar_box,
            actionbar_box=actionbar_box,
            label=label,
        )
        return

    container_r = container_x + container_w
    case.assertLessEqual(
        abs(canvas_w - container_w), tolerance,
        f"{label}: canvas lost width ({canvas_w} vs {container_w})",
    )
    case.assertLessEqual(
        abs((card_left - container_x) - expected_margin), tolerance,
        f"{label}: left outer edge misaligned ({card_left - container_x} vs {expected_margin})",
    )
    case.assertLessEqual(
        abs((container_r - card_right) - expected_margin), tolerance,
        f"{label}: right outer edge misaligned ({container_r - card_right} vs {expected_margin})",
    )
    if scrollbar_box is not None:
        assert_scrollbar_gutter_and_focus(
            case,
            container_x=container_x,
            container_y=container_y,
            container_w=container_w,
            container_h=container_h,
            canvas_inset=canvas_inset,
            card_right=card_right,
            scrollbar_box=scrollbar_box,
            label=label,
        )
    if actionbar_box is not None:
        ab_h, ab_children, ab_mapped = actionbar_box
        if ab_mapped and ab_children == 0:
            case.assertEqual(ab_h, 0, f"{label}: empty actionbar reserves {ab_h}px")


def assert_scrollbar_gutter_and_focus(
    case: unittest.TestCase,
    *,
    container_x: int,
    container_y: int,
    container_w: int,
    container_h: int,
    canvas_inset: int,
    card_right: int,
    scrollbar_box: tuple[int, int, int, int],
    min_focus_px: int = 2,
    label: str = "",
) -> None:
    """Ensure the scrollbar sits outside painted cards and strictly inside the canvas focus ring."""
    case.assertGreaterEqual(
        canvas_inset, min_focus_px,
        f"{label}: canvas focus inset {canvas_inset}px < {min_focus_px}px",
    )
    container_r = container_x + container_w
    sx, sy, sw, sh = scrollbar_box
    sr = sx + sw
    sb = sy + sh
    case.assertGreaterEqual(sx, card_right, f"{label}: scrollbar overlaps visible card")
    case.assertLessEqual(sr, container_r - canvas_inset, f"{label}: scrollbar overlaps right focus border")
    case.assertGreaterEqual(sy, container_y + canvas_inset, f"{label}: scrollbar overlaps top focus border")
    case.assertLessEqual(sb, container_y + container_h - canvas_inset, f"{label}: scrollbar overlaps bottom focus border")


def assert_vertical_outer_alignment(
    case: unittest.TestCase,
    *,
    area_y: int,
    canvas_y: int,
    origin_y: int,
    canvas_inset: int,
    card_top: int,
    expected_top: int,
    yview_top: float,
    label: str = "",
) -> None:
    """Separate viewport outer edge, logical content origin, scroll offset, and card top."""
    logical_origin_y = origin_y - canvas_inset
    case.assertEqual(canvas_y, area_y, f"{label}: viewport outer top edge shifted")
    case.assertEqual(card_top - logical_origin_y, expected_top, f"{label}: inner top margin misaligned")
    if yview_top == 0.0:
        case.assertEqual(logical_origin_y, area_y, f"{label}: logical content origin shifted at yview=0")
        case.assertEqual(card_top - area_y, expected_top, f"{label}: visible card top edge misaligned at yview=0")


def assert_empty_rows_collapsed(
    case: unittest.TestCase,
    *,
    header_frame: Any | None = None,
    has_header_text: bool = True,
    actionbar: Any | None = None,
    label: str = "",
    official_qa: Any | None = None,
) -> None:
    """Verify empty Bento headers and empty actionbars reserve 0 px height."""
    if official_qa is not None:
        official_qa.assert_empty_rows(
            case,
            header_frame=header_frame,
            has_header_text=has_header_text,
            actionbar=actionbar,
            label=label,
        )
        return
    if header_frame is not None and not has_header_text:
        children = [c for c in header_frame.winfo_children() if c.winfo_ismapped()]
        if not children and header_frame.winfo_ismapped():
            case.assertEqual(
                header_frame.winfo_height(), 0,
                f"{label}: empty header frame reserves {header_frame.winfo_height()}px",
            )
    if actionbar is not None and actionbar.winfo_ismapped():
        children = [c for c in actionbar.winfo_children() if c.winfo_ismapped()]
        if not children:
            case.assertEqual(
                actionbar.winfo_height(), 0,
                f"{label}: empty actionbar reserves {actionbar.winfo_height()}px",
            )


def assert_no_content_clipping(
    case: unittest.TestCase,
    container: Any,
    widgets: Iterable[Any],
    *,
    tolerance: int = 1,
    label: str = "",
) -> None:
    """Verify mapped child widgets fit inside their container without horizontal/vertical clipping."""
    cx = container.winfo_rootx()
    cy = container.winfo_rooty()
    cr = cx + container.winfo_width()
    cb = cy + container.winfo_height()
    for widget in widgets:
        if not widget.winfo_ismapped():
            continue
        wx = widget.winfo_rootx()
        wy = widget.winfo_rooty()
        ww = widget.winfo_width()
        wh = widget.winfo_height()
        req_w = widget.winfo_reqwidth()
        case.assertGreaterEqual(wx, cx - tolerance, f"{label}: widget clipped on left ({wx} < {cx})")
        case.assertLessEqual(wx + ww, cr + tolerance, f"{label}: widget clipped on right ({wx + ww} > {cr})")
        case.assertLessEqual(req_w, ww + tolerance, f"{label}: widget text/content reqwidth {req_w} > width {ww}")
        case.assertLessEqual(wy + wh, cb + tolerance, f"{label}: widget clipped on bottom ({wy + wh} > {cb})")


def assert_scrollability_stability(
    case: unittest.TestCase,
    viewport: Any,
    surface: Any,
    toggle_fn: Callable[[], None],
    *,
    update_fn: Callable[[], None],
    tolerance: int = 0,
    label: str = "",
) -> None:
    """Ensure canvas width and surface right edge do not jump when scrollability toggles."""
    update_fn()
    canvas_before = viewport.canvas.winfo_width()
    right_before = surface.winfo_rootx() + surface.winfo_width()
    toggle_fn()
    update_fn()
    canvas_after = viewport.canvas.winfo_width()
    right_after = surface.winfo_rootx() + surface.winfo_width()
    case.assertLessEqual(
        abs(canvas_after - canvas_before), tolerance,
        f"{label}: canvas width jumped ({canvas_before} -> {canvas_after})",
    )
    case.assertLessEqual(
        abs(right_after - right_before), tolerance,
        f"{label}: surface right edge jumped ({right_before} -> {right_after})",
    )


def assert_semantic_metrics(
    case: unittest.TestCase,
    widget: Any,
    *,
    min_height: int | None = None,
    max_height: int | None = None,
    scaling: float = 1.0,
    tolerance: int = 2,
    label: str = "",
) -> None:
    """Verify semantic widget height against scaled design-role bounds."""
    actual_h = widget.winfo_height()
    if min_height is not None:
        expected_min = round(min_height * scaling) - tolerance
        case.assertGreaterEqual(
            actual_h, expected_min,
            f"{label}: height {actual_h}px < scaled min {expected_min}px",
        )
    if max_height is not None:
        expected_max = round(max_height * scaling) + tolerance
        case.assertLessEqual(
            actual_h, expected_max,
            f"{label}: height {actual_h}px > scaled max {expected_max}px",
        )
