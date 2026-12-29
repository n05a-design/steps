"""STEPS settings surface: the shared Glide `SettingsView` over the STEPS preferences.

There is exactly one settings surface. `SettingsPanel` wraps
`glide_bento.settings_view.SettingsView` and wires it to the one preference
store of STEPS (`app.settings`):

- the registry comes from `app.settings.build_registry` (one definition of keys,
  defaults, categories and texts, German and English);
- edits live in a `SettingsDraft`; nothing is applied or stored before "Save";
- "Save" hands the values to the window (`window.save_settings_values`), which
  stores them atomically first and applies them afterwards, so a failed write
  keeps every edit open and reports no success;
- the appearance preview only reads the draft and never touches the running
  theme, so preview and saved state cannot disagree.

The panel is shown as the `settings` workspace (sidebar hidden, the view brings
its own category navigation) and, for embedders without a workspace host, in a
modal dialog.
"""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Callable, Mapping

from glide_bento.settings_view import SettingsView
from glide_shell.settings_registry import SettingsDraft

from app.settings import EDITABLE_KEYS, INTERNAL_KEYS, build_registry
from app.ui import layout_policy
from app.ui.custom_widgets import RoundedButton, RoundedSurfaceCard
from app.ui.ecosystem import bento_context, steps_product_pages
from app.ui.theme import FONT_SCALE_MAP, RADIUS_MAP, ThemeColors, ThemeManager, with_accent, with_background


def preview_style(theme: ThemeManager, values: Mapping[str, object], widget: tk.Misc) -> tuple[ThemeColors, int, float]:
    """Colours, corner radius and text scale the draft `values` would produce."""
    selected = str(values["theme_preference"])
    if selected == "system":
        resolved = theme.resolve_system_mode(widget)
    else:
        resolved = theme.normalize_theme_name(selected)
    themes = theme._raw["themes"]
    base = ThemeColors(**themes.get(resolved, themes["dark"]))
    colors = with_background(with_accent(base, str(values["accent_color"])), str(values["background_color"]))
    return colors, RADIUS_MAP.get(str(values["corner_radius"]), 12), FONT_SCALE_MAP.get(str(values["font_scale"]), 1.0)


class AppearancePreview(tk.Frame):
    """Small sample card drawn from the draft; the running theme stays untouched."""

    def __init__(self, master: tk.Misc, theme: ThemeManager, i18n, draft: SettingsDraft) -> None:
        self.theme, self.i18n, self.draft = theme, i18n, draft
        c, sp = theme.colors, theme.spacing
        super().__init__(master, bg=master.cget("bg"))
        t = i18n.translate
        self.caption = tk.Label(self, text=t("appearance.dialog.preview_title"), anchor="w",
                                font=theme.font_spec(theme.typography.size_xs, "bold"),
                                bg=master.cget("bg"), fg=c.text_secondary)
        self.caption.pack(fill=tk.X, pady=(0, sp.xs))
        self.frame = tk.Frame(self, bg=c.bg_window, padx=sp.sm, pady=sp.sm)
        self.frame.pack(fill=tk.X)
        self.card = RoundedSurfaceCard(self.frame, bg_color=c.bg_window, fill_color=c.bg_surface,
                                       outline_color=c.border, radius=theme.corner_radius, padding=sp.md,
                                       auto_height=True)
        self.card.pack(fill=tk.X)
        self.title = tk.Label(self.card.inner, text=t("appearance.dialog.preview_progression"), anchor="w",
                              bg=c.bg_surface, fg=c.text_primary,
                              font=theme.font_spec(theme.typography.size_md, "bold"))
        self.title.pack(fill=tk.X, pady=(0, sp.xs))
        self.sub = tk.Label(self.card.inner, text=t("appearance.dialog.preview_analysis"), anchor="w",
                            bg=c.bg_surface, fg=c.text_secondary, font=theme.font_spec(theme.typography.size_xs))
        self.sub.pack(fill=tk.X, pady=(0, sp.sm))
        self.button = RoundedButton(
            self.card.inner, text=layout_policy.clip_button_text(t("appearance.dialog.preview_button")),
            bg_color=c.bg_surface, base_bg=c.harmonic_tonic, base_fg=c.text_inverted, hover_bg=c.border_focus,
            hover_fg=c.text_inverted, active_bg=c.harmonic_tonic, active_fg=c.text_inverted,
            border_color=c.border, radius=theme.corner_radius, height=30, width=150)
        self.button.pack(anchor="w")
        self._stop = draft.subscribe(self._draft_changed)
        self.bind("<Destroy>", self._on_destroy, add="+")
        self.update_preview()

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self and self._stop is not None:
            self._stop()
            self._stop = None

    def _draft_changed(self, _key: str) -> None:
        if self.winfo_exists():
            self.update_preview()

    def update_preview(self) -> None:
        colors, radius, scale = preview_style(self.theme, self.draft.values(), self)
        typography = self.theme.typography
        self.frame.configure(bg=colors.bg_window)
        self.card.set_theme(bg_color=colors.bg_window, fill_color=colors.bg_surface,
                            outline_color=colors.border, radius=radius)
        self.title.configure(bg=colors.bg_surface, fg=colors.text_primary,
                             font=(typography.font_family_sans, max(6, round(typography.size_md * scale)), "bold"))
        self.sub.configure(bg=colors.bg_surface, fg=colors.text_secondary,
                           font=(typography.font_family_sans, max(6, round(typography.size_xs * scale))))
        self.button.set_theme(bg_color=colors.bg_surface, base_bg=colors.harmonic_tonic, base_fg=colors.text_inverted,
                              hover_bg=colors.border_focus, hover_fg=colors.text_inverted,
                              active_bg=colors.harmonic_tonic, active_fg=colors.text_inverted,
                              border_color=colors.border, radius=max(0, radius - 2))


def _choice_names(setting, language: str) -> dict[str, str]:
    names = setting.choice_labels or {}
    return dict(names.get(language.split("-")[0]) or names.get("en") or {})


def labeled_choice(parent: tk.Misc, setting, draft: SettingsDraft, view: SettingsView) -> tk.OptionMenu:
    """Drop-down that shows the choice names, never the raw ids (the view's own list shows ids)."""
    names = _choice_names(setting, view.language)
    shown = {choice: names.get(choice, str(choice)) for choice in setting.choices}
    by_label = {label: choice for choice, label in shown.items()}
    var = tk.StringVar(master=parent, value=shown[draft.value(setting.key)])
    menu = tk.OptionMenu(parent, var, *shown.values(),
                         command=lambda label: draft.set(setting.key, by_label[label]))
    resolve = view.context.resolve_color
    menu.configure(bg=resolve("input", parent.cget("bg")), fg=resolve("text_primary"), relief="flat",
                   activebackground=resolve("hover", parent.cget("bg")), activeforeground=resolve("text_primary"),
                   highlightthickness=1, highlightbackground=resolve("line"), highlightcolor=resolve("focus"),
                   takefocus=True, anchor="w", width=max(len(label) for label in shown.values()) + 2)
    menu["menu"].configure(bg=resolve("input", parent.cget("bg")), fg=resolve("text_primary"))
    menu.variable = var
    return menu


class SettingsPanel(tk.Frame):
    """The settings view of STEPS, bound to the window's saved preferences."""

    def __init__(self, master: tk.Misc, window, *, initial: str | None = None,
                 on_close: Callable[[], None] | None = None) -> None:
        self.window = window
        self.on_close_requested = on_close
        self.theme: ThemeManager = window.theme
        self.i18n = window.i18n
        super().__init__(master, bg=self.theme.colors.bg_window)
        catalogs = self.i18n.catalogs
        self.registry = build_registry(lambda key: {code: catalogs[code][key] for code in ("de", "en")})
        saved = {key: window.user_settings.get(key) for key in (*EDITABLE_KEYS, *INTERNAL_KEYS)}
        self.draft = SettingsDraft(self.registry, saved)
        renderers = {"theme_preference": self._theme_renderer}
        renderers.update({s.key: labeled_choice for s in map(self.registry.get, self.registry.keys())
                          if s.kind == "choice" and len(s.choices) > 4 and s.key not in renderers})
        self.view = SettingsView(
            self, bento_context(self.theme, self), self.registry, self.draft, language=self.i18n.language,
            pages=steps_product_pages(window), renderers=renderers, on_save=window.save_settings_values,
            on_close=self.request_close, initial=initial)
        self.view.pack(fill=tk.BOTH, expand=True)
        self._retheme_job: str | None = None
        self._focus_job: str | None = None
        self._focus_target = None
        self._applied_language = None
        self._rebuilding = False
        self.bind("<Destroy>", self._cancel_retheme, add="+")

    def _cancel_retheme(self, event=None) -> None:
        if event is not None and event.widget is not self:
            return
        for job in (self._retheme_job, self._focus_job):
            if job is not None:
                self.after_cancel(job)
        self._retheme_job = self._focus_job = None
        self._focus_target = self._applied_language = None

    # -- renderers -------------------------------------------------------
    def _theme_renderer(self, parent: tk.Misc, setting, draft: SettingsDraft, view: SettingsView) -> tk.Frame:
        frame = tk.Frame(parent, bg=parent.cget("bg"))
        labeled_choice(frame, setting, draft, view).pack(anchor="w")
        AppearancePreview(frame, self.theme, self.i18n, draft).pack(fill=tk.X, pady=(self.theme.spacing.sm, 0))
        return frame

    # -- state -----------------------------------------------------------
    @property
    def dirty(self) -> bool:
        return self.draft.is_dirty()

    def select(self, category: str | None) -> None:
        if category:
            self.view.select(category)

    def confirm_leave(self) -> bool:
        """Ask once about unsaved edits before the settings are left; False keeps them open.

        Yes saves (a failed save keeps the settings open), No discards, Cancel stays.
        """
        if not self.dirty:
            return True
        answer = messagebox.askyesnocancel(
            self.i18n.translate("settings.unsaved.title"), self.i18n.translate("settings.unsaved.message"),
            parent=self.winfo_toplevel())
        if answer is None:
            return False
        if answer:
            ok, _problems = self.view.save()
            if not ok:
                return False
        else:
            self.draft.revert()
        return True

    def request_close(self) -> bool:
        """Close the panel; unsaved edits are saved, discarded or kept open after asking."""
        if not self.confirm_leave():
            return False
        if callable(self.on_close_requested):
            self.on_close_requested()
        return True

    # -- host hooks (Workspace view protocol) ----------------------------
    def set_theme(self, _roles: Mapping[str, str] | None = None) -> None:
        """Rebuild with the new theme after the current event finished."""
        if self._retheme_job is None:
            self._retheme_job = self.after_idle(self._retheme)

    def _retheme(self) -> None:
        self._retheme_job = None
        if self.winfo_exists():
            self.configure(bg=self.theme.colors.bg_window)
            self._rebuild_view(lambda: self.view.update_theme(bento_context(self.theme, self)))

    def set_language(self) -> None:
        """Apply translations synchronously, including when a theme change is queued."""
        if not self.winfo_exists():
            return
        language = self.i18n.language
        if self._applied_language == language:
            return
        self._applied_language = language
        if not self._rebuilding:
            self._rebuild_view(lambda: self.view.set_language(language))

    def _owner(self):
        try:
            return self.focus_get()
        except (KeyError, tk.TclError):
            return None

    def _rebuild_view(self, rebuild: Callable[[], None]) -> None:
        # Keep focus on a stable parent while Bento replaces its children.
        view = self.view
        owner = self._owner()
        if owner is not self:
            names = ("search_entry", "save_button", "discard_button", "defaults_button", "close_button")
            name = next((key for key in names if owner is getattr(view, key)), None)
            category = next((key for key, item in view.nav_items.items() if owner is item), None)
            self._focus_target = (name, category) if name or category else None
            if self._focus_target:
                self.focus_set()
        self._rebuilding = True
        try:
            rebuild()
            if self.winfo_exists() and self._applied_language is not None:
                if view.language != self._applied_language:
                    view.set_language(self._applied_language)
        finally:
            self._rebuilding = False
            if self.winfo_exists() and self._focus_job is None:
                self._focus_job = self.after_idle(self._restore_focus)

    def _restore_focus(self) -> None:
        self._focus_job = None
        if self._retheme_job is not None:
            return  # The queued rebuild schedules the final restoration.
        target = self._focus_target
        self._focus_target = self._applied_language = None
        if target and self._owner() is self:
            name, category = target
            widget = getattr(self.view, name) if name else self.view.nav_items.get(category)
            if widget is not None and widget.winfo_exists():
                widget.focus_set()

    def on_close(self) -> None:
        """Workspace teardown: pending edits are dropped, nothing was applied or stored."""
        self._cancel_retheme()
        self.draft.revert()
