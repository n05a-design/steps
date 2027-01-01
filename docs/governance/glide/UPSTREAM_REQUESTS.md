# Glide upstream requirements from STEPS

## Global workspace alignment & portable Bento `0.12.0` findings · 2026-12-30

Full measured handover for Antigravity in Glide: [GLIDE_HANDOVER_WORKSPACE_ALIGNMENT_2026-12-30.md](GLIDE_HANDOVER_WORKSPACE_ALIGNMENT_2026-12-30.md) (Aqua Tk `9.1.0`, Python `3.16.0a3`, baseline `c699fc0e`, checkpoint `93c5cccf`, Shell `0.24.1` / Bento `0.12.0`).

- **STEPS host fix (Class B, implemented locally):** `BentoViewport` (`app/ui/ecosystem.py`) now keeps `canvas` at 100% width with `ThemedAutoScrollbar` (`bar_width = min(tokens.gap_default, max(0, tokens.grid_margin - inset))`, 12 px / 6 px thumb with canonical tokens) placed in the free right `grid_margin` lane strictly clear of cards and the 2 px focus ring; callers use `edge_margin`. All four main workspaces (`home`, `guided`, `workspace`, `harmony`) now measure **16 / 16 px** outer margins (`0 px` asymmetry, previously `18 / 32 px`). `show_component_gallery` keeps `gutter=False`.
- **G1 (`glide_bento/settings_view.py` `0.12.0`, Class D):** `holder` packs `ThemedAutoScrollbar` (14 px) `side="right"` beside `canvas`, leaving a constant **14 px** right gap between `header_card`/`actions_card` and `category_card`/`BentoGrid`/custom `pages` even when not scrollable. Pinned with `known_defect` (`BENTO-0.12.0-SETTINGS-SCROLLBAR-GAP (G1)`) in `tests/test_spacing_and_bento_compliance.py` (removal condition: replace with direct `0 px` check once adopted).
- **G2 (`glide_bento/grid.py` `0.12.0`, Class D):** Empty `_header_frame` measures **1 px** high on Aqua Tk `9.0.3`/`9.1.0` (matches Chess & Chains Windows report). Pinned with `known_defect` (`BENTO-0.12.0-EMPTY-HEADER (G2)`).
- **G3 (`glide_shell/custom_controls.py` `0.24.1`, Class C/D):** `ThemedAutoScrollbar._metrics()` computes `track_pad_x = max(3, int(quer * 0.28))`, yielding only a **2 px** visible thumb at `width=8` (vs. **6 px** at `width=12`).
- **G4 (`glide_bento/settings_view.py` `0.12.0`, Class D, OA-0043 R18):** `_on_destroy()` (lines 950–953) does not call `search_var.trace_remove("write", self._search_trace)` (registered at line 381, removed only in `_rebuild()` at line 940). No causal link to F029 claimed.
- **G5 (`glide_bento/settings_view.py:690–693`, Class D, usability defect):** `<= 4` `GlideRadiobutton` choices are packed horizontally (`side="left"`) without wrap; in `Appearance` → `Form` (`1280x820`, `bodyW=284` vs `req=500`), option 3 (`Dezent (6 px)`) clips to `27/123 px` and option 4 (`Scharf (0 px)`) to **`1/120 px`** (unusable). Full regression expectations in handover (`de`/`en`, font scales, themes, DPI, 1-/2-/3-col, keyboard & focus).
- **Glide `main` `ef49ed26` (M5) status:** 0 changes to `settings_view.py`, `grid.py`, `custom_controls.py`, or `workspaces.py`; G1–G5 remain open upstream.

## Settings keyboard focus and compact actions · 2026-12-26

Stage A was integrated in #338 at 2affc41d. Shell 0.23.2 and Bento 0.11.0 remain pinned.
Rebuilding SettingsView destroys its focused widget. STEPS now restores the corresponding search field, navigation item or action in its existing panel adapter. Focus outside the view stays outside. No changes to stored settings, notation or session state. Revert the adapter and its regression test together to roll back.

Windows, Python 3.14.7, Tk 9.1.0, artificial data. Three focus cases failed before the change. After the change, `python -B -m unittest -v tests.test_settings_workspace` passed 15 tests, including category and external focus. `python -B scripts/check_glide_integration.py` passed. Personal acceptance remains open.

Finding F stays open on the pin. At 480 px the German Close action initially received 40 of 93 requested pixels. English fitted on this Windows machine. In an isolated import trial of Glide 00980f87 (Shell 0.24.1, Bento 0.12.0), all four actions fitted without overlap at 480, 960 and 480 px in both languages. The German Close action occupied 93 px on a separate row at 480. Repeat on the approved checkpoint before adoption. Keep the existing provider and dock behavior.

### Isolated qualification on Glide `5ff854e6` · 2026-12-27

Re-verified on Windows 11 (Python 3.14.7, Tk 9.0.4) against official checkpoint `9ee8482e9dc6c52c` from Glide `main` `5ff854e6` (Shell `0.24.1`, Bento `0.12.0`; `glide_shell`/`glide_bento` bytes unchanged from `00980f87`). See [GLIDE_0241_0120_QUALIFICATION.md](../../audit/2026-12-27/GLIDE_0241_0120_QUALIFICATION.md):

- **Finding F:** Reproduced on pinned `0.23.2`/`0.11.0` (`DE` 480 px overlap); confirmed fixed on `0.24.1`/`0.12.0` (`DE` wraps onto 2 rows cleanly at 480 px).
- **Finding E (`LicenseView`):** Reproduced on pinned `0.11.0` (3 clipped labels in `DE` and `EN` at 480 px); confirmed fixed on `0.12.0` (0 fixed-`520` labels, 0 clipped labels).
- **Unlisted workspaces & >4 choice labels:** `Workspace(..., listed=False)` and built-in `choice_labels` rendering for >4 options are now present in `0.24.1` / `0.12.0`.
- **H3.4 adapter parity note:** Removing `_SettingsUnlistedRegistry` and `labeled_choice` (>4 options) in an isolated full-checkout test showed both host adapters remain required on `0.24.1`/`0.12.0`: `Workspace(..., listed=False)` did not exclude `"settings"` from `WorkspaceRegistry.ordered()`/`ids()`, and Bento `0.12.0`'s built-in >4-option control wraps a `tk.Menubutton` inside a `tk.Frame` (incompatible with direct `controls["background_color"]["menu"]` access).
- **H2 `shell_uebernehmen.py` rollback finding:** Running `--zurueck` from a partial Bento write failure (with `--sicherung`) restored all 73 baseline files byte-for-byte, but `main()` lacks `try/except` around `uebernehmen()`/`bento_uebernehmen()` (so without `--sicherung`, `auto_tempdir` is discarded on exception), and `_pakete_wiederherstellen()` only unlinks files listed in the on-disk manifest (leaving newly created files behind). Safe interim strategy: always pass external `--sicherung` on a clean Git tree.
- **Pin status:** Productive STEPS `main` (`f7149490` / `0dd763d9`, PR [#342](https://github.com/n05a-design/steps/pull/342)) now pins Shell `0.24.1` / Bento `0.12.0` (`9ee8482e9dc6c52c0efa99850dcc32098b790084186d4e1cacc33224b3dd5c07`, source `5ff854e6dc72b87eccc541e2d1612a6e7126bc0a`, Catalog `2026.12.25`). Findings E & F are verified with positive regression tests in `tests/test_settings_framework_defects.py`; `_SettingsUnlistedRegistry` and `labeled_choice` remain active per `OWNER-04`/`OWNER-15`; the upstream rollback fix for `shell_uebernehmen.py` (P1-A/B/C, §5.4, L1/L2, and R1–R4 linked-root rejection, Windows backup path verification & journal-forwarding tests, `V1.141.43`) is in [glide-to-do#322](https://github.com/n05a-design/glide-to-do/pull/322) (head `f0c0b711`, local Windows tests `72 PASS, 1 SKIP, 0 FAIL, 0 ERROR` + `34 PASS` `test_standpruefung.py`, CI & `@codex review` pending, not merged per `OWNER-14`; does not block integrated STEPS runtime).

## Earlier requests

These items are prepared for Glide review. Source snapshot `75ec9e4f27811ea072702c1a6ab42e32e9a7034efb8abd27092593723a1f4c27`.

| Request | STEPS use case and existing API | Portable contract and acceptance |
| --- | --- | --- |
| Combined adoption | First Shell 0.6.2 → 0.12.0 and first Bento install. The checkpoint CLI advances Shell before Bento has completed. An injected error during the second Bento write leaves a partial directory and rollback refuses that directory. | Validate both sources and every destination before mutation. Run recursive public-API scanning over explicit consumer roots, rejecting symlinks and junctions. Ensure bytes and directory membership before/after agree on Windows, macOS and Linux on failure before/after either manifest write. Keep approved checkpoints identical across STEPS and Chess & Chains. |
| Hierarchical navigation | `WorkspaceHost` currently supports registered groups and flat view selection. STEPS needs project groups, collapsible subtrees and filtered views while keeping musical state in STEPS. | Stable opaque IDs, display names, permitted drops, order and expansion snapshots, lazy callbacks. Keep focus and scroll after insertion or reordering. Context actions and keyboard access need the same host permissions. Preserve active view under compact/rail mode. Reject restricted drop targets without state change. |
| Rendering and image lifecycle | STEPS uses a specialist Tk canvas for keyboard, piano roll and chord rendering. `BoundedCache` and `AfterScope` cover cache and timers. General retained-widget binding, preview invalidation and conversion are app-bound upstream. | Neutral resource key and ownership protocol with size/theme and document revision invalidation. Retain widgets safely during incremental rebuild, report cancelled/stale results after resize, and deliver widget mutations only on the owning Tk thread. Release resource handles on close. Test rapid resize, multiple windows and repeated theme switches. |
| Font and accessibility roles | STEPS and Glide both implement typography mapping, glyph sizing and canvas fallback. `ThemeProvider` covers color roles. | Portable font and accessibility adapter preserving user-installed fonts and native fallbacks, with explicit font provenance, high-size variants, non-color focus and keyboard-only checks. Prove behavior on all supported Tk platforms. |
| Sequential desktop self-tests | E11 [PR #295](https://github.com/n05a-design/steps/pull/295) records a Tk 8.6/Xvfb crash on Linux when the Bento self-test creates and destroys a mapped root before the Shell self-test runs in the same interpreter. The reported stack ends in `modal_session.bring_to_front` / `focus_force`; STEPS uses a separate interpreter for Bento. | Reproduce in an isolated Linux process with `PYTHONFAULTHANDLER=1` under Xvfb by calling the Bento self-test and then the Shell self-test in the same interpreter. Verify both sequences and standalone runs repeatedly, including modal keyboard focus. Keep the STEPS checkpoint at Shell 0.12.0 and Bento 0.5.1 pending separate approval. |
| SettingsView mouse wheel scope | E13-A: STEPS embeds `glide_bento.settings_view.SettingsView` as a workspace. The view binds the wheel with `bind_all` on Enter and `unbind_all` on Leave, which can capture or remove wheel handling of other widgets in the same application (source review; runtime double-scroll not reproduced). | Bind the wheel only to the view's own canvas and descendants, or restore previous bindings on Leave. Test nested scrollable widgets and a second window. |
| Choice settings with many options | E13-A: choice settings with more than four options render raw IDs in an `OptionMenu`. STEPS works around this with a per-setting `renderers` entry. | Show `choice_labels` (localised) for every choice widget and keep stored values as IDs. |
| Header title and search at narrow widths | E13-A: at about 520 px window width the `SettingsView` header title touches the search field (no gap); at 600 px and above there is room. | Reserve minimum spacing or let the search field shrink or wrap below a width threshold. |
| Unlisted workspaces | E13-A: STEPS shows settings as a workspace that must not appear in the sidebar list or Ctrl+Tab order. `WorkspaceRegistry` has no such option, so STEPS subclasses it. | Add a supported `listed=False` option on `Workspace` honoured by `ordered()` and `neighbour()`. |

Compatibility result for the Glide matrix should cite the STEPS revision and this snapshot. Native packaging, manual keyboard and design acceptance, and external status remain separate gates.

## Status at checkpoint `c4f322ae` (2026-12-25)

Findings A (global wheel binding) and B (compact header) are fixed in the adopted framework. Finding E (licence view wrap), choice labels and unlisted workspaces remain open; STEPS keeps its adapters. New request: a usable screen area without the taskbar in `glide_shell.window_geometry`. STEPS and Chess & Chains both estimate it from `SCREEN_RESERVE`; acceptance is that both host calculations can be deleted and dialogs stay above the taskbar on every monitor. New finding F, action row of `SettingsView`: the four actions are packed in one row without wrapping. At the 480 px compact minimum the German *Close* button is unmapped; this was already the case with Bento 0.8.0 (436 px available, 545 px needed). Bento 0.11.0 leaves 400 px, so the English *Close* button is now clipped as well (47 of 78 px). Escape and the sidebar still leave the settings. Acceptance: every action is fully visible at 480 px in both languages and at the large font scale. [Adoption evidence](../../audit/2026-12-25/E07A_STAGE_A_FRAMEWORK_ADOPTION.md). The sections below record the E13-B qualification of the previous checkpoint.

## E13-B qualification of the SettingsView and workspace findings

Qualified on macOS (Tk 9.0, native window) with `tests/test_settings_framework_defects.py`. No upstream issue or pull request exists for any of them (searched `n05a-design/glide-to-do`, state all, 2026-12-12); no Glide change is made from STEPS. Glide `main` `28f17bac` has the same `glide_shell` and `glide_bento` tree hashes as the adopted checkpoint source `3c43321b`, so none of the four is fixed upstream yet (#237 only synchronised the distribution copy under `07_Python-Versionen/`).

| Finding | Reproduced | Cause | Layer | STEPS workaround | Proposed canonical fix and acceptance | Status |
| --- | --- | --- | --- | --- | --- | --- |
| Mouse wheel scope | Partly. Leaving the scroll area removes every global `<MouseWheel>` binding, including one set by another component. Double scrolling is not reproduced (one notch scrolls three units once). Closing the workspace releases the binding, nothing leaks. | `_wheel_on`/`_wheel_off` use `bind_all`/`unbind_all` | Glide `glide_bento.settings_view` (generic) | None needed today: STEPS has no other `bind_all` consumer | Bind to the view's canvas and descendants, or restore the previous binding on leave. Acceptance: a pre-existing `bind_all` survives Enter/Leave; nested scroll areas and a second window scroll independently. | Fixed in Bento 0.11.0, adopted 2026-12-25. Marker removed, real assertion active |
| Choice labels | Not a defect for STEPS: all eight choice settings render localised, unique names in German and English, store stable ids, and show the default name after reset. The raw-id list of the built-in control is only reachable through the workaround. | Built-in control lists ids above four options | Glide (generic) | `labeled_choice` renderer for every choice above four options | Show `choice_labels` in the built-in control. Acceptance: same assertions without a host renderer. | Open upstream, mitigated in STEPS and tested |
| Header at narrow widths | Yes, at the 480 px compact minimum: German title and search entry touch (gap 0), English placeholder touches the title. At the 860 px normal minimum the gap is at least 16 px. The 520 px figure of E13-A is not the STEPS limit. | `pack` header with fixed-width entry, no shrink or wrap | Glide (generic) | None; no minimum-width increase | Let the search entry shrink or wrap below a width threshold. Acceptance: gap of at least 8 px at 480 px in German and English. | Fixed in Bento 0.11.0, adopted 2026-12-25. Search sits below the title; marker removed |
| Unlisted workspaces | Not a defect for STEPS: settings are absent from the list and the Tab cycle, return to the previous workspace works, saved sidebar preferences are unchanged. | `WorkspaceRegistry` has no `listed=False` | Glide (generic) | `_SettingsUnlistedRegistry` adapter | Supported `listed=False` honoured by `ordered()` and `neighbour()`. Acceptance: the adapter can be deleted without a behaviour change. | Open upstream, adapter kept |

Test pinning: the two reproduced defects are not marked with `unittest.expectedFailure`, because that decorator also hides setup errors (`TclError`, `AttributeError`, missing widgets, workspace initialisation). `known_defect` in `tests/test_settings_framework_defects.py` runs preparation and explicit preconditions (binding registered, window at the compact minimum, title and entry laid out) outside the exception. Only the single assertion that expresses the defect may fail. When it stops failing, the test fails with "documented defect no longer reproduces", so a qualified fix forces removal of the marker. The suite reports these tests as passed, not as expected failures.

| | A: global wheel binding | B: compact header |
| --- | --- | --- |
| Reproduction | `bind_all("<MouseWheel>")` by another component, then `<Enter>`/`<Leave>` on the settings canvas | Window at 480 px compact minimum, settings open, German and English |
| Cause | `_wheel_off` calls `unbind_all` | Fixed `pack` header without shrink or wrap |
| Component | `glide_bento.settings_view.SettingsView` | same |
| Platforms | Reproduced on macOS, Tk 9.0; logic is platform independent. Windows and Linux use other event names, not separately measured | Reproduced on macOS only; font metrics differ per platform |
| Productive impact in STEPS | None today: no other `bind_all` consumer | Cosmetic touching of title and search at the narrowest window |
| Severity | Low | Low |
| Workaround | None needed | None; no minimum-width increase |
| Merge relevance | Owner decision on a known exception | Owner decision on a known exception |
| Release relevance | Must be resolved or accepted before a release that adds a global wheel consumer | Resolve or accept before release |
| Canonical work order | [GLIDE_WORK_ORDER_E13B.md](GLIDE_WORK_ORDER_E13B.md) | same |

| | E: licence view wrap |
| --- | --- |
| Reproduction | Window at the 480 px compact minimum, *Licence and Premium* open, German and English |
| Cause | `glide_bento.license_view.LicenseView` labels use a fixed `wraplength=520` and are not tied to the available width |
| Component | `glide_bento.license_view` (generic) |
| Platforms | Reproduced on macOS, Tk 9.0 |
| Productive impact in STEPS | Text of the framework licence block is clipped in compact windows; STEPS's own rights card wraps correctly since E13-C |
| Workaround | None; no minimum-width increase |
| Proposed fix | Follow the real width (`<Configure>`) like `glide_bento.marketing`. Acceptance: no label wider than its container at 480 px, both languages |
| Status | Open. Pinned by `known_defect` (finding E); not part of [GLIDE_WORK_ORDER_E13B.md](GLIDE_WORK_ORDER_E13B.md) until Glide accepts it |

A separately executable Glide work order for the two generic defects A and B is in [GLIDE_WORK_ORDER_E13B.md](GLIDE_WORK_ORDER_E13B.md). Both are fixed as of checkpoint `c4f322ae`.

## Consolidated consumer findings G1–G5 · fixed in `0.27.1` / `0.16.2`

Verified on checkpoint `0c663925` with Linux, Python 3.12, Tk 8.6 and artificial data. The former `known_defect` pins are direct assertions now. Each of them fails on the previous pin `93c5cccf` and passes here. Windows, macOS and Tk 9 are covered by CI only, personal acceptance is open.

| Finding | Result on this checkpoint | Regression |
| --- | --- | --- |
| G1 settings scrollbar gap | Header and category card share the right edge, the scrollbar sits in the outer margin | `test_empty_bento_header_and_settings_scrollbar_keep_shared_edges` |
| G2 empty Bento header | Not mapped, reserves 0 px. The start page begins at 16 px instead of 17 px | same test, `test_workspaces_and_dock_follow_canonical_glide_bento_spacing` |
| G3 narrow scrollbar | `BentoViewport` delegates to `place_in_margin()` | `test_scrollbar_gutter_interaction_focus_and_no_layout_jump` |
| G4 search trace | Released on destroy. After 60 open/close cycles 0 settings views stay alive, 60 before | `test_settings_lifecycle_releases_host_callbacks_and_search_trace` |
| G5 radio options | Wrap inside their row at 1000, 640 and 480 px, German and English, large font | `test_settings_compact_radio_options_stay_unclipped` |

The earlier G5 pin compared every option with the row of the first setting and would have kept failing after the fix. The test now checks each row on its own.

`shell_uebernehmen.py` now catches a failure during the write, restores both packages itself and exits non-zero. `--host-auslassen research` skips the archived file without Python content that used to abort the adoption. `_SettingsUnlistedRegistry` stays: `Workspace(listed=False)` leaves `ordered()` and `ids()` unchanged. `labeled_choice` stays as well.

## Closed windows kept alive · checkpoint `eddaa0e1` (Shell `0.27.2`)

Measured on 2027-01-01 with Linux, Python 3.12, Tk 8.6: open a toplevel, close it, run `gc.collect()`, check a weak reference.

| Source | State | Regression |
| --- | --- | --- |
| `ScrollRouter` left the Tcl command of the rejected `<TouchpadScroll>` binding behind under Tk 8.6 | Fixed in Shell `0.27.2` | `test_closed_toplevel_with_scroll_router_is_released` |
| `BentoViewport` (STEPS) never deleted the commands of its class bindings | Fixed in STEPS | `test_closed_toplevel_with_viewport_is_released` |
| G6: `SearchField` adds a write trace to its variable and never removes it, so each closed window with a search field stays in memory (component gallery, action picker, example library) | Open. Reported to Glide, not part of Glide 1.4.6. Removing the trace on `<Destroy>` releases the window. No local change to the pinned copy | `known_defect` in `test_closed_toplevel_with_search_field_stays_alive` |

Every other component of the Shell and Bento showcase catalogs released its window in the same check.
