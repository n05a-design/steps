"""
Unit Tests for STEPS Settings & Preferences Persistence (Glide parity).
"""

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.settings import (
    DEFAULT_SETTINGS,
    EDITABLE_KEYS,
    INTERNAL_KEYS,
    build_registry,
    get_settings_file,
    load_settings,
    normalize_settings,
    save_settings,
    save_settings_strict,
)


class TestSettingsPersistence(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.base_dir = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_default_settings_when_file_missing(self):
        loaded = load_settings(self.base_dir)
        self.assertEqual(loaded, DEFAULT_SETTINGS)

    def test_save_and_reload_settings(self):
        custom = {
            "theme_preference": "glass-dark",
            "background_color": "due_action",
            "accent_color": "export",
            "corner_radius": "large",
            "font_scale": "large",
            "font_weight": "bold",
            "animations_enabled": False,
            "hints_visible": False,
            "language": "de",
            "window_geometry": "1024x720+100+100",
            "saved_compact_geometry": "520x720+604+100",
            "sidebar_state": "compact",
            "sidebar_visible": True,
            "sidebar_narrow": True,
            "previous_tool_options": {"volume": 40},
        }
        ok = save_settings(custom, self.base_dir)
        self.assertTrue(ok)

        filepath = get_settings_file(self.base_dir)
        self.assertTrue(filepath.is_file())

        loaded = load_settings(self.base_dir)
        self.assertEqual(loaded, custom)

    def test_normalize_invalid_values(self):
        corrupt = {
            "theme_preference": "invalid_mode",
            "background_color": "not_a_bg",
            "accent_color": "bad_accent",
            "corner_radius": "huge",
            "font_scale": "tiny",
            "font_weight": "heavy",
            "animations_enabled": "not_a_bool",
            "hints_visible": 1,
            "language": "es",
        }
        normalized = normalize_settings(corrupt)
        self.assertEqual(normalized["theme_preference"], DEFAULT_SETTINGS["theme_preference"])
        self.assertEqual(normalized["background_color"], DEFAULT_SETTINGS["background_color"])
        self.assertEqual(normalized["accent_color"], DEFAULT_SETTINGS["accent_color"])
        self.assertEqual(normalized["corner_radius"], DEFAULT_SETTINGS["corner_radius"])
        self.assertEqual(normalized["font_scale"], DEFAULT_SETTINGS["font_scale"])
        self.assertEqual(normalized["font_weight"], DEFAULT_SETTINGS["font_weight"])
        self.assertTrue(normalized["animations_enabled"])
        self.assertTrue(normalized["hints_visible"])
        self.assertEqual(normalized["language"], DEFAULT_SETTINGS["language"])


class TestSidebarMigration(unittest.TestCase):
    def test_every_legacy_pair_maps_to_a_shell_state(self):
        cases = {
            (True, False): "expanded",
            (True, True): "compact",
            (False, False): "hidden",
            (False, True): "hidden",
        }
        for (visible, narrow), expected in cases.items():
            with self.subTest(visible=visible, narrow=narrow):
                result = normalize_settings({"sidebar_visible": visible, "sidebar_narrow": narrow})
                self.assertEqual(result["sidebar_state"], expected)
                self.assertEqual(result["sidebar_visible"], expected != "hidden")
                self.assertEqual(result["sidebar_narrow"], expected == "compact")

    def test_stored_state_wins_over_legacy_flags(self):
        result = normalize_settings({"sidebar_state": "hidden", "sidebar_visible": True, "sidebar_narrow": False})
        self.assertEqual(result["sidebar_state"], "hidden")
        self.assertFalse(result["sidebar_visible"])

    def test_invalid_state_falls_back_to_legacy_then_default(self):
        self.assertEqual(normalize_settings({"sidebar_state": "bogus", "sidebar_narrow": True})["sidebar_state"], "compact")
        self.assertEqual(normalize_settings({"sidebar_state": 7})["sidebar_state"], "expanded")
        self.assertEqual(normalize_settings({})["sidebar_state"], "expanded")

    def test_old_profile_keeps_other_preferences_and_unknown_keys(self):
        old = {"theme_preference": "light", "language": "de", "sidebar_visible": False, "custom": {"a": 1}}
        result = normalize_settings(old)
        self.assertEqual((result["theme_preference"], result["language"]), ("light", "de"))
        self.assertEqual(result["sidebar_state"], "hidden")
        self.assertEqual(result["custom"], {"a": 1})


class TestSettingsStorageSafety(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def test_loading_never_changes_the_file_system(self):
        target = self.base / "fresh"
        load_settings(target)
        self.assertFalse(target.exists())
        (self.base / "settings.json").write_text("{broken", encoding="utf-8")
        before = sorted(p.name for p in self.base.iterdir())
        self.assertEqual(load_settings(self.base), DEFAULT_SETTINGS)
        self.assertEqual(sorted(p.name for p in self.base.iterdir()), before)

    def test_language_of_the_former_preferences_file_is_adopted_once(self):
        (self.base / "preferences.json").write_text('{"language": "de"}', encoding="utf-8")
        self.assertEqual(load_settings(self.base)["language"], "de")
        (self.base / "settings.json").write_text('{"theme_preference": "light"}', encoding="utf-8")
        self.assertEqual(load_settings(self.base)["language"], "de")
        (self.base / "settings.json").write_text('{"language": "en"}', encoding="utf-8")
        self.assertEqual(load_settings(self.base)["language"], "en")

    def test_failed_write_raises_leaves_old_file_and_no_temporary_files(self):
        save_settings({"theme_preference": "light"}, self.base)
        original = get_settings_file(self.base).read_text(encoding="utf-8")
        with patch("app.settings.os.replace", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                save_settings_strict({"theme_preference": "dark"}, self.base)
            self.assertFalse(save_settings({"theme_preference": "dark"}, self.base))
        self.assertEqual(get_settings_file(self.base).read_text(encoding="utf-8"), original)
        self.assertEqual([p.name for p in self.base.iterdir()], ["settings.json"])

    def test_unwritable_directory_reports_failure(self):
        blocker = self.base / "file"
        blocker.write_text("x", encoding="utf-8")
        self.assertFalse(save_settings({}, blocker / "sub"))

    def test_damaged_file_is_kept_aside_before_it_is_replaced(self):
        (self.base / "settings.json").write_text("{broken", encoding="utf-8")
        self.assertTrue(save_settings({"theme_preference": "light"}, self.base))
        self.assertEqual((self.base / "settings.json.invalid").read_text(encoding="utf-8"), "{broken")
        self.assertEqual(json.loads((self.base / "settings.json").read_text(encoding="utf-8"))["theme_preference"], "light")

    def test_registry_separates_user_settings_from_internal_state(self):
        texts = lambda key: {"de": key, "en": key}  # noqa: E731
        registry = build_registry(lambda key: texts(key))
        visible = {s.key for c in registry.categories({}) for _card, settings in registry.cards(c.id, {}) for s in settings}
        self.assertEqual(visible, set(EDITABLE_KEYS))
        self.assertFalse(visible & set(INTERNAL_KEYS))
        self.assertEqual(registry.unplaced(), [])
        self.assertEqual(registry.defaults(), DEFAULT_SETTINGS)


if __name__ == "__main__":
    unittest.main()
