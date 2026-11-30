"""
STEPS Desktop Application User Settings & Preferences Persistence.

Adheres to Glide Shell architectural rules:
- WA-49: Safe imports with zero side-effects (no directory creation or file I/O upon import).
- WA-50: Clean, modular, well-budgeted functions under 50 lines.
- Safe atomic persistence via temporary file and atomic replace.
- Environment override via STEPS_DATA_DIR for isolated testing without altering user data.
"""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any, Mapping

from glide_shell import runtime_paths
from glide_shell.settings_registry import Setting, SettingsRegistry

APP_NAME = "STEPS"
SETTINGS_FILENAME = "settings.json"
ENV_DATA_DIR = "STEPS_DATA_DIR"

VALID_THEMES = frozenset({
    "system",
    "dark",
    "light",
    "glass-dark",
    "glass-light",
    "dopamine",
    "pixel",
    "contrast-dark",
    "contrast-light",
    "minimal-dark",
    "minimal-light",
})

VALID_BACKGROUNDS = frozenset({
    "default",
    "surface",
    "accent",
    "clear",
    "due_action",
    "export",
    "flag",
    "delete",
    "import",
    "muted",
})

VALID_ACCENTS = frozenset({
    "accent",
    "clear",
    "due_action",
    "export",
    "flag",
    "delete",
    "import",
    "muted",
})

VALID_RADII = frozenset({"large", "standard", "subtle", "flat"})
VALID_SCALES = frozenset({"compact", "standard", "large"})
VALID_WEIGHTS = frozenset({"auto", "standard", "bold"})
VALID_LANGUAGES = frozenset({"system", "de", "en"})


SETTINGS = SettingsRegistry((
    Setting("theme_preference", "choice", "dark", "appearance", "theme.menu", sorted(VALID_THEMES)),
    Setting("background_color", "choice", "default", "appearance", "theme.background.menu", sorted(VALID_BACKGROUNDS)),
    Setting("accent_color", "choice", "accent", "appearance", "theme.accent.menu", sorted(VALID_ACCENTS)),
    Setting("corner_radius", "choice", "standard", "appearance", "theme.radius.menu", sorted(VALID_RADII)),
    Setting("font_scale", "choice", "standard", "appearance", "theme.font_scale.menu", sorted(VALID_SCALES)),
    Setting("font_weight", "choice", "standard", "appearance", "theme.font_weight.menu", sorted(VALID_WEIGHTS)),
    Setting("animations_enabled", "bool", True, "appearance", "theme.animation"),
    Setting("hints_visible", "bool", True, "appearance", "theme.hints"),
    Setting("language", "choice", "system", "general", "language.menu", sorted(VALID_LANGUAGES)),
    Setting("window_geometry", "str", "", "window", "view.window_geometry"),
    Setting("saved_compact_geometry", "str", "", "window", "view.saved_compact_geometry"),
    Setting("sidebar_visible", "bool", True, "navigation", "view.sidebar.button"),
    Setting("sidebar_narrow", "bool", False, "navigation", "view.sidebar.collapse"),
))
DEFAULT_SETTINGS = SETTINGS.defaults()


def resolve_settings_dir(base_dir: str | Path | None = None) -> Path:
    """Resolve directory for user settings without creating it."""
    if base_dir is not None:
        return Path(base_dir).resolve()
    resolved, _ = runtime_paths.resolve_base(
        None,
        os.environ,
        ENV_DATA_DIR,
        runtime_paths.platform_data_dir(APP_NAME),
    )
    return Path(resolved).resolve()


def get_settings_file(base_dir: str | Path | None = None) -> Path:
    """Return absolute path to settings.json without creating files."""
    return resolve_settings_dir(base_dir) / SETTINGS_FILENAME


def normalize_settings(raw: Mapping[str, Any] | None) -> dict[str, Any]:
    """Validate and normalize settings dictionary against canonical defaults."""
    data = dict(raw) if isinstance(raw, Mapping) else {}
    for group in SETTINGS.groups().values():
        for setting in group:
            key = setting.key
            if key not in data:
                continue
            if setting.kind == "bool":
                data[key] = bool(data[key])
            elif setting.kind == "choice":
                data[key] = str(data[key]).strip().lower()
                if key == "theme_preference":
                    data[key] = data[key].replace("_", "-")
            else:
                data[key] = str(data[key] or "").strip()
    values, _ = SETTINGS.normalize(data)
    return values


def load_settings(base_dir: str | Path | None = None) -> dict[str, Any]:
    """Load settings from JSON file; returns normalized defaults if missing or invalid."""
    filepath = get_settings_file(base_dir)
    if not filepath.is_file():
        return dict(DEFAULT_SETTINGS)
    try:
        raw_text = filepath.read_text(encoding="utf-8-sig")
        parsed = json.loads(raw_text)
        return normalize_settings(parsed)
    except Exception:
        return dict(DEFAULT_SETTINGS)


def save_settings(settings: Mapping[str, Any], base_dir: str | Path | None = None) -> bool:
    """Atomically write normalized settings to settings.json via temporary file."""
    normalized = normalize_settings(settings)
    target_path = get_settings_file(base_dir)
    target_dir = target_path.parent

    try:
        target_dir.mkdir(parents=True, exist_ok=True)
        content = json.dumps(normalized, indent=2, ensure_ascii=False) + "\n"
        fd, tmp_path_str = tempfile.mkstemp(
            prefix="steps_settings_",
            suffix=".tmp",
            dir=str(target_dir),
        )
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path_str, str(target_path))
        return True
    except Exception:
        return False
