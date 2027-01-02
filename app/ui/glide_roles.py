"""STEPS host audit, Glide design-role bindings (contract V2) and protected musical geometries.

Records which `glide_shell.design_contract` role governs each STEPS UI category, how every
Glide call site is bound, and which geometries stay STEPS-owned. Framework versions are
pinned in `GLIDE_INTEGRATION_MANIFEST.json` only. `tests/test_glide_roles.py` resolves
every binding against the adopted contract, so a renamed or removed role fails there.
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
    binding: str
    host_part: str


@dataclass(frozen=True, slots=True)
class DesignRoleBinding:
    """Maps a STEPS UI category to the design-contract role that governs it."""

    steps_category: str
    role: str
    notes: str


STEPS_GLIDE_HOST_AUDIT: tuple[HostCallSiteAudit, ...] = (
    HostCallSiteAudit(
        component="WorkspaceHost",
        steps_location="app/ui/main_window.py",
        binding="glide_shell.workspaces.WorkspaceHost with sidebar; make_sidebar_toggle in the window header",
        host_part="_SettingsUnlistedRegistry keeps settings out of ordered()/ids(); Workspace(listed=False) covers navigation only",
    ),
    HostCallSiteAudit(
        component="HeaderCard",
        steps_location="app/ui/main_window.py, app/ui/guided_composition.py, app/ui/harmony_workspace.py",
        binding="glide_bento.BentoCard / STEPS RoundedSurfaceCard",
        host_part="edge_margin offset inside BentoViewport",
    ),
    HostCallSiteAudit(
        component="BentoGrid",
        steps_location="app/ui/ecosystem.py, app/ui/guided_composition.py, app/ui/harmony_workspace.py",
        binding="glide_bento.BentoGrid; an empty header reserves no height",
        host_part="None",
    ),
    HostCallSiteAudit(
        component="BentoViewport",
        steps_location="app/ui/ecosystem.py",
        binding="ThemedAutoScrollbar.place_in_margin with the canvas focus inset",
        host_part="Focus ring (2 px), edge_margin, wheel/touchpad routing, packed fallback for narrow lanes",
    ),
    HostCallSiteAudit(
        component="SettingsView",
        steps_location="app/ui/settings_panel.py",
        binding="glide_bento.settings_view.SettingsView",
        host_part="Focus preservation across rebuilds; labeled_choice for more than 4 options",
    ),
    HostCallSiteAudit(
        component="ThemeProvider",
        steps_location="app/ui/theme.py, app/ui/ecosystem.py::bento_context",
        binding="glide_shell.color_roles via theme_roles()",
        host_part="STEPS token bridge for semantic harmonic colors",
    ),
    HostCallSiteAudit(
        component="ScrollRouter",
        steps_location="app/ui/ecosystem.py::BentoViewport.bind_scrolling",
        binding="SettingsView uses the shared ScrollRouter; STEPS workspaces keep their own class bindings",
        host_part="Inner Text/Listbox scroll ownership and Aqua PreciseScrollDeltas",
    ),
    HostCallSiteAudit(
        component="ThemedAutoScrollbar",
        steps_location="app/ui/ecosystem.py, app/ui/main_window.py",
        binding="glide_shell.custom_controls.ThemedAutoScrollbar",
        host_part="None",
    ),
    HostCallSiteAudit(
        component="CustomControls",
        steps_location="app/ui/custom_widgets.py, app/ui/ecosystem.py",
        binding="ShellButton, SearchField",
        host_part="RoundedButton / RoundedSurfaceCard for musical accents and piano controls",
    ),
    HostCallSiteAudit(
        component="Dialogs",
        steps_location="app/ui/dialog_support.py, app/ui/chord_types_dialog.py",
        binding="ModalDialog on glide_shell.window_geometry and modal_session",
        host_part="ChordTypesDialog keeps its musical diagram geometry",
    ),
    HostCallSiteAudit(
        component="Navigation",
        steps_location="app/ui/main_window.py, app/ui/layout_policy.py",
        binding="Sidebar wide/rail/hidden via glide_shell.workspaces (D113)",
        host_part="SIDEBAR_STATE_MODES mapping (expanded/compact/hidden)",
    ),
    HostCallSiteAudit(
        component="Toolbars",
        steps_location="app/ui/main_window.py, app/ui/guided_composition.py",
        binding="Bento spacing tokens",
        host_part="RoundedSurfaceCard toolbar containers",
    ),
    HostCallSiteAudit(
        component="KeyboardDock",
        steps_location="app/ui/keyboard_dock.py",
        binding="None, STEPS-owned instrument surface",
        host_part="Musical key proportions and note-label geometry",
    ),
)


STEPS_DESIGN_ROLE_BINDINGS: tuple[DesignRoleBinding, ...] = (
    DesignRoleBinding("compact_row", "row.compact", "Compact list rows"),
    DesignRoleBinding("regular_row", "row.task", "Progression/task rows"),
    DesignRoleBinding("navigation", "row.navigation", "Workspace sidebar navigation"),
    DesignRoleBinding("input_field", "control.field", "Search and chord entry fields"),
    DesignRoleBinding("icon_button", "control.min_target", "Compact symbol/transport buttons"),
    DesignRoleBinding("min_tap_target", "control.min_target", "Minimum interactive target height"),
    DesignRoleBinding("toolbar", "chrome.toolbar", "Workspace action/toolbar strips"),
    DesignRoleBinding("card_inner_padding", "inset.card", "Standard Bento card inner padding"),
    DesignRoleBinding("card_inner_compact", "inset.card_compact", "Compact metric/info card padding"),
    DesignRoleBinding("card_outer_gap", "space.group", "Card-to-card outer spacing"),
    DesignRoleBinding("grid_gap", "space.group", "Bento grid column/row spacing"),
    DesignRoleBinding("workspace_margin", "space.section", "Outer workspace margin, 16 px on every side; `inset.workspace` is host-scoped and stays Glide's"),
    DesignRoleBinding("scrollbar_lane", "width.scrollbar_min", "Smallest usable scrollbar inside the workspace margin"),
    DesignRoleBinding("dialog_padding", "inset.dialog", "Modal dialog outer margins"),
    DesignRoleBinding("focus_ring", "border.focus", "Canvas and control focus border (fixed 2 px)"),
    DesignRoleBinding("start_page_two_columns", "breakpoint.two_column", "Start page switches to two columns"),
    DesignRoleBinding("start_page_three_columns", "breakpoint.three_column", "Start page switches to three columns"),
    DesignRoleBinding("body_text", "type.body", "Running text and field content"),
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
    """Resolve a ``glide_shell.design_contract`` role in pixels.

    ``FIXED`` roles (hairline, focus ring) are never scaled; ``GEOMETRY`` roles
    scale linearly when ``scaling != 1.0``.
    """
    entry = design_contract.role(role_name)
    raw = entry.value
    factor = 1.0 if entry.scaling == design_contract.FIXED else max(0.5, float(scaling))
    if isinstance(raw, tuple):
        return (round(raw[0] * factor), round(raw[1] * factor))
    return round(raw * factor)
