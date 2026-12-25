# E07-A stage A: framework adoption from Glide 1.4.1

The owner approved this adoption for STEPS on 2026-12-25. It is implemented on a branch and not integrated. Merge authorization and native acceptance are open. AI-assisted.

## Adoption

| | Before | Now |
| --- | --- | --- |
| Checkpoint | `240d2b60…` | `c4f322ae26da1d21b410c47d52525995ed097c2180b85c2d8c5e2cf5adadb4dd` |
| Glide source | `3c43321b…` | `effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643` (v1.4.1) |
| Shell / Bento | 0.17.0 / 0.8.0 | 0.23.2 / 0.11.0 |
| Glide system | V1.131.0 | V1.141.21 |

Base is STEPS main `c545416175f9aef53799aeb06d466528d68c87a7`. The checkpoint tool `shell_uebernehmen.py` ran on a staging copy of `app`, `src`, `design`, `glide_shell` and `glide_bento`, because its host scan stops at a non-Python file under `research/STEPS_Bibliothek/`. Both packages were copied back unchanged. Hashes are in the [integration manifest](../../../GLIDE_INTEGRATION_MANIFEST.json).

## Host changes

- `place_dialog` in [`app/ui/theme.py`](../../../app/ui/theme.py) centres a dialog over its owner and keeps title bar and content above the taskbar. The shell's `SCREEN_RESERVE` is scaled with the display. An owner on another monitor keeps Tk's own limits.
- The component gallery and the action picker use it instead of a fixed size.
- Tests follow the new versions and file counts. The two `known_defect` markers for the global wheel binding and the compact settings header are gone; the real assertions now run ([upstream requests](../../governance/glide/UPSTREAM_REQUESTS.md)).
- Musical logic, settings keys, project format and MIDI behaviour are unchanged.

Measured at 1280×720 with a 1000×600 main window at 100/40, without a window manager:

| Dialog | Before | Now |
| --- | --- | --- |
| Component gallery (900×690), lower edge | 690 px | 637 px |
| Action picker (575×460), position | top left corner | centred over the main window |

## Checks

Linux, Tk 8.6, Python 3.12, Xvfb, artificial data, full Git history.

| Check | Result |
| --- | --- |
| Complete suite, 133 modules in four parallel processes | 1,346 tests, 8 skips. One failure before the commit: `test_shell_checkout_contract` compares the working tree with the committed manifest. It passes on the committed state. |
| Shell and Bento self-tests (part of the suite) | 16/16 each |
| `scripts/check_glide_integration.py` | passed |

In a preliminary Linux measurement, opening the settings took 69 to 77 ms instead of 35 to 37 ms, and startup 232 to 246 ms instead of 208 to 222 ms. Windows and macOS are not measured.

## Open

- GitHub checks: see the pull request.
- Native visual and interaction acceptance on Windows (100 to 200 %) and macOS, second monitor, screen reader.
- Visual acceptance of the framework changes: left-aligned navigation, rounded sidebar, settings as Bento cards, inset focus ring. With the keyboard dock visible, a 1100×760 window leaves about 260 px of scroll height in the settings. The owner decides whether that is enough or the dock should hide there.
- Settings action row at the 480 px compact minimum: *Close* is hidden in German (as before the adoption) and now clipped in English. Reported to Glide as finding F in the [upstream requests](../../governance/glide/UPSTREAM_REQUESTS.md); not worked around in STEPS.
- Native packages with catalogue, logos and licence.

## Rollback

Revert the pull request. User data is not affected because no format changes.
