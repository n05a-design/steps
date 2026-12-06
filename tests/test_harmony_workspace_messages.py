"""Localized error and selection feedback in the harmony workspace."""

import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from app.i18n import LocaleManager

try:
    from app.ui.harmony_workspace import HarmonyWorkspace
except ImportError:  # pragma: no cover - tkinter is unavailable
    HarmonyWorkspace = None


def _inserted_text(detail_text: Mock) -> str:
    return "".join(str(call.args[1]) for call in detail_text.insert.call_args_list)


@unittest.skipIf(HarmonyWorkspace is None, "tkinter is unavailable")
class HarmonyWorkspaceMessageTests(unittest.TestCase):
    def _workspace(self, language: str, *, selected_index=None, controller=None):
        i18n = LocaleManager(language, settings_file=Mock(), system_locale="en_US")
        return SimpleNamespace(
            i18n=i18n,
            detail_text=Mock(),
            workbench=SimpleNamespace(selected_index=selected_index),
            controller=controller or Mock(),
            on_project_change=None,
            variation_replacement=SimpleNamespace(get=lambda: "Dm"),
            variation_semitones=SimpleNamespace(get=lambda: "0"),
            _show_variation_message=Mock(),
        )

    def test_replace_without_selection_shows_localized_hint_in_each_language(self):
        for language in ("en", "de"):
            with self.subTest(language=language):
                workspace = self._workspace(language)
                result = HarmonyWorkspace._apply_replace(workspace)
                self.assertEqual(result, "break")
                expected = workspace.i18n.translate("harmony.error.select_event")
                self.assertIn(expected, _inserted_text(workspace.detail_text))
                workspace.controller.replace_harmonic_chord.assert_not_called()

    def test_variation_replacement_without_selection_does_not_reach_controller(self):
        workspace = self._workspace("de")
        HarmonyWorkspace._create_variation(workspace)
        workspace._show_variation_message.assert_called_once_with(
            workspace.i18n.translate("harmony.error.select_event"),
        )
        workspace.controller.create_variation.assert_not_called()

    def test_apply_failure_wraps_engine_detail_in_localized_frame(self):
        controller = Mock()
        controller.apply_harmonic_chord.side_effect = ValueError("engine detail")
        workspace = self._workspace("de", controller=controller)
        HarmonyWorkspace._apply_append(workspace)
        self.assertIn(
            workspace.i18n.translate("harmony.error.apply", error="engine detail"),
            _inserted_text(workspace.detail_text),
        )


if __name__ == "__main__":
    unittest.main()
