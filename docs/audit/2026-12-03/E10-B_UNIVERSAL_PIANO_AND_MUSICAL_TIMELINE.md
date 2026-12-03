# E10-B – Universal Piano and Musical Timeline

**Status:** historical implementation and verification record for PR [#283](https://github.com/n05a-design/steps/pull/283), merged after dependency PR [#282](https://github.com/n05a-design/steps/pull/282). E10-A and E10-B are now on `main`; this report records the earlier feature-branch baseline and does not claim release approval. The tempo-map gap below was subsequently addressed by E10-B.1; see [`E10-B1_INTEGRATION_AND_TEMPO_INTEGRITY.md`](E10-B1_INTEGRATION_AND_TEMPO_INTEGRITY.md).

## Scope delivered

- Extends the existing `KeyboardDock`, `KeyboardWorkbench`, and `PianoKeyboardCanvas`; it does not add another keyboard engine.
- Keeps the dock in the app shell across workspace switches, spanning available width and using the existing lower-fifth layout target. The dock displays current key/chord or empty/preview context.
- Adds the reusable `ChordKeyboardDiagram` for compact C-to-C diagrams. It uses existing chord/scale domain data, labels root/chord/scale membership without relying on colour alone, and repeats C at the upper boundary. The dock separately shows selected-chord context and transient held-key feedback.
- Updates the shared `PianoRoll` and its consumers to use actual MIDI voicings, chord-derived spellings, event ticks/durations, PPQ, meter and session BPM. It shows an explicit empty state, tempo, musical bar/beat positions, readable note names, and a distinct selected-event outline.
- Keeps preview rendering read-only. The changes do not add playback, a soundfont, live MIDI, a second theory engine, or project-schema migration. English/German UI strings are added to the existing catalogs; music notation remains controlled by `INT`/`DE`, independently of UI language.

## Data and architecture boundary

The note rows are calculated by the existing progression/voicing APIs and label adapter. The view does not reconstruct chords or infer inversions. Start positions and lengths come from the stored chord-event timings, including gaps and overlaps.

**Tempo-map gap at the E10-B baseline (historical):** project storage recognized and persisted `time_settings.tempo_points`, but that implementation of `ProgressionSession` loaded only `tempo_bpm` and wrote one point at tick zero. Consequently a multi-tempo project opened and saved through the session lost later tempo points. Its ruler's bar/beat positions remained PPQ/meter-based, but elapsed-time conversion used the single session BPM for the full range. E10-B introduced neither a new persistence structure nor a migration.

**Follow-up outcome:** E10-B.1 makes the tempo map session-owned and undoable, preserves normalized points through load/save, retains a scalar BPM mirror at tick zero, and uses piecewise tempo conversion for elapsed time. The existing project fields were sufficient, so no schema migration was needed. See the linked B.1 report for regression, CI and artifact evidence.

## Validation evidence

| Check | Result |
|---|---|
| `STEPS_REQUIRE_DESKTOP_TK=1 python3 -B -m unittest discover -s tests -p test_universal_instrument.py` | **Passed** — 7 tests, native Tk required |
| `python3 -B -m unittest discover -s tests -p test_glide_ecosystem.py` | **Passed** — 7 tests |
| `python3 -B -m unittest discover -s tests -p test_keyboard_domain.py` | **Passed** — 32 tests |
| `python3 -B -m unittest discover -s tests -p 'test_*.py'` | Historical report recorded 1,184 tests and 7 skips, but the original raw unittest summary was not preserved. The manual CI run skipped the Python matrix. Do **not** interpret this historical count as 1,184 passes; use the B.1 report for fresh, evidenced statistics. |
| `python3 -B -m py_compile app/ui/keyboard_dock.py app/ui/keyboard_view.py app/ui/piano_roll.py app/ui/main_window.py app/ui/guided_composition.py app/ui/harmony_workspace.py app/ui/harmonic_map_dialog.py app/ui/chord_types_dialog.py app/ui/ecosystem.py app/ui/voice_leading_lab_dialog.py tests/test_universal_instrument.py` | **Passed** |
| `python3 -B -m json.tool app/locales/en.json >/dev/null && python3 -B -m json.tool app/locales/de.json >/dev/null` | **Passed** |
| `python3 -B scripts/check_glide_integration.py` | **Passed** — snapshot bytes, packages, catalog, skills, adapters, layers, versions |
| `python3 -B -m glide_shell.selftest` | **Passed** — 16/16 |
| `python3 -B -m glide_bento.selftest` | **Passed** — 16/16 |
| macOS development bundle build and resource/signature verification | **Passed** — built from clean code commit `0b75a7d`, Python 3.14.5, Tk 9.0.3, PyInstaller 6.22.3, arm64; archive re-extracted and verified, packaged headless EN/DE starts passed |
| Repository structure CI on E10-B head `2cd9d53` | **Passed** — push run [47055631396](https://github.com/n05a-design/steps/actions/runs/47055631396) and PR run [47055714170](https://github.com/n05a-design/steps/actions/runs/47055714170); PR run executed the root test suite |
| Manual Python Tests & Verification Suite (`profile=pr`) on `2cd9d53` | **Partial by workflow design** — [run 47055965735](https://github.com/n05a-design/steps/actions/runs/47055965735): continuous technical music validation and external three-comparator validation passed. The Python matrix, desktop UI matrix, and several push/PR-only jobs were skipped for `workflow_dispatch`; this run is not complete PR CI. The earlier local full-suite count is not backed by a retained raw summary. |
| Manual Native Development Builds on `2cd9d53` | **Passed** — [run 47055965881](https://github.com/n05a-design/steps/actions/runs/47055965881); macOS, Windows x64, and Ubuntu 24.04 x86_64 portable builds and verifiers passed |

## Artifacts and acceptance

- Screenshot reference: native CUA capture embedded in this session — `STEPS-Dev`, English Home, empty progression, 1024 × 752; it shows the full-width dock and “C major · No chord selected”. The capture is session evidence and is not committed as a binary.
- Development artifacts: `~/Library/Application Support/STEPS/Owner Acceptance/E10-B/STEPS-Dev-macos-arm64-0b75a7d.zip` (SHA-256 `3fc138b0e09edce071e0f2f032c3c058e1df2b95129ce7ed93db45157e1dd147`), `STEPS-Dev-verification-0b75a7d.json`, and the embedded app executable SHA-256 `addab547cf3930ec3ebd986f75baffa094a3835a3428c905686afb62f1702cb4`. The artifact was verified both before and after archive extraction. It is locally ad-hoc-signed, not a public release or notarized installer.
- Cross-platform artifact downloads are retained for 14 days from [workflow run 47055965881](https://github.com/n05a-design/steps/actions/runs/47055965881): `steps-dev-macos-47055965881`, `steps-dev-windows-x64-47055965881`, and `steps-dev-linux-ubuntu-24.04-x86_64-47055965881`.
- Music validation artifacts are retained for 14 days from [workflow run 47055965735](https://github.com/n05a-design/steps/actions/runs/47055965735): `continuous-music-validation-47055965735` and `music-external-47055965735`.
- E10-A PR [#282](https://github.com/n05a-design/steps/pull/282) merged before E10-B PR [#283](https://github.com/n05a-design/steps/pull/283); both are on `main`. E10-B.1 is a separate follow-up against current `main`, not a rewrite or duplication of either merged PR.
- Human gates remain open: owner/product acceptance; music-theory review of musical spellings and timeline semantics; design review for small-window and theme behavior; native accessibility and screen-reader acceptance; independent macOS/Windows/Linux artifact review. Automated tests are not substitutes for these approvals.
