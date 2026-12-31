"""STEPS views composed with the portable Glide Shell and Bento contracts."""
from __future__ import annotations

import tkinter as tk
import webbrowser
from collections.abc import Callable
from dataclasses import replace

from glide_bento import (
    BentoActions, BentoCard, BentoCardSpec, BentoContext, BentoDivider,
    BentoEmptyState, BentoGrid, BentoMetric,
)
from glide_bento.charts import BentoTable
from glide_bento.data import series
from glide_bento.license_view import LicenseView
from glide_bento.marketing import DEFAULT_LOGO_SIZE, CatalogLogoProvider, PortfolioView, ProductAboutView, default_texts
from glide_bento.settings_view import product_pages
from glide_bento.showcase import bento_entries
from glide_shell import action_picker
from glide_shell.controls import SearchField, ShellButton
from glide_shell.licensing import Entitlements
from glide_shell.custom_controls import ThemedAutoScrollbar
from glide_shell.showcase import ShowcaseEnv, ShowcaseRegistry, shell_entries
from glide_shell import software_catalog
from glide_shell.software_catalog import AppInfo, system_info
from glide_shell.window_lifetime import scope_for

from app.ui.dialog_support import ModalDialog
from app.ui.keyboard_dock import voicing_note_labels
from app.ui.piano_roll import PianoRoll, TickViewport
from app.ui.theme import ecosystem_catalog, place_dialog, theme_roles
from src.steps import __version__


def bento_context(theme, parent: tk.Misc) -> BentoContext:
    def make_button(master, text, callback, role):
        variant = "primary" if role in {"accent", "primary"} else "secondary"
        return ShellButton(
            master, text, callback, theme_roles(theme), variant=variant,
            font=theme.font_spec(theme.typography.size_sm),
        )

    return BentoContext.for_host(
        theme_provider=lambda: theme_roles(theme),
        token_provider=lambda: {"card_radius": theme.corner_radius},
        font_provider=lambda size, weight: theme.font_spec(size, weight),
        after_scope=scope_for(parent),
        button_factory=make_button,
    )


class BentoViewport(tk.Frame):
    """Viewport for a Bento grid whose content may outgrow the window."""

    def __init__(self, master, context: BentoContext, *, gutter: bool = True):
        self.context = context
        self.gutter = bool(gutter)
        bg = context.resolve_color("canvas_bg")
        super().__init__(master, bg=bg)
        self.canvas = tk.Canvas(
            self, bg=bg, borderwidth=0, highlightthickness=2,
            highlightbackground=bg, highlightcolor=context.resolve_color("focus"),
            takefocus=True, yscrollincrement=1,
        )
        self.scrollbar = ThemedAutoScrollbar(
            self, bg_color=bg, track_color=bg,
            thumb_color=context.resolve_color("card_border"),
            active_thumb_color=context.resolve_color("accent"), orient="vertical",
        )
        self.scrollbar.set_command(self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self._apply_scrollbar_placement()
        self.content = tk.Frame(self.canvas, bg=bg)
        region = self.canvas.create_window((0, 0), window=self.content, anchor=tk.NW)
        def fit_content(event):
            inset = self.canvas_inset
            self.canvas.itemconfigure(region, width=max(1, event.width - 2 * inset))

        self.canvas.bind("<Configure>", fit_content)
        self.content.bind("<Configure>", lambda _event: self.canvas.configure(scrollregion=self.canvas.bbox(region)))
        self._wheel_tag = f"StepsViewportWheel:{self}"
        self.bind_class(self._wheel_tag, "<MouseWheel>", self._on_wheel)
        self.bind_class(self._wheel_tag, "<FocusIn>", self._reveal_focus)
        self._has_precise_scroll = bool(self.tk.call("info", "commands", "tk::PreciseScrollDeltas"))
        if self._has_precise_scroll:
            self.bind_class(self._wheel_tag, "<TouchpadScroll>", self._on_precise_scroll)
        for sequence, direction in (("<Button-4>", -1), ("<Button-5>", 1)):
            self.bind_class(self._wheel_tag, sequence, lambda event, delta=direction: self._on_button_wheel(event, delta))
        self.bind("<Destroy>", self._unbind_scrolling, add="+")
        for key, direction in (("Prior", -1), ("Next", 1)):
            self.canvas.bind(f"<{key}>", lambda _event, delta=direction: self._scroll(delta, "pages"))
        self.canvas.bind("<Home>", lambda _event: (self.canvas.yview_moveto(0.0), "break")[1])
        self.canvas.bind("<End>", lambda _event: (self.canvas.yview_moveto(1.0), "break")[1])

    @property
    def canvas_inset(self) -> int:
        return (
            self.canvas.winfo_pixels(str(self.canvas.cget("highlightthickness")))
            + self.canvas.winfo_pixels(str(self.canvas.cget("borderwidth")))
        )

    @property
    def edge_margin(self) -> int:
        """Margin inside `content` so visible cards sit exactly `grid_margin` from the viewport edge."""
        return max(0, self.context.tokens.grid_margin - self.canvas_inset)

    def _compute_gutter_placement(self) -> tuple[bool, int, int]:
        """Return ``(use_overlay, bar_width, inset)`` for the trailing scrollbar lane.

        Kept compatible with ``glide_shell 0.24.1`` while preserving the
        ``highlightthickness=2`` canvas focus ring. Once Shell ``>= 0.25.0`` /
        ``0.27.0`` with ``margin_scrollbar_geometry()`` and
        ``ThemedAutoScrollbar.place_in_margin(..., inset=...)`` is adopted,
        ``_apply_scrollbar_placement()`` can delegate directly to the central
        contract without double-counting ``canvas_inset``.
        """
        inset = self.canvas_inset
        lane = max(0, self.context.tokens.grid_margin - inset)
        bar_width = min(self.context.tokens.gap_default, lane)
        use_overlay = self.gutter and bar_width >= self.context.tokens.gap_compact
        return use_overlay, bar_width, inset

    def _apply_scrollbar_placement(self) -> None:
        """Place the viewport scrollbar in the trailing gutter or fall back to packing."""
        use_overlay, bar_width, inset = self._compute_gutter_placement()
        if use_overlay:
            self.scrollbar.configure(width=bar_width)
            self.scrollbar.bar_width = bar_width
            self.scrollbar.radius = bar_width // 2
            self.scrollbar.place(
                relx=1.0, x=-inset, y=inset, anchor=tk.NE,
                width=bar_width, relheight=1.0, height=-2 * inset,
            )
            # Canvas overrides `lift()` with `tag_raise()`.
            self.tk.call("raise", str(self.scrollbar))
        else:
            self.gutter = False
            self.scrollbar.pack(side=tk.RIGHT, fill=tk.Y, before=self.canvas)

    def _scroll(self, delta, unit="units"):
        self.canvas.yview_scroll(delta, unit)
        return "break"

    def _reveal_focus(self, event):
        widget = event.widget
        if widget is not self.focus_get() or not widget.winfo_ismapped():
            return
        inset = self.canvas.winfo_pixels(self.canvas.cget("highlightthickness"))
        viewport_bottom = self.canvas.winfo_height() - inset
        top = widget.winfo_rooty() - self.canvas.winfo_rooty()
        height = widget.winfo_height()
        bottom = top + height
        if height > viewport_bottom - inset and bottom > inset and top < viewport_bottom:
            return  # A tall focused control is already partly visible.
        if top < inset or top >= viewport_bottom:
            self.canvas.yview_scroll(top - inset, "units")
        elif bottom > viewport_bottom:
            self.canvas.yview_scroll(bottom - viewport_bottom, "units")

    @staticmethod
    def _inner_scroll_owns(event, direction):
        """True while a scrollable Text/Listbox under the pointer can still move in `direction`.

        `direction` is -1 for up and +1 for down. At its own edge the inner widget
        hands the gesture to the viewport, so one notch never moves both.
        """
        widget = event.widget
        if not isinstance(widget, (tk.Text, tk.Listbox)):
            return False
        first, last = widget.yview()
        return first > 0.0 if direction < 0 else last < 1.0

    def _on_button_wheel(self, event, direction):
        if self._inner_scroll_owns(event, direction):
            return None
        return self._scroll(direction * 48)

    def _on_wheel(self, event):
        if not event.delta:
            return None
        if self._inner_scroll_owns(event, -1 if event.delta > 0 else 1):
            return None
        if self.tk.call("tk", "windowingsystem") == "aqua":
            # Aqua reports small, frequent wheel deltas for precision devices.
            delta = event.delta if abs(event.delta) < 120 else event.delta / 120 * 12
            distance = round(delta * 4)
        else:
            distance = round(event.delta * 48 / 120)
        return self._scroll(-distance)

    def _on_precise_scroll(self, event):
        _horizontal, vertical = self.tk.splitlist(self.tk.call("tk::PreciseScrollDeltas", event.delta))
        if vertical:
            if self._inner_scroll_owns(event, -1 if int(vertical) > 0 else 1):
                return None
            return self._scroll(-int(vertical) * 3)
        return None

    def bind_scrolling(self):
        def bind_children(widget):
            tags = widget.bindtags()
            if self._wheel_tag not in tags:
                # Before the class tag, so a scrollable Text/Listbox decides first (`_inner_scroll_owns`).
                widget.bindtags((tags[0], self._wheel_tag, *tags[1:]))
            for child in widget.winfo_children():
                bind_children(child)

        bind_children(self)

    def _unbind_scrolling(self, event):
        if event.widget is self:
            for sequence in ("<MouseWheel>", "<Button-4>", "<Button-5>", "<FocusIn>"):
                self.unbind_class(self._wheel_tag, sequence)
            if self._has_precise_scroll:
                self.unbind_class(self._wheel_tag, "<TouchpadScroll>")

    def set_theme(self, _roles):
        self.context.refresh_from_host()
        bg = self.context.resolve_color("canvas_bg")
        for widget in (self, self.canvas, self.content):
            widget.configure(bg=bg)
        self.canvas.configure(
            highlightbackground=bg,
            highlightcolor=self.context.resolve_color("focus"),
        )
        self.scrollbar.set_theme(
            bg_color=bg, track_color=bg, thumb_color=self.context.resolve_color("card_border"),
            active_thumb_color=self.context.resolve_color("accent"),
        )


class StartPage(BentoViewport):
    def __init__(self, master, window, open_workspace: Callable[[], None]):
        self.window = window
        self.open_workspace = open_workspace
        super().__init__(master, bento_context(window.theme, master))
        self.grid_view = BentoGrid(self.content, context=self.context)
        tokens = self.context.tokens
        margin = self.edge_margin
        self.grid_view.pack(fill=tk.BOTH, expand=True, padx=margin,
                            pady=(margin, max(0, margin - tokens.gap_default)))
        self._displayed = None
        self.window.controller.add_listener(self._refresh_if_visible)
        self.bind("<Destroy>", self._unsubscribe, add="+")

    def _unsubscribe(self, event):
        if event.widget is self:
            self.window.controller.remove_listener(self._refresh_if_visible)

    def _refresh_if_visible(self):
        if self.winfo_ismapped():
            self.on_show()

    def on_show(self):
        title = self.window.controller.session.state.title
        chords = tuple(self.window.controller.session.chords)
        key = (
            self.window.i18n.language,
            title,
            chords,
            tuple(self.window.controller.session.state.chord_event_timings),
            self.window.controller.revision,
        )
        if key == self._displayed:
            return
        self._displayed = key
        t = self.window.i18n.translate
        self.grid_view.clear()
        main = self._card("progression", "home.progression", subtitle=title if chords else None, span="full", weight=4)
        if chords:
            BentoMetric(main.body, self.context, value=len(chords), label=t("home.chord_count")).pack(anchor=tk.W)
            BentoDivider(main.body, self.context).pack(fill=tk.X)
            roll = PianoRoll(main.body, self.window.theme.colors,
                             self.window.theme.font_spec(self.window.theme.typography.size_sm))
            roll.configure(height=150)
            roll.pack(fill=tk.X, pady=(self.context.tokens.gap_default, self.context.tokens.header_icon_gap))
            try:
                _analyses, voicings = self.window.controller.session.analyze_progression_with_voicings()
                midi_notes = [tuple(voicing.midi_notes) for voicing in voicings]
                timings = tuple(self.window.controller.session.state.chord_event_timings)
                all_notes = [note for chord_notes in midi_notes for note in chord_notes]
                pitch_low = min(all_notes) if all_notes else 48
                pitch_high = max(all_notes) if all_notes else 72
                if pitch_low == pitch_high:
                    pitch_low, pitch_high = pitch_low - 4, pitch_high + 4
                project_end = max((start + duration for start, duration in timings), default=1920)
                def draw_preview(_event=None):
                    roll.draw(
                        timings,
                        midi_notes,
                        (pitch_low, pitch_high),
                        TickViewport(0, max(project_end, 1)),
                        0,
                        bpm=self.window.controller.session.bpm,
                        ppq=self.window.controller.session.state.ppq,
                        convention=self.window.controller.session.convention,
                        time_signature=self.window.controller.session.time_signature,
                        tempo_map=self.window.controller.session.tempo_map,
                        note_labels=voicing_note_labels(
                            self.window.controller.session.chords,
                            midi_notes,
                            self.window.controller.session.convention,
                        ),
                    )
                roll.bind("<Configure>", draw_preview)
                draw_preview()
            except Exception:
                roll.create_text(
                    160, 75, text=t("home.preview_unavailable"),
                    fill=self.context.resolve_color("text_secondary"),
                )
            names = series("progression", title or t("home.progression"),
                           [(str(chord), index) for index, chord in enumerate(chords[:4], start=1)])
            BentoTable(
                main.body, self.context,
                [('position', t('home.position'), 'number'), ('chord', t('home.chord'), 'text')],
                [{"id": p.id, "position": p.value, "chord": p.label} for p in names.points],
            ).pack(fill=tk.X)
        else:
            BentoEmptyState(main.body, self.context, title=t("home.empty")).pack(fill=tk.X)
        self._actions(main, ("guided.resume" if chords else "guided.start", self.open_workspace, "primary"),
                      ("file.open", self._open_project, "secondary"))
        keyboard = self._card("keyboard", "home.keyboard", weight=3)
        self._actions(keyboard, ("keyboard.open", self.window._on_open_keyboard, "secondary"))
        harmony = self._card("harmony", "home.harmony", weight=2)
        self._actions(
            harmony,
            ("harmony.workspace.open", lambda: self.window._show_workspace("harmony"), "secondary"),
            ("harmony.map.open", self.window._on_open_harmonic_map, "secondary"),
            ("voice.lab.open", self.window._on_open_voice_leading_lab, "secondary"),
        )
        library = self._card("library", "home.library", weight=2)
        self._actions(library, ("home.library.browse", self.window._on_browse_reviewed_library, "secondary"))
        tools = self._card("tools", "home.tools", weight=1)
        self._actions(tools, ("settings.appearance", self.window._on_open_appearance_dialog, "secondary"),
                      ("home.about_app", lambda: show_product_page(self.window, "about"), "secondary"),
                      ("home.more_projects", lambda: show_product_page(self.window, "ecosystem"), "secondary"))
        self.canvas.yview_moveto(0)
        self.bind_scrolling()

    def set_theme(self, roles):
        super().set_theme(roles)
        self.grid_view.update_theme(self.context)
        self._displayed = None
        self.on_show()

    def _open_project(self):
        if self.window._on_open_project():
            self.open_workspace()

    def _card(self, identifier, label, *, span=1, weight, variant="standard", subtitle=None):
        spec = BentoCardSpec(
            identifier, title=self.window.i18n.translate(label), subtitle=subtitle, span=span,
            weight=weight, variant=variant,
        )
        card = BentoCard(self.grid_view, context=self.context, spec=spec, auto_height=True)
        self.grid_view.add_card(card)
        return card

    def _actions(self, card, *entries):
        t = self.window.i18n.translate
        BentoActions(
            card.body, self.context, align="fill",
            actions=[(t(label), callback, role) for label, callback, role in entries],
        ).pack(fill=tk.X)


def steps_entitlements(window) -> Entitlements:
    """The one entitlement decision point of STEPS (G3).

    STEPS has no premium feature and no qualified signature verifier, so this
    stays in the free tier: nothing is locked, nothing is checked online and no
    licence file is read. A premium feature would be listed in
    `premium_features` and decided only by this object.
    """
    entitlements = getattr(window, "_entitlements", None)
    if entitlements is None:
        entitlements = Entitlements("steps")
        window._entitlements = entitlements
    return entitlements


def _about_options(window, language: str) -> dict:
    """STEPS content of the shared About page (single source: locale catalogs and ADR-004)."""
    catalogs = window.i18n.catalogs
    t = (catalogs.get(language) or catalogs["en"]).get
    texts = default_texts(language)
    texts["links"].update({"repository": t("about.github"), "website": t("about.website")})
    texts.update({
        "about_prefix": "",
        "license": t("home.license"),
        "component_column": t("home.component"),
        "value_column": t("home.version"),
        "technical_heading": t("home.technical"),
    })
    return {
        "tagline": t("about.tagline"),
        "credits": (t("about.ai_credit"), t("about.design_credit")),
        "extra_links": (
            (t("about.github_org"), "https://github.com/n05a-design"),
            (t("about.website"), "https://shaye.de/"),
            (t("about.instagram"), "https://www.instagram.com/off.shaye/"),
        ),
        "license_text": "MPL-2.0",
        "hero_logo_size": 96,
        "card_logo_size": 80,
        "texts": texts,
    }


_RIGHTS_WRAP_FALLBACK = 360
_RIGHTS_WRAP_MIN = 120


def _wrap_to_available_width(label) -> None:
    """Keep a wrapped label inside its parent: follow the real width, not a fixed pixel value.

    A fixed ``wraplength`` clips the text when the content area is narrower
    (compact window, settings category list beside the page).
    """
    def follow(event):
        inset = 2 * (int(str(label.cget("padx"))) + int(str(label.cget("bd"))) + int(str(label.cget("highlightthickness"))))
        width = max(_RIGHTS_WRAP_MIN, event.width - inset)
        if int(str(label.cget("wraplength"))) != width:
            label.configure(wraplength=width)

    label.bind("<Configure>", follow, add="+")


def _license_page(window, parent, context, language):
    """Shared licence view (free state) plus the separate rights of software and content.

    Three things stay apart: the open-source licence of the code, the rights to
    knowledge and music content (ADR-004) and technical product entitlements.
    """
    catalogs = window.i18n.catalogs
    t = (catalogs.get(language) or catalogs["en"]).get
    page = tk.Frame(parent, bg=context.resolve_color("canvas_bg"), highlightthickness=0, bd=0)
    LicenseView(page, context, steps_entitlements(window), language=language).pack(fill=tk.X)
    card = BentoCard(page, context=context, spec=BentoCardSpec("license-rights", title=t("license.rights.title"), span=2))
    card.pack(fill=tk.X, pady=(context.tokens.gap_default, 0))
    for key, role in (("license.rights.software", "text_primary"), ("license.rights.knowledge", "text_primary"),
                      ("license.rights.thirdparty", "text_primary"), ("license.rights.separate", "text_muted")):
        label = tk.Label(card.body, text=t(key), anchor="w", justify="left", wraplength=_RIGHTS_WRAP_FALLBACK,
                         bg=context.resolve_color("card_bg"), fg=context.resolve_color(role))
        label.pack(fill=tk.X, pady=(0, context.tokens.gap_compact))
        _wrap_to_available_width(label)
    return page


def steps_product_pages(window) -> dict:
    """Informational settings pages: About, More projects (shared catalog) and Licence.

    The pages read host data only; they never touch the settings draft, the
    saved preferences or the musical session.
    """
    catalog = ecosystem_catalog()
    app_info = AppInfo(product_id="steps", name="STEPS", version=__version__, status="development")

    def product_page(parent, context, language, category, options, size):
        provider = CatalogLogoProvider(parent, catalog=catalog, size=size)
        images = {}

        def load_logo(product):
            image = provider(product)
            if image is not None:
                images[str(image)] = image
            return image

        def release_logos():
            # Destroyed page widgets can retain PhotoImage wrappers until Python GC.
            if images:
                parent.tk.call("image", "delete", *images)
            images.clear()
            provider.clear()

        pages = product_pages(catalog, "steps", app_info, on_link=webbrowser.open,
                              **{category: {**options, "logo_provider": load_logo}})
        try:
            page = pages[category](parent, context, language)
        except Exception:
            release_logos()
            raise

        def on_destroy(event):
            if event.widget is page:
                release_logos()

        page.bind("<Destroy>", on_destroy, add="+")
        return page

    def about_page(parent, context, language):
        options = _about_options(window, language)
        return product_page(parent, context, language, "about", options, options["hero_logo_size"])

    def ecosystem_page(parent, context, language):
        options = {"texts": _about_options(window, language)["texts"]}
        return product_page(parent, context, language, "ecosystem", options, DEFAULT_LOGO_SIZE)

    pages = {"about": about_page}
    if catalog.products():
        pages["ecosystem"] = ecosystem_page
    pages["license"] = lambda parent, context, language: _license_page(window, parent, context, language)
    return pages


def show_product_page(window, category: str):
    """Menu and start-page entry to a product page: the settings workspace, never a second surface."""
    return window.open_settings(category)


def show_component_gallery(window):
    """Inspect portable components and example compositions on demand."""
    dialog = ModalDialog(window.root)
    t = window.i18n.translate
    dialog.window.title(t("home.gallery"))
    place_dialog(dialog.window, window.root, 900, 690)
    context = bento_context(window.theme, dialog.window)
    roles = theme_roles(window.theme)
    registry = ShowcaseRegistry((*shell_entries(), *bento_entries()))
    body = tk.Frame(dialog.window, bg=roles["bg"])
    body.pack(fill=tk.BOTH, expand=True, padx=context.tokens.grid_margin, pady=context.tokens.grid_margin)
    buttons = tk.Listbox(body, exportselection=False, bg=roles["card"], fg=roles["text"], width=28)
    viewport = BentoViewport(body, context, gutter=False)
    shown = []

    def filter_components(query):
        shown[:] = registry.search(query)
        buttons.delete(0, tk.END)
        for entry in shown:
            buttons.insert(tk.END, entry.name)

    def preview(_event):
        indexes = buttons.curselection()
        if not indexes:
            return
        for child in viewport.content.winfo_children():
            child.destroy()
        entry = shown[indexes[0]]
        if entry.build is not None:
            env = ShowcaseEnv(roles, context.resolve_font, {"bento_context": context})
            entry.build(viewport.content, env).pack(fill=tk.X)
            viewport.bind_scrolling()
        else:
            tk.Label(
                viewport.content, text=entry.summary, bg=roles["bg"], fg=roles["text"],
                justify=tk.LEFT, wraplength=430,
            ).pack(anchor=tk.W)

    search = SearchField(body, roles, placeholder=t("home.gallery.search"), on_change=filter_components)
    search.pack(fill=tk.X, pady=(0, context.tokens.gap_compact))
    buttons.pack(side=tk.LEFT, fill=tk.Y, padx=(0, context.tokens.gap_default))
    viewport.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    buttons.bind("<<ListboxSelect>>", preview)
    filter_components("")
    dialog._show(search)
    search.focus_entry()
    return dialog


def show_action_picker(window):
    """Search the current menus and invoke the original enabled command."""
    dialog = ModalDialog(window.root)
    t = window.i18n.translate
    title = t("home.action_picker")
    dialog.window.title(title)
    place_dialog(dialog.window, window.root, 575, 460)
    roles = theme_roles(window.theme)
    tokens = bento_context(window.theme, dialog.window).tokens
    content = tk.Frame(dialog.window, bg=roles["bg"])
    content.pack(fill=tk.BOTH, expand=True, padx=tokens.grid_margin, pady=tokens.grid_margin)
    menu_rows = []
    commands = {}

    def visit(menu, path=(), indices=()):
        last = menu.index(tk.END)
        if last is None:
            return
        for index in range(last + 1):
            item_type = menu.type(index)
            if item_type in {"separator", "tearoff"}:
                continue
            label = menu.entrycget(index, "label")
            key = (*indices, index)
            enabled = menu.entrycget(index, "state") != tk.DISABLED
            if item_type == "cascade" and enabled:
                visit(menu.nametowidget(menu.entrycget(index, "menu")), (*path, label), key)
            elif item_type in {"command", "radiobutton", "checkbutton"} and label != title:
                menu_rows.append((key, label, path, enabled, 0, "command"))
                commands[key] = (menu, index)

    visit(window.menu_bar)
    entries = action_picker.entries(menu_rows)
    matches = []
    results = tk.Listbox(
        content, exportselection=False, bg=roles["card"], fg=roles["text"],
        selectbackground=roles["selection"], selectforeground=roles["selection_text"],
    )

    def update(query):
        matches[:] = action_picker.search(entries, query)
        results.delete(0, tk.END)
        for index, item in enumerate(matches):
            results.insert(tk.END, f"{item.location}  ›  {item.label}")
            if not item.enabled:
                results.itemconfigure(index, foreground=roles["muted"])
        first = next((index for index, item in enumerate(matches) if item.enabled), None)
        if first is not None:
            results.selection_set(first)
            results.see(first)

    def invoke(_event=None):
        selection = results.curselection()
        if selection and matches[selection[0]].enabled:
            entry = matches[selection[0]]
            menu, index = commands[entry.key]
            if menu.entrycget(index, "state") != tk.DISABLED:
                dialog._close()
                menu.invoke(index)
        return "break"

    def focus_results(_event):
        search.flush()
        if results.size():
            results.focus_set()
        return "break"

    def clear_or_close(event):
        if not search.get():
            return dialog._cancel(event)
        search.clear()
        search.flush()
        return "break"

    search = SearchField(content, roles, placeholder=title, on_change=update, on_submit=invoke)
    search.pack(fill=tk.X, pady=(0, tokens.gap_compact))
    search.entry.bind("<Down>", focus_results)
    search.entry.bind("<Escape>", clear_or_close)
    scrollbar = tk.Scrollbar(content, orient=tk.VERTICAL, command=results.yview)
    scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    results.configure(yscrollcommand=scrollbar.set)
    results.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
    results.bind("<Return>", invoke)
    results.bind("<Double-Button-1>", invoke)
    update("")
    dialog._show(search.entry)
    return dialog
