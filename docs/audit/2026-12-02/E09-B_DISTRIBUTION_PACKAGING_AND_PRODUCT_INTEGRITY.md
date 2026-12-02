# E09-B Distribution, Packaging and Product Integrity

Date: 2026-12-02

## A. Repository

- Starting SHA: `460a91b65583737784e01a77d2b9dde08aef353e`
- Origin/main SHA: `460a91b65583737784e01a77d2b9dde08aef353e`
- Feature branch: `ishayei-feat-steps-e09b-distribution-packaging`
- Branch was created from the clean post-merge `origin/main` state.
- App source commit recorded by the build receipt: `a667b92442624291b78578f06c9b134f0d06dbb8`.
- Worktree status: clean after this closure record; seven local commits ahead of `origin/main`.
- No open PR targets this branch; it has not been pushed or merged.
- The latest main-branch Python verification, repository structure, and pilot-review workflows passed on `460a91b65583737784e01a77d2b9dde08aef353e` (runs `46823554283`, `46823554301`, and `46823554281`). No CI run exists for this local feature branch.

## B. Product Integrity

### Variation lifecycle

- **Reproduction:** Confirmed that creative variation state was not consistently cleared for every project mutation. Harmonic and keyboard mutations also needed one centralized invalidation path.
- **Cause:** The controller mixed direct `_variation = None` assignments with `invalidate_musical_preview()` calls and did not always notify preview listeners.
- **Correction:** Added `_mutate_project()` as a controller-level project-mutation boundary. Project chord/context/timing mutations now clear transient previews and notify preview listeners; harmonic insert/replace preserve the selected harmonic preview while clearing an active creative variation.
- **Files:** `app/ui/session_controller.py`, `app/ui/harmony_workspace.py`, `app/locales/en.json`, `app/locales/de.json`, `tests/test_harmonic_map.py`.
- **Regression:** Added controller coverage for all project chord mutations and voice-leading-style preservation. The full harmonic map controller suite passes.
- **UI correction:** `_refresh_preview()` now clears stale rolls, clears stale detail text, disables Apply and Discard, and restores a normal preview state. Create enables valid actions; Apply and Discard disable after their action.
- **Layout correction:** The Harmony Workspace context and variation controls are split into primary and secondary rows, keeping preview and Apply/Discard actions in a separate reachable row.
- **Remaining limitation:** Real on-screen visual verification and screenshots were not executed in this turn.

### Error communication

- Preview creation and application failures now use localized English/German variation error text and clear stale detail content. Technical exceptions remain available to logging and test diagnostics.

## C. Distribution

| Platform | Architecture | Artifact | Build | Start | Verification | Hash |
|---|---|---|---|---|---|---|
| macOS | arm64 | `STEPS-Dev-macos-arm64.zip` | PASS | PASS | PASS, including verification after archive extraction | `c75923932c3c7082f59fc38ca242894ebccc26f30087ba807b7507c6a4dd2003` |
| macOS | arm64 | `STEPS-Dev.app` executable | PASS | PASS | PASS | `be92dd75838faea79ae33da53d8c8dc6e65159ad1f3573595dea7937c6e83c72` |
| Windows | x64 | Portable build script | NOT_RUN | NOT_RUN | NOT_RUN | N/A |
| Linux | Ubuntu 24.04 x86_64 | Native portable build | NOT_RUN | NOT_RUN | NOT_RUN | N/A |

The macOS executable hash is SHA-256. The ZIP is a separate archive hash and is not a byte-reproducibility claim. These files are local development artifacts, not public releases.

### macOS build evidence

- Python: `3.14.5`
- Tcl/Tk: `9.0.3`
- PyInstaller: `6.22.3`
- Platform: macOS `27.2.1`, arm64
- Bundle ID: `de.n05a.steps.dev`
- Build environment: isolated Python virtual environment with the pinned native build requirements
- Verification: isolated EN and DE headless starts, reviewed catalog loaded, MIDI export parsed
- MIDI export notes by track: `[0, 16, 4]`
- MIDI export hash: `9048660685274acd4d03081c30726af0f025fb3724296e2e3d4b5f91095359f0`
- Source commit: `a667b92442624291b78578f06c9b134f0d06dbb8`; tracked source clean.
- Build timestamp: `2026-12-02 12:49:40 +0100`.
- Archive size: `12,849,319` bytes; app bundle size: approximately `31 MB`.
- Durable local bundle: `/Users/shaye/Library/Application Support/STEPS/Owner Acceptance/E09-B/STEPS-Dev.app`
- Durable local archive: `/Users/shaye/Library/Application Support/STEPS/Owner Acceptance/E09-B/STEPS-Dev-macos-arm64.zip`
- Receipt: `/Users/shaye/Library/Application Support/STEPS/Owner Acceptance/E09-B/STEPS-Dev-build-receipt.json`
- App Bundle ID: `de.n05a.steps.dev`; 39 allowlisted runtime resources and four license notices.
- The license notices are added before the bundle receives an ad-hoc signature. Signature verification passed both in the staged bundle and after extracting the final ZIP. This is not Developer ID signing or notarization.

## D. Native App

- The existing macOS bundle pipeline was used rather than replacing the packaging system.
- Actual package start path: `/Users/shaye/Library/Application Support/STEPS/Owner Acceptance/E09-B/STEPS-Dev.app`
- The final bundle was opened with `--language de`; the packaged process was confirmed running.
- Automated isolated package smoke passed without `PYTHONPATH` or repository checkout access.
- Ten Golden MIDI files and six DAW import probes are copied to the durable acceptance folder; all existing SHA-256 manifests pass.
- Human visual review, owner keyboard/accessibility review, VoiceOver review and independent DAW imports remain NOT_RUN.

## E. Verification

- Final regression at `a667b92442624291b78578f06c9b134f0d06dbb8`: `1172` tests, `OK`, `7` skipped.
- Native macOS Tk entrypoint and dialog workflows each passed in separate Python processes.
- `python3 -B scripts/check_glide_integration.py`: PASS
- `python3 -B -m glide_shell.selftest`: `16/16`
- `python3 -B -m glide_bento.selftest`: `16/16`
- `git diff --check`: PASS
- Distribution resource contract tests: `3/3`; macOS package integrity regression: PASS.
- macOS bundle verifier and extracted-archive verifier: PASS.
- Framework snapshot and integration manifests remain intact.

## F. Governance

- Development version remains `0.9.0-dev`.
- Python package version remains `0.9.0.dev0`.
- macOS ad-hoc signature is not public signing or notarization.
- Windows and Linux native builds require their own runner/host environments.
- The existing Windows portable script is not a Windows x64 runner build artifact in this environment.
- No public release, tag or merge was created.
- Live audio and virtual/physical MIDI remain outside scope.
- Persistent per-event voicings and schema migration remain outside scope.

## G. Release Readiness

| Status | Assessment |
|---|---|
| `CODE_READY` | PASS |
| `DEVELOPMENT_BUILD_READY` | PASS for macOS arm64 development bundle |
| `DRAFT_PR_READY` | NOT_CREATED; branch remains local and unpushed |
| `REVIEW_READY` | OWNER_ACTION_REQUIRED for native visual and accessibility review |
| `MERGE_READY` | NOT_RUN |
| `RELEASE_CANDIDATE_READY` | BLOCKED; Windows/Linux native builds and human acceptance are NOT_RUN |
| `PUBLIC_RELEASE_READY` | BLOCKED |

## H. Owner acceptance pack

- Checklist: `/Users/shaye/Library/Application Support/STEPS/Owner Acceptance/E09-B/OWNER_ACCEPTANCE.md`
- Golden MIDI: `/Users/shaye/Library/Application Support/STEPS/Owner Acceptance/E09-B/Golden_MIDI/`
- DAW protocol and six probes: `/Users/shaye/Library/Application Support/STEPS/Owner Acceptance/E09-B/DAW_Import_Protocol/`
- Start command: `open "/Users/shaye/Library/Application Support/STEPS/Owner Acceptance/E09-B/STEPS-Dev.app" --args --language de`

The next action is the owner's ten-step app and DAW acceptance. Keep the local feature branch unpushed until a separate push/PR decision is authorized.
