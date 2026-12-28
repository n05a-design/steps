import tempfile
import unittest
from pathlib import Path

from app.i18n import LocaleManager, detect_system_locale


class LegacyLocale(unittest.TestCase):
    def test_legacy_bytes(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "preferences.json"
            for data in (bytes([255, 254, 255]), b"{"):
                path.write_bytes(data)
                value = detect_system_locale({"LANGUAGE": "fr:de.UTF-8:en"})
                self.assertEqual(LocaleManager(settings_file=path, system_locale=value).language, "de")
                self.assertEqual(path.read_bytes(), data)
                self.assertEqual(LocaleManager.resolve_language("en", value), "en")
