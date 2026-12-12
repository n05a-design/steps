# Glide work order: SettingsView wheel scope and narrow header

Target repository `n05a-design/glide-to-do`, package `glide_bento` (`settings_view.py`). Prepared by STEPS E13B; not executed from STEPS. Evidence: [UPSTREAM_REQUESTS.md](UPSTREAM_REQUESTS.md#e13-b-qualification-of-the-settingsview-and-workspace-findings) and `tests/test_settings_framework_defects.py` in STEPS.

1. **Wheel scope.** Replace `bind_all`/`unbind_all` in `_wheel_on`/`_wheel_off` with bindings on the canvas, the content frame and their descendants (or restore the previous global binding on leave). Acceptance: a global `<MouseWheel>` binding set before `Enter`/`Leave` is unchanged afterwards; one notch scrolls once; nested scrollable pages and a second toplevel are unaffected; no binding remains after `destroy()`.
2. **Narrow header.** Make the search entry shrink or wrap below a width threshold. Acceptance: title and search entry are at least 8 px apart at 480 px window width in German and English at the default font scale, and still fit at the largest font scale without overlap.
3. Add both cases to the Bento self-test, raise `BENTO_VERSION`, and publish a new checkpoint through the normal Glide process. STEPS adopts it only through a separately authorised checkpoint.
4. Optional, same release: show `choice_labels` in the built-in choice control and add `Workspace.listed=False`; afterwards STEPS removes `labeled_choice` and `_SettingsUnlistedRegistry`.
