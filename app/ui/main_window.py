"""
STEPS Desktop Main Window – Ein Fenster, zwei Bereiche (ADR-001 / Prompt 01).

Implements the 2-Pane architectural contract:
- Area 1 (Top): Arbeitsbereich (Chord progression timeline, transpose, tempo, MIDI export)
- Area 2 (Bottom): Informations- und Theoriebereich (Voicings, scale recommendations, harmonic functions)
"""

from __future__ import annotations

import logging
import re
import sys
import tkinter as tk
from fractions import Fraction
from functools import partial
from pathlib import Path
from tkinter import filedialog, messagebox
from collections.abc import Callable
from typing import Literal, Mapping, Optional

from glide_shell import app_host, custom_controls, desktop_adapter, window_lifetime
from glide_bento.tokens import BentoTokens
from glide_shell.controls import HeaderCard
from glide_shell.workspaces import (
    SIDEBAR_STATES,
    Workspace,
    WorkspaceHost,
    WorkspaceRegistry,
    next_sidebar_state,
)

from app.brand import apply_window_icon, load_in_app_logo
from app.i18n import LocaleManager
from app.knowledge import get_reviewed_progression, list_reviewed_progressions
from app.ui import layout_policy
from app.ui.custom_widgets import RoundedSurfaceCard
from app.ui.chord_types_dialog import ChordTypesDialog
from app.ui.section_dialog import SectionDialog
from app.ui.dialog_support import configure_readonly_preview
from app.ui.ecosystem import BentoViewport, StartPage, bento_context, show_action_picker, show_component_gallery, show_product_page
from app.ui.file_feedback import format_project_file_error
from app.ui.guided_composition import GuidedComposition
from app.ui.keyboard_dock import ChordKeyboardDiagram, KeyboardDock, voicing_note_labels
from app.ui.keyboard_view import readable_text
from app.ui.harmonic_inspector import format_beginner_voicings, format_chord_analysis
from app.ui.harmonic_map_dialog import HarmonicMapDialog
from app.ui.harmony_workspace import HarmonyWorkspace
from app.ui.piano_roll import PianoRoll, TickViewport
from app.ui.midi_export_dialog import (
    MidiExportOptions,
    MidiExportOptionsDialog,
    format_midi_file_error,
)
from app.settings import EDITABLE_KEYS, load_settings, save_settings, save_settings_strict
from app.ui.next_chord_panel import NextChordPanel
from app.ui.reviewed_library_dialog import ReviewedProgressionLibraryDialog
from app.ui.settings_panel import SettingsPanel
from app.ui.session_controller import ProgressionSessionController
from app.ui.theme import (
    ThemeManager,
    apply_window_geometry,
    create_button,
    default_theme,
    retheme_button,
    set_button_active,
    style_entry,
    style_surface_card,
    style_ttk,
    theme_roles,
)
from glide_shell.custom_controls import ThemedAutoScrollbar
from app.ui.keyboard_dialog import KeyboardDialog
from app.ui.voice_leading_lab_dialog import (
    VOICE_LEADING_STYLE_OPTIONS,
    VoiceLeadingLabDialog,
)
from src.steps.midi.time import RationalMidiTime
from src.steps.models.timeline import TimeSignature
from src.steps.progression.reviewed import PublicationError
from src.steps.progression.session import ChordRecommendation
from src.steps.storage.exceptions import StorageError
from src.steps.theory.chord import parse_chord
from src.steps.theory.exceptions import MusicTheoryError


logger = logging.getLogger(__name__)

_CHORD_EVENT_SHORTCUTS = (("duplicate", "d"), ("split", "t"), ("section", "e"))

_INVALID_FILENAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f\ud800-\udfff]')
_WINDOWS_RESERVED_FILENAME = re.compile(
    r"^(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])(?:\.|$)",
    re.IGNORECASE,
)


def _portable_filename(title: str, extension: str) -> str:
    filename = _INVALID_FILENAME_CHARS.sub("_", title.strip())
    # Leave room for the extension and a possible Windows device-name prefix.
    max_stem_bytes = 254 - len(extension)
    filename = filename.encode("utf-8")[:max_stem_bytes].decode("utf-8", "ignore").rstrip(" .")
    if not filename:
        filename = "progression"
    if _WINDOWS_RESERVED_FILENAME.match(filename):
        filename = f"_{filename}"
    return f"{filename}{extension}"


HEADER_TITLE_KEYS = {
    "home": "home.title",
    "guided": "guided.title",
    "workspace": "guided.editor",
    "harmony": "home.harmony",
}


class _SettingsUnlistedRegistry(WorkspaceRegistry):
    """Workspace registry whose `settings` entry is reachable but not part of the navigation list."""

    UNLISTED = frozenset({"settings"})

    def ordered(self):
        return [workspace for workspace in super().ordered() if workspace.id not in self.UNLISTED]

    def neighbour(self, workspace_id, step=1):
        ids = self.ids()
        if workspace_id not in ids:
            return ids[0]
        return super().neighbour(workspace_id, step)


class StepsMainWindow:
    """The primary STEPS desktop application window adhering to ADR-001."""

    def __init__(
        self,
        root: tk.Tk,
        controller: Optional[ProgressionSessionController] = None,
        theme: Optional[ThemeManager] = None,
        locale_manager: Optional[LocaleManager] = None,
        *,
        startup_workspace: Literal["home", "workspace"] | None = None,
        shutdown: Callable[[], object] | None = None,
    ) -> None:
        self.root = root
        self._startup_workspace = startup_workspace
        self._shutdown = shutdown
        self.workspace_host: WorkspaceHost | None = None
        self.controller = controller or ProgressionSessionController()
        self.theme = theme or default_theme
        self.i18n = locale_manager or LocaleManager()
        self._project_path: Optional[Path] = None
        self._last_midi_export_directory: Path | None = None
        # The user's sidebar choice: one of the shell's SIDEBAR_STATES. The shown state
        # (window width, compact mode) is derived from it and never stored.
        self._sidebar_state: str = "expanded"
        self._settings_return: str | None = None
        self._compact_state: Optional[dict[str, object]] = None
        self._saved_compact_geometry: str = ""
        self._header_density: str = "full"
        self._height_density: str = "full"
        self._header_logo_image = None

        # Load persisted appearance and user preferences (Glide parity)
        self._user_settings = load_settings()
        if startup_workspace is not None:
            self._sidebar_state = self._user_settings.get("sidebar_state", "expanded")
        if locale_manager is None:
            saved_lang = self._user_settings.get("language", "system")
            if saved_lang in ("de", "en", "system"):
                try:
                    self.i18n.set_preference(saved_lang, persist=False)
                except Exception:
                    pass
        self.theme.set_background_choice(self._user_settings.get("background_color", "default"))
        if hasattr(self.theme, "set_accent_choice"):
            self.theme.set_accent_choice(self._user_settings.get("accent_color", "accent"))
        self.theme.set_radius_choice(self._user_settings.get("corner_radius", "standard"))
        self.theme.set_font_scale_choice(self._user_settings.get("font_scale", "standard"))
        if hasattr(self.theme, "set_font_weight_choice"):
            self.theme.set_font_weight_choice(self._user_settings.get("font_weight", "standard"))
        if hasattr(self.theme, "set_animations_enabled"):
            self.theme.set_animations_enabled(self._user_settings.get("animations_enabled", True))
        if hasattr(self.theme, "set_hints_visible"):
            self.theme.set_hints_visible(self._user_settings.get("hints_visible", True))
        self._theme_preference: str = self._user_settings.get("theme_preference", self.theme.mode)

        saved_geom = str(self._user_settings.get("window_geometry") or "").strip()
        saved_compact = str(self._user_settings.get("saved_compact_geometry") or "").strip()
        if saved_compact:
            self._saved_compact_geometry = saved_compact

        self.root.title(self.i18n.translate("app.title"))
        self.theme.configure_shell_providers(self.root)
        style_ttk(self.root, self.theme.colors)
        if isinstance(self.root, tk.Misc):
            restored = False
            if saved_geom:
                try:
                    parsed = layout_policy.window_geometry.parse(saved_geom)
                    if parsed:
                        w, h, x, y = parsed
                        screen_w = int(self.root.winfo_screenwidth())
                        screen_h = int(self.root.winfo_screenheight())
                        cw, ch, cx, cy = layout_policy.window_geometry.clamp(
                            w, h, x, y, screen_w, screen_h, (860, 600)
                        )
                        self.root.geometry(layout_policy.window_geometry.format_geometry(cw, ch, cx, cy))
                        self.root.minsize(860, 600)
                        restored = True
                except Exception:
                    pass
            if not restored:
                apply_window_geometry(self.root, 1024, 720, 860, 600)
            self._lifetime_scope = window_lifetime.scope_for(self.root)
        else:
            self.root.geometry("1024x720")
            self.root.minsize(860, 600)
            self._lifetime_scope = None
        self._init_file_menu()

        # A missing optional icon must not prevent startup.
        try:
            apply_window_icon(self.root)
        except Exception:
            logger.exception("Could not apply the STEPS window icon")

        self._init_ui()
        self._localize_widgets()
        self._refresh_all()
        if self.workspace_host is not None:
            self.workspace_host.show(self._startup_workspace)
            self._apply_sidebar_visibility()

    def _window_platform(self) -> str:
        try:
            windowing = self.root.tk.call("tk", "windowingsystem")
            return app_host.platform_of(windowing)
        except Exception:
            return desktop_adapter.platform_name()

    def _init_file_menu(self) -> None:
        shortcut = "⌘" if desktop_adapter.is_macos() else "Ctrl+"
        self.menu_bar = tk.Menu(self.root)
        self.file_menu = tk.Menu(self.menu_bar, tearoff=False)
        self.file_menu.add_command(
            label="", command=self._on_new_project, accelerator=f"{shortcut}N"
        )
        self.file_menu.add_command(
            label="", command=self._on_open_project, accelerator=f"{shortcut}O"
        )
        self.file_menu.add_command(
            label="", command=self._on_save_project, accelerator=f"{shortcut}S"
        )
        self.file_menu.add_command(label="", command=self._on_save_project_as)
        self.file_menu.add_command(
            label="", command=self._on_browse_reviewed_library
        )
        self.reviewed_menu = tk.Menu(self.file_menu, tearoff=False)
        try:
            self._reviewed_examples = list_reviewed_progressions()
        except (PublicationError, OSError, ValueError):
            logger.warning("Could not load reviewed STEPS example catalog", exc_info=True)
            self._reviewed_examples = ()
        if self._reviewed_examples:
            for example in self._reviewed_examples:
                self.reviewed_menu.add_command(
                    label=example.progression.name,
                    command=lambda prog_id=example.progression.prog_id: self._on_new_from_example(prog_id),
                )
        else:
            self.reviewed_menu.add_command(
                label="",
                command=self._on_reviewed_catalog_error,
            )
        self.file_menu.add_cascade(label="", menu=self.reviewed_menu)
        self.menu_bar.add_cascade(label="", menu=self.file_menu)
        self.chord_menu = tk.Menu(self.menu_bar, tearoff=False)
        for action, key in _CHORD_EVENT_SHORTCUTS:
            self.chord_menu.add_command(
                label="", accelerator=f"{shortcut}{key.upper()}", state=tk.DISABLED,
                command=lambda selected=action: self._on_chord_event_edit(selected),
            )
        self.tools_menu = tk.Menu(self.menu_bar, tearoff=False)
        for action in (
            self._on_explore_next, self._on_open_voice_leading_lab,
            self._on_export_midi, self._on_open_keyboard, self._on_open_harmonic_map,
        ):
            self.tools_menu.add_command(label="", command=action)
        self.settings_menu = tk.Menu(self.menu_bar, tearoff=False)
        self.settings_menu.add_command(
            label="",
            command=self.open_settings,
            accelerator=f"{shortcut},",
        )
        self.language_menu = tk.Menu(self.settings_menu, tearoff=False)
        self.language_var = tk.StringVar(self.root, value=self.i18n.preference)
        for preference in ("system", "en", "de"):
            self.language_menu.add_radiobutton(
                label="",
                value=preference,
                variable=self.language_var,
                command=lambda selected=preference: self._on_language_change(selected),
            )
        self.settings_menu.add_cascade(label="", menu=self.language_menu)
        self.settings_menu.add_separator()
        self.settings_menu.add_command(
            label="",
            command=self.toggle_sidebar,
            accelerator=f"{shortcut}B",
        )
        self.settings_menu.add_command(
            label="",
            command=self.toggle_sidebar_narrow,
            accelerator=f"{shortcut}Shift+B",
        )
        self.settings_menu.add_command(
            label="",
            command=self.toggle_compact_mode,
            accelerator=f"{shortcut}Shift+K",
        )
        self.menu_bar.add_cascade(label="", menu=self.settings_menu)
        if self._startup_workspace is not None:
            self.view_menu = tk.Menu(self.menu_bar, tearoff=False)
            self.view_menu.add_command(label="", command=lambda: self._show_workspace("home"))
            self.view_menu.add_command(label="", command=lambda: self._show_workspace("guided"))
            self.view_menu.add_command(label="", command=self._open_action_picker, accelerator=f"{shortcut}Shift+P")
            self.view_menu.add_command(label="", command=lambda: self._show_workspace("workspace"))
            self.view_menu.add_command(label="", command=self._on_open_harmony_workspace)
            self.help_menu = tk.Menu(self.menu_bar, tearoff=False)
            self.help_menu.add_command(label="", command=lambda: show_product_page(self, "about"))
            self.help_menu.add_command(label="", command=lambda: show_product_page(self, "ecosystem"))
            self.help_menu.add_command(label="", command=lambda: show_product_page(self, "license"))
            self.help_menu.add_command(label="", command=lambda: show_component_gallery(self))
        if not app_host.attach_menubar(self.root, self.menu_bar):
            self.root.configure(menu=self.menu_bar)
        self._attach_macos_app_menu()
        shortcut_entries = []
        for key, handler, shift in (
            ("o", self._on_open_shortcut, False),
            ("s", self._on_save_shortcut, False),
            ("n", self._on_new_shortcut, False),
            ("z", self._on_undo_shortcut, False),
            ("z", self._on_redo_shortcut, True),
            ("b", self._on_toggle_sidebar_shortcut, False),
            ("b", self._on_toggle_sidebar_narrow_shortcut, True),
            ("k", self._on_toggle_compact_shortcut, True),
            ("comma", self._on_appearance_shortcut, False),
        ):
            shortcut_entries.extend(
                app_host.primary_shortcuts(key, handler, app_host.MACOS, shift=shift)
            )
        if self._startup_workspace is not None:
            shortcut_entries.extend(app_host.primary_shortcuts("p", self._open_action_picker, app_host.MACOS, shift=True))
        app_host.bind_shortcuts(self.root, shortcut_entries, app_host.MACOS)
        app_host.install_close(
            self.root,
            self._on_close,
            self._window_platform(),
            scope=getattr(self, "_lifetime_scope", None),
        )

    def _localize_widgets(self) -> None:
        t = self.i18n.translate
        self.root.title(t("app.title"))
        self.file_menu.entryconfigure(0, label=t("file.new"))
        self.file_menu.entryconfigure(1, label=t("file.open"))
        self.file_menu.entryconfigure(2, label=t("file.save"))
        self.file_menu.entryconfigure(3, label=t("file.save_as"))
        if hasattr(self, "reviewed_menu"):
            self.file_menu.entryconfigure(4, label=t("file.browse_reviewed"))
            self.file_menu.entryconfigure(5, label=t("file.new_from_example"))
            if hasattr(self, "_reviewed_examples"):
                if self._reviewed_examples:
                    for index, example in enumerate(self._reviewed_examples):
                        self.reviewed_menu.entryconfigure(index, label=example.progression.name)
                else:
                    self.reviewed_menu.entryconfigure(0, label=t("file.example.unavailable"))
        self.menu_bar.delete(0, tk.END)
        self.menu_bar.add_cascade(label=t("file.menu"), menu=self.file_menu)
        self.menu_bar.add_cascade(label=t("chord.menu"), menu=self.chord_menu)
        for index, (action, _) in enumerate(_CHORD_EVENT_SHORTCUTS):
            self.chord_menu.entryconfigure(index, label=t(f"chord.event.{action}"))
        self.menu_bar.add_cascade(label=t("tools.menu"), menu=self.tools_menu)
        for index, key in enumerate((
            "next_chord.explore", "voice.lab.open", "midi.export", "keyboard.open",
            "harmony.map.open",
        )):
            try:
                self.tools_menu.entryconfigure(index, label=t(key))
            except (IndexError, tk.TclError):
                break
        self.menu_bar.add_cascade(label=t("settings.menu"), menu=self.settings_menu)
        if hasattr(self, "view_menu"):
            self.menu_bar.add_cascade(label=t("home.view_menu"), menu=self.view_menu)
            self.view_menu.entryconfigure(0, label=t("home.title"))
            self.view_menu.entryconfigure(1, label=t("home.progression"))
            self.view_menu.entryconfigure(2, label=t("home.action_picker"))
            self.view_menu.entryconfigure(3, label=t("guided.editor"))
            self.view_menu.entryconfigure(4, label=t("home.harmony"))
            self.menu_bar.add_cascade(label=t("home.help_menu"), menu=self.help_menu)
            self.help_menu.entryconfigure(0, label=t("home.about_app"))
            self.help_menu.entryconfigure(1, label=t("home.more_projects"))
            self.help_menu.entryconfigure(2, label=t("home.license_page"))
            self.help_menu.entryconfigure(3, label=t("home.gallery"))
        if (
            callable(getattr(self.settings_menu, "index", None))
            and self.settings_menu.index(tk.END) is not None
            and self.settings_menu.index(tk.END) >= 5
        ):
            self.settings_menu.entryconfigure(0, label=t("settings.open"))
            self.settings_menu.entryconfigure(1, label=t("language.menu"))
            self.settings_menu.entryconfigure(3, label=t("view.sidebar.toggle"))
            self.settings_menu.entryconfigure(4, label=t("view.sidebar.narrow"))
            self.settings_menu.entryconfigure(5, label=t("view.compact.toggle"))
        elif (
            callable(getattr(self.settings_menu, "index", None))
            and self.settings_menu.index(tk.END) is not None
            and self.settings_menu.index(tk.END) >= 0
        ):
            self.settings_menu.entryconfigure(0, label=t("language.menu"))
        for index, key in enumerate(("language.system", "language.en", "language.de")):
            self.language_menu.entryconfigure(index, label=t(key))
        self._localize_sidebar_widgets()
        desktop = getattr(self, "workspace_host", None) is not None
        self.title_lbl.configure(text=layout_policy.clip_title(self._header_title()))
        if desktop:
            self.editor_types_btn.configure(text=t("chord.types"))
            self._sync_editor_disclosures()
        self._update_header_subtitle()
        self.project_title_lbl.configure(text=t("project.title"))
        self.key_lbl.configure(text=t("context.key"))
        self.mode_lbl.configure(text=t("context.mode"))
        self.major_btn.configure(text=t("context.major"))
        self.minor_btn.configure(text=t("context.minor"))
        self.notation_lbl.configure(text=t("notation.label"))
        self.notation_int_btn.configure(text=t("notation.int"))
        self.notation_de_btn.configure(text=t("notation.de"))
        self.tempo_lbl.configure(text=t("context.tempo"))
        self.meter_lbl.configure(text=t("context.meter"))
        self.context_btn.configure(text=t("context.apply"))
        if hasattr(self, "voice_style_lbl"):
            self.voice_style_lbl.configure(text=t("voice.style"))
            self._localize_voice_style_menu()
        self._update_event_timing_labels()
        self.event_timing_btn.configure(text=t("event.apply"))
        self.add_btn.configure(text=t("editor.add_chord" if desktop else "chord.add"))
        self.update_btn.configure(text=t("chord.update"))
        self.remove_btn.configure(text=t("chord.remove"))
        self.move_up_btn.configure(text=t("chord.move_up"))
        self.move_down_btn.configure(text=t("chord.move_down"))
        self.undo_btn.configure(text=t("history.undo"))
        self.redo_btn.configure(text=t("history.redo"))
        self.trans_down_btn.configure(text=t("transpose.down"))
        self.trans_up_btn.configure(text=t("transpose.up"))
        self.export_btn.configure(text=t("midi.export"))
        self.info_lbl.configure(text=t("information.heading"))
        if hasattr(self, "voice_lab_btn"):
            self.voice_lab_btn.configure(text=t("voice.lab.open"))

    def _on_language_change(self, preference: str) -> None:
        try:
            self.i18n.set_preference(preference)
        except OSError:
            logger.warning("Could not save STEPS language preference", exc_info=True)
            self.language_var.set(self.i18n.preference)
            messagebox.showerror(
                self.i18n.translate("settings.language.error.title"),
                self.i18n.translate("settings.language.error.message"),
                parent=self.root,
            )
            return
        self._after_language_change()
        self._persist_settings()

    def _after_language_change(self) -> None:
        """Re-localise every surface after `self.i18n` switched language."""
        self._localize_widgets()
        host = getattr(self, "workspace_host", None)
        if host is not None:
            host.registry = self._workspace_registry()
            host.labels.update(self._sidebar_labels())
            host.set_theme(theme_roles(self.theme))
            self._apply_sidebar_visibility()
            panel = host.view("settings")
            if panel is not None:
                panel.set_language()
        if hasattr(self, "keyboard_dock"):
            self.keyboard_dock.set_theme()
        self._update_window_title()
        chords = self.controller.session.chords
        selected = self._selected_chord_index()
        first_visible = self.chord_listbox.yview()[0]
        self._render_chord_rows(chords)
        if selected is not None:
            self._select_chord_row(selected)
        self.chord_listbox.yview_moveto(first_visible)
        self._refresh_timeline_roll()

        if not self.next_chord_panel.localize():
            self.next_chord_panel.clear()
            if selected is not None:
                self._display_chord_details(chords[selected], index=selected)
            else:
                self._display_empty_info()

    @property
    def user_settings(self) -> dict[str, object]:
        """Saved preferences as loaded from, or last written to, the settings file."""
        return self._user_settings

    def _collect_settings(self) -> dict[str, object]:
        """Preferences as the running window holds them (appearance is always the saved state)."""
        geom = ""
        if hasattr(self, "root") and isinstance(self.root, tk.Misc):
            try:
                geom = self.root.geometry()
            except Exception:
                pass
        values = dict(self._user_settings)
        values.update({
            "theme_preference": self._theme_preference,
            "background_color": self.theme.background_choice,
            "accent_color": getattr(self.theme, "accent_choice", "accent"),
            "corner_radius": self.theme.radius_choice,
            "font_scale": self.theme.font_scale_choice,
            "font_weight": getattr(self.theme, "font_weight_choice", "standard"),
            "animations_enabled": getattr(self.theme, "animations_enabled", True),
            "hints_visible": getattr(self.theme, "hints_visible", True),
            "language": self.i18n.preference,
            "window_geometry": geom or self._user_settings.get("window_geometry", ""),
            "saved_compact_geometry": getattr(self, "_saved_compact_geometry", ""),
            "sidebar_state": self._sidebar_state,
        })
        return values

    def _persist_settings(self) -> bool:
        """Store window state and the saved preferences; `False` when nothing could be written."""
        try:
            values = self._collect_settings()
            if not save_settings(values):
                return False
            self._user_settings.update(values)
            return True
        except Exception:
            logger.warning("Could not persist STEPS settings", exc_info=True)
            return False

    def _on_appearance_shortcut(self, _event: Optional[tk.Event] = None) -> str:
        self.open_settings()
        return "break"

    def _on_open_appearance_dialog(self) -> None:
        """Kept for callers of the former appearance dialog: opens the appearance category."""
        self.open_settings("appearance")

    # -- settings (one surface: the shared SettingsView) --------------------
    def open_settings(self, category: str | None = None) -> SettingsPanel | None:
        """Show the settings; `category` selects one. Closing returns to the previous workspace."""
        host = getattr(self, "workspace_host", None)
        self._release_keyboard_input()
        if host is None:
            return self._open_settings_dialog(category)
        if host.current != "settings":
            self._settings_return = host.current
        panel = host.show("settings")
        if panel is not None:
            panel.select(category)
        return panel

    def _attach_macos_app_menu(self) -> None:
        """macOS application menu: "About STEPS" and "Settings…" open the shared settings pages."""
        if self.root.tk.call("tk", "windowingsystem") != "aqua" or not callable(getattr(self.root, "createcommand", None)):
            return
        for name, category in (("tkAboutDialog", "about"), ("::tk::mac::ShowPreferences", None)):
            try:
                self.root.createcommand(name, lambda category=category: self.open_settings(category))
            except tk.TclError:
                pass

    def close_settings(self) -> None:
        """Leave the settings and return to the workspace that was open before."""
        host = getattr(self, "workspace_host", None)
        if host is None or host.current != "settings":
            return
        target = self._settings_return if self._settings_return in host.registry.ids() else "home"
        self._settings_return = None
        self._show_workspace(target)

    def _open_settings_dialog(self, category: str | None) -> SettingsPanel:
        from app.ui.dialog_support import ModalDialog

        dialog = ModalDialog(self.root)
        dialog.window.title(self.i18n.translate("settings.menu"))
        apply_window_geometry(dialog.window, 900, 640, 640, 480)
        dialog.window.configure(bg=self.theme.colors.bg_window)
        panel = SettingsPanel(dialog.window, self, initial=category, on_close=dialog._close)
        panel.pack(fill=tk.BOTH, expand=True)
        dialog._show(panel)
        return panel

    def save_settings_values(self, values: Mapping[str, object]) -> None:
        """Store the settings view's values atomically, then apply what changed.

        Raises `OSError` when the file could not be written: the settings view then
        keeps every edit and reports the failure; nothing is applied.
        """
        changes = {key: values[key] for key in EDITABLE_KEYS if values.get(key) != self._user_settings.get(key)}
        candidate = self._collect_settings()
        candidate.update(changes)
        save_settings_strict(candidate)
        self._user_settings.update(candidate)
        self._apply_settings_changes(changes)

    def _apply_settings_changes(self, changes: Mapping[str, object]) -> None:
        theme = self.theme
        appearance = False
        for key, setter in (
            ("background_color", theme.set_background_choice),
            ("accent_color", getattr(theme, "set_accent_choice", None)),
            ("corner_radius", theme.set_radius_choice),
            ("font_scale", theme.set_font_scale_choice),
            ("font_weight", getattr(theme, "set_font_weight_choice", None)),
            ("animations_enabled", getattr(theme, "set_animations_enabled", None)),
            ("hints_visible", getattr(theme, "set_hints_visible", None)),
        ):
            if key in changes and setter is not None:
                setter(changes[key])
                appearance = appearance or key not in ("animations_enabled", "hints_visible")
        if "theme_preference" in changes:
            self._apply_theme_preference(str(changes["theme_preference"]))
        elif appearance:
            self.apply_theme()
        if "language" in changes:
            self.i18n.set_preference(str(changes["language"]), persist=False)
            self._mirror_language_preference()
            self._after_language_change()
        if "sidebar_state" in changes:
            self._set_user_sidebar_state(str(changes["sidebar_state"]))

    def _mirror_language_preference(self) -> None:
        """`preferences.json` is the former language store; keep it in step, best effort."""
        try:
            self.i18n.set_preference(self.i18n.preference)
        except OSError:
            logger.warning("Could not mirror the language preference", exc_info=True)

    def _on_background_change(self, choice: str) -> None:
        self.theme.set_background_choice(choice)
        self.apply_theme()
        self._persist_settings()

    def _on_accent_change(self, choice: str) -> None:
        if hasattr(self.theme, "set_accent_choice"):
            self.theme.set_accent_choice(choice)
        self.apply_theme()
        self._persist_settings()

    def _on_radius_change(self, choice: str) -> None:
        self.theme.set_radius_choice(choice)
        self.apply_theme()
        self._persist_settings()

    def _on_scale_change(self, choice: str) -> None:
        self.theme.set_font_scale_choice(choice)
        self.apply_theme()
        self._persist_settings()

    def _on_weight_change(self, choice: str) -> None:
        if hasattr(self.theme, "set_font_weight_choice"):
            self.theme.set_font_weight_choice(choice)
        self.apply_theme()
        self._persist_settings()

    def _on_open_shortcut(self, _event: tk.Event) -> str:
        self._on_open_project()
        return "break"

    def _on_save_shortcut(self, _event: tk.Event) -> str:
        self._on_save_project()
        return "break"

    def _on_new_shortcut(self, _event: tk.Event) -> str:
        self._on_new_project()
        return "break"

    def _on_undo_shortcut(self, _event: tk.Event) -> Optional[str]:
        if self._text_control_has_shortcuts(_event.widget):
            return None
        self._on_undo()
        return "break"

    def _on_redo_shortcut(self, _event: tk.Event) -> Optional[str]:
        if self._text_control_has_shortcuts(_event.widget):
            return None
        self._on_redo()
        return "break"

    def _text_control_has_shortcuts(self, widget: tk.Misc) -> bool:
        return widget is not getattr(self, "detail_text", None) and widget.winfo_class() in {
            "Entry", "TEntry", "Text", "Spinbox", "TSpinbox", "TCombobox",
        }

    def _on_context_shortcut(self, _event: tk.Event) -> str:
        self._on_apply_context()
        return "break"

    def _update_window_title(self) -> None:
        dirty_marker = "*" if self.controller.session.is_dirty else ""
        if self._project_path:
            title = f"{self._project_path.name} — STEPS"
        else:
            title = self.i18n.translate("app.title")
        self.root.title(f"{dirty_marker}{title}")

    def _on_save_project(self) -> bool:
        return self._save_project(save_as=False)

    def _on_new_project(self) -> bool:
        if not self._confirm_unsaved_changes():
            return False
        self.controller.new_project()
        self._reset_project_input()
        self._project_path = None
        self._last_midi_export_directory = None
        self._load_context_controls()
        self._refresh_all()
        return True

    def _on_reviewed_catalog_error(self) -> bool:
        messagebox.showerror(
            self.i18n.translate("file.example.error.title"),
            self.i18n.translate("file.example.error.message"),
            parent=self.root,
        )
        return False

    def _on_browse_reviewed_library(self) -> ReviewedProgressionLibraryDialog | bool:
        if not self._reviewed_examples:
            return self._on_reviewed_catalog_error()
        return ReviewedProgressionLibraryDialog(
            parent=self.root,
            examples=self._reviewed_examples,
            i18n=self.i18n,
            theme=self.theme,
            on_load=self._on_new_from_example,
        )

    def _on_new_from_example(
        self, prog_id: str, semitones: int = 0, convention: Literal["INT", "DE"] = "INT",
    ) -> bool:
        try:
            reviewed = get_reviewed_progression(prog_id)
            if not self._confirm_unsaved_changes():
                return False
            self.controller.new_reviewed_project(reviewed, semitones, convention)
        except (PublicationError, MusicTheoryError, OSError, ValueError):
            logger.warning("Could not open reviewed STEPS example", exc_info=True)
            messagebox.showerror(
                self.i18n.translate("file.example.error.title"),
                self.i18n.translate("file.example.open.error.message"),
                parent=self.root,
            )
            return False
        self._reset_project_input()
        self._project_path = None
        self._last_midi_export_directory = None
        self._load_context_controls()
        self._refresh_all()
        self._update_window_title()
        return True

    def _on_save_project_as(self) -> bool:
        return self._save_project(save_as=True)

    def _dialog_parent(self):
        if isinstance(self.root, tk.Misc):
            return self.root.grab_current() or self.root
        return self.root

    def _choose_project_path(self, operation: Literal["open", "save"]) -> str:
        translate = self.i18n.translate
        parent = self._dialog_parent()
        options = {
            "parent": parent,
            "title": translate(f"project.{operation}.title"),
            "filetypes": (
                (translate("project.filetype"), "*.stepsproj"),
                (translate("json.filetype"), "*.json"),
            ),
        }
        try:
            if operation == "open":
                return filedialog.askopenfilename(**options)
            title = self.controller.get_state_summary()["title"]
            extension = ".stepsproj"
            initial_file = _portable_filename(title, extension)
            if desktop_adapter.is_macos():
                # Aqua adds the selected project format to the proposed name.
                initial_file = initial_file.removesuffix(extension)
            return filedialog.asksaveasfilename(
                **options,
                defaultextension=extension,
                initialfile=initial_file,
            )
        except tk.TclError:
            logger.exception("Could not open the project %s dialog", operation)
            messagebox.showerror(
                translate(f"project.{operation}.error.title"),
                translate("project.file.error.dialog"),
                parent=parent,
            )
            return ""

    def _save_project(self, save_as: bool) -> bool:
        path = None if save_as else self._project_path
        if path is None:
            selected = self._choose_project_path("save")
            if not selected:
                return False
            path = Path(selected)

        try:
            self._project_path = self.controller.save(path)
        except (StorageError, OSError, MusicTheoryError, ValueError) as exc:
            logger.warning("Could not save STEPS project", exc_info=True)
            messagebox.showerror(
                self.i18n.translate("project.save.error.title"),
                format_project_file_error(exc, path, "save", self.i18n),
                parent=self._dialog_parent(),
            )
            return False

        self._update_window_title()
        return True

    def _confirm_unsaved_changes(self) -> bool:
        if not self.controller.session.is_dirty:
            return True

        choice = messagebox.askyesnocancel(
            self.i18n.translate("project.unsaved.title"),
            self.i18n.translate("project.unsaved.message"),
            parent=self._dialog_parent(),
        )
        if choice is None:
            return False
        return self._save_project(save_as=False) if choice else True

    def _on_open_project(self) -> bool:
        selected = self._choose_project_path("open")
        if not selected or not self._confirm_unsaved_changes():
            return False

        try:
            self.controller.load(selected)
        except (StorageError, OSError, MusicTheoryError, ValueError) as exc:
            logger.warning("Could not open STEPS project", exc_info=True)
            messagebox.showerror(
                self.i18n.translate("project.open.error.title"),
                format_project_file_error(exc, selected, "open", self.i18n),
                parent=self._dialog_parent(),
            )
            return False

        self._reset_project_input()
        self._project_path = Path(selected)
        self._last_midi_export_directory = None
        self._load_context_controls()
        self._refresh_all()
        if getattr(self.controller.session, "last_load_recovered_from_backup", False):
            backup = getattr(self.controller.session, "last_loaded_backup_path", None)
            recovery_text = (
                self.i18n.translate("project.recovery.named", backup=backup.name)
                if backup else self.i18n.translate("project.recovery.message")
            )
            messagebox.showinfo(
                self.i18n.translate("project.recovery.title"),
                recovery_text,
                parent=self.root,
            )
        elif getattr(self.controller.session, "last_load_migrations", ()):
            migrations = ", ".join(self.controller.session.last_load_migrations)
            messagebox.showinfo(
                self.i18n.translate("project.migration.title"),
                self.i18n.translate("project.migration.message", migrations=migrations),
                parent=self.root,
            )
        return True

    def _on_close(self) -> None:
        if self._confirm_leave_settings() and self._confirm_unsaved_changes():
            self._release_keyboard_input()
            self._persist_settings()
            if getattr(self, "_shutdown", None) is None:
                self.root.destroy()
            else:
                self._shutdown()

    def _on_toggle_sidebar_shortcut(self, _event: tk.Event) -> str:
        self.toggle_sidebar()
        return "break"

    def _on_toggle_sidebar_narrow_shortcut(self, _event: tk.Event) -> str:
        self.toggle_sidebar_narrow()
        return "break"

    def _on_toggle_compact_shortcut(self, _event: tk.Event) -> str:
        self.toggle_compact_mode()
        return "break"

    def _open_action_picker(self, _event=None) -> str:
        show_action_picker(self)
        return "break"

    def _workspace_registry(self) -> WorkspaceRegistry:
        t = self.i18n.translate
        return _SettingsUnlistedRegistry((
            Workspace("home", t("home.title"), lambda parent, _host: StartPage(
                parent, self, lambda: self._show_workspace("guided"),
            ), icon=t("home.rail.home")),
            Workspace("guided", t("guided.title"), lambda parent, _host: GuidedComposition(parent, self),
                      icon=t("home.rail.guided")),
            Workspace("workspace", t("guided.editor"), lambda _parent, _host: self.editor_viewport,
                      icon=t("home.rail.workspace")),
            Workspace("harmony", t("home.harmony"), lambda parent, _host: HarmonyWorkspace(
                parent,
                controller=self.controller,
                i18n=self.i18n,
                theme=self.theme,
                on_project_change=lambda index: self._refresh_all(selected_index=index),
            ), icon=t("home.rail.harmony")),
            # The settings view brings its own category navigation, so the shell sidebar
            # steps aside (`sidebar=False`); it is reached from the sidebar footer, the
            # menu and Cmd/Ctrl+, and not listed among the navigation entries.
            Workspace("settings", t("settings.menu"), lambda parent, _host: SettingsPanel(
                parent, self, on_close=self.close_settings,
            ), keep_alive=False, sidebar=False, icon="\u2699"),
        ))

    def _confirm_leave_settings(self) -> bool:
        """Unsaved settings are never dropped silently by navigation or quitting."""
        host = getattr(self, "workspace_host", None)
        if host is None or host.current != "settings":
            return True
        panel = host.view("settings")
        return panel is None or panel.confirm_leave()

    def _guarded_show(self, workspace_id):
        """Sidebar, shortcuts and menus all go through the host: ask before leaving edited settings."""
        host = self.workspace_host
        if host.current == "settings" and workspace_id != "settings" and not self._confirm_leave_settings():
            return None
        return self._host_show(workspace_id)

    def _show_workspace(self, workspace: str) -> None:
        if self.workspace_host is not None:
            self.workspace_host.show(workspace)
            self._apply_sidebar_visibility()
        if workspace == "workspace":
            self._focus_workspace()

    def _sync_keyboard(self, symbol: str | None = None) -> None:
        dock = getattr(self, "keyboard_dock", None)
        if dock is not None:
            dock.preview_symbol = symbol
            dock.sync()

    def _release_keyboard_input(self) -> None:
        dock = getattr(self, "keyboard_dock", None)
        if dock is not None:
            dock.release_input()

    def _reset_project_input(self) -> None:
        self._release_keyboard_input()
        host = getattr(self, "workspace_host", None)
        if host is not None:
            guide = host.view("guided")
            if guide is not None:
                guide.reset_project_preview()
            if host.current != "guided":
                self._sync_keyboard()

    def _on_workspace_switched(self, workspace: str) -> None:
        self._release_keyboard_input()
        if self.compact_mode_active() and workspace != "settings":
            self.header_toggle.set_enabled(True)
        self.title_lbl.configure(text=layout_policy.clip_title(self._header_title()))
        if workspace == "workspace":
            self.next_chord_panel.refresh_for_selection()
            self._focus_workspace()
        elif workspace in self.workspace_host.nav_buttons:
            self.workspace_host.nav_buttons[workspace].focus_set()
        if workspace == "settings":
            # The musical context (preview, keyboard, session) stays exactly as it was.
            return
        symbol = None
        if workspace == "harmony":
            symbol = self.controller.musical_preview.selected_symbol
        elif workspace == "guided":
            guide = self.workspace_host.view("guided")
            guide.sync_event_selection(self._selected_chord_index())
            symbol = guide.preview_symbol
        self._sync_keyboard(symbol)

    def _on_musical_preview(self) -> None:
        if self.workspace_host is not None and self.workspace_host.current == "harmony":
            self._sync_keyboard(self.controller.musical_preview.selected_symbol)

    def _focus_workspace(self) -> None:
        if hasattr(self, "chord_listbox"):
            self.chord_listbox.focus_set()

    def _sidebar_nav_items(self) -> tuple[tuple[str, str, str, object], ...]:
        return (
            ("workspace", "sidebar.nav.workspace", "sidebar.rail.workspace", self._focus_workspace),
            ("harmony", "sidebar.nav.harmony", "sidebar.rail.harmony", self._on_open_harmony_workspace),
            ("explorer", "sidebar.nav.explorer", "sidebar.rail.explorer", self._on_explore_next),
            ("voice_lab", "sidebar.nav.voice_lab", "sidebar.rail.voice_lab", self._on_open_voice_leading_lab),
            ("keyboard", "sidebar.nav.keyboard", "sidebar.rail.keyboard", self._on_open_keyboard),
            ("library", "sidebar.nav.library", "sidebar.rail.library", self._on_browse_reviewed_library),
            ("midi", "sidebar.nav.midi", "sidebar.rail.midi", self._on_export_midi),
        )

    def _build_sidebar(self) -> None:
        colors = self.theme.colors
        sp = self.theme.spacing

        self.sidebar_frame = RoundedSurfaceCard(
            self.shell_frame,
            bg_color=colors.bg_window,
            fill_color=colors.bg_surface,
            outline_color=colors.border,
            radius=self.theme.corner_radius,
            padding=sp.xs,
            width=layout_policy.SIDEBAR_WIDE_WIDTH,
        )
        self.sidebar_frame.pack_propagate(False)
        self.sidebar_heading_lbl = tk.Label(
            self.sidebar_frame.inner,
            text="",
            font=self.theme.font_spec(layout_policy.FONT_SIZES["caption"], "bold"),
            fg=colors.text_secondary,
            bg=colors.bg_surface,
            anchor=tk.W,
            padx=sp.sm,
            pady=sp.sm,
        )
        self.sidebar_heading_lbl.pack(fill=tk.X)

        self._sidebar_buttons: dict[str, tk.Button | tk.ttk.Button] = {}
        for item_id, _nav_key, _rail_key, callback in self._sidebar_nav_items():
            btn = create_button(
                self.sidebar_frame.inner,
                text="",
                command=callback,
                bg=colors.bg_surface,
                fg=colors.text_primary,
                hover_bg=colors.bg_surface_hover,
                active_bg=colors.bg_active,
                active_fg=colors.harmonic_tonic,
                relief=tk.FLAT,
                anchor=tk.W,
                padx=sp.sm,
            )
            btn.pack(fill=tk.X, padx=sp.xs, pady=2)
            self._sidebar_buttons[item_id] = btn
        set_button_active(self._sidebar_buttons["workspace"], True, colors)

        self.sidebar_collapse_btn = create_button(
            self.sidebar_frame.inner,
            text="",
            command=self.toggle_sidebar_narrow,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.sm,
        )
        self.sidebar_collapse_btn.pack(side=tk.BOTTOM, fill=tk.X, padx=sp.xs, pady=sp.xs)

        self.sidebar_rail_frame = RoundedSurfaceCard(
            self.shell_frame,
            bg_color=colors.bg_window,
            fill_color=colors.bg_surface,
            outline_color=colors.border,
            radius=self.theme.corner_radius,
            padding=sp.xs,
            width=layout_policy.SIDEBAR_RAIL_WIDTH,
        )
        self.sidebar_rail_frame.pack_propagate(False)
        self._rail_buttons: list[tk.Button | tk.ttk.Button] = []
        self._rail_button_map: dict[str, tk.Button | tk.ttk.Button] = {}
        for item_id, _nav_key, _rail_key, callback in self._sidebar_nav_items():
            btn = create_button(
                self.sidebar_rail_frame.inner,
                text="",
                command=callback,
                bg=colors.bg_surface,
                fg=colors.text_primary,
                hover_bg=colors.bg_surface_hover,
                active_bg=colors.bg_active,
                active_fg=colors.harmonic_tonic,
                relief=tk.FLAT,
                padx=sp.xs,
            )
            btn.pack(fill=tk.X, padx=sp.xs, pady=2)
            self._rail_buttons.append(btn)
            self._rail_button_map[item_id] = btn
        set_button_active(self._rail_button_map["workspace"], True, colors)

        self.sidebar_expand_btn = create_button(
            self.sidebar_rail_frame.inner,
            text="",
            command=self.toggle_sidebar_narrow,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.xs,
        )
        self.sidebar_expand_btn.pack(side=tk.BOTTOM, fill=tk.X, padx=sp.xs, pady=sp.xs)
        self._rail_buttons.append(self.sidebar_expand_btn)

        for idx, rail_btn in enumerate(self._rail_buttons):
            rail_btn.bind(
                "<Down>",
                lambda _e, i=idx: self._focus_rail_button((i + 1) % len(self._rail_buttons)),
            )
            rail_btn.bind(
                "<Up>",
                lambda _e, i=idx: self._focus_rail_button((i - 1) % len(self._rail_buttons)),
            )

    def _focus_rail_button(self, index: int) -> str:
        self._rail_buttons[index].focus_set()
        return "break"

    def _localize_sidebar_widgets(self) -> None:
        t = self.i18n.translate
        if hasattr(self, "sidebar_toggle_btn"):
            self.sidebar_toggle_btn.configure(text=t("view.sidebar.button"))
        if hasattr(self, "settings_btn"):
            self.settings_btn.configure(text=t("settings.button"))
        if not hasattr(self, "sidebar_heading_lbl"):
            return
        self.sidebar_heading_lbl.configure(text=t("sidebar.heading"))
        self.sidebar_collapse_btn.configure(text=t("view.sidebar.collapse"))
        self.sidebar_expand_btn.configure(text=t("view.sidebar.expand"))
        for item_id, nav_key, rail_key, _callback in self._sidebar_nav_items():
            self._sidebar_buttons[item_id].configure(text=layout_policy.clip_button_text(t(nav_key)))
            self._rail_button_map[item_id].configure(text=t(rail_key))

    def _current_window_width(self) -> int:
        try:
            width = int(self.root.winfo_width())
            if width <= 1:
                parsed = layout_policy.window_geometry.parse(self.root.geometry())
                if parsed is not None:
                    return parsed[0]
            return width
        except Exception:
            return 1024

    def _current_window_height(self) -> int:
        try:
            height = int(self.root.winfo_height())
            if height <= 1:
                parsed = layout_policy.window_geometry.parse(self.root.geometry())
                if parsed is not None:
                    return parsed[1]
            return height
        except Exception:
            return 720

    def _sidebar_labels(self) -> dict[str, str]:
        t = self.i18n.translate
        return {
            "collapse": t("sidebar.toggle.collapse"),
            "hide": t("sidebar.toggle.hide"),
            "show": t("sidebar.toggle.show"),
            "settings": t("sidebar.settings"),
        }

    def _shell_inset(self) -> int:
        """Horizontal space between window edge and shell host (both sides)."""
        return 0 if self.workspace_host is not None else 2 * self.theme.spacing.sm

    def _shell_padx(self) -> tuple[int, int]:
        """Left edge shared with the header: pages bring their own margin, the sidebar does not."""
        return (BentoTokens().grid_margin if self.workspace_host.sidebar.winfo_manager() else 0, 0)

    def _align_shell_edge(self) -> None:
        if self.shell_frame.winfo_manager():
            self.shell_frame.pack_configure(padx=self._shell_padx())

    def shown_sidebar_state(self, width: Optional[int] = None) -> str:
        """Sidebar state the window shows now: the user's choice narrowed by width and compact mode."""
        w = self._current_window_width() if width is None else width
        return layout_policy.effective_sidebar_state(self._sidebar_state, self.compact_mode_active(), w)

    def effective_sidebar_mode(self, width: Optional[int] = None) -> layout_policy.SidebarMode:
        return layout_policy.SIDEBAR_STATE_MODES[self.shown_sidebar_state(width)]

    def _apply_sidebar_visibility(self, width: Optional[int] = None) -> None:
        mode = self.effective_sidebar_mode(width)
        self._last_sidebar_mode = mode
        host = getattr(self, "workspace_host", None)
        if host is not None:
            # The shared host owns the sidebar. STEPS only tells it the width it may use
            # and whether compact window mode forbids a sidebar; the host narrows or hides.
            # The header command restores the desktop before opening the navigation.
            w = self._current_window_width() if width is None else width
            host.set_available_width(w - self._shell_inset())
            host.set_sidebar_suppressed(self.compact_mode_active())
            if self.compact_mode_active() and host.current != "settings":
                self.header_toggle.set_enabled(True)
            self._sync_sidebar_toggle()
            self._align_shell_edge()
            return
        if not hasattr(self, "sidebar_frame") or not hasattr(self, "paned"):
            return
        sp = self.theme.spacing
        if mode == "wide":
            self.sidebar_rail_frame.pack_forget()
            self.sidebar_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, sp.sm), before=self.paned)
        elif mode == "rail":
            self.sidebar_frame.pack_forget()
            self.sidebar_rail_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, sp.sm), before=self.paned)
        else:
            self.sidebar_frame.pack_forget()
            self.sidebar_rail_frame.pack_forget()
        self._sync_sidebar_toggle()

    def _sync_sidebar_toggle(self) -> None:
        if hasattr(self, "sidebar_toggle_btn"):
            set_button_active(self.sidebar_toggle_btn, self.effective_sidebar_mode() == "hidden", self.theme.colors)

    def _set_user_sidebar_state(self, state: str, *, persist: bool = False) -> None:
        """Make `state` the user's sidebar choice (the host or the embedded sidebar shows it)."""
        if state not in SIDEBAR_STATES:
            raise ValueError(f"unknown sidebar state {state!r}")
        host = getattr(self, "workspace_host", None)
        self._sidebar_state = state
        if host is not None:
            # Inside a workspace with its own side panel (settings) the host keeps the old
            # choice on show; the user choice itself is still ours to change.
            host.sidebar_user_state = state
        self._apply_sidebar_visibility()
        if persist:
            self._persist_settings()

    def _on_host_sidebar_state(self, state: str) -> None:
        """The user changed the sidebar in the host (toggle button): remember and store it."""
        self._sidebar_state = state
        self._sync_sidebar_toggle()
        self._persist_settings()

    def _toggle_header_navigation(self) -> str:
        if self.compact_mode_active():
            self.leave_compact_mode()
            if self.workspace_host.sidebar_state != "hidden":
                return self.workspace_host.sidebar_state
        return self.workspace_host.toggle_sidebar()

    def toggle_sidebar(self) -> str:
        """The single sidebar toggle: expanded, narrow, hidden, expanded, ... from what is shown."""
        host = getattr(self, "workspace_host", None)
        if host is not None:
            host.toggle_sidebar()
        else:
            self._set_user_sidebar_state(next_sidebar_state(self.shown_sidebar_state()), persist=True)
        return "break"

    def toggle_sidebar_narrow(self) -> str:
        """Menu shortcut for the common switch between expanded and narrow."""
        target = "expanded" if self.shown_sidebar_state() == "compact" else "compact"
        host = getattr(self, "workspace_host", None)
        if host is not None:
            host.set_sidebar_state(target)
        else:
            self._set_user_sidebar_state(target, persist=True)
        return "break"

    def compact_mode_active(self) -> bool:
        return self._compact_state is not None

    def toggle_compact_mode(self) -> str:
        if self.compact_mode_active():
            return self.leave_compact_mode()
        return self.enter_compact_mode()

    def enter_compact_mode(self) -> str:
        if self.compact_mode_active():
            return "break"
        try:
            normal = self.root.geometry()
            screen_w = int(self.root.winfo_screenwidth())
            screen_h = int(self.root.winfo_screenheight())
        except tk.TclError:
            return "break"
        self._compact_state = {"normal_geometry": normal}
        sp = self.theme.spacing
        self.shell_frame.pack_configure(padx=self._shell_padx() if self.workspace_host is not None else sp.xs, pady=sp.xs)
        self._apply_sidebar_visibility()
        self.sync_header_logo()
        self.root.minsize(*layout_policy.COMPACT_MIN)
        self.root.geometry(
            layout_policy.compact_geometry(
                normal, self._saved_compact_geometry, screen_w, screen_h
            )
        )
        return "break"

    def leave_compact_mode(self) -> str:
        state = self._compact_state
        if state is None:
            return "break"
        try:
            self._saved_compact_geometry = self.root.geometry()
        except tk.TclError:
            pass
        self._compact_state = None
        sp = self.theme.spacing
        self.shell_frame.pack_configure(padx=self._shell_padx() if self.workspace_host is not None else sp.sm, pady=sp.md if self.workspace_host is not None else sp.sm)
        self.root.minsize(*layout_policy.NORMAL_MIN)
        try:
            self.root.geometry(
                layout_policy.normal_geometry(
                    str(state.get("normal_geometry") or ""), self.root.geometry()
                )
            )
        except tk.TclError:
            pass
        self._apply_sidebar_visibility()
        self.sync_header_logo()
        return "break"

    def _header_title(self) -> str:
        """Name of the page on show; the embedded editor keeps its own heading."""
        host = getattr(self, "workspace_host", None)
        if host is not None and host.current == "settings":
            return "STEPS"  # the settings page opens with its own large heading
        key = "workspace.heading" if host is None else HEADER_TITLE_KEYS[host.current or "home"]
        return self.i18n.translate(key)

    def _header_background(self) -> str:
        colors = self.theme.colors
        return colors.bg_surface

    def _header_title_color(self) -> str:
        colors = self.theme.colors
        return colors.harmonic_tonic

    def _update_header_subtitle(self) -> None:
        if not hasattr(self, "subtitle_lbl"):
            return
        session = self.controller.session
        t = self.i18n.translate
        mode_label = t("context.minor" if session.is_minor else "context.major")
        numerator, denominator = session.time_signature
        count = len(session.chords)
        subtitle = t(
            "workspace.subtitle.one" if count == 1 else "workspace.subtitle",
            count=count,
            key=session.key_root,
            mode=mode_label,
            bpm=f"{session.bpm:g}",
            meter=f"{numerator}/{denominator}",
        )
        self.subtitle_lbl.configure(text=layout_policy.clip_title(subtitle))

    def sync_header_logo(self) -> None:
        logo_lbl = getattr(self, "header_logo_lbl", None)
        subtitle_lbl = getattr(self, "subtitle_lbl", None)
        if logo_lbl is None or not hasattr(self, "title_lbl"):
            return
        show_logo_and_subtitle = (
            self._header_logo_image is not None
            and self._header_density != "minimal"
            and not self.compact_mode_active()
        )
        if self.workspace_host is not None:
            # Only the dedicated compact window drops the reserved space for the second line.
            self.header_toggle.pack_configure(
                pady=0 if self.compact_mode_active() else BentoTokens().gap_compact)
        if not show_logo_and_subtitle:
            logo_lbl.pack_forget()
            if subtitle_lbl is not None:
                subtitle_lbl.pack_forget()
            return
        sp = self.theme.spacing
        anchor_target = getattr(self, "header_title_box", self.title_lbl)
        if not logo_lbl.winfo_manager():
            logo_lbl.pack(side=tk.LEFT, padx=(0, sp.md), before=anchor_target)
        if subtitle_lbl is not None:
            self._update_header_subtitle()
            if not subtitle_lbl.winfo_manager():
                subtitle_lbl.pack(side=tk.TOP, anchor=tk.W)

    def _sync_height_density(self) -> None:
        if not hasattr(self, "control_bar"):
            return
        sp = self.theme.spacing
        pad_y = 2 if self._height_density == "minimal" else sp.xs
        self.control_bar.configure(pady=sp.xs if self._height_density == "minimal" else sp.sm)
        for bar in (self.edit_bar, self.context_bar, self.playback_bar, self.timing_bar):
            if bar.winfo_manager():
                bar.pack_configure(pady=(0, pad_y))
        if hasattr(self, "toolbar_card") and hasattr(self.toolbar_card, "_sync_auto_height"):
            self.toolbar_card._sync_auto_height()

    def _on_window_resize(self, event: tk.Event) -> None:
        width = getattr(event, "width", 0) or self._current_window_width()
        height = getattr(event, "height", 0) or self._current_window_height()
        if width <= 1 or height <= 1:
            return
        dock = getattr(self, "keyboard_dock", None)
        if dock is not None:
            expected = max(94, round(height * 0.20))
            if int(dock.cget("height")) != expected:
                dock.configure(height=expected)
        previous_header = self._header_density
        previous_height = self._height_density
        previous_sidebar = getattr(self, "_last_sidebar_mode", None)
        self._header_density = layout_policy.header_density(width)
        self._height_density = layout_policy.height_density(height)
        if (previous_header == "minimal") != (self._header_density == "minimal"):
            self.sync_header_logo()
        if (previous_height == "minimal") != (self._height_density == "minimal"):
            self._sync_height_density()
        if self.effective_sidebar_mode(width) != previous_sidebar:
            self._apply_sidebar_visibility(width=width)

    def _init_ui(self) -> None:
        colors = self.theme.colors
        sp = self.theme.spacing

        self.root.configure(bg=colors.bg_window)

        if self._startup_workspace is None:
            self.shell_frame = tk.Frame(self.root, bg=colors.bg_window, bd=0)
            self._build_sidebar()
            parent = self.shell_frame
        else:
            # One header above sidebar and content, as in Glide and Chess & Chains: the
            # sidebar toggle keeps its place in every sidebar state and names the page.
            tokens = BentoTokens()
            self.header_card = HeaderCard(
                self.root, theme_roles(self.theme), self.theme.corner_radius,
                tokens.card_padding_x, tokens.card_padding_y,
            )
            self.header_card.pack(fill=tk.X, padx=tokens.grid_margin, pady=(layout_policy.HEADER_TOP, 0))
            self.app_header = self.header_card.identity
            self.workspace_host = WorkspaceHost(
                self.root, self._workspace_registry(), theme_roles(self.theme),
                on_change=self._on_workspace_switched,
                sidebar_state=self._sidebar_state,
                on_sidebar_state=self._on_host_sidebar_state,
                on_settings=self.open_settings,
                labels=self._sidebar_labels(),
                compact_below=layout_policy.HEADER_DENSITY_COMPACT - self._shell_inset(),
                toggle_in_actionbar=False,
            )
            self.header_toggle = self.workspace_host.make_sidebar_toggle(self.app_header)
            self.header_toggle.command = self._toggle_header_navigation
            self.header_toggle.variant = "secondary"
            self.header_toggle.font = ("TkDefaultFont", 16)
            self.header_toggle.configure(width=50, height=38)  # Glide header action including symbol insets
            self.header_toggle.pack(side=tk.RIGHT, anchor=tk.N, padx=(tokens.gap_compact, 0),
                                    pady=tokens.gap_compact)
            for sequence in ("<Map>", "<Unmap>"):
                self.workspace_host.sidebar.bind(sequence, lambda _event: self._align_shell_edge(), add="+")
            self.shell_frame = self.workspace_host
            self._host_show = self.workspace_host.show
            self.workspace_host.show = self._guarded_show
            self.workspace_host.status.pack_forget()
            area = self.workspace_host.area
            self.editor_viewport = BentoViewport(area, bento_context(self.theme, area))
            parent = self.editor_viewport.content
            # The root allocates the workspace. Editor requests do not need to
            # propagate back through the workspace during sash or window resize.
            area.pack_propagate(False)
            self.keyboard_dock = KeyboardDock(area, self)
            self.keyboard_dock.configure(height=round(self._current_window_height() * 0.20))
            self.keyboard_dock.pack_propagate(False)
            self.keyboard_dock.pack(side=tk.BOTTOM, fill=tk.X)
            self.controller.add_preview_listener(self._on_musical_preview)
            self.keyboard_dock.bind("<Destroy>", lambda event: self.controller.remove_preview_listener(
                self._on_musical_preview) if event.widget is self.keyboard_dock else None, add="+")
        # Desktop pages already own the left and right grid margins.
        self.shell_frame.pack(fill=tk.BOTH, expand=True,
                              padx=self._shell_padx() if self.workspace_host is not None else sp.sm, pady=sp.md if self.workspace_host is not None else sp.sm)

        # The desktop viewport scrolls the complete editor. Embedded legacy
        # callers retain their resizable workspace/theory split.
        desktop = self.workspace_host is not None
        card_insets = {}
        if desktop:
            tokens = self.editor_viewport.context.tokens
            margin = self.editor_viewport.edge_margin
            card_insets = {"inner_pad_x": tokens.card_padding_x, "inner_pad_y": tokens.card_padding_y}
            self.paned = tk.Frame(parent, bg=colors.bg_window)
            self.paned.pack(fill=tk.BOTH, expand=True, padx=margin, pady=margin)
        else:
            self.paned = tk.PanedWindow(
                parent, orient=tk.VERTICAL, bg=colors.bg_window, bd=0,
                sashrelief=tk.FLAT, sashwidth=sp.md, sashpad=0,
            )
            self.paned.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.work_area = tk.Frame(self.paned, bg=colors.bg_window, bd=0)
        if desktop:
            self.work_area.pack(fill=tk.X)
        else:
            self.paned.add(self.work_area, minsize=260)

        self.toolbar_card = self.theme.make_surface_card(
            self.work_area,
            radius=self.theme.corner_radius,
            padding=sp.xs,
            **card_insets,
            auto_height=True,
        )
        self.toolbar_card.pack(fill=tk.X, padx=0, pady=(0, sp.md))

        # Top Control Bar (Logo, Title, Add Chord, Transpose, Export, Sidebar toggle, Settings)
        self.control_bar = tk.Frame(self.toolbar_card.inner, bg=colors.bg_surface, pady=sp.sm, padx=0 if desktop else sp.sm)
        self.control_bar.pack(fill=tk.X)

        if not desktop:
            # The embedded two-pane variant has no workspace host: it keeps its own header
            # buttons. With the host, the sidebar toggle sits in the window header and
            # settings open from the sidebar footer, the menu and Cmd/Ctrl+, (D113).
            self.settings_btn = create_button(
                self.control_bar,
                text="",
                command=self.open_settings,
                bg=colors.bg_active,
                fg=colors.text_primary,
                hover_bg=colors.bg_surface_hover,
                relief=tk.FLAT,
                width=38,
                padx=sp.xs,
            )
            self.settings_btn.pack(side=tk.RIGHT, padx=(sp.xs, 0))

            self.sidebar_toggle_btn = create_button(
                self.control_bar,
                text="",
                command=self.toggle_sidebar,
                bg=colors.bg_active,
                fg=colors.text_primary,
                hover_bg=colors.bg_surface_hover,
                active_bg=colors.harmonic_tonic,
                active_fg=colors.text_inverted,
                relief=tk.FLAT,
                width=38,
                padx=sp.xs,
            )
            self.sidebar_toggle_btn.pack(side=tk.RIGHT, padx=sp.xs)

        try:
            self._header_logo_image = load_in_app_logo(self.root, target_height=32 if desktop else 28)
        except Exception:
            self._header_logo_image = None
        header = self.app_header if desktop else self.control_bar
        header_bg = self._header_background()
        self.header_logo_lbl = tk.Label(
            header,
            image=self._header_logo_image if self._header_logo_image is not None else "",
            bg=header_bg,
            bd=0,
        )

        self.header_title_box = tk.Frame(header, bg=header_bg, bd=0)
        self.header_title_box.pack(side=tk.LEFT, padx=(0, sp.md))

        self.title_lbl = tk.Label(
            self.header_title_box,
            text=layout_policy.clip_title(self._header_title()),
            font=self.theme.font_spec(layout_policy.FONT_SIZES["section"] if desktop else self.theme.typography.size_md, "bold"),
            fg=self._header_title_color(),
            bg=header_bg,
            anchor=tk.W,
        )
        self.title_lbl.pack(side=tk.TOP, anchor=tk.W)

        self.subtitle_lbl = tk.Label(
            self.header_title_box,
            text="",
            font=self.theme.font_spec(layout_policy.FONT_SIZES["caption"], "bold"),
            fg=colors.text_secondary,
            bg=header_bg,
            anchor=tk.W,
        )

        w = self._current_window_width()
        h = self._current_window_height()
        self._header_density = layout_policy.header_density(w)
        self._height_density = layout_policy.height_density(h)
        self._apply_sidebar_visibility(width=w)
        self.sync_header_logo()

        # Keep the primary action on its own row, including narrow windows.
        chord_bar = self.control_bar
        if desktop:
            chord_bar = self.editor_chord_bar = tk.Frame(self.toolbar_card.inner, bg=colors.bg_surface)
            self.editor_hint = tk.Label(
                self.control_bar, anchor=tk.W, justify=tk.LEFT,
                bg=colors.bg_surface, fg=colors.text_secondary,
            )
            self.editor_hint.bind("<Configure>", lambda event: self.editor_hint.configure(wraplength=event.width))
            chord_bar.pack(fill=tk.X, pady=(0, sp.sm))
        self._chord_feedback_key = None
        self._chord_input = tk.StringVar(chord_bar)
        self.chord_entry = tk.Entry(
            chord_bar,
            width=10,
            textvariable=self._chord_input,
            font=self.theme.font_spec(layout_policy.FONT_SIZES["body"], mono=True),
        )
        style_entry(self.chord_entry, colors)
        self.chord_entry.pack(side=tk.LEFT, padx=(0, sp.xs))
        if desktop:
            self._chord_input.trace_add("write", self._clear_chord_feedback)

        self.add_btn = create_button(
            chord_bar,
            text=self.i18n.translate("chord.add"),
            command=self._on_add_chord,
            bg=colors.border_focus,
            fg=readable_text(colors.border_focus),
            hover_bg=colors.border_focus,
            relief=tk.FLAT,
            padx=sp.sm
        )
        self.add_btn.pack(side=tk.LEFT, padx=(0, sp.xs))
        self.chord_entry.bind("<Return>", lambda _event: self._on_add_chord())
        if desktop:
            self.editor_types_btn = create_button(
                chord_bar, text="", command=self._open_editor_chord_types,
                bg=colors.bg_active, fg=colors.text_primary, hover_bg=colors.bg_surface_hover,
            )
            self.editor_types_btn.pack(side=tk.LEFT)

        self.edit_bar = tk.Frame(self.toolbar_card.inner, bg=colors.bg_surface, padx=0 if desktop else sp.sm)
        self.edit_bar.pack(fill=tk.X, pady=(0, sp.xs))
        self.update_btn = create_button(
            self.edit_bar,
            text=self.i18n.translate("chord.update"),
            command=self._on_update_chord,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.sm,
        )
        self.update_btn.pack(side=tk.LEFT, padx=sp.xs)
        self.remove_btn = create_button(
            self.edit_bar,
            text=self.i18n.translate("chord.remove"),
            command=self._on_remove_chord,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.sm,
        )
        self.remove_btn.pack(side=tk.LEFT, padx=sp.xs)
        self.move_up_btn = create_button(
            self.edit_bar,
            text=self.i18n.translate("chord.move_up"),
            command=lambda: self._on_move_chord(-1),
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.sm,
        )
        self.move_up_btn.pack(side=tk.LEFT, padx=(sp.md, sp.xs))
        self.move_down_btn = create_button(
            self.edit_bar,
            text=self.i18n.translate("chord.move_down"),
            command=lambda: self._on_move_chord(1),
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.sm,
        )
        self.move_down_btn.pack(side=tk.LEFT, padx=sp.xs)
        self.undo_btn = create_button(
            self.edit_bar,
            text=self.i18n.translate("history.undo"),
            command=self._on_undo,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.sm,
        )
        self.undo_btn.pack(side=tk.LEFT, padx=(sp.md, sp.xs))
        self.redo_btn = create_button(
            self.edit_bar,
            text=self.i18n.translate("history.redo"),
            command=self._on_redo,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.sm,
        )
        self.redo_btn.pack(side=tk.LEFT, padx=sp.xs)

        self.context_bar = tk.Frame(self.toolbar_card.inner, bg=colors.bg_surface, padx=0 if desktop else sp.sm)
        if not desktop:
            self.context_bar.pack(fill=tk.X, pady=(0, sp.xs))
        self.project_title_lbl = tk.Label(
            self.context_bar, text="", bg=colors.bg_surface, fg=colors.text_primary
        )
        self.project_title_lbl.pack(side=tk.LEFT, padx=(0, sp.xs))
        self.project_title_entry = tk.Entry(self.context_bar, width=16)
        style_entry(self.project_title_entry, colors)
        self.project_title_entry.pack(side=tk.LEFT, padx=(0, sp.sm))
        self.project_title_entry.insert(0, self.controller.session.state.title)
        self.project_title_entry.bind("<Return>", self._on_context_shortcut)

        self.key_lbl = tk.Label(self.context_bar, text="", bg=colors.bg_surface, fg=colors.text_primary)
        self.key_lbl.pack(side=tk.LEFT, padx=(0, sp.xs))
        self.key_entry = tk.Entry(self.context_bar, width=5)
        style_entry(self.key_entry, colors)
        self.key_entry.pack(side=tk.LEFT, padx=(0, sp.sm))
        self.key_entry.insert(0, self.controller.session.key_root)
        self.key_entry.bind("<Return>", self._on_context_shortcut)

        self.mode_lbl = tk.Label(self.context_bar, text="", bg=colors.bg_surface, fg=colors.text_primary)
        self.mode_lbl.pack(side=tk.LEFT, padx=(0, sp.xs))
        self.mode_var = tk.BooleanVar(self.root, value=self.controller.session.is_minor)
        self.major_btn = tk.Radiobutton(
            self.context_bar,
            text="",
            variable=self.mode_var,
            value=False,
            bg=colors.bg_surface,
            fg=colors.text_primary,
            selectcolor=colors.bg_window,
            activebackground=colors.bg_surface,
        )
        self.major_btn.pack(side=tk.LEFT, padx=sp.xs)
        self.minor_btn = tk.Radiobutton(
            self.context_bar,
            text="",
            variable=self.mode_var,
            value=True,
            bg=colors.bg_surface,
            fg=colors.text_primary,
            selectcolor=colors.bg_window,
            activebackground=colors.bg_surface,
        )
        self.minor_btn.pack(side=tk.LEFT, padx=sp.xs)

        self.notation_lbl = tk.Label(
            self.context_bar, text="", bg=colors.bg_surface, fg=colors.text_primary
        )
        self.notation_lbl.pack(side=tk.LEFT, padx=(sp.sm, sp.xs))
        self.notation_var = tk.StringVar(
            self.root, value=self.controller.session.convention
        )
        self.notation_int_btn = tk.Radiobutton(
            self.context_bar,
            text="",
            variable=self.notation_var,
            value="INT",
            command=self._on_notation_change,
            bg=colors.bg_surface,
            fg=colors.text_primary,
            selectcolor=colors.bg_window,
            activebackground=colors.bg_surface,
        )
        self.notation_int_btn.pack(side=tk.LEFT, padx=sp.xs)
        self.notation_de_btn = tk.Radiobutton(
            self.context_bar,
            text="",
            variable=self.notation_var,
            value="DE",
            command=self._on_notation_change,
            bg=colors.bg_surface,
            fg=colors.text_primary,
            selectcolor=colors.bg_window,
            activebackground=colors.bg_surface,
        )
        self.notation_de_btn.pack(side=tk.LEFT, padx=(0, sp.sm))

        self.playback_bar = tk.Frame(self.toolbar_card.inner, bg=colors.bg_surface, padx=0 if desktop else sp.sm)
        if not desktop:
            self.playback_bar.pack(fill=tk.X, pady=(0, sp.xs))
        self.tempo_lbl = tk.Label(
            self.playback_bar, text="", bg=colors.bg_surface, fg=colors.text_primary
        )
        self.tempo_lbl.pack(side=tk.LEFT, padx=(sp.md, sp.xs))
        self.tempo_entry = tk.Entry(self.playback_bar, width=6)
        style_entry(self.tempo_entry, colors)
        self.tempo_entry.pack(side=tk.LEFT, padx=(0, sp.sm))
        self.tempo_entry.insert(0, f"{self.controller.session.bpm:g}")
        self.tempo_entry.bind("<Return>", self._on_context_shortcut)

        self.meter_lbl = tk.Label(
            self.playback_bar, text="", bg=colors.bg_surface, fg=colors.text_primary
        )
        self.meter_lbl.pack(side=tk.LEFT, padx=(sp.sm, sp.xs))
        self.meter_entry = tk.Entry(self.playback_bar, width=5)
        style_entry(self.meter_entry, colors)
        self.meter_entry.pack(side=tk.LEFT, padx=(0, sp.sm))
        self.meter_entry.insert(
            0, f"{self.controller.session.time_signature[0]}/{self.controller.session.time_signature[1]}"
        )
        self.meter_entry.bind("<Return>", self._on_context_shortcut)

        self.context_btn = create_button(
            self.playback_bar,
            text="",
            command=self._on_apply_context,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.sm,
        )
        self.context_btn.pack(side=tk.LEFT, padx=sp.xs)

        transform_bar = self.playback_bar
        if desktop:
            transform_bar = self.editor_transform_bar = tk.Frame(
                self.toolbar_card.inner, bg=colors.bg_surface,
            )
        self.voice_style_lbl = tk.Label(
            transform_bar, text="", bg=colors.bg_surface, fg=colors.text_primary
        )
        self.voice_style_lbl.pack(side=tk.LEFT, padx=(0 if desktop else sp.md, sp.xs))
        self.voice_style_var = tk.StringVar(
            self.root, value=self.controller.session.voice_leading_style.value
        )
        self.voice_style_menu = tk.OptionMenu(
            transform_bar,
            self.voice_style_var,
            *(style.value for style, _ in VOICE_LEADING_STYLE_OPTIONS),
            command=self._on_voice_style_change,
        )
        self.voice_style_menu.configure(
            bg=colors.bg_active,
            fg=colors.text_primary,
            activebackground=colors.bg_active,
            highlightthickness=0,
            textvariable="",
        )
        self.voice_style_menu.pack(side=tk.LEFT, padx=(0, sp.sm))

        self.timing_bar = tk.Frame(self.toolbar_card.inner, bg=colors.bg_surface, padx=0 if desktop else sp.sm)
        if not desktop:
            self.timing_bar.pack(fill=tk.X, pady=(0, sp.xs))
        self.event_start_lbl = tk.Label(
            self.timing_bar, text="", bg=colors.bg_surface, fg=colors.text_primary
        )
        self.event_start_lbl.pack(side=tk.LEFT, padx=(0, sp.xs))
        self.event_start_entry = tk.Entry(self.timing_bar, width=9)
        style_entry(self.event_start_entry, colors)
        self.event_start_entry.pack(side=tk.LEFT, padx=(0, sp.sm))
        self.event_start_entry.bind("<Return>", self._on_event_timing_shortcut)
        self.event_start_entry.bind("<Escape>", self._on_reset_event_timing)

        self.event_duration_lbl = tk.Label(
            self.timing_bar, text="", bg=colors.bg_surface, fg=colors.text_primary
        )
        self.event_duration_lbl.pack(side=tk.LEFT, padx=(0, sp.xs))
        self.event_duration_entry = tk.Entry(self.timing_bar, width=9)
        style_entry(self.event_duration_entry, colors)
        self.event_duration_entry.pack(side=tk.LEFT, padx=(0, sp.sm))
        self.event_duration_entry.bind("<Return>", self._on_event_timing_shortcut)
        self.event_duration_entry.bind("<Escape>", self._on_reset_event_timing)

        self.event_timing_btn = create_button(
            self.timing_bar,
            text="",
            command=self._on_apply_event_timing,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.sm,
        )
        self.event_timing_btn.pack(side=tk.LEFT, padx=sp.xs)

        # Project-wide commands live together when the project controls are open.
        transpose_bar = transform_bar if desktop else self.control_bar
        self.trans_down_btn = create_button(
            transpose_bar,
            text=self.i18n.translate("transpose.down"),
            command=lambda: self._on_transpose(-1),
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.xs
        )
        self.trans_down_btn.pack(side=tk.LEFT, padx=sp.xs)

        self.trans_up_btn = create_button(
            transpose_bar,
            text=self.i18n.translate("transpose.up"),
            command=lambda: self._on_transpose(1),
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.xs
        )
        self.trans_up_btn.pack(side=tk.LEFT, padx=sp.xs)

        # MIDI Export Button
        self.export_btn = create_button(
            self.control_bar,
            text=self.i18n.translate("midi.export"),
            command=self._on_export_midi,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.sm
        )
        self.export_btn.pack(side=tk.RIGHT, padx=sp.xs)
        if desktop:
            self.editor_options_open = False
            self.editor_options_btn = create_button(
                self.control_bar, text="", command=self._toggle_editor_options,
                bg=colors.bg_active, fg=colors.text_primary, hover_bg=colors.bg_surface_hover,
            )
            self.editor_options_btn.pack(side=tk.RIGHT, padx=sp.xs)
            # Packed last, so the hint wraps in what the buttons leave free.
            self.editor_hint.pack(side=tk.LEFT, fill=tk.X, expand=True)

        # Chord Listbox / Progression Display
        self.prog_frame = self.theme.make_surface_card(
            self.work_area,
            radius=self.theme.corner_radius,
            padding=sp.xs,
            **card_insets,
            auto_height=desktop,
        )
        self.prog_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)
        roll_parent = self.prog_frame.inner
        if desktop:
            roll_parent = self.editor_roll_row = tk.Frame(roll_parent, bg=colors.bg_surface)
            roll_parent.pack(fill=tk.X, pady=(0, sp.sm))
            roll_parent.columnconfigure(0, weight=3, uniform="editor_preview")
            roll_parent.columnconfigure(1, weight=2, uniform="editor_preview")
        self.timeline_roll = PianoRoll(
            roll_parent,
            colors,
            self.theme.font_spec(layout_policy.FONT_SIZES["caption"]),
        )
        self.timeline_roll.configure(
            height=174 if desktop else 124, takefocus=True, highlightthickness=2,
            highlightbackground=colors.bg_surface, highlightcolor=colors.border_focus,
        )
        if desktop:
            self.timeline_roll.grid(row=0, column=0, sticky="ew")
        else:
            self.timeline_roll.pack(fill=tk.X, pady=(0, sp.xs))
        self.timeline_roll.bind("<Configure>", lambda _event: self._refresh_timeline_roll())
        self.timeline_roll.bind("<Button-1>", self._on_timeline_roll_click)
        self.timeline_roll.bind("<Left>", lambda _event: self._step_timeline_selection(-1))
        self.timeline_roll.bind("<Right>", lambda _event: self._step_timeline_selection(1))

        progression_body = self.prog_frame.inner
        if desktop:
            self.editor_list_panel = tk.Frame(progression_body, bg=colors.bg_surface)
            progression_body = self.editor_list_panel
        self.chord_listbox = tk.Listbox(
            progression_body,
            font=("Helvetica", 13),
            height=4 if desktop else 10,
            bg=colors.bg_surface,
            fg=colors.text_primary,
            selectbackground=colors.harmonic_tonic,
            selectforeground=colors.text_inverted,
            relief=tk.FLAT,
            bd=0,
            activestyle="dotbox",
            exportselection=False,
            highlightthickness=2,
            highlightbackground=colors.bg_surface,
            highlightcolor=colors.border_focus,
        )
        self.progression_scrollbar = ThemedAutoScrollbar(
            progression_body,
            bg_color=colors.bg_surface,
            track_color=colors.bg_surface_hover,
            thumb_color=colors.border,
            active_thumb_color=colors.harmonic_tonic,
            width=12,
            radius=6,
            orient="vertical",
        )
        if desktop:
            self.progression_scrollbar.configure(height=1)
        self.progression_scrollbar.set_command(self.chord_listbox.yview)
        self.chord_listbox.configure(yscrollcommand=self.progression_scrollbar.set)
        self.progression_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.chord_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, pady=(sp.xs, 0) if desktop else sp.xs)
        self.chord_listbox.bind("<<ListboxSelect>>", self._on_chord_selected)
        modifier = "Mod1"
        self.chord_listbox.bind(f"<{modifier}-Up>", lambda _event: self._move_chord_shortcut(-1))
        self.chord_listbox.bind(f"<{modifier}-Down>", lambda _event: self._move_chord_shortcut(1))
        edit_modifier = "Command" if sys.platform == "darwin" else "Control"
        for action, key in _CHORD_EVENT_SHORTCUTS:
            self.chord_listbox.bind(
                f"<{edit_modifier}-{key}>",
                lambda _event, selected=action: self._chord_event_edit_shortcut(selected),
            )

        if desktop:
            inner = self.editor_preview_panel = tk.Frame(roll_parent, bg=colors.bg_surface)
            inner.grid(row=0, column=1, sticky="new", padx=(sp.md, 0))
            self.editor_preview_title = tk.Label(
                inner, anchor=tk.W, justify=tk.LEFT, bg=colors.bg_surface, fg=colors.text_primary,
                font=self.theme.font_spec(self.theme.typography.size_sm, "bold"),
            )
            self.editor_preview_title.pack(fill=tk.X, pady=(0, sp.sm))
            self.editor_preview_title.bind(
                "<Configure>", lambda event: self.editor_preview_title.configure(wraplength=event.width),
            )
            self.editor_preview_keys = ChordKeyboardDiagram(
                inner, colors, self.theme.font_spec(10), height=92,
            )
            self.editor_preview_keys.configure(width=1, takefocus=False)
            self.editor_preview_keys.pack(fill=tk.X)
            self.editor_theory_open = False
            self.editor_theory_btn = create_button(
                inner, text="", command=self._toggle_editor_theory,
                bg=colors.bg_active, fg=colors.text_primary, hover_bg=colors.bg_surface_hover,
            )
            self.editor_theory_btn.pack(anchor=tk.W, pady=(sp.sm, 0))

        self.info_area = tk.Frame(self.paned, bg=colors.bg_window, bd=0)
        if not desktop:
            self.paned.add(self.info_area, minsize=260)

        self.info_header_card = self.theme.make_surface_card(
            self.info_area,
            radius=self.theme.corner_radius,
            padding=sp.xs,
            **card_insets,
            auto_height=True,
        )
        self.info_header_card.pack(fill=tk.X, padx=0, pady=(0, sp.md))

        self.info_bar = tk.Frame(self.info_header_card.inner, bg=colors.bg_surface, pady=sp.xs, padx=0 if desktop else sp.sm)
        self.info_bar.pack(fill=tk.X)

        self.info_lbl = tk.Label(
            self.info_bar,
            text=self.i18n.translate("information.heading"),
            font=self.theme.font_spec(self.theme.typography.size_md, "bold"),
            fg=colors.text_primary,
            bg=colors.bg_surface
        )
        self.info_lbl.pack(side=tk.LEFT)

        self.voice_lab_btn = create_button(
            self.info_bar,
            text="",
            command=self._on_open_voice_leading_lab,
            bg=colors.bg_active,
            fg=colors.text_primary,
            hover_bg=colors.bg_surface_hover,
            relief=tk.FLAT,
            padx=sp.sm,
        )

        # Detail Content Frame
        self.detail_frame = self.theme.make_surface_card(
            self.info_area,
            radius=self.theme.corner_radius,
            padding=sp.xs,
            **card_insets,
            auto_height=desktop,
        )
        self.detail_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=0)

        self.detail_text = tk.Text(
            self.detail_frame.inner,
            font=("Courier", 11),
            bg=colors.bg_surface,
            fg=colors.text_primary,
            relief=tk.FLAT,
            bd=0,
            wrap=tk.WORD,
            height=9 if desktop else 15,
            padx=sp.md,
            pady=sp.md
        )
        self.detail_text.configure(state=tk.DISABLED)
        configure_readonly_preview(self.detail_text, colors)
        self.next_chord_panel = NextChordPanel(
            self.info_bar, self.detail_frame.inner,
            controller=self.controller, i18n=self.i18n, theme=self.theme,
            selected_chord=self._selected_chord_index,
            show_detail=self._write_detail, on_applied=self._on_recommendation_applied,
        )
        self.voice_lab_btn.pack(side=tk.RIGHT, padx=sp.xs)
        self.detail_scrollbar = ThemedAutoScrollbar(
            self.detail_frame.inner,
            bg_color=colors.bg_surface,
            track_color=colors.bg_surface_hover,
            thumb_color=colors.border,
            active_thumb_color=colors.harmonic_tonic,
            width=12,
            radius=6,
            orient="vertical",
        )
        self.detail_scrollbar.set_command(self.detail_text.yview)
        self.detail_text.configure(yscrollcommand=self.detail_scrollbar.set)
        self.detail_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.detail_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._sync_height_density()

        # A regular toplevel bind also receives every descendant's Configure
        # event. This bindtag belongs to the window alone.
        resize_tag = f"StepsWindowResize:{self.root}"
        if self.workspace_host is not None:
            self.editor_viewport.bind_scrolling()
        self.root.bindtags((*self.root.bindtags(), resize_tag))
        self.root.bind_class(resize_tag, "<Configure>", self._on_window_resize)

    def _open_section_dialog(self, index: int) -> None:
        session = self.controller.session
        t = self.i18n.translate
        by_tick: dict[int, list[str]] = {}
        for item in session.sections:
            by_tick.setdefault(item.start_tick, []).append(item.text)

        def apply(name: str, position: str, previous_tick: int | None) -> str | None:
            if not name.strip():
                if previous_tick is not None:
                    self.controller.place_section(previous_tick, "", previous_tick=previous_tick)
            else:
                try:
                    start_tick = self._parse_event_start(position)
                except ValueError:
                    return t("event.start.invalid", beats=session.time_signature[0])
                if start_tick != previous_tick and start_tick in by_tick:
                    return t("section.occupied", name=" / ".join(by_tick[start_tick]))
                self.controller.place_section(start_tick, name, previous_tick=previous_tick)
            self._refresh_all(selected_index=index)
            self.chord_listbox.focus_set()
            return None

        self._section_dialog = SectionDialog(
            self.root, self.theme, t,
            chord=session.chords[index], start_tick=session.get_chord_event_timing(index)[0],
            sections=[(tick, " / ".join(texts)) for tick, texts in by_tick.items()],
            format_position=lambda tick: self._position_text(tick).removesuffix(":0"), on_apply=apply,
        )

    def _open_editor_chord_types(self) -> ChordTypesDialog:
        session = self.controller.session
        try:
            symbol = self.chord_entry.get().strip()
            parse_chord(symbol, convention=session.convention)
        except MusicTheoryError:
            symbol = session.key_root
        return ChordTypesDialog(
            self.root, self.theme, self.i18n.translate, session.convention,
            symbol, self._use_catalog_symbol, "editor.use_symbol",
        )

    def _use_catalog_symbol(self, symbol: str) -> None:
        self.chord_entry.delete(0, tk.END)
        self.chord_entry.insert(0, symbol)

    def _toggle_editor_options(self) -> None:
        self.editor_options_open = not self.editor_options_open
        self._sync_editor_disclosures()

    def _toggle_editor_theory(self) -> None:
        self.editor_theory_open = not self.editor_theory_open
        self._sync_editor_disclosures()

    def _sync_editor_disclosures(self) -> None:
        t = self.i18n.translate
        session = self.controller.session
        has_chords = bool(session.chords)
        self._update_editor_hint()
        self.editor_options_btn.configure(
            text=t("editor.hide_options" if self.editor_options_open else "editor.show_options"),
        )
        self.editor_theory_btn.configure(
            text=t("editor.hide_theory" if self.editor_theory_open else "editor.show_theory"),
        )
        pad = (0, self.theme.spacing.xs)
        if has_chords or session.can_undo or session.can_redo:
            self.edit_bar.pack(fill=tk.X, pady=pad, after=self.editor_chord_bar)
        else:
            self.edit_bar.pack_forget()
        for row in (self.context_bar, self.playback_bar, self.editor_transform_bar, self.timing_bar):
            if self.editor_options_open and (row is not self.timing_bar or has_chords):
                row.pack(fill=tk.X, pady=pad)
            else:
                row.pack_forget()
        if has_chords:
            self.prog_frame.pack(fill=tk.X, pady=(0, self.theme.spacing.md))
            self.editor_list_panel.pack(fill=tk.X)
        else:
            self.prog_frame.pack_forget()
        if self.editor_theory_open and has_chords:
            self.info_area.pack(fill=tk.X, pady=(self.theme.spacing.md, 0))
            self.editor_viewport.bind_scrolling()
        else:
            self.info_area.pack_forget()

    def set_theme_preference(self, preference: str) -> str:
        """Switch UI appearance between themes or OS system mode via glide_shell."""
        resolved = self._apply_theme_preference(preference)
        self._persist_settings()
        return resolved

    def _apply_theme_preference(self, preference: str) -> str:
        normalized = self.theme.normalize_theme_name(preference)
        allowed = {"system", *self.theme.THEMES}
        self._theme_preference = normalized if normalized in allowed else "dark"
        resolved = (
            self.theme.resolve_system_mode(self.root, fallback=self.theme.mode, preference=self._theme_preference)
            if self._theme_preference == "system"
            else self._theme_preference
        )
        self.apply_theme(resolved)
        return resolved

    def apply_theme(self, mode: Optional[str] = None) -> None:
        """Apply a Glide palette live across main-window surfaces, entries and buttons."""
        if mode is not None:
            self.theme.set_mode(mode)
        colors = self.theme.colors
        self.root.configure(bg=colors.bg_window)
        style_ttk(self.root, colors)
        if hasattr(self, "keyboard_dock"):
            self.keyboard_dock.set_theme()
        self.timeline_roll.set_colors(colors)
        self.timeline_roll.configure(
            highlightbackground=colors.bg_surface, highlightcolor=colors.border_focus,
        )
        self.shell_frame.configure(bg=colors.bg_window)
        self.paned.configure(bg=colors.bg_window)
        if getattr(self, "workspace_host", None) is not None:
            self.header_card.radius = self.theme.corner_radius
            self.header_card.set_theme(theme_roles(self.theme))
            roles = theme_roles(self.theme)
            self.workspace_host.set_theme(roles)
            # The editor exists before its first registration as a visited workspace.
            if self.workspace_host.view("workspace") is None:
                self.editor_viewport.set_theme(roles)
            self._apply_sidebar_visibility()
        for area in (self.work_area, self.info_area):
            area.configure(bg=colors.bg_window)
        for surface_bar in (
            self.control_bar,
            self.edit_bar,
            self.context_bar,
            self.playback_bar,
            self.timing_bar,
            self.info_bar,
        ):
            surface_bar.configure(bg=colors.bg_surface)
        for frame in (
            getattr(self, "sidebar_frame", None),
            getattr(self, "sidebar_rail_frame", None),
            self.toolbar_card,
            self.prog_frame,
            self.info_header_card,
            self.detail_frame,
        ):
            if frame is None:
                continue
            if hasattr(frame, "set_theme") and callable(getattr(frame, "set_theme")):
                frame.set_theme(
                    bg_color=colors.bg_window,
                    fill_color=colors.bg_surface,
                    outline_color=colors.border,
                    radius=self.theme.corner_radius,
                )
            else:
                style_surface_card(frame, colors)
        for scrollbar in (
            getattr(self, "progression_scrollbar", None),
            getattr(self, "detail_scrollbar", None),
        ):
            if scrollbar is not None and hasattr(scrollbar, "set_theme") and callable(getattr(scrollbar, "set_theme")):
                scrollbar.set_theme(
                    bg_color=colors.bg_surface,
                    track_color=colors.bg_surface_hover,
                    thumb_color=colors.border,
                    active_thumb_color=colors.harmonic_tonic,
                )
        if hasattr(self, "header_logo_lbl"):
            self.header_logo_lbl.configure(bg=self._header_background())

        # Dynamic typography derived from tokens & font scale
        title_font = self.theme.font_spec(self.theme.typography.size_md, "bold")
        subtitle_font = self.theme.font_spec(self.theme.typography.size_xs)
        heading_font = self.theme.font_spec(self.theme.typography.size_xs, "bold")
        form_label_font = self.theme.font_spec(self.theme.typography.size_xs, "bold")
        body_font = self.theme.font_spec(self.theme.typography.size_sm)
        button_font = self.theme.font_spec(self.theme.typography.size_xs)
        mono_font = self.theme.font_spec(self.theme.typography.size_sm, mono=True)

        header_bg = self._header_background()
        self.header_title_box.configure(bg=header_bg)
        self.title_lbl.configure(
            font=self.theme.font_spec(layout_policy.FONT_SIZES["section"], "bold") if self.workspace_host else title_font,
            fg=self._header_title_color(), bg=header_bg,
        )
        self.subtitle_lbl.configure(font=subtitle_font, fg=colors.text_secondary, bg=header_bg)
        self.info_lbl.configure(font=title_font, fg=colors.text_primary, bg=colors.bg_surface)
        if hasattr(self, "sidebar_heading_lbl"):
            self.sidebar_heading_lbl.configure(font=heading_font, fg=colors.text_secondary, bg=colors.bg_surface)
        for lbl in (
            self.project_title_lbl,
            self.key_lbl,
            self.mode_lbl,
            self.notation_lbl,
            self.tempo_lbl,
            self.meter_lbl,
            self.voice_style_lbl,
            self.event_start_lbl,
            self.event_duration_lbl,
        ):
            lbl.configure(font=form_label_font, bg=colors.bg_surface, fg=colors.text_primary)
        for radio in (
            self.major_btn,
            self.minor_btn,
            self.notation_int_btn,
            self.notation_de_btn,
        ):
            radio.configure(
                font=body_font,
                bg=colors.bg_surface,
                fg=colors.text_primary,
                selectcolor=colors.bg_window,
                activebackground=colors.bg_surface,
            )
        for entry in (
            self.chord_entry,
            self.project_title_entry,
            self.key_entry,
            self.tempo_entry,
            self.meter_entry,
            self.event_start_entry,
            self.event_duration_entry,
        ):
            style_entry(entry, colors)
            try:
                entry.configure(font=body_font)
            except Exception:
                pass
        self.voice_style_menu.configure(
            font=body_font,
            bg=colors.bg_active,
            fg=colors.text_primary,
            activebackground=colors.bg_surface_hover,
        )
        self.voice_style_menu["menu"].configure(font=body_font, bg=colors.bg_surface, fg=colors.text_primary)
        self.chord_listbox.configure(
            font=mono_font,
            bg=colors.bg_surface,
            fg=colors.text_primary,
            selectbackground=colors.harmonic_tonic,
            selectforeground=colors.text_inverted,
            highlightbackground=colors.bg_surface,
            highlightcolor=colors.border_focus,
        )
        self.detail_text.configure(
            font=mono_font,
            bg=colors.bg_surface,
            fg=colors.text_primary,
            highlightbackground=colors.bg_surface,
            highlightcolor=colors.border_focus,
        )
        self.next_chord_panel.apply_theme(self.theme)
        if self.workspace_host:
            for surface in (self.editor_chord_bar, self.editor_list_panel, self.editor_transform_bar,
                            self.editor_roll_row, self.editor_preview_panel):
                surface.configure(bg=colors.bg_surface)
            self.editor_hint.configure(bg=colors.bg_surface, fg=colors.text_secondary, font=body_font)
            self.editor_preview_title.configure(bg=colors.bg_surface, fg=colors.text_primary, font=form_label_font)
            self.editor_preview_keys.set_colors(colors)
        for item_id in getattr(self, "_sidebar_buttons", {}):
            is_ws = item_id == "workspace"
            for btn in (self._sidebar_buttons[item_id], self._rail_button_map[item_id]):
                retheme_button(
                    btn,
                    colors,
                    base_bg=colors.bg_surface,
                    base_fg=colors.text_primary,
                    active_bg=colors.bg_active,
                    active_fg=colors.harmonic_tonic,
                    radius=self.theme.corner_radius,
                    font=button_font,
                )
                set_button_active(btn, is_ws, colors)
        if hasattr(self, "sidebar_toggle_btn"):
            retheme_button(
                self.sidebar_toggle_btn,
                colors,
                base_bg=colors.bg_active,
                base_fg=colors.text_primary,
                active_bg=colors.harmonic_tonic,
                active_fg=colors.text_inverted,
                radius=self.theme.corner_radius,
                font=button_font,
            )
            set_button_active(
                self.sidebar_toggle_btn,
                self.effective_sidebar_mode() == "hidden",
                colors,
            )
        for btn in (
            getattr(self, "sidebar_collapse_btn", None),
            getattr(self, "sidebar_expand_btn", None),
            self.update_btn,
            self.remove_btn,
            self.move_up_btn,
            self.move_down_btn,
            self.undo_btn,
            self.redo_btn,
            self.context_btn,
            self.event_timing_btn,
            self.trans_down_btn,
            self.trans_up_btn,
            self.voice_lab_btn,
            getattr(self, "settings_btn", None),
            getattr(self, "editor_options_btn", None),
            getattr(self, "editor_theory_btn", None),
            getattr(self, "editor_types_btn", None),
            self.export_btn,
        ):
            if btn is None:
                continue
            retheme_button(
                btn,
                colors,
                base_bg=colors.bg_active,
                base_fg=colors.text_primary,
                radius=self.theme.corner_radius,
                font=button_font,
            )
        retheme_button(
            self.add_btn,
            colors,
            base_bg=colors.border_focus,
            base_fg=readable_text(colors.border_focus),
            hover_bg=colors.border_focus,
            radius=self.theme.corner_radius,
            font=button_font,
        )

    def _refresh_all(
        self,
        preserve_selection: bool = False,
        selected_index: Optional[int] = None,
    ) -> None:
        """Synchronizes UI state with the ProgressionSessionController."""
        self.next_chord_panel.clear()
        state = self.controller.get_state_summary()
        selected = self.chord_listbox.curselection() if preserve_selection else ()
        self._update_window_title()
        self._update_header_subtitle()
        has_chords = bool(state["chords"])
        self.update_btn.configure(state=tk.NORMAL if has_chords else tk.DISABLED)
        self.remove_btn.configure(
            state=tk.NORMAL if has_chords else tk.DISABLED
        )
        self.undo_btn.configure(state=tk.NORMAL if state["can_undo"] else tk.DISABLED)
        self.redo_btn.configure(state=tk.NORMAL if state["can_redo"] else tk.DISABLED)

        self._render_chord_rows(state["chords"])

        if state["chords"]:
            if selected_index is not None:
                index = max(0, min(selected_index, len(state["chords"]) - 1))
            else:
                index = min(selected[0], len(state["chords"]) - 1) if selected else 0
            self._select_chord_row(index)
            self._load_event_timing_controls(index)
            self._update_chord_controls(index, len(state["chords"]))
            self._display_chord_details(state["chords"][index], index=index)
        else:
            self._load_event_timing_controls(None)
            self._update_chord_controls(None, 0)
            self._display_empty_info()
        self._refresh_timeline_roll()
        if getattr(self, "workspace_host", None) is not None:
            guide = self.workspace_host.view("guided")
            if guide is not None:
                guide.sync_event_selection(self._selected_chord_index())
            self._sync_editor_disclosures()
            if self.workspace_host.current == "workspace":
                self.next_chord_panel.refresh_for_selection()
        if getattr(self, "workspace_host", None) is not None and self.workspace_host.current == "guided":
            self._sync_keyboard(self.workspace_host.view("guided").preview_symbol)
        elif hasattr(self, "keyboard_dock"):
            self.keyboard_dock.sync()

    def _render_chord_rows(self, chords: list[str]) -> None:
        self.chord_listbox.delete(0, tk.END)
        t = self.i18n.translate
        for index, chord in enumerate(chords):
            position, duration = self._event_timing_display(index)
            beat_ticks = self._ticks_per_metric_beat()
            bar, beat, subdivision = position.split(":")
            if int(subdivision):
                beat = f"{beat}+{Fraction(int(subdivision), beat_ticks)}"
            length = str(Fraction(duration, beat_ticks))
            length_key = "event.beats.one" if length == "1" else "event.beats.many"
            timing = t("event.row.musical_timing", bar=bar, beat=beat, duration=t(length_key, count=length))
            section = self.controller.session.section_at(index)
            row = f"  [{index + 1:02d}]   {chord}   ·   {timing}"
            self.chord_listbox.insert(tk.END, f"{row}   ·   {section}" if section else row)

    def _refresh_timeline_roll(self) -> None:
        if not hasattr(self, "timeline_roll"):
            return
        session = self.controller.session
        timings = tuple(session.state.chord_event_timings)
        if not session.chords:
            self.timeline_roll.draw_empty(self.i18n.translate("timeline.empty"))
            return
        try:
            _, voicings = session.analyze_progression_with_voicings()
            midi_notes = tuple(tuple(voicing.midi_notes) for voicing in voicings)
        except Exception:
            logger.exception("Could not render progression timeline voicings")
            self.timeline_roll.draw_empty(self.i18n.translate("timeline.unavailable"))
            return
        pitches = [note for notes in midi_notes for note in notes]
        if not pitches:
            self.timeline_roll.draw_empty(self.i18n.translate("timeline.unavailable"))
            return
        low, high = min(pitches), max(pitches)
        if low == high:
            low, high = low - 4, high + 4
        project_end = max((start + duration for start, duration in timings), default=1920)
        selected = self._selected_chord_index()
        if selected is None:
            selected = 0
        viewport = TickViewport(0, max(project_end, 1))
        self.timeline_roll.draw(
            timings,
            midi_notes,
            (low, high),
            viewport,
            selected,
            bpm=session.bpm, ppq=session.state.ppq, convention=session.convention,
            time_signature=session.time_signature,
            note_labels=voicing_note_labels(session.chords, midi_notes, session.convention),
            tempo_map=session.tempo_map,
            sections=tuple((item.start_tick, item.text) for item in session.sections),
        )

    def _on_timeline_roll_click(self, event: tk.Event) -> str:
        self.timeline_roll.focus_set()
        selected = self.timeline_roll.event_at(event.x, event.y)
        if selected is not None:
            self._inspect_chord_event(selected)
        return "break"

    def _step_timeline_selection(self, delta: int) -> str:
        index = self._selected_chord_index()
        if index is not None:
            target = index + delta
            if 0 <= target < len(self.controller.session.chords):
                self._inspect_chord_event(target)
        return "break"

    def _inspect_chord_event(self, index: int) -> None:
        self.chord_listbox.selection_clear(0, tk.END)
        self._select_chord_row(index)
        self._on_chord_selected(None)

    def _select_chord_row(self, index: int) -> None:
        self.chord_listbox.select_set(index)
        self.chord_listbox.activate(index)
        self.chord_listbox.selection_anchor(index)
        self.chord_listbox.see(index)

    def _event_timing_display(self, index: int) -> tuple[str, int]:
        start_tick, duration_ticks = self.controller.session.get_chord_event_timing(index)
        return self._position_text(start_tick), duration_ticks

    def _position_text(self, start_tick: int) -> str:
        session = self.controller.session
        bar, beat, tick = RationalMidiTime.ticks_to_bar_beat_tick(
            start_tick,
            ppq=session.state.ppq,
            numerator=session.time_signature[0],
            denominator=session.time_signature[1],
        )
        return f"{bar}:{beat}:{tick}"

    def _ticks_per_metric_beat(self) -> int:
        session = self.controller.session
        return RationalMidiTime.ticks_per_beat(session.state.ppq, session.time_signature[1])

    def _load_event_timing_controls(self, index: Optional[int]) -> None:
        position, length = "", ""
        if index is not None:
            position, duration = self._event_timing_display(index)
            position = position.removesuffix(":0")
            length = f"{Fraction(duration, self._ticks_per_metric_beat())}b"
        self.event_start_entry.delete(0, tk.END)
        self.event_start_entry.insert(0, position)
        self.event_duration_entry.delete(0, tk.END)
        self.event_duration_entry.insert(0, length)
        self.event_timing_btn.configure(state=tk.NORMAL if index is not None else tk.DISABLED)

    def _on_event_timing_shortcut(self, _event: tk.Event) -> str:
        self._on_apply_event_timing()
        return "break"

    def _on_reset_event_timing(self, _event: tk.Event) -> str:
        self._load_event_timing_controls(self._selected_chord_index())
        return "break"

    def _parse_event_start(self, text: str) -> int:
        fields = text.split(":")
        if len(fields) == 1:
            tick = int(fields[0])
            if tick < 0:
                raise ValueError("Start tick must be non-negative.")
            return tick
        if len(fields) == 2:
            fields.append("0")
        if len(fields) != 3:
            raise ValueError("Expected a bar and beat position.")

        session = self.controller.session
        bar, beat, tick = map(int, fields)
        numerator, denominator = session.time_signature
        return RationalMidiTime.bar_beat_tick_to_ticks(
            bar, beat, tick, ppq=session.state.ppq,
            numerator=numerator, denominator=denominator,
        )

    def _show_event_timing_error(self, entry: tk.Entry, message: str) -> None:
        messagebox.showerror(
            self.i18n.translate("event.timing.error.title"), message, parent=self.root,
        )
        entry.focus_set()
        entry.selection_range(0, tk.END)

    def _on_apply_event_timing(self) -> None:
        index = self._selected_chord_index()
        if index is None:
            return

        session = self.controller.session
        t = self.i18n.translate
        try:
            start_tick = self._parse_event_start(self.event_start_entry.get())
        except ValueError:
            beats, _denominator = session.time_signature
            self._show_event_timing_error(
                self.event_start_entry, t("event.start.invalid", beats=beats),
            )
            return

        try:
            duration_text = self.event_duration_entry.get().strip().lower()
            if duration_text.endswith("b"):
                duration = Fraction(duration_text[:-1].replace(",", ".")) * self._ticks_per_metric_beat()
                if duration.denominator != 1:
                    raise ValueError("Cannot represent duration on the project grid.")
                duration_ticks = int(duration)
            else:
                duration_ticks = int(duration_text)
            if duration_ticks <= 0:
                raise ValueError("Duration must be positive.")
        except (ValueError, ZeroDivisionError):
            self._show_event_timing_error(self.event_duration_entry, t("event.duration.invalid"))
            return

        if session.get_chord_event_timing(index) == (start_tick, duration_ticks):
            self._load_event_timing_controls(index)
            return
        self.controller.set_chord_event_timing(index, start_tick, duration_ticks)
        self._refresh_all(preserve_selection=True)

    def _load_context_controls(self) -> None:
        self.project_title_entry.delete(0, tk.END)
        self.project_title_entry.insert(0, self.controller.session.state.title)
        self.key_entry.delete(0, tk.END)
        self.key_entry.insert(0, self.controller.session.key_root)
        self.mode_var.set(self.controller.session.is_minor)
        if hasattr(self, "notation_var"):
            self.notation_var.set(self.controller.session.convention)
        self.tempo_entry.delete(0, tk.END)
        self.tempo_entry.insert(0, f"{self.controller.session.bpm:g}")
        if hasattr(self, "voice_style_var"):
            self.voice_style_var.set(self.controller.session.voice_leading_style.value)
            if hasattr(self, "voice_style_menu"):
                self._localize_voice_style_menu()
        numerator, denominator = self.controller.session.time_signature
        self.meter_entry.delete(0, tk.END)
        self.meter_entry.insert(0, f"{numerator}/{denominator}")
        self._update_event_timing_labels()

    def _update_event_timing_labels(self) -> None:
        self.event_start_lbl.configure(text=self.i18n.translate("event.start"))
        self.event_duration_lbl.configure(text=self.i18n.translate("event.duration"))

    def _on_notation_change(self) -> None:
        convention = self.notation_var.get()
        if convention == self.controller.session.convention:
            return
        confirmed = messagebox.askyesno(
            self.i18n.translate("notation.confirm.title"),
            self.i18n.translate(
                "notation.confirm.message",
                from_convention=self.controller.session.convention,
                to_convention=convention,
            ),
            parent=self.root,
        )
        if not confirmed:
            self.notation_var.set(self.controller.session.convention)
            return
        try:
            self.controller.set_notation_convention(convention)
        except (ValueError, MusicTheoryError) as exc:
            self.notation_var.set(self.controller.session.convention)
            messagebox.showerror(
                self.i18n.translate("notation.error.title"),
                self.i18n.translate("notation.error.message", error=exc),
                parent=self.root,
            )
            return
        self._load_context_controls()
        self._refresh_all(preserve_selection=True)

    def _localize_voice_style_menu(self) -> None:
        style_labels = {
            style.value: self.i18n.translate(label_key)
            for style, label_key in VOICE_LEADING_STYLE_OPTIONS
        }
        menu = self.voice_style_menu["menu"]
        menu.delete(0, tk.END)
        for style, _label_key in VOICE_LEADING_STYLE_OPTIONS:
            value = style.value
            menu.add_radiobutton(
                label=style_labels[value],
                value=value,
                variable=self.voice_style_var,
                command=lambda selected=value: self._on_voice_style_change(selected),
            )
        selected = self.voice_style_var.get()
        self.voice_style_menu.configure(text=style_labels.get(selected, selected))

    def _on_open_voice_leading_lab(self) -> VoiceLeadingLabDialog:
        return VoiceLeadingLabDialog(
            parent=self.root,
            controller=self.controller,
            i18n=self.i18n,
            theme=self.theme,
            on_apply=self._on_voice_style_change,
            selected_index=self._selected_chord_index(),
        )

    def _on_open_keyboard(self) -> KeyboardDialog:
        return KeyboardDialog(
            parent=self.root,
            controller=self.controller,
            i18n=self.i18n,
            theme=self.theme,
            on_project_change=lambda index: self._refresh_all(selected_index=index),
            selected_index=self._selected_chord_index(),
        )

    def _on_open_harmony_workspace(self) -> None:
        self._show_workspace("harmony")

    def _on_open_harmonic_map(self) -> HarmonicMapDialog:
        return HarmonicMapDialog(
            parent=self.root,
            controller=self.controller,
            i18n=self.i18n,
            theme=self.theme,
            on_project_change=lambda index: self._refresh_all(selected_index=index),
        )

    def _on_voice_style_change(self, style: str) -> bool:
        try:
            self.controller.set_voice_leading_style(style)
        except (ValueError, MusicTheoryError) as exc:
            self.voice_style_var.set(self.controller.session.voice_leading_style.value)
            messagebox.showerror(
                self.i18n.translate("voice.style.error.title"),
                self.i18n.translate("voice.style.error.message", error=exc),
                parent=self.root,
            )
            return False
        self._localize_voice_style_menu()
        self._refresh_all(preserve_selection=True)
        return True

    def _on_apply_context(self) -> None:
        title = self.project_title_entry.get().strip()
        if not title:
            messagebox.showerror(
                self.i18n.translate("context.error.title"),
                self.i18n.translate("project.title.invalid"),
                parent=self.root,
            )
            return
        try:
            bpm = float(self.tempo_entry.get().strip())
        except ValueError:
            messagebox.showerror(
                self.i18n.translate("context.error.title"),
                self.i18n.translate("context.tempo.invalid"),
                parent=self.root,
            )
            return
        try:
            parts = self.meter_entry.get().strip().split("/")
            if len(parts) != 2:
                raise ValueError("Expected numerator/denominator.")
            meter = (int(parts[0].strip()), int(parts[1].strip()))
            if not 1 <= meter[0] <= 32:
                raise ValueError("Numerator must be between 1 and 32.")
            TimeSignature(*meter)
        except ValueError:
            messagebox.showerror(
                self.i18n.translate("context.error.title"),
                self.i18n.translate("context.meter.invalid"),
                parent=self.root,
            )
            return
        try:
            self.controller.set_context(
                self.key_entry.get().strip(),
                bool(self.mode_var.get()),
                bpm,
                meter,
                title=title,
            )
        except MusicTheoryError:
            messagebox.showerror(
                self.i18n.translate("context.error.title"),
                self.i18n.translate("context.key.invalid"),
                parent=self.root,
            )
            return
        except ValueError:
            messagebox.showerror(
                self.i18n.translate("context.error.title"),
                self.i18n.translate("context.tempo.invalid"),
                parent=self.root,
            )
            return
        self._load_context_controls()
        self._refresh_all(preserve_selection=True)

    def _update_chord_controls(self, index: Optional[int], chord_count: int) -> None:
        self.move_up_btn.configure(
            state=tk.NORMAL if index is not None and index > 0 else tk.DISABLED
        )
        self.move_down_btn.configure(
            state=tk.NORMAL if index is not None and index < chord_count - 1 else tk.DISABLED
        )
        self.chord_menu.entryconfigure(0, state=tk.NORMAL if index is not None else tk.DISABLED)
        can_split = (
            index is not None and self.controller.session.get_chord_event_timing(index)[1] >= 2
        )
        self.chord_menu.entryconfigure(1, state=tk.NORMAL if can_split else tk.DISABLED)
        self.chord_menu.entryconfigure(2, state=tk.NORMAL if index is not None else tk.DISABLED)

    def _selected_chord_index(self) -> Optional[int]:
        selection = self.chord_listbox.curselection()
        return selection[0] if selection else None

    def _update_editor_hint(self) -> None:
        default = "editor.select_chord" if self.controller.session.chords else "editor.first_chord"
        self.editor_hint.configure(text=self.i18n.translate(self._chord_feedback_key or default))

    def _clear_chord_feedback(self, *_args) -> None:
        if self._chord_feedback_key is not None:
            self._chord_feedback_key = None
            self._update_editor_hint()

    def _show_chord_change_error(self, message_key: str) -> None:
        if hasattr(self, "editor_hint"):
            self._chord_feedback_key = message_key
            self._update_editor_hint()
        else:
            messagebox.showerror(
                self.i18n.translate("chord.change.error.title"),
                self.i18n.translate(message_key),
                parent=self.root,
            )
        self.chord_entry.focus_set()
        self.chord_entry.selection_range(0, tk.END)

    def _write_detail(self, text: str, *, append: bool = False) -> None:
        self.detail_text.configure(state=tk.NORMAL)
        try:
            if not append:
                self.detail_text.delete("1.0", tk.END)
            self.detail_text.insert(tk.END, text)
        finally:
            self.detail_text.configure(state=tk.DISABLED)
        if not append:
            self.detail_text.yview_moveto(0)

    def _display_chord_details(self, chord_name: str, *, index: int | None = None) -> None:
        """Update the inspector, keeping optional keyboard details independent."""
        translate = self.i18n.translate
        try:
            if getattr(self, "workspace_host", None) is not None:
                convention = self.controller.session.convention
                notes = self.editor_preview_keys.set_chord(chord_name, convention)
                summary = f"{chord_name}  ·  {notes}"
                _, _, bass = chord_name.partition("/")
                if bass:
                    summary += "  ·  " + translate("editor.preview_bass", note=bass)
                self.editor_preview_title.configure(text=summary)
            degree = self.controller.harmonic_degree_at(index) if index is not None else None
            details = format_chord_analysis(
                chord_name, self.controller.session.convention, translate, degree=degree,
            )
        except Exception as exc:
            self._write_detail(translate("chord.hint", chord=chord_name, error=exc))
            return

        try:
            keyboard = format_beginner_voicings(self.controller.get_beginner_voicings(), translate)
            if keyboard:
                details += "\n\n" + keyboard
        except Exception:
            logger.exception("Could not render optional beginner voicing details")
        if index is not None:
            try:
                from src.steps.keyboard.voicing_inspector import inspect_voicing
                from src.steps.keyboard.voice_motion import compare_voicings

                inspection = inspect_voicing(
                    self.controller.session,
                    index=index,
                    voicing_type="CLOSE",
                )
                details += "\n\n" + translate(
                    "studio.inspector.summary",
                    symbol=inspection.symbol,
                    quality=inspection.quality,
                    root=inspection.root,
                    bass=inspection.bass,
                    inversion=translate(f"keyboard.inversion.{inspection.inversion}") if inspection.inversion in {
                        "ROOT_POSITION", "FIRST_INVERSION", "SECOND_INVERSION", "THIRD_INVERSION",
                    } else translate("keyboard.inversion.slash"),
                    count=inspection.voice_count,
                    low=inspection.register_low,
                    high=inspection.register_high,
                    midi=", ".join(map(str, inspection.midi_notes)),
                    voicing=translate("keyboard.voicing.CLOSE"),
                )
                if index + 1 < len(self.controller.session.chords):
                    _, voicings = self.controller.session.analyze_progression_with_voicings()
                    comparison = compare_voicings(
                        voicings[index].midi_notes,
                        voicings[index + 1].midi_notes,
                    )
                    held = ", ".join(map(str, comparison.held_pitches)) or "–"
                    movement = ", ".join(
                        f"{motion.semitones:+d}" if motion.semitones else "0"
                        for motion in comparison.motions
                    ) or "–"
                    details += "\n\n" + translate(
                        "studio.transition.summary",
                        held=held,
                        movement=movement,
                        paired=self.i18n.translate("studio.transition.paired") if comparison.paired
                        else self.i18n.translate("studio.transition.unpaired"),
                    )
            except Exception as exc:
                logger.exception("Could not render voicing inspector details")
                details += "\n\n" + translate("studio.inspector.unavailable", error=exc)
        self._write_detail(details)

    def _display_empty_info(self) -> None:
        if hasattr(self, "editor_preview_keys"):
            self.editor_preview_keys.set_chord(None, self.controller.session.convention)
            self.editor_preview_title.configure(text="")
        self._write_detail(self.i18n.translate("progression.empty"))

    def _on_add_chord(self) -> None:
        txt = self.chord_entry.get().strip()
        if not txt:
            self._show_chord_change_error("chord.input.required")
            return
        try:
            self.controller.add_chord(txt)
        except (MusicTheoryError, ValueError) as exc:
            logger.info("Invalid chord entry: %s", exc)
            self._show_chord_change_error("chord.invalid")
            return
        self._refresh_all(selected_index=len(self.controller.session.chords) - 1)
        self.chord_entry.focus_set()
        self.chord_entry.selection_range(0, tk.END)

    def _on_update_chord(self) -> None:
        index = self._selected_chord_index()
        if index is None:
            messagebox.showerror(
                self.i18n.translate("chord.change.error.title"),
                self.i18n.translate("chord.selection.required"),
                parent=self.root,
            )
            return
        try:
            self.controller.set_chord(index, self.chord_entry.get().strip())
        except (MusicTheoryError, ValueError) as exc:
            logger.info("Invalid chord update: %s", exc)
            self._show_chord_change_error("chord.invalid")
            return
        self._refresh_all(selected_index=index)

    def _on_remove_chord(self) -> None:
        index = self._selected_chord_index()
        if index is None:
            messagebox.showerror(
                self.i18n.translate("chord.change.error.title"),
                self.i18n.translate("chord.selection.required"),
                parent=self.root,
            )
            return
        try:
            self.controller.remove_chord(index)
        except ValueError:
            messagebox.showerror(
                self.i18n.translate("chord.change.error.title"),
                self.i18n.translate("chord.remove.minimum"),
                parent=self.root,
            )
            return
        self._refresh_all(selected_index=min(index, len(self.controller.session.chords) - 1))

    def _chord_event_edit_shortcut(self, action: Literal["duplicate", "split", "section"]) -> str:
        self._on_chord_event_edit(action)
        return "break"

    def _on_chord_event_edit(self, action: Literal["duplicate", "split", "section"]) -> None:
        index = self._selected_chord_index()
        if index is None:
            return
        if action == "section":
            self._open_section_dialog(index)
            return
        if action == "split":
            if self.controller.session.get_chord_event_timing(index)[1] < 2:
                return
            new_index = self.controller.split_chord_event(index)
        else:
            new_index = self.controller.duplicate_chord_event(index)
        self._refresh_all(selected_index=new_index)
        self.chord_listbox.focus_set()

    def _move_chord_shortcut(self, direction: Literal[-1, 1]) -> str:
        self._on_move_chord(direction)
        return "break"

    def _on_move_chord(self, direction: Literal[-1, 1]) -> None:
        index = self._selected_chord_index()
        if index is None or not 0 <= index + direction < len(self.controller.session.chords):
            return
        self.controller.move_chord(index, direction)
        self._refresh_all(selected_index=index + direction)

    def _on_undo(self) -> None:
        if self.controller.session.can_undo:
            self.controller.undo()
            self._load_context_controls()
            self._refresh_all(preserve_selection=True)

    def _on_redo(self) -> None:
        if self.controller.session.can_redo:
            self.controller.redo()
            self._load_context_controls()
            self._refresh_all(preserve_selection=True)

    def _on_transpose(self, semitones: int) -> None:
        try:
            self.controller.transpose(semitones)
        except MusicTheoryError:
            messagebox.showerror(
                self.i18n.translate("transpose.error.title"),
                self.i18n.translate("transpose.error.message"),
                parent=self.root,
            )
            return
        self._load_context_controls()
        self._refresh_all(preserve_selection=True)

    def _on_chord_selected(self, event) -> None:
        sel = self.chord_listbox.curselection()
        if sel:
            state = self.controller.get_state_summary()
            idx = sel[0]
            if idx < len(state["chords"]):
                self._update_chord_controls(idx, len(state["chords"]))
                self._load_event_timing_controls(idx)
                self.next_chord_panel.clear()
                self._display_chord_details(state["chords"][idx], index=idx)
                host = getattr(self, "workspace_host", None)
                if host is not None:
                    guide = host.view("guided")
                    if guide is not None:
                        guide.sync_event_selection(idx, inspect=True)
                    if host.current == "workspace":
                        self.next_chord_panel.refresh_for_selection()
                self._refresh_timeline_roll()
                if host is None or host.current == "workspace":
                    self._sync_keyboard()

    def _on_explore_next(self) -> None:
        self.next_chord_panel.explore()

    def _on_recommendation_applied(self, index: int, recommendation: ChordRecommendation) -> None:
        self._refresh_all(selected_index=index)
        self._write_detail(
            f"\n\n{self.i18n.translate('next_chord.applied', chord=recommendation.candidate_symbol)}",
            append=True,
        )
        self.chord_listbox.focus_set()

    def _on_export_midi(self) -> MidiExportOptionsDialog | None:
        if not self.controller.session.chords:
            messagebox.showinfo(
                self.i18n.translate("midi.options.title"),
                self.i18n.translate("midi.export.empty"),
                parent=self.root,
            )
            return None
        return MidiExportOptionsDialog(
            parent=self.root,
            i18n=self.i18n,
            theme=self.theme,
            on_export=partial(self._export_midi_with_options, expected_revision=self.controller.revision),
            voicing_failures=self.controller.midi_voicing_failures(),
            preview=self.controller.midi_export_preview,
        )

    def _midi_export_initial_directory(self) -> dict[str, str]:
        project_directory = self._project_path.parent if self._project_path else None
        for directory in (self._last_midi_export_directory, project_directory):
            if directory is None:
                continue
            try:
                if directory.is_dir():
                    return {"initialdir": str(directory)}
            except OSError:
                continue
        return {}

    def _check_midi_export_revision(self, revision: int) -> bool:
        if revision == self.controller.revision:
            return True
        t = self.i18n.translate
        messagebox.showerror(t("midi.export.error.title"), t("midi.export.error.stale"),
                             parent=self._dialog_parent())
        return False

    def _export_midi_with_options(
        self, options: MidiExportOptions, *, expected_revision: int | None = None,
    ) -> bool:
        revision = self.controller.revision if expected_revision is None else expected_revision
        if not self._check_midi_export_revision(revision):
            return False
        blocked_chord = self.controller.midi_voicing_failures().get(options.voicing_type)
        if blocked_chord is not None:
            messagebox.showerror(
                self.i18n.translate("midi.export.error.title"),
                self.i18n.translate(
                    "midi.options.voicing.unavailable", mode=options.voicing_type, chord=blocked_chord,
                ),
                parent=self._dialog_parent(),
            )
            return False
        translate = self.i18n.translate
        parent = self._dialog_parent()
        try:
            selected = filedialog.asksaveasfilename(
                parent=parent,
                title=translate("midi.save.title"),
                defaultextension=".mid",
                filetypes=((translate("midi.filetype"), "*.mid *.midi"),),
                initialfile=_portable_filename(self.controller.session.state.title, ".mid"),
                **self._midi_export_initial_directory(),
            )
        except tk.TclError:
            logger.exception("Could not open the MIDI save dialog")
            messagebox.showerror(
                translate("midi.export.error.title"),
                translate("midi.export.error.dialog"),
                parent=parent,
            )
            return False
        if not selected or not self._check_midi_export_revision(revision):
            return False
        try:
            output_path = self.controller.export_midi(
                selected,
                voicing_type=options.voicing_type,
                note_duration_mode=options.note_duration_mode,
                smf_format=options.smf_format,
            )
        except OSError as exc:
            logger.warning("Could not write MIDI export", exc_info=True)
            messagebox.showerror(
                translate("midi.export.error.title"),
                format_midi_file_error(exc, selected, self.i18n),
                parent=parent,
            )
            return False
        except (ValueError, MusicTheoryError):
            logger.warning("Could not prepare MIDI export", exc_info=True)
            messagebox.showerror(
                translate("midi.export.error.title"),
                translate("midi.export.error.data"),
                parent=parent,
            )
            return False
        destination = output_path.absolute()
        self._last_midi_export_directory = destination.parent
        message = translate("midi.export.success", path=destination)
        self._write_detail("\n\n" + message, append=True)
        self.detail_text.see(tk.END)
        if not self.detail_text.winfo_viewable():
            messagebox.showinfo(translate("midi.options.title"), message, parent=parent)
        return True
