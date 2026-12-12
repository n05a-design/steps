# E13-C interaction quality: evidence

Base: `main` `0d92ebf8` (PR #327). Framework checkpoint `240d2b60` is unchanged; Glide `main` is still `28f17bac`, so no successor checkpoint exists and P1-A (adoption) did not apply. Evidence class for everything below: **automated evidence** and **agent observation** on macOS, Python 3.14.5, Tk 9.0. None of it is a personal owner acceptance, an independent music review or a DAW check.

## Defects found and fixed in STEPS (host layer)

| ID | Observation before | Cause | Fix | Regression |
| --- | --- | --- | --- | --- |
| E13C-01 | Unsaved settings were dropped silently when the sidebar, a shortcut or the menu left the settings page; quitting did not ask about them either. | `SettingsPanel.on_close` reverts the draft; only the panel's own close button asked. | `SettingsPanel.confirm_leave()`; `StepsMainWindow._guarded_show` asks once before leaving edited settings (save, discard or stay; a failed save stays), and `_on_close` asks about settings before the project question. No new persistence. | `tests/test_settings_leave_guard.py` |
| E13C-02 | A scrollable `Listbox`/`Text` inside a `BentoViewport` scrolled together with the surrounding page (one notch moved both). | The viewport's wheel tag ran after the widget's class binding without checking whether the widget had already scrolled. | `BentoViewport._inner_scroll_owns`: the inner widget keeps the gesture while it can move in that direction and hands over at its edge. Wheel, Button-4/5 and Tk 9 `<TouchpadScroll>` share the rule. | `tests/test_scroll_routing.py` |
| E13C-03 | At the 480 px compact minimum the four rights paragraphs of the licence page were wider than the card (fixed `wraplength=520`) and clipped. | Fixed pixel wrap instead of the real width. | `_wrap_to_available_width` follows the label's actual width minus its own inset. No licence text or decision changed. | `tests/test_product_pages.py` |

Not defects (checked, no change): failed or unsupported project opens leave chords, revision, dirty flag and path unchanged; a failed save into a read-only folder reports one error and keeps the dirty state (`tests/test_project_failure_states.py`); repeated workspace switches keep a foreign global wheel binding; a destroyed viewport leaves no class binding; Reference progression A (save, reopen, MIDI export from Composition) and the PROG-001 link for C–G–Am–F already have end-to-end tests in `tests/test_glide_ecosystem.py`.

## Framework findings (Glide, not changed here)

A (wheel `bind_all`/`unbind_all`) and B (compact header) stay open and pinned by `known_defect`; C and D stay mitigated. New finding **E**: `glide_bento.license_view.LicenseView` wraps its text at a fixed 520 px and is clipped at 480 px. It is pinned by `known_defect` in `tests/test_settings_framework_defects.py` and listed in [UPSTREAM_REQUESTS.md](../../governance/glide/UPSTREAM_REQUESTS.md). STEPS keeps no copy of that view and raises no minimum width.

## Still open (not covered by this evidence)

Personal owner acceptance (N6, P7, P8 below and the earlier IDs), independent music review (OA-0037), human DE/EN language review (OA-0039), native screen-reader acceptance, DAW imports in two applications (external check `NOT_RUN`), a native build of the new source commit.
