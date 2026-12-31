"""STEPS host compatibility audit, D125 design-role bindings, and protected musical geometries.

This module prepares STEPS for the upcoming consolidated Glide framework
generation (``FRAMEWORK_ADOPTION_READY``) while keeping the active productive pin
(``glide_shell 0.24.1``, ``glide_bento 0.12.0``, ``DESIGN_CONTRACT_VERSION == 1``)
unchanged.

Only public V1 symbols from ``glide_shell.design_contract`` are referenced at
runtime. Future D125 V2 role names are recorded purely as metadata strings.
"""
from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

from glide_shell import design_contract


@dataclass(frozen=True, slots=True)
class HostCallSiteAudit:
    """Compatibility record for one Glide Shell/Bento call site in STEPS."""

    component: str
    steps_location: str
    active_status: str
    local_compensations: str
    post_adoption_action: str


@dataclass(frozen=True, slots=True)
class DesignRoleBinding:
    """Maps a STEPS UI category to an active V1 role and a planned D125 V2 role."""

    steps_category: str
    v1_role: str
    planned_d125_v2_role: str
    notes: str


STEPS_GLIDE_HOST_AUDIT: tuple[HostCallSiteAudit, ...] = (
    HostCallSiteAudit(
        component="WorkspaceHost",
        steps_location="app/ui/main_window.py",
        active_status="Active on glide_shell 0.24.1 (Sidebar + WorkspaceRegistry)",
        local_compensations="Custom _SettingsUnlistedRegistry proxy in settings_panel.py",
        post_adoption_action="Switch to Workspace(listed=False) once Shell >= 0.25.0 is adopted",
    ),
    HostCallSiteAudit(
        component="HeaderCard",
        steps_location="app/ui/main_window.py, app/ui/guided_composition.py, app/ui/harmony_workspace.py",
        active_status="Active via glide_bento.BentoCard / RoundedSurfaceCard",
        local_compensations="edge_margin offset inside BentoViewport",
        post_adoption_action="Align header padding with central D125 header role when available",
    ),
    HostCallSiteAudit(
        component="BentoGrid",
        steps_location="app/ui/ecosystem.py, app/ui/guided_composition.py, app/ui/harmony_workspace.py",
        active_status="Active on glide_bento 0.12.0",
        local_compensations="G2 empty-header collapse pinned via known_defect in compliance tests",
        post_adoption_action="Remove G2 known_defect pin once Bento >= 0.13.0/0.15.0 is adopted",
    ),
    HostCallSiteAudit(
        component="BentoViewport",
        steps_location="app/ui/ecosystem.py",
        active_status="Active STEPS host viewport with highlightthickness=2 focus ring",
        local_compensations="Manual gutter placement (_compute_gutter_placement) + edge_margin + bind_scrolling",
        post_adoption_action="Delegate _apply_scrollbar_placement to ThemedAutoScrollbar.place_in_margin(inset=..., extra_inset=...)",
    ),
    HostCallSiteAudit(
        component="SettingsView",
        steps_location="app/ui/settings_panel.py",
        active_status="Active on glide_bento 0.12.0",
        local_compensations="PR #357 focus preservation across rebuilds; labeled_choice (>4 options); G1/G4/G5 pins",
        post_adoption_action="Retire G1/G4/G5 known_defect pins after verified checkpoint adoption",
    ),
    HostCallSiteAudit(
        component="ThemeProvider",
        steps_location="app/ui/theme.py, app/ui/ecosystem.py::bento_context",
        active_status="Active via glide_shell.color_roles & theme_roles()",
        local_compensations="STEPS JSON token bridge for semantic harmonic colors",
        post_adoption_action="Keep harmonic color roles in STEPS; bind structural metrics to D125 V2",
    ),
    HostCallSiteAudit(
        component="ScrollRouter",
        steps_location="app/ui/ecosystem.py::BentoViewport.bind_scrolling",
        active_status="Active custom bind_class wheel/touchpad/FocusIn router",
        local_compensations="Protects inner Text/Listbox scroll ownership and Aqua PreciseScrollDeltas",
        post_adoption_action="Evaluate against central ScrollRouter once adopted; keep inner-widget guard",
    ),
    HostCallSiteAudit(
        component="ThemedAutoScrollbar",
        steps_location="app/ui/ecosystem.py, app/ui/main_window.py",
        active_status="Active on glide_shell 0.24.1 (manual place/pack)",
        local_compensations="Manual bar_width/radius calculation in BentoViewport._compute_gutter_placement",
        post_adoption_action="Adopt margin_scrollbar_geometry() and place_in_margin() with canvas_inset",
    ),
    HostCallSiteAudit(
        component="CustomControls",
        steps_location="app/ui/custom_widgets.py, app/ui/ecosystem.py",
        active_status="ShellButton, SearchField + STEPS RoundedButton / RoundedSurfaceCard",
        local_compensations="STEPS RoundedButton kept for musical accent/piano controls",
        post_adoption_action="Bind non-musical control heights/radii to D125 V2 roles",
    ),
    HostCallSiteAudit(
        component="Dialogs",
        steps_location="app/ui/dialog_support.py, app/ui/chord_types_dialog.py",
        active_status="ModalDialog using glide_shell.window_geometry & modal_session",
        local_compensations="ChordTypesDialog preserves musical diagram geometry",
        post_adoption_action="Keep chord diagram layout STEPS-owned; adopt D125 dialog chrome tokens",
    ),
    HostCallSiteAudit(
        component="Navigation",
        steps_location="app/ui/main_window.py, app/ui/layout_policy.py",
        active_status="Sidebar wide/rail/hidden via glide_shell.workspaces",
        local_compensations="SIDEBAR_STATE_MODES mapping (expanded/compact/hidden)",
        post_adoption_action="Keep D113 sidebar contract intact",
    ),
    HostCallSiteAudit(
        component="Toolbars",
        steps_location="app/ui/main_window.py, app/ui/guided_composition.py",
        active_status="RoundedSurfaceCard toolbar containers with tokenized spacing",
        local_compensations="Tokenized via theme.spacing",
        post_adoption_action="Map toolbar gap/height to central D125 toolbar roles when available",
    ),
    HostCallSiteAudit(
        component="KeyboardDock",
        steps_location="app/ui/keyboard_dock.py",
        active_status="STEPS-owned musical instrument surface",
        local_compensations="Dedicated musical key proportions and note-label geometry",
        post_adoption_action="Protected product geometry; never auto-overridden by generic Bento card metrics",
    ),
)


STEPS_DESIGN_ROLE_BINDINGS: tuple[DesignRoleBinding, ...] = (
    DesignRoleBinding("compact_row", "row.compact", "row.compact", "Compact sidebar/list rows"),
    DesignRoleBinding("regular_row", "row.task", "row.regular", "Standard progression/task rows"),
    DesignRoleBinding("input_field", "radius.field", "control.input", "Search & chord entry fields"),
    DesignRoleBinding("icon_button", "icon.default", "control.icon_button", "Compact symbol/transport buttons"),
    DesignRoleBinding("toolbar", "space.control", "bar.toolbar", "Workspace action/toolbar strips"),
    DesignRoleBinding("navigation", "row.compact", "nav.sidebar_item", "Workspace sidebar navigation"),
    DesignRoleBinding("card_inner_padding", "inset.card", "inset.card", "Standard Bento card inner padding"),
    DesignRoleBinding("card_inner_compact", "inset.card_compact", "inset.card_compact", "Compact metric/info card padding"),
    DesignRoleBinding("card_outer_gap", "space.group", "space.group", "Card-to-card outer spacing"),
    DesignRoleBinding("workspace_margin", "space.section", "inset.workspace", "Outer workspace margin (minus canvas_inset)"),
    DesignRoleBinding("grid_gap", "space.group", "grid.gap", "Bento grid column/row spacing"),
    DesignRoleBinding("dialog_padding", "inset.dialog", "inset.dialog", "Modal dialog outer margins"),
    DesignRoleBinding("focus_ring", "border.focus", "border.focus", "Canvas & control focus border (2 px fixed)"),
    DesignRoleBinding("min_tap_target", "control.action", "control.min_target", "Minimum interactive button height"),
    DesignRoleBinding("native_scaling", "type.body", "scale.native_tk", "Logical-to-screen scaling via tk scaling"),
)


STEPS_PROTECTED_MUSICAL_GEOMETRIES = MappingProxyType({
    "KeyboardDock": "Fixed piano key proportions, octave aspect ratio, and live chord/voicing labels",
    "PianoRoll": "Tick-to-pixel timeline and MIDI pitch-row geometry in app/ui/piano_roll.py",
    "ChordDiagrams": "Musical staff/keyboard chord voicing diagrams and enharmonic label placement",
    "HarmonicGrids": "Progression degree cards, Roman numeral columns, and interval badges",
    "ScrollableMusicWorkspaces": "BentoViewport canvas highlightthickness=2 focus ring and Aqua wheel/touchpad routing",
    "SettingsFocusContinuity": "PR #357 keyboard focus preservation across theme/language rebuilds",
    "MusicDialogs": "ChordTypesDialog and harmonic analysis modal layouts",
    "DynamicStartPage": "Responsive 1/2/3-column start page card layouts (616 px / 932 px breakpoints)",
})


def resolve_design_role_px(role_name: str, scaling: float = 1.0) -> int | tuple[int, int]:
    """Resolve an active V1 ``glide_shell.design_contract`` role in pixels.

    ``FIXED`` roles (hairline, focus ring) are never scaled; ``GEOMETRY`` roles
    scale linearly when ``scaling != 1.0``.
    """
    entry = design_contract.role(role_name)
    raw = entry.value
    factor = 1.0 if entry.scaling == design_contract.FIXED else max(0.5, float(scaling))
    if isinstance(raw, tuple):
        return (round(raw[0] * factor), round(raw[1] * factor))
    return round(raw * factor)
