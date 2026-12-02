# E08-D: Integrated Composition Studio

**Date:** 2026-12-01
**Status:** Implemented and locally verified; native, DAW and human-domain acceptance remain open.

## A. Repository

- Starting SHA: `3cf9452a432063b2622081f4ba471967aad59784`
- `origin/main` at inventory: `3cf9452a432063b2622081f4ba471967aad59784`
- Branch: `it568-feat-steps-integrated-composition-studio`
- Worktree: clean before implementation; changes are isolated to this feature branch
- Remote push: NOT_PERFORMED
- Release: NOT_PERFORMED

## B. Findings

| Finding | Evidence | Result |
|---|---|---|
| Cmaj7/Fmaj7 displayed lower-case Roman numerals | Reproduced: `Cmaj7 -> imaj7`, `Fmaj7 -> ivmaj7` | Fixed with explicit supported triad/seventh quality mappings |
| Graph/list/preview used inconsistent chord types | Graph nodes used triads; list and preview used seventh chords | Fixed with a shared `triad` / `seventh` selection context |
| Preview state was controller-local but not observable or lifecycle-safe | Project loads, key changes, undo/redo and notation changes did not invalidate all preview state | Fixed with typed `MusicalPreviewContext`, separate preview listeners and lifecycle invalidation |
| Map nodes had no selectable relationship edges | Only label classifications existed | Added deterministic common-tone counts and text summaries |
| IV/V were generically labelled as dominant side | Modal context was not respected | Replaced with tonic/diatonic; dominant-side only for degree V in diatonic-major context |

## C. Product implementation

- Added an embedded Harmony Workspace to the existing `WorkspaceHost`.
- Retained the existing modal Harmonic Map and Keyboard dialog entries.
- Added explicit triad/seventh selection, localized mode names and localized relation labels.
- Added append and replace actions through existing undoable session commands.
- Added insert-position support to the controller and existing session insertion contract.
- Added a keyboard harmonic-preview mode without project mutation or dirty-state changes.
- Added EN/DE strings for new workspace actions and preview labels.

## D. Verification

Passed:

- `python3 -B -m unittest discover -s tests -p 'test_*.py'` — 1156 run, 7 skipped, 0 failures
- `python3 -B -m unittest tests.test_harmonic_map -v` — 12 tests passed
- `python3 -B scripts/check_glide_integration.py`
- `python3 -B -m glide_shell.selftest` — 16/16
- `python3 -B -m glide_bento.selftest` — 16/16
- `python3 -B scripts/verify_musical_release.py --report-only` — `theory-core` and `midi-export` READY; other musical areas include independent-review blockers

The 7 full-suite skips remain platform/dependency-gated and are not reported as passes.

Native app screenshots, VoiceOver/NVDA/Orca, external DAW imports and independent music-theory review are `NOT_RUN` or `BLOCKED` in the absence of an identifiable native window, external DAW, platform runtime or authorized reviewer.

## E. Governance

- ADR-018 remains `proposed`; the permanent Instrument Dock was not adopted.
- ADR-019 remains `proposed`; no in-app audio or live MIDI hardware behavior was added.
- MIDI 480-PPQ and ADR-017 contracts remain unchanged.
- No managed Glide Shell or Bento source was changed.
- UI language remains independent of INT/DE spelling.
- New public domain symbols are recorded in the component traceability registry.

## F. Next work

P0:
1. Independent musical and native keyboard/accessibility review.
2. Native screenshot and resize acceptance for the Harmony Workspace.
3. Owner decision on permanent Instrument Dock integration (ADR-018).

## G. Abnahmeempfehlung

- Integrated Composition Workflow: technically usable, but native acceptance remains open.
- Musical Context: consistent for the implemented preview and project lifecycles.
- Displayed and applied chords: synchronized by the chord-type selection.
- Instrument Dock: reusable workbench candidate exists; permanent integration is not owner-approved.
- Branch PR readiness: implementation and automated verification are complete; human review and native evidence remain.
- Merge/release readiness: merge readiness is separate from release readiness; native, DAW and human decisions block release.
