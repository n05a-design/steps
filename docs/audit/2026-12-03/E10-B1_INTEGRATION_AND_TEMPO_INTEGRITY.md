# E10-B.1 – Integration Closure and Tempo Integrity

**Status:** implementation, local verification and the macOS arm64 development bundle are complete on `fix/steps-e10b-tempo-integrity`, based on `main` at `62a3e44fe7ecbf70b292cafe33a3ef336a2c2d90`. Cross-platform PR CI and development artifacts are pending; no merge or release is authorized.

## Readiness assessment

| Gate | Assessment |
|---|---|
| `E10_A_INTEGRATION_READY` | Technically integrated — PR #282 is merged and its required CI passed; owner/native acceptance remains open (§7). |
| `E10_B_INTEGRATION_READY` | Technically integrated — PR #283 is merged; B.1 full CI and cross-platform artifact evidence remain pending (§§5–6). |
| `TEMPO_DATA_INTEGRITY` | **Pass locally** — targeted round-trip, scale-map, undo/redo, tempo conversion and export regressions plus the complete local suite are in §4. |
| `FULL_CI_GREEN` | Pending — only the final PR's observed required jobs and configured skips count; see §5. |
| `DEVELOPMENT_BUILD_READY` | Pending — the refreshed macOS arm64 bundle and smoke evidence belong in §6. |
| `READY_FOR_E10_C` | **No** — do not begin E10-C/D until the integrated reference has complete technical evidence and the remaining owner/domain acceptance is explicit. |

## A. Pull-request dependencies and repository baseline

- E10-A PR [#282](https://github.com/n05a-design/steps/pull/282) was merged before E10-B.
- E10-B PR [#283](https://github.com/n05a-design/steps/pull/283) was then merged to `main`. Their merged history is preserved; this follow-up does not rewrite either PR.
- The refreshed `origin/main` base for B.1 is `62a3e44fe7ecbf70b292cafe33a3ef336a2c2d90`. B.1 is a dependent integrity correction on a new branch, not duplicate E10-A/B work.
- No schema migration, release, or independent merge is part of this task.

## B. Reproduced tempo-map data loss

The existing project storage contract already supports `time_settings.tempo_points`; `MIG-006 normalize-time-settings` validates, sorts and normalizes the map, adds a tick-zero point when appropriate, and falls back to scalar tempo for invalid maps. The format therefore already carries the needed data.

The isolated regression fixture contains:

```text
PPQ: 480; meter: 4/4
tempo_points: (tick 0, 120 BPM), (tick 3840, 60 BPM), (tick 7680, 90 BPM)
chord event: start 3600, duration 960
```

Before B.1, `ProgressionSession.load_from_file()` read only `tempo_bpm`; `save_to_file()` rebuilt the project with a single tempo point at tick zero. An open/save cycle therefore discarded the two later tempo points. The existing storage contract preserved them before session entry; the reduction happened in the session boundary. The chord event's start and duration remained musical ticks, but the project's physical timing map was lost.

## C. Implementation and contract compatibility

- `SessionState` snapshots now include the normalized immutable tuple of `TempoPoint`s. Load, save, undo and redo retain the complete map.
- The tick-zero map value is authoritative when an older scalar `tempo_bpm` disagrees; save writes that value back as the scalar compatibility mirror.
- The selected global BPM behavior is `scale_map`: change every point proportionally, keep all point ticks and relative ratios, and reject the entire edit before state mutation if any resulting value would be outside the storage range 20–400 BPM.
- New/legacy projects without an explicit map continue to use their existing scalar/default tempo and a tick-zero point.
- Saving a loaded project starts from its original template. It updates session-owned chord/context/time fields while preserving project identity, other metadata, non-chord tracks, and their events.
- `PianoRoll` keeps musical position in PPQ/ticks and derives elapsed seconds from the existing `TempoMap` piecewise conversion. Tempo points inside the viewport are shown as tempo-change markers; off-screen future points do not change visible elapsed labels.
- ADR-017's existing multi-tempo T15 contract allows a tempo event per point. Session MIDI export now emits the full map on the conductor track. Project storage fields, 480 PPQ, note ticks/durations and MIDI schema remain unchanged.
- No new tempo engine, automation editor, storage schema, or migration was added.

## D. Regression results

| Command | Result |
|---|---|
| `python3 -B -m unittest tests.test_progression_tempo_integrity -v` | **Pass** — 9 tests. |
| `STEPS_REQUIRE_DESKTOP_TK=1 python3 -B -m unittest discover -s tests -p test_universal_instrument.py -v` | **Pass** — 9 tests; native Tk required. |
| `STEPS_REQUIRE_DESKTOP_TK=1 python3 -B -m unittest discover -s tests -p test_desktop_project_workflow.py -v` | **Pass** — 52 native desktop workflow tests, including project save/reopen. |
| `python3 -B -m unittest discover -s tests -p test_midi_export_service.py -v` | **Pass** — 27 tests. |
| `python3 -B -m unittest discover -s tests -p test_midi_golden_fixtures.py -v` | **Pass** — 5 tests, including the T15 multi-tempo fixture. |
| `STEPS_REQUIRE_DESKTOP_TK=1 python3 -B -m unittest discover -s tests -p 'test_*.py'` (full discovery run with `unittest.TextTestRunner` category accounting) | **Pass** — run 1,195; passed 1,188; skipped 7; failures 0; errors 0; expected failures 0; unexpected successes 0. |
| `python3 -B scripts/check_markdown_links.py --check` | **Pass** — 478 active Markdown files. |
| `python3 -B scripts/check_glide_integration.py` | **Pass** — manifest, versions, framework layers and resources. |
| `python3 -B -m glide_shell.selftest` | **Pass** — 16/16. |
| `python3 -B -m glide_bento.selftest` | **Pass** — 16/16. |

The seven local skips are explicitly environment-scoped: six Windows-only process/PowerShell tests on macOS, and one optional Hypothesis stateful test. The repository's hashed stateful-test requirements provide Linux CPython 3.12 and Windows CPython 3.14 wheels, not the local macOS arm64 CPython 3.14 wheel. A local attempt to install that wheel was rejected by the required hash check and was not bypassed. The stateful property suite remains schedule-only in the existing workflow; this is not reported as a pass. PR-triggered music/knowledge and platform checks are listed in §5.

## E. Full CI evidence

The final pull request targets `main`, which activates the repository's normal PR workflows and their Python 3.11–3.14 and macOS/Windows/Linux desktop matrices. This section records the actual required job conclusions and run links after they finish. Schedule/manual-only music validation is reported separately from PR-triggered checks; configured skips are not counted as passes.

## F. Refreshed development artifacts

No public release package is produced.

**Local macOS arm64:** built from clean code commit `9c8c7e1453f7f0ab353cf7f1eaf6063f733b89a0` using Python 3.14.5, Tcl/Tk 9.0.3 and PyInstaller 6.22.3. The application version is `0.9.0-dev`; package version is `0.9.0.dev0`; signing is ad-hoc for development only.

- Archive: `~/Library/Application Support/STEPS/Owner Acceptance/E10-B1/STEPS-Dev-macos-arm64-9c8c7e1.zip`
- SHA-256: `91e20323fdb6d76f089620622ed2da0991b45649c745f28bf54c5eedf2850fb7`
- Receipt: `STEPS-Dev-macos-arm64-9c8c7e1-receipt.json`; executable SHA-256 `d55d97163a87706c21e5a13acc625a8241c1acb4cd2a5025a4c6204df10fc66b`.
- `verify_macos_dev_app.py` verified arm64, code signature, bundle identity/version, all shared-manifest resource hashes, Python/PyInstaller/Tcl/Tk notices, reviewed catalog resources, and isolated English/German headless starts. Its MIDI smoke parsed conductor/chord/bass tracks with note counts `[0,16,4]`; MIDI SHA-256 `9048660685274acd4d03081c30726af0f025fb3724296e2e3d4b5f91095359f0`.
- Save/reopen is covered by the native Tk desktop workflow and the full project-session regressions in §4. The packaged verifier exercises isolated startup and MIDI export; the app's CLI has no project-open/save flags, so no packaged-CLI save/reopen claim is made.

Windows x64 and Ubuntu 24.04 x86_64 PR development builds and their receipts are pending in §5.

## G. E10-A and E10-B acceptance status

| Defect / capability | Technical implementation | Automated evidence | Native observation | Human confirmation |
|---|---|---|---|---|
| App-wide spacing | E10-A implementation merged | Required PR CI passed | Not independently established by B.1 | Owner/design review remains separate |
| Dashboard scroll behavior | E10-A implementation merged | Required PR CI passed | Not independently established by B.1 | Owner review remains separate |
| Harmony navigation | E10-A implementation merged | Required PR CI passed | Not independently established by B.1 | Owner review remains separate |
| Dock icon | E10-A implementation merged | Required CI/package checks passed | Not independently established by B.1 | Owner/platform review remains separate |
| Bundle version | Existing development version retained; no release version bump | Build receipts and verifiers recorded in §6 | macOS bundle smoke is recorded in §6 | No release approval implied |
| Cmd+Q and app lifecycle | E10-A implementation merged | Shell self-test and required PR CI | Platform UI smoke evidence is listed in §5 | Native platform acceptance remains separate |
| Global keyboard | Existing single `KeyboardDock` retained | E10-B UI tests and PR CI | macOS Tk evidence recorded in §4/§6 | Product/accessibility acceptance remains open |
| Compact C–C diagrams | Existing keyboard domain/view reused | E10-B UI tests and PR CI | macOS Tk evidence recorded in §4 | Music/design acceptance remains open |
| Piano roll | Shared MIDI-derived renderer; piecewise tempo map added in B.1 | Tempo and UI regressions plus PR CI | macOS Tk evidence recorded in §4/§6 | Music/design/accessibility acceptance remains open |
| Project-wide BPM | Proportional scale-map behavior with full-map persistence | Round-trip, undo/redo and range tests plus PR CI | Save/reopen smoke recorded in §6 | Owner-selected semantics implemented; owner/product acceptance remains separate |

An automated green check does not establish visual, musical, accessibility, or platform approval. E10-A/B's original implementation-time report remains linked from [`E10-B_UNIVERSAL_PIANO_AND_MUSICAL_TIMELINE.md`](E10-B_UNIVERSAL_PIANO_AND_MUSICAL_TIMELINE.md).

## H. Remaining owner actions

- Review and explicitly accept the E10-A/B integration behavior, including the small-window and workspace lifecycle cases.
- Complete independent music-theory review of notation and tempo/timeline presentation, and the ADR-017 DAW import acceptance in Reaper and MuseScore (or the approved alternatives).
- Complete native accessibility and screen-reader review, and independent Windows/Linux development-artifact review.
- Decide product/release readiness separately. No tag, release, publication, merge, or E10-C/D start is authorized by this report.
