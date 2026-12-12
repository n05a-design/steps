"""
STEPS Desktop Application User Settings & Preferences Persistence.

Adheres to Glide Shell architectural rules:
- WA-49: Safe imports with zero side-effects (no directory creation or file I/O upon import).
- WA-50: Clean, modular, well-budgeted functions under 50 lines.
- Safe atomic persistence via temporary file and atomic replace.
- Environment override via STEPS_DATA_DIR for isolated testing without altering user data.

One definition (`_SPECS`) describes every stored preference. The storage
registry (`SETTINGS`) and the categorised registry of the shared settings view
(`build_registry(texts)`) are both derived from it, so there is exactly one
list of keys, defaults and valid values. Internal values (window geometry and
the legacy sidebar mirror) live in the hidden category `internal` and are
never offered to the user.

Sidebar: `sidebar_state` (`expanded`, `compact`, `hidden`) is the canonical
navigation preference of the shared Glide shell. Profiles written before
E13-A only know `sidebar_visible`/`sidebar_narrow`; they are migrated with
`glide_shell.workspaces.migrate_sidebar_state` while loading. The two legacy
keys stay in the file as a derived mirror so an older STEPS build still finds
the choice; they are never read once `sidebar_state` exists.
"""

from __future__ import annotations

import json
import logging
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Mapping

from glide_shell import runtime_paths
from glide_shell.settings_registry import (
    Setting,
    SettingsCard,
    SettingsCategory,
    SettingsRegistry,
    standard_categories,
)
from glide_shell.workspaces import SIDEBAR_STATES, migrate_sidebar_state

logger = logging.getLogger(__name__)

APP_NAME = "STEPS"
SETTINGS_FILENAME = "settings.json"
INVALID_SETTINGS_SUFFIX = ".invalid"
LEGACY_LANGUAGE_FILENAME = "preferences.json"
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
VALID_SIDEBAR_STATES = frozenset(SIDEBAR_STATES)

# Display order of the choices in the settings view (the frozensets above stay
# the validation contract; these tuples only order what the user sees).
THEME_ORDER = ("system", "dark", "light", "glass-dark", "glass-light", "dopamine",
               "contrast-dark", "contrast-light", "minimal-dark", "minimal-light", "pixel")
BACKGROUND_ORDER = ("default", "surface", "accent", "clear", "due_action", "export", "flag",
                    "delete", "import", "muted")
ACCENT_ORDER = ("accent", "clear", "due_action", "export", "flag", "delete", "import", "muted")
RADIUS_ORDER = ("large", "standard", "subtle", "flat")
SCALE_ORDER = ("compact", "standard", "large")
WEIGHT_ORDER = ("auto", "standard", "bold")
LANGUAGE_ORDER = ("system", "en", "de")

INTERNAL_CATEGORY = "internal"
USER_CATEGORIES = ("general", "appearance", "interaction")
# Informational pages the host fills itself; they hold no setting.
PAGE_CATEGORIES = ("license", "about", "ecosystem")


@dataclass(frozen=True)
class _Spec:
    key: str
    kind: str
    default: object
    category: str
    group: str
    label_key: str
    choices: tuple = ()
    choice_keys: Mapping[str, str] | None = None
    description_key: str = ""
    order: int = 0


_THEME_KEYS = {
    "system": "theme.system", "dark": "theme.dark", "light": "theme.light",
    "glass-dark": "theme.glass_dark", "glass-light": "theme.glass_light", "dopamine": "theme.dopamine",
    "contrast-dark": "theme.contrast_dark", "contrast-light": "theme.contrast_light",
    "minimal-dark": "theme.minimal_dark", "minimal-light": "theme.minimal_light", "pixel": "theme.pixel",
}
_SPECS: tuple[_Spec, ...] = (
    _Spec("theme_preference", "choice", "dark", "appearance", "theme", "theme.menu",
          THEME_ORDER, _THEME_KEYS, order=10),
    _Spec("background_color", "choice", "default", "appearance", "colors", "theme.background.menu",
          BACKGROUND_ORDER, {c: f"theme.background.{c}" for c in BACKGROUND_ORDER},
          "appearance.dialog.background_note", order=20),
    _Spec("accent_color", "choice", "accent", "appearance", "colors", "theme.accent.menu",
          ACCENT_ORDER, {c: f"theme.accent.{c}" for c in ACCENT_ORDER}, order=21),
    _Spec("corner_radius", "choice", "standard", "appearance", "shape", "theme.radius.menu",
          RADIUS_ORDER, {c: f"theme.radius.{c}" for c in RADIUS_ORDER}, order=30),
    _Spec("font_scale", "choice", "standard", "appearance", "text", "theme.font_scale.menu",
          SCALE_ORDER, {c: f"theme.font_scale.{c}" for c in SCALE_ORDER}, order=40),
    _Spec("font_weight", "choice", "standard", "appearance", "text", "theme.font_weight.menu",
          WEIGHT_ORDER, {c: f"theme.font_weight.{c}" for c in WEIGHT_ORDER}, order=41),
    _Spec("animations_enabled", "bool", True, "interaction", "feedback", "settings.animations", order=10),
    _Spec("hints_visible", "bool", True, "interaction", "feedback", "settings.hints", order=11),
    _Spec("sidebar_state", "choice", "expanded", "interaction", "navigation", "settings.sidebar.label",
          tuple(SIDEBAR_STATES), {c: f"settings.sidebar.{c}" for c in SIDEBAR_STATES},
          "settings.sidebar.description", order=20),
    _Spec("language", "choice", "system", "general", "language", "language.menu",
          LANGUAGE_ORDER, {"system": "language.system", "en": "language.en", "de": "language.de"}, order=10),
    _Spec("window_geometry", "str", "", INTERNAL_CATEGORY, "window", "view.window_geometry"),
    _Spec("saved_compact_geometry", "str", "", INTERNAL_CATEGORY, "window", "view.saved_compact_geometry"),
    _Spec("sidebar_visible", "bool", True, INTERNAL_CATEGORY, "legacy", "view.sidebar.button"),
    _Spec("sidebar_narrow", "bool", False, INTERNAL_CATEGORY, "legacy", "view.sidebar.collapse"),
)
_CARD_KEYS = {
    ("general", "language"): "settings.card.language",
    ("appearance", "theme"): "settings.card.theme",
    ("appearance", "colors"): "settings.card.colors",
    ("appearance", "shape"): "settings.card.shape",
    ("appearance", "text"): "settings.card.text",
    ("interaction", "feedback"): "settings.card.feedback",
    ("interaction", "navigation"): "settings.card.navigation",
}
_CARD_ORDER = {"language": 10, "theme": 10, "colors": 20, "shape": 30, "text": 40, "feedback": 10, "navigation": 20}

# Keys the user may change in the settings view; everything else is internal.
EDITABLE_KEYS = tuple(spec.key for spec in _SPECS if spec.category != INTERNAL_CATEGORY)
INTERNAL_KEYS = tuple(spec.key for spec in _SPECS if spec.category == INTERNAL_CATEGORY)


def build_registry(texts: Callable[[str], Mapping[str, str]] | None = None) -> SettingsRegistry:
    """Registry of every preference.

    Without `texts` the labels are plain message ids (storage use). With
    `texts(message_id) -> {"de": ..., "en": ...}` the registry also carries
    localised labels, descriptions, choice names, categories and cards for the
    shared settings view.
    """
    registry = SettingsRegistry()
    if texts is not None:
        for category in standard_categories(*USER_CATEGORIES, *PAGE_CATEGORIES):
            registry.register_category(category)
        registry.register_category(SettingsCategory(
            INTERNAL_CATEGORY, "Internal", visible_when=lambda _values: False))
        for (category, group), key in _CARD_KEYS.items():
            labels = dict(texts(key))
            registry.register_card(
                SettingsCard(group, category, labels["en"], order=_CARD_ORDER[group], labels=labels))
    for spec in _SPECS:
        extra: dict[str, Any] = {}
        if texts is not None and spec.category != INTERNAL_CATEGORY:
            extra["labels"] = dict(texts(spec.label_key))
            if spec.description_key:
                extra["descriptions"] = dict(texts(spec.description_key))
            if spec.choice_keys:
                extra["choice_labels"] = {
                    language: {choice: texts(key)[language] for choice, key in spec.choice_keys.items()}
                    for language in ("de", "en")
                }
        registry.register(Setting(
            spec.key, spec.kind, spec.default, spec.group, spec.label_key, choices=spec.choices,
            category=spec.category, order=spec.order, **extra))
    return registry


SETTINGS = build_registry()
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


def _coerce_loose(data: dict[str, Any]) -> None:
    """Loose type clean-up of stored values (strip, lower-case, bool) before validation."""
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


def _resolve_sidebar_state(data: dict[str, Any]) -> str:
    """Stored `sidebar_state` wins; otherwise map the former two booleans (never lose a choice)."""
    stored = data.get("sidebar_state")
    return migrate_sidebar_state(
        visible=bool(data.get("sidebar_visible", True)),
        narrow=bool(data.get("sidebar_narrow", False)),
        stored=stored if stored in VALID_SIDEBAR_STATES else None,
    )


def normalize_settings(raw: Mapping[str, Any] | None) -> dict[str, Any]:
    """Validate and normalize settings dictionary against canonical defaults.

    Unknown keys are kept untouched. The sidebar preference is migrated and the
    legacy mirror keys are derived from it, so the result never contradicts itself.
    """
    data = dict(raw) if isinstance(raw, Mapping) else {}
    _coerce_loose(data)
    state = _resolve_sidebar_state(data)
    data["sidebar_state"] = state
    data["sidebar_visible"] = state != "hidden"
    data["sidebar_narrow"] = state == "compact"
    values, _ = SETTINGS.normalize(data)
    return values


def _legacy_language(directory: Path) -> str | None:
    """Language of the former `preferences.json` store (read-only; never written again)."""
    try:
        parsed = json.loads((directory / LEGACY_LANGUAGE_FILENAME).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    language = parsed.get("language") if isinstance(parsed, dict) else None
    return language if language in VALID_LANGUAGES else None


def load_settings(base_dir: str | Path | None = None) -> dict[str, Any]:
    """Load settings from JSON file; returns normalized defaults if missing or invalid.

    Reading never changes the file system. A profile that predates `settings.json`
    keeps its language from the former `preferences.json`.
    """
    directory = resolve_settings_dir(base_dir)
    filepath = directory / SETTINGS_FILENAME
    parsed: Any = {}
    if filepath.is_file():
        try:
            parsed = json.loads(filepath.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return dict(DEFAULT_SETTINGS)
        if not isinstance(parsed, dict):
            return dict(DEFAULT_SETTINGS)
    if "language" not in parsed and (legacy := _legacy_language(directory)) is not None:
        parsed = {**parsed, "language": legacy}
    return normalize_settings(parsed)


def _keep_unreadable_file(target: Path) -> None:
    """Copy a damaged settings file aside before it is replaced, so nothing is lost silently."""
    if not target.is_file():
        return
    try:
        json.loads(target.read_text(encoding="utf-8-sig"))
        return
    except OSError:
        return
    except ValueError:
        pass
    backup = target.with_name(target.name + INVALID_SETTINGS_SUFFIX)
    if not backup.exists():
        backup.write_bytes(target.read_bytes())


def save_settings_strict(settings: Mapping[str, Any], base_dir: str | Path | None = None) -> None:
    """Atomically write normalized settings; raises `OSError` when they could not be stored.

    The temporary file is removed on every failure and the previous file stays
    untouched until `os.replace` succeeds.
    """
    normalized = normalize_settings(settings)
    target_path = get_settings_file(base_dir)
    target_dir = target_path.parent
    target_dir.mkdir(parents=True, exist_ok=True)
    _keep_unreadable_file(target_path)
    content = json.dumps(normalized, indent=2, ensure_ascii=False) + "\n"
    fd, tmp_path_str = tempfile.mkstemp(prefix="steps_settings_", suffix=".tmp", dir=str(target_dir))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_path_str, str(target_path))
    except BaseException:
        try:
            os.unlink(tmp_path_str)
        except OSError:
            pass
        raise


def save_settings(settings: Mapping[str, Any], base_dir: str | Path | None = None) -> bool:
    """Atomically write normalized settings; `False` when they could not be stored."""
    try:
        save_settings_strict(settings, base_dir)
    except OSError:
        logger.warning("Could not save STEPS settings", exc_info=True)
        return False
    return True
