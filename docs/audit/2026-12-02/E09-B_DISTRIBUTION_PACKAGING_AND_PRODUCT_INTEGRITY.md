# E09-B Distribution, Packaging and Product Integrity

Date: 2026-12-02

## A. Repository

- Starting SHA: `460a91b65583737784e01a77d2b9dde08aef353e`
- Origin/main SHA: `460a91b65583737784e01a77d2b9dde08aef353e`
- Feature branch: `ishayei-feat-steps-e09b-distribution-packaging`
- Branch was created from the clean post-merge `origin/main` state.
- Final commit: pending at report creation.
- Worktree status: product-integrity and audit changes are uncommitted.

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
| macOS | arm64 | `STEPS-Dev-macos-arm64.zip` | PASS | PASS | PASS | `f5dc1840960d47e6a40665ea4a87b59424e1ad079451752d9e4831f3e67c9113` |
| macOS | arm64 | `STEPS-Dev.app` executable | PASS | PASS | PASS | `44137797dc704b1fcb5be38c844ac4f1b615955c740f5e7fd1e402f8444c63d9` |
| Windows | x64 | Portable build script | NOT_RUN | NOT_RUN | NOT_RUN | N/A |
| Linux | native runner only | N/A | NOT_RUN | NOT_RUN | NOT_RUN | N/A |

The macOS executable hash is SHA-256. The ZIP is a separate archive hash and is not a byte-reproducibility claim.

### macOS build evidence

- Python: `3.14.5`
- Tcl/Tk: `9.0.3`
- PyInstaller: `6.22.3`
- Platform: macOS `27.2.1`, arm64
- Bundle ID: `de.n05a.steps.dev`
- Build environment: isolated `/tmp` virtual environment
- Verification: isolated EN and DE headless starts, reviewed catalog loaded, MIDI export parsed
- MIDI export notes by track: `[0, 16, 4]`
- MIDI export hash: `9048660685274acd4d03081c30726af0f025fb3724296e2e3d4b5f91095359f0`
- The process was started successfully with `--language de`.
- No public signing or notarization claim is made.

## D. Native App

- The existing macOS bundle pipeline was used rather than replacing the packaging system.
- Actual package start path: `/tmp/steps-e09b-macos.p6U7rf/build/dist/STEPS-Dev.app`
- Start check passed with the German language argument.
- Automated isolated package smoke passed without `PYTHONPATH` or repository checkout access.
- Human visual review, screenshots, VoiceOver review and independent DAW imports remain NOT_RUN.

## E. Verification

- Baseline: `1167` tests executed, `OK`, `7` skipped.
- Post-change: `1169` tests executed, `OK`, `7` skipped.
- Baseline and post-change skips are not counted as passed tests.
- `python3 -B scripts/check_glide_integration.py`: PASS
- `python3 -B -m glide_shell.selftest`: `16/16`
- `python3 -B -m glide_bento.selftest`: `16/16`
- `git diff --check`: PASS
- Targeted harmonic map controller suite: PASS
- macOS bundle verifier: PASS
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
| `DRAFT_PR_READY` | REVIEW_READY |
| `REVIEW_READY` | OWNER_ACTION_REQUIRED for native visual and accessibility review |
| `MERGE_READY` | NOT_RUN |
| `RELEASE_CANDIDATE_READY` | BLOCKED |
| `PUBLIC_RELEASE_READY` | BLOCKED |

Recommended follow-up:

1. Complete native macOS visual, keyboard and VoiceOver acceptance.
2. Run the existing Windows portable build on a Windows x64 runner and prepare Linux evidence on a documented reference runner.
3. Obtain independent music/DAW acceptance and owner decisions for signing, notarization and platform scope.
