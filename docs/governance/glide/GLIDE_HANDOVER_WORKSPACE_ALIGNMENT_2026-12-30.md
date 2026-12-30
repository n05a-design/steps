# STEPS → Glide Technical Handover: Global Workspace Alignment & Host Compliance

Date: 2026-12-30 · STEPS `main` baseline: `c699fc0e8f4bc5af51f0494b0196ae589c4268d7` (includes PR #351 and PR #357) · Branch: `fix/workspace-alignment-host-compliance`  
Managed framework pin (unchanged): checkpoint `93c5cccf56c69cf0a5bd62692c0d57c1dd23e16766f86de4f9da68c1bfa50503` (source `e0ab6d03654093aa9934b214d33f8500b9125f95`), `glide_shell` `0.24.1`, `glide_bento` `0.12.0`, `glide_system` `1.141.43`, catalog `2026.12.25`.  
Reference comparison: Chess & Chains PR #112 (`e54893cd715d5a1029dde506055d49aafc696429`, `docs/reports/2026-12-28_CC31-40.md`).  
Environments measured: macOS Aqua **Python `3.14.5` / Tk `9.0.3`** (official CI macOS version) and experimental macOS Aqua **Python `3.16.0a3` / Tk `9.1.0`** (`tk scaling = 1.3346238938053097`). Windows & Linux X11: `NOT_RUN` locally.

> **Boundary:** No managed framework files (`glide_shell/`, `glide_bento/`, `docs/governance/glide/upstream/`) were edited locally. All portable findings below are handed over to Glide for central remediation.

---

## 1. Affected STEPS Views

| Workspace / Surface | View Class | File | Scroll Container | Status After Host Fix |
| --- | --- | --- | --- | --- |
| Home (`home`) | `StartPage(BentoViewport)` | `app/ui/ecosystem.py` | `BentoViewport` (`gutter=True`) | Outer edges **16 / 16 px** exact; `top = 17 px` (+1 px portable `BentoGrid._header_frame`) |
| Guided (`guided`) | `GuidedComposition(BentoViewport)` | `app/ui/guided_composition.py` | `BentoViewport` (`gutter=True`) | Outer edges **16 / 16 px** exact; `top = 16 px` exact |
| Editor (`workspace`) | `StepsMainWindow` | `app/ui/main_window.py` | `BentoViewport` (`gutter=True`) | Outer edges **16 / 16 px** exact; `top = 16 px` exact |
| Harmony (`harmony`) | `HarmonyWorkspace(BentoViewport)` | `app/ui/harmony_workspace.py` | `BentoViewport` (`gutter=True`) | Outer edges **16 / 16 px** exact; `top = 16 px` exact |
| Component Gallery | `show_component_gallery` | `app/ui/ecosystem.py` | `BentoViewport` (`gutter=False`) | Separate packed scrollbar retained (no `grid_margin` inside content) |
| Settings (`settings`) | `SettingsPanel` → `glide_bento.settings_view.SettingsView` | `app/ui/settings_panel.py` / `glide_bento/settings_view.py` | Managed `SettingsView.canvas` + packed `ThemedAutoScrollbar` | **Blocked on Glide:** `category_card`, `BentoGrid`, `about`, `ecosystem`, `license` end **14 px left** of `header_card` right edge |

---

## 2. Measured Baseline vs. Post-Fix Geometry (Aqua Tk 9.1.0)

Measurements are taken relative to `workspace_host.area` (`ax`, `ay`, `ar = ax + area.winfo_width()`) using actual mapped card bounds (for `home`, `grid_view._cards`, not `_header_frame`).

| Config | Workspace | `areaW` | Before `cvW` | Before `L / R / top` | After `cvW` | After `L / R / top` | Scrollable | Note |
| --- | --- | ---: | ---: | --- | ---: | --- | --- | --- |
| `1280x820`, `expanded`, `de`/`dark` | `home` | 1080 | 1066 | `18 / 32 / 17` | 1080 | `16 / 16 / 17` | `True` | +1 px top = empty `BentoGrid._header_frame` |
| `1280x820`, `expanded`, `de`/`dark` | `guided` | 1080 | 1066 | `18 / 32 / 16` | 1080 | `16 / 16 / 16` | `True` | 0 px offset on all outer edges |
| `1280x820`, `expanded`, `de`/`dark` | `workspace` | 1080 | 1066 | `18 / 32 / 16` | 1080 | `16 / 16 / 16` | `False` | No loss even without scrollbar |
| `1280x820`, `expanded`, `de`/`dark` | `harmony` | 1080 | 1066 | `18 / 32 / 16` | 1080 | `16 / 16 / 16` | `True` | 0 px offset on all outer edges |
| `1280x820`, `compact`, `de`/`dark` | `home`..`harmony` | 1224 | 1210 | `18 / 32` | 1224 | `16 / 16` | mixed | 0 px horizontal asymmetry |
| `1280x820`, `hidden`, `de`/`dark` | `home`..`harmony` | 1280 | 1266 | `18 / 32` | 1280 | `16 / 16` | mixed | Full width used when sidebar hidden |
| `960x680`, `expanded`, `de`/`dark` | `home`..`harmony` | 760 | 746 | `18 / 32` | 760 | `16 / 16` | `True` | 0 px offset |
| `860x600`, `compact`, `de`/`light` | `home`..`harmony` | 804 | 790 | `18 / 32` | 804 | `16 / 16` | `True` | 0 px offset |
| `860x600`, `hidden`, `en`/`light` | `home`..`harmony` | 860 | 846 | `18 / 32` | 860 | `16 / 16` | `True` | 0 px offset |
| `1600x960`, `expanded`, `en`/`dark` | `home`..`harmony` | 1400 | 1386 | `18 / 32` | 1400 | `16 / 16` | mixed | 0 px offset |
| `480x700` compact, `hidden` | `home` | 480 | 466 | `18 / 32` | 480 | `16 / 16` | `True` | 1-column grid |
| `1280x820`, `hidden` | `settings` (`general`, `appearance`, `interaction`, `about`, `ecosystem`, `license`) | 1280 | 1026 | `catR_delta = 14` | 1026 | `catR_delta = 14` | mixed | **Portable Bento `0.12.0` defect** (not patched locally) |
| `860x600`, `960x680`, `1600x960`, `480x700` | `settings` | various | various | `catR_delta = 14` | various | `catR_delta = 14` | mixed | Constant 14 px gap vs `header_card` & `actions_card` |

`WorkspaceHost.actionbar` in STEPS is **not** empty: `height=42`, `1` child (the sidebar toggle button `◧`, 34 px wide).  
`KeyboardDock` spans `100%` of `root` width and `max(94, round(height * 0.20))` height in all configurations.  
`SettingsView.header_card` and `SettingsView.actions_card` both sit at `L_area = 16`, `R_area = 16`; `SettingsView.nav` left edge matches `header_card` (`0 px` delta).

---

## 3. Root-Cause Classification

- **Class B (Same host integration pattern across projects) — Fixed in STEPS:** `BentoViewport` (`app/ui/ecosystem.py`) packed `ThemedAutoScrollbar` (14 px) `side=tk.RIGHT` beside `self.canvas` even when not scrollable, and callers applied full `grid_margin` (16 px) inside `self.content` without accounting for `self.canvas`'s `highlightthickness=2` focus border. Result: `L = 18 px`, `R = 32 px` (**14 px asymmetry, 18 px total width loss**).
- **Class D (Portable defects in `glide_bento` `0.12.0`) — Reported to Glide:**
  1. **G1 — `SettingsView` scrollbar & outer alignment (`glide_bento/settings_view.py` lines 428–432):** `holder` packs `ThemedAutoScrollbar` (14 px) `side="right"` beside `self.canvas`, causing `category_card`, `BentoGrid`, and custom `pages` (`about`, `ecosystem`, `license`) to end **14 px left** of `header_card` and `actions_card` across all sizes, themes, and languages — even when `is_scrollable()` is `False`.
  2. **G2 — `BentoGrid` empty header (`glide_bento/grid.py` `_build_scaffolding()`):** empty `_header_frame` occupies **1 px height** on Aqua Tk `9.0.3`/`9.1.0` (matches Chess & Chains' Windows report), pushing `BentoCard[0]` 1 px below `grid_view`'s top edge (`home`: `17 px` instead of `16 px`; `SettingsView.grid`: `top_delta = 1 px`).
  3. **G4 — `SettingsView` `search_var` trace lifecycle (OA-0043 R18, independently confirmed):** `self._search_trace` is registered via `self.search_var.trace_add("write", ...)` at line 381 and removed in `_rebuild()` at line 940, but `_on_destroy()` (lines 950–953) only calls `self._stop_draft()` and omits `trace_remove`. Coordinate with Glide's separate OA-0043 R18 probe (`9b368ae0` / `Bento.patch`). **No causal link to F029 or to G1/G2 is claimed.**
- **Class C / D (Component geometry & contract detail) — Reported to Glide:**
  - **G3** (`glide_shell/custom_controls.py`): `_metrics()` computes `track_pad_x = max(3, int(quer * 0.28))`, producing a **2 px** thumb at `width=8`, **4 px** at `width=10`, **6 px** at `width=12`, and **8 px** at `width=14`. A central scrollbar-in-gutter contract should define minimum hit width and visible thumb width relative to `grid_margin` and canvas `highlightthickness`.
  - **G5 (usability & layout defect — NOT merely cosmetic)** (`glide_bento/settings_view.py:690–693`): for `choice` settings with `<= 4` options, all `GlideRadiobutton`s are packed horizontally with `side="left"` and no wrap. In `SettingsView` → `Appearance` → `Form` (`1280x820`, `3` columns, `cardW=320`, `bodyW=284` vs `req=500`), option 3 (`Dezent (6 px)`) receives `27/123 px` and option 4 (`Scharf (0 px)`) receives **`1/120 px`** (effectively unusable). Verified on Aqua Tk `9.0.3`; not patched locally in STEPS.
    - **Required Glide regression expectations for G5:** fully visible labels, fully operable radio options, responsive layout/wrapping, no horizontal clipping, preserved outer card alignment, verified across `de`/`en`, font sizes, themes, DPI scales, 1-/2-/3-column Bento grids, full keyboard operation, and visible focus.
- **Glide `main` `ef49ed26164dc6041202848429cd7e66904a89e1` (M5) check:** 0 changes between `9b368ae0` and `ef49ed26` to `settings_view.py`, `grid.py`, `custom_controls.py`, or `workspaces.py`. All of G1–G5 remain open upstream.
- **Class N/A (Intended BentoGrid behavior, documented for clarity):**
  - In `SettingsView` at `1280x820` (`cols=3`), `general` (1 card) fills 1/3 column (`maxR_delta = 687`) and `interaction` (2 cards) fills 2/3 columns (`maxR_delta = 350`), while `category_card` and `grid` span to `header_card.r - 14`. Confirm in Glide whether single-card settings categories should stay column-width or span full width.

---

## 4. Minimal Reproductions for Glide

1. **SettingsView 14 px right gap (`glide_bento/settings_view.py`):**
   Open any `SettingsView` (`1280x820` or `860x600`, light or dark, DE or EN). Compare `header_card.winfo_rootx() + header_card.winfo_width()` with `category_card.winfo_rootx() + category_card.winfo_width()`. Observed difference: **`14 px`** (exact `ThemedAutoScrollbar` width) even when `scrollbar.is_scrollable() == False`.
2. **BentoGrid 1 px empty header (`glide_bento/grid.py`):**
   Create a `BentoGrid` with one `BentoCard` (no grid header content), call `update()`, compare `grid._header_frame.winfo_height()` and `card.winfo_rooty() - grid.winfo_rooty()`. Observed on Aqua Tk `9.1.0`: **`1 px`** (same as Chess & Chains Windows report).
3. **ThemedAutoScrollbar thumb width (`glide_shell/custom_controls.py`):**
   Instantiate `ThemedAutoScrollbar(root, ..., width=8, radius=4)`, call `set(0.0, 0.5)`, call `_metrics()`. Observed: `track_x=(3, 5)` → **2 px** visible thumb.

4. **G4 — `SettingsView` `search_var` trace leak (`glide_bento/settings_view.py` lines 381, 940, 950–953):**
   Instantiate and destroy `SettingsView` without triggering `_rebuild()`; `_on_destroy()` clears `_stop_draft` but leaves `self._search_trace` attached to `search_var`.

---

## 5. Host Fixes Implemented in STEPS

- `app/ui/ecosystem.py`:
  - `BentoViewport(..., gutter: bool = True)`: when `gutter=True`, `self.canvas` takes 100% width; `bar_width = min(context.tokens.gap_default, max(0, context.tokens.grid_margin - inset))` (12 px with canonical tokens, 6 px thumb, never exceeds available lane); `ThemedAutoScrollbar` is `place`d at `relx=1.0, x=-inset, y=inset, anchor=tk.NE, width=bar_width, relheight=1.0, height=-2*inset` and lifted above the canvas with `self.tk.call("raise", str(self.scrollbar))` (avoiding `Canvas.lift()` -> `tag_raise()`).
  - Card right edge = `area.r - grid_margin`; scrollbar = `[area.r - 14, area.r - 2]` (2 px gap to card, 0 px overlap with 2 px focus ring); thumb center = `area.r - 8` (centered inside the 16 px margin).
  - Added `canvas_inset` (using `winfo_pixels`) and `edge_margin` (`max(0, grid_margin - canvas_inset)`) properties.
  - `StartPage` uses `self.edge_margin` for `padx`, top `pady`, and `max(0, margin - tokens.gap_default)` for bottom `pady`.
  - `show_component_gallery` passes `gutter=False`.
- `app/ui/guided_composition.py`, `app/ui/harmony_workspace.py`, `app/ui/main_window.py`:
  - Switched outer viewport margin from `tokens.grid_margin` to `self.edge_margin` / `self.editor_viewport.edge_margin` so visible cards sit exactly `grid_margin` from `workspace_host.area` while retaining `highlightthickness=2` on `BentoViewport.canvas`.

---

## 6. Central Framework Changes Needed in Glide

1. **G1 (`glide_bento/settings_view.py`):** Replace the side-packed `ThemedAutoScrollbar` in `holder` with the central gutter scrollbar contract so `category_card`, `BentoGrid`, and `pages` align with `header_card` and `actions_card` (`0 px` delta).
2. **G2 (`glide_bento/grid.py`):** Only pack `_header_frame` when it contains children (target: `0 px` empty vertical row on Windows and Aqua Tk `9.0.3`/`9.1.0`).
3. **G3 (`glide_shell` / Design Contract D112):** Define the canonical viewport + scrollbar-gutter helper/contract, including minimum hit area, minimum visible thumb width (`_metrics()`), interaction with `highlightthickness=2`, and `lift()` note for `Canvas` subclasses.
4. **G4 (`glide_bento/settings_view.py`):** Invoke the same idempotent `search_var.trace_remove` teardown in `_on_destroy()` as in `_rebuild()` (coordinate with OA-0043 R18 `Bento.patch`).

---

## 7. STEPS-Specific Requirements to Preserve

- Permanent `KeyboardDock` (`100%` width, `max(94, round(height * 0.20))` height, separator intact).
- `BentoViewport.canvas` `highlightthickness >= 2` (enforced by `tests/test_universal_instrument.py` and keyboard-focus accessibility).
- `SettingsPanel` focus continuation across consecutive rebuilds (PR #357).
- `_SettingsUnlistedRegistry` and `labeled_choice` (>4 options) host adapters until upstream parity is verified.
- Musical domain logic, MIDI export, project JSON format, DE/EN UI separation from `INT`/`DE` note spelling, `OA-0043` qualification gates.

---

## 8. Positive & Negative Regressions Added

Permanently integrated in `tests/test_spacing_and_bento_compliance.py` (`STEPS_REQUIRE_DESKTOP_TK=1 python3 -B -m unittest -v tests.test_spacing_and_bento_compliance` → **8/8 PASS** on Aqua Tk `9.1.0`):

- Outer-edge assertions measured against `workspace_host.area` (not `content`), using actual mapped `grid_view._cards` on `home`.
- Matrix across `expanded`/`compact`/`hidden` navigation, `1280x820`/`1600x960`/`960x680`/`860x600`/`480x700`, `dark`/`light`, `de`/`en`, `standard`/`large` font scale, empty/populated progressions, 1-/2-/3-column `StartPage` grids.
- Scrollbar non-overlap with cards and all 4 sides of the 2 px focus ring, usable thumb width (`>= 6 px`), drag `yview()` check, zero horizontal layout jump when scrollability flips `False → True`.
- `show_component_gallery` keeps `gutter=False` packed scrollbar.
- `known_defect` pins for `BENTO-0.12.0-EMPTY-HEADER` (`1 px`) and `BENTO-0.12.0-SETTINGS-SCROLLBAR-GAP` (`14 px`) — will fail automatically once Glide fixes them and STEPS adopts the checkpoint.
- **7 negative counter-probes:** (1) packed scrollbar width loss, (2) double workspace padding, (3) uncompensated canvas highlight, (4) wide container / narrow card, (5) empty actionbar residual height, (6) scrollbar overlapping card, (7) layout jump when scrollability flips.

---

## 9. Remaining Open Native Proofs & Adoption Preparation

- **A/B disposition of earlier Aqua Tk `9.1.0` failures (`tests.test_glide_ecosystem`):**
  - `test_workspace_preview_priority_and_keyboard_release`: **`PASS`** on both baseline `c699fc0` (A) and patched branch (B) under both Python `3.14.5` / Tk `9.0.3` and Python `3.16.0a3` / Tk `9.1.0` when run exclusively without competing GUI windows (earlier `None` failure occurred only in backgrounded batch run; aligns with OA-0043 F029 external focus loss).
  - `test_long_project_keeps_events_and_midi_through_workspace_cycles_and_reopen`: **`PASS`** on both A and B under Python `3.14.5` / Tk `9.0.3` (`20 -> 20` images, `TK_INDICATOR_CACHE_WARMUP []`). Under experimental Python `3.16.0a3` / Tk `9.1.0`, **both A and B** identically gain 3 toolkit-owned Tk `9.1.0` chevron icon cache images on cycle 1 (`::tk::icons::chevron_down4_1.00_15243c`, `::tk::icons::chevron_down4_1.00_6e6e73`, `::tk::icons::chevron_up4_1.00_6e6e73`, each `9x5` photo) with **0 further growth** on cycles 2 and 3. Zero regression from the host alignment diff.
- **OA-0043 R18 / R19 & register coordination:** Private R18 candidate `d560dbb8a52969de39587536c695726ceb6910b8` (`2026-12-29-0af75231-R18-d560dbb8`) was inspected read-only; no R19 handover exists yet in `STEPS-Übergaben`. No confidential R18 storage fixes are pulled into this public layout PR, and no new Acceptance Candidate is declared here. Host measurements map directly into the existing canonical register IDs in `docs/audit/2026-12-27/FEATURE_FREEZE_DOSSIER.md` (`A10` desktop application / `KeyboardDock`, `A11` Glide Shell, `A12` Glide Bento / `test_spacing_and_bento_compliance.py`, `U01` fresh launch, `U15` mid-session language/theme/scale switch) — no parallel audit structure is created.
- **Cross-platform CI gate & `main` `24dc846b` findings (run `52655369950`):** `tests.test_spacing_and_bento_compliance` (with `STEPS_REQUIRE_DESKTOP_TK=1`) is wired into both `desktop-ui-smoke` (`Ubuntu/Xvfb`) and `desktop-ui-platform-smoke` (`windows-latest`, `macos-latest`) in `.github/workflows/python-tests.yml`. On merged `main` `24dc846b` (`124ec92`), both Windows (`162950397935`: `14 != 16`, `2 px` scroll) and macOS (`162950397825`: `-38 != 16`, `54 px` scroll) failed on the same two scroll-state-dependent assertions where `editor_viewport` was already scrollable due to platform font metrics and `_reveal_focus` on `chord_listbox.focus_set()`. Fixed in follow-up Draft PR #359 (`tests/test_spacing_and_bento_compliance.py` only).
- **`Pilot review evidence` workflow root cause:** `.github/workflows/pilot-evidence.yml` uses `pull_request_target`, which GitHub's default security policy for public repositories blocks before any job starts (`startup_failure`, 0 jobs; documented in `docs/product/tulip-chords/VERIFICATION.md:72`). `steps/pilot-review-evidence` is not required by the active ruleset; `push` to `main` (`24dc846b`, run `52655370006`) runs separately and succeeded, and `Pilot publication gate` checks a different contract. A push-to-`main` run does not substitute for a required PR check.
- **OA-0042 governance evidence:** PR #358 was merged externally (`2026-12-30T01:32:34Z`) before Windows/macOS CI finished; no retroactive approval is granted. The prepared R18 `core/OA42-proposal.json` (still `enforcement: "disabled"`, not activated here) already lists all three required contexts (`Desktop UI smoke (Ubuntu/Xvfb)`, `Desktop UI smoke (windows-latest)`, `Desktop UI smoke (macos-latest)`), which now enforce `tests.test_spacing_and_bento_compliance`.
- **Retina / HiDPI screenshot inspection** & **personal owner design acceptance** remain open.
- **Future Glide checkpoint adoption checklist:** diff scope & compatibility check, external backup, isolated adoption & manifest/SHA-256 check, verify whether `BENTO-0.12.0-EMPTY-HEADER (G2)` and `BENTO-0.12.0-SETTINGS-SCROLLBAR-GAP (G1)` pins flip (remove pins and replace with direct `0 px` assertions when resolved), check for double compensation against `BentoViewport.edge_margin`, re-run native UI + musical + functional regressions, prove rollback.
