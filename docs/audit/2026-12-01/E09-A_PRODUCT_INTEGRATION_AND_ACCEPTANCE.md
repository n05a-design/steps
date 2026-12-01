# E09-A: Product Integration and Native Acceptance

**Date:** 2026-12-02
**Status:** DRAFT_PR_READY with human/native/release blockers.

## A. Repository

- Starting SHA: `e7012fe49c44f4e4fb7cccbe2fc40626cf470dd4`
- Full starting SHA: `e7012fe49c44f4e4fb7cccbe2fc40626cf470dd4`
- Remote main: `3cf9452a432063b2622081f4ba471967aad59784`
- Checkpoint branch: `checkpoint/steps-e08-complete`
- Integration branch: `feat/steps-e09-product-integration`
- Final integration SHA: `b83acb56e1b55f9192506728d42fcce60b7c97c3`
- Isolated merge SHA: `cce5dca7ca99de033c8ea68ea130715b26bf6682`
- Cumulative diff from `origin/main`: 25 files, 2473 insertions, 54 deletions
- Worktree: clean
- Push/PR/merge/release: NOT_PERFORMED

The eight E08-D through E08-G commits are preserved on the checkpoint and integration branches.

## B. Product integration

- Dashboard, Harmony Workspace, Harmonic Map, instrument panel, voicing inspector, timeline, reviewed library, advanced harmony and variation preview are wired through the existing desktop entry points.
- `ProgressionSession` remains the persistent source of project state.
- Harmonic and creative variations remain transient.
- Harmonic apply and replace actions invalidate stale variation previews.
- The existing modal keyboard remains available; the reusable instrument panel is used by both the modal and embedded workspace.
- No individual persistent voicing or per-event voicing schema was introduced.
- MIDI export remains ADR-017/global-option based and does not consume preview variations.

## C. End-to-end and acceptance matrix

| Case | Automated result | Native result | Evidence |
|---|---|---|---|
| CW01 Empty/diatonic composition | PASS | NOT_RUN | Desktop project workflow, Harmonic Map and keyboard tests |
| CW02 Advanced harmony | PASS | NOT_RUN | C-major secondary and C-Aeolian golden tests |
| CW03 Voicing/stimmführung | PASS | NOT_RUN | Keyboard and voicing inspector tests |
| CW04 Creative variation | PASS | NOT_RUN | Immutable variation and undo/redo tests |
| CW05 Reviewed library | PASS | NOT_RUN | Reviewed-library search/load/dirty-state tests |
| CW06 Project/MIDI workflow | PASS | NOT_RUN | Save/load/export and MIDI export suites |
| CW07 State integrity | PASS | NOT_RUN | Listener, preview, language and notation tests |
| PA01 Empty project | PASS | NOT_RUN | Existing empty-project and native workflow tests |
| PA02 Diatonic composition | PASS | NOT_RUN | Harmonic-map and desktop native tests |
| PA03 Advanced harmony | PASS | NOT_RUN | Advanced Harmony goldens |
| PA04 Instrument/voicing | PASS | NOT_RUN | 54 native/Tk desktop tests |
| PA05 Creative variations | PASS | NOT_RUN | 1167-test suite |
| PA06 Library | PASS | NOT_RUN | Reviewed-library suite |
| PA07 Project/MIDI | PASS | NOT_RUN | Project/MIDI suites |
| PA08 I18n/notation | PASS | NOT_RUN | No native macOS window discoverable |
| PA09 Error/recovery | PASS | NOT_RUN | Storage recovery and error workflow tests |
| PA10 repeated workspace use | PASS | NOT_RUN | Native widget lifecycle tests |

## D. Quality and verification

Passed on the integration branch:

- `python3 -B -m unittest discover -s tests -p 'test_*.py'` — 1167 run, 7 skipped
- `python3 -B scripts/check_glide_integration.py`
- `python3 -B -m glide_shell.selftest` — 16/16
- `python3 -B -m glide_bento.selftest` — 16/16
- Native Tk desktop workflow subset — 54 tests passed
- Wheel build/install/headless run — PASS outside the source tree
- Isolated merge against `origin/main` — PASS, no conflicts
- Headless app entrypoint — PASS
- Merged integration suite — 1167 run, 7 skipped

Environment:

- macOS 27.2.1 arm64
- Python 3.14.5
- Tcl/Tk 9.0
- Display 1710x1112
- Scaling factor: NOT_MEASURED

Native window discovery through Computer Use found no STEPS/Python/Tk window. Therefore real visual screenshots and human-style native interaction are `NOT_RUN`.

### Skipped tests

| Test | Reason | Remaining need |
|---|---|---|
| `test_scope_contents_and_rollback` | Windows PowerShell required | Windows runtime |
| `test_powershell_51_forwards_arguments_to_python_entry_point` | Windows PowerShell unavailable | Windows runtime |
| `test_hypothesis_dependencies` | Isolated Hypothesis dependency unavailable | Install/enable dependency in CI environment |
| `test_child_process_keeps_empty_and_missing_git_values_distinct` | Windows Git environment semantics | Windows runtime |
| `test_windows_contenders_preserve_lock_and_recover_after_termination` | Windows child-process liveness | Windows runtime |
| `test_windows_lock_liveness_does_not_send_console_signal` | Windows process liveness semantics | Windows runtime |
| `test_windows_process_handle_results_fail_closed_and_release_handle` | Win32 process handle contract | Windows runtime |

### Performance probe

Variation creation, one repetition:

| Chords | Seconds |
|---|---|
| 4 | 0.000355 |
| 16 | 0.000421 |
| 64 | 0.001221 |
| 256 | 0.004970 |

These are local exploratory measurements, not release thresholds.

## E. Governance

- ADR-006 and ADR-017 remain unchanged.
- ADR-018 remains proposed: permanent instrument dock versus modal plus optional panel.
- ADR-019 remains proposed: live audio and virtual/physical MIDI input are outside scope.
- Persistent individual voicings remain intentionally unsupported.
- Persistent modal project context remains outside scope.
- Musical release report-only gate: theory-core and midi-export are READY; independent human review gates remain BLOCKED.

## F. Packaging

Passed:

- Wheel build for `steps-music==0.9.0.dev0`.
- Wheel SHA-256: `5bddf15c3ef8506f9067b439f2024a5a8fc2a6b4f2bd2d329b0a8033bd945baf`.
- Isolated virtualenv installation.
- Headless execution outside the source tree.

Missing or blocked:

- macOS bundle build: NO builder artifact found; bundle verification remains NOT_RUN.
- macOS signing/notarization: NOT_RUN.
- Windows portable build: NOT_RUN on macOS.
- Linux packaging: NOT_RUN.
- Independent DAW import: NOT_RUN.

## G. Owner decisions

| Decision | Current state | Required owner action |
|---|---|---|
| OD01 Instrument Dock | Optional reusable collapsible panel implemented; modal entry retained | Choose permanent dock or retain optional candidate |
| OD02 Live/physical MIDI | Proposed only; no implementation | Approve or reject scope |
| OD03 Individual persistent voicings | Diagnostic preview only | Decide schema, migration and export contract |
| OD04 Persistent modes | Temporary exploration only | Decide project schema support |
| OD05 Supported platforms | macOS tested locally; Windows/Linux CI/platform evidence incomplete | Confirm supported platforms |
| OD06 1.0 scope | Product contract remains proposed | Approve release scope |

## H. Decision matrix

1. **E08 technically consolidated:** PASS
2. **DRAFT_PR_READY:** PASS
3. **REVIEW_READY:** PASS for code review; human/native acceptance is still required
4. **MERGE_READY:** BLOCKED pending owner review and relevant native/human acceptance
5. **RELEASE_READY:** BLOCKED
6. Missing evidence: real screenshots/native interaction, VoiceOver/NVDA/Orca, two independent DAW imports, human music review, package signing/platforms
7. Required owner actions: ADR decisions, supported-platform scope, DAW/musical/native reviewer assignment
8. E09-B can start for packaging preparation; public installer/release remains out of scope

## I. Recommended next work

1. Human native + accessibility acceptance with a short PA checklist.
2. Independent musical and DAW import acceptance.
3. Resolve OD01/OD03/OD05 as release prerequisites.

## Draft PR

**Title:** `feat(steps): integrated composition studio, advanced harmony and creative workflow`

**Summary:** Consolidates E08-D through E08-G: integrated Harmony Workspace, harmonic and modal exploration, reusable instrument panel, diagnostic voicing inspector, voice-leading integration, progression timeline, reviewed library and reversible progression variations.

**Validation:** 1167 local tests passed with 7 platform/dependency skips; integration suite passed in an isolated merge simulation; Glide integration PASS; Shell 16/16; Bento 16/16; wheel build/install/headless execution PASS.

**Known blockers:** native visual and screen-reader acceptance, independent DAW/musical review, packaging/signing/platform evidence and owner ADR decisions.
