"""E13-B: About, More projects and Licence as informational pages of the shared settings workspace."""

from __future__ import annotations

import json
import re
import tkinter as tk
import unittest
from unittest.mock import patch

from glide_bento.license_view import LicenseView
from glide_bento.marketing import PortfolioView, ProductAboutView
from glide_shell.licensing import Entitlements
from glide_shell.software_catalog import load_ecosystem

from tests import test_settings_workspace as _harness


def descendants(widget):
    for child in widget.winfo_children():
        yield child
        yield from descendants(child)


class ProductPageTests(unittest.TestCase):
    """Reuses the desktop harness (not the tests) of the settings workspace tests."""

    setUp = _harness.SettingsWorkspaceTests.setUp
    open = _harness.SettingsWorkspaceTests.open
    saved = _harness.SettingsWorkspaceTests.saved

    def page(self, window, root, category):
        panel = window.open_settings(category)
        root.update()
        self.assertEqual(panel.view.active, category)
        return panel

    def test_menu_commands_open_the_canonical_pages_in_the_settings_workspace(self):
        window, root = self.open()
        host = window.workspace_host
        before = list(window.controller.session.chords)
        for index, category in ((0, "about"), (1, "ecosystem"), (2, "license")):
            window.help_menu.invoke(index)
            root.update()
            self.assertEqual(host.current, "settings")
            self.assertEqual(host.view("settings").view.active, category)
            host.view("settings").request_close()
            root.update()
            self.assertEqual(host.current, "workspace")
        self.assertEqual(list(window.controller.session.chords), before)
        self.assertFalse([w for w in root.winfo_children() if isinstance(w, tk.Toplevel)])

    def test_macos_application_menu_opens_the_shared_pages(self):
        window, root = self.open()
        if root.tk.call("tk", "windowingsystem") != "aqua":
            self.skipTest("macOS application menu only")
        root.tk.call("tkAboutDialog")
        root.update()
        self.assertEqual(window.workspace_host.view("settings").view.active, "about")
        window.workspace_host.view("settings").request_close()
        root.tk.call("::tk::mac::ShowPreferences")
        root.update()
        self.assertEqual(window.workspace_host.current, "settings")

    def test_about_page_keeps_identity_version_status_and_rights(self):
        for language in ("de", "en"):
            with self.subTest(language=language), patch("app.ui.ecosystem.webbrowser.open") as open_link:
                window, root = self.open(language=language)
                panel = self.page(window, root, "about")
                about = next(w for w in descendants(panel) if isinstance(w, ProductAboutView))
                self.assertTrue(about.has_hero_logo)
                self.assertIsNone(getattr(about, "family_view", None))
                from src.steps import __version__
                texts = [w.cget("text") for w in descendants(about) if isinstance(w, tk.Label)]
                self.assertIn(__version__, " ".join(texts))
                self.assertIn("MPL-2.0", " ".join(texts))
                self.assertIn("♥ AI-assisted code" if language == "en" else "♥ KI-unterstützter Code", texts)
                open_link.assert_not_called()

    def test_more_projects_use_the_shared_catalogue_and_mark_steps(self):
        window, root = self.open()
        panel = self.page(window, root, "ecosystem")
        portfolio = next(w for w in descendants(panel) if isinstance(w, PortfolioView))
        catalog = load_ecosystem()
        self.assertEqual(sorted(portfolio.cards), sorted(p.id for p in catalog.products()))
        self.assertTrue(portfolio.cards["steps"].current)
        self.assertFalse(portfolio.cards["glide"].current)
        for card in portfolio.cards.values():
            self.assertTrue(card.has_logo)

    def test_product_page_destruction_releases_its_native_logos(self):
        window, root = self.open()

        def image_names():
            return set(root.tk.call("image", "names"))

        for _ in range(2):
            before = image_names()
            panel = self.page(window, root, "about")
            about = next(w for w in descendants(panel) if isinstance(w, ProductAboutView))
            hero = str(about.hero_logo_image)
            self.assertIn(hero, image_names() - before)

            panel.select("ecosystem")
            root.update()
            self.assertNotIn(hero, image_names())
            portfolio = next(w for w in descendants(panel) if isinstance(w, PortfolioView))
            logos = {str(card.logo_image) for card in portfolio.cards.values()}
            self.assertTrue(logos)
            self.assertLessEqual(logos, image_names() - before)

            panel.request_close()
            root.update()
            self.assertEqual(image_names(), before)

    def test_licence_page_shows_the_free_state_without_locks_or_actions(self):
        window, root = self.open()
        panel = self.page(window, root, "license")
        view = next(w for w in descendants(panel) if isinstance(w, LicenseView))
        entitlements = view.entitlements
        self.assertIsInstance(entitlements, Entitlements)
        self.assertEqual(entitlements.tier, "free")
        self.assertEqual(entitlements.premium_features, frozenset())
        self.assertIsNone(view.on_import)
        self.assertIsNone(view.on_remove)
        self.assertEqual(view.reason_text(), "")
        self.assertIs(window._entitlements, entitlements)

    @staticmethod
    def _catalog_text(language, key):
        from app.i18n import LocaleManager
        return LocaleManager(preference=language).catalogs[language][key]

    def _compact_licence(self, language):
        window, root = self.open(language=language, geometry="1000x700")
        window.toggle_compact_mode()
        root.update()
        root.geometry("480x700")
        panel = window.open_settings("license")
        root.update()
        root.update()
        self.assertEqual(root.winfo_width(), 480, "precondition: compact minimum applied")
        return panel

    def test_licence_rights_text_wraps_inside_the_available_width_at_the_compact_minimum(self):
        """E13-C: the rights card used a fixed 520 px wrap and was clipped in compact windows."""
        for language in ("de", "en"):
            with self.subTest(language=language):
                panel = self._compact_licence(language)
                texts = {self._catalog_text(language, key) for key in (
                    "license.rights.software", "license.rights.knowledge", "license.rights.thirdparty", "license.rights.separate")}
                rights = [w for w in descendants(panel) if isinstance(w, tk.Label) and w.cget("text") in texts]
                self.assertEqual(len(rights), 4, "precondition: four rights paragraphs")
                for label in rights:
                    self.assertGreater(label.winfo_width(), 1, "precondition: laid out")
                    self.assertLessEqual(label.winfo_reqwidth(), label.winfo_width(), label.cget("text")[:30])
                    self.assertLessEqual(int(str(label.cget("wraplength"))), label.winfo_width())

    def test_product_pages_do_not_touch_drafts_settings_or_the_session(self):
        window, root = self.open()
        panel = self.page(window, root, "appearance")
        panel.draft.set("theme_preference", "light")
        draft_values = dict(panel.draft.values())
        chords = list(window.controller.session.chords)
        for category in ("about", "ecosystem", "license"):
            panel.select(category)
            root.update()
            self.assertTrue(panel.dirty)
            self.assertEqual(dict(panel.draft.values()), draft_values)
        panel.select("appearance")
        root.update()
        self.assertEqual(panel.draft.values()["theme_preference"], "light")
        self.assertFalse(self.settings_file.exists())
        self.assertEqual(list(window.controller.session.chords), chords)
        panel.draft.revert()

    def test_navigation_pages_and_licence_do_not_change_exported_music(self):
        """Reference progression: MIDI bytes are identical; the project is identical as a parsed document, apart from the
        modification timestamp."""
        import tempfile
        from pathlib import Path

        window, root = self.open()
        controller = window.controller
        controller.new_project()
        for symbol in ("Cmaj7", "Am7", "Dm7", "G7"):
            controller.add_chord(symbol)
        out = Path(self.enterContext(tempfile.TemporaryDirectory()))

        def snapshot(name):
            midi = controller.export_midi(out / f"{name}.mid")
            project = controller.save(out / f"{name}.stepsproj")
            # Compare project identity, creation date and all musical data.
            document = json.loads(project.read_text(encoding="utf-8"))
            self.assertTrue(document["metadata"].pop("modified_at"))
            return midi.read_bytes(), document

        baseline = snapshot("a")
        self.assertEqual(snapshot("a2"), baseline, "export must be deterministic before comparing")
        history = (controller.can_undo, controller.can_redo) if hasattr(controller, "can_undo") else None
        revision = controller.revision
        symbols = [chord.symbol if hasattr(chord, "symbol") else str(chord) for chord in controller.session.chords]
        self.assertEqual(len(symbols), 4)
        panel = window.open_settings("general")
        for category in ("appearance", "about", "ecosystem", "license", "interaction"):
            panel.select(category)
            root.update()
        panel.request_close()
        for index in (0, 1, 2):
            window.help_menu.invoke(index)
            root.update()
            window.workspace_host.view("settings").request_close()
            root.update()
        self.assertEqual(controller.revision, revision, "UI navigation must not create a controller revision")
        self.assertEqual(snapshot("b"), baseline)
        self.assertEqual([chord.symbol if hasattr(chord, "symbol") else str(chord)
                          for chord in controller.session.chords], symbols)
        if history is not None:
            self.assertEqual((controller.can_undo, controller.can_redo), history)

    def test_categories_are_ordered_main_block_then_product_pages(self):
        window, root = self.open()
        panel = self.page(window, root, "general")
        ids = [c.id for c in panel.registry.categories(panel.draft.values(), pages=panel.view.pages)]
        self.assertEqual(ids[:3], ["general", "appearance", "interaction"])
        self.assertEqual(set(ids[3:]), {"license", "about", "ecosystem"})

    def test_page_switch_in_both_languages_and_themes(self):
        window, root = self.open()
        for theme in ("light", "dark"):
            window.apply_theme(theme)
            for language in ("de", "en"):
                window._on_language_change(language)
                for category in ("about", "ecosystem", "license"):
                    panel = self.page(window, root, category)
                    self.assertTrue(panel.view.content.winfo_children())
                panel.request_close()
                root.update()


if __name__ == "__main__":
    unittest.main()
