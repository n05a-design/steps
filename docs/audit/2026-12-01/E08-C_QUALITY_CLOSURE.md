# E08-C Product Excellence and Quality Closure

**Date:** 2026-12-01
**Branch:** `alexmendler333-lang-steps-e08a-e08b-harmonic-composition`
**Base:** `faaf2110ca142338b8adcaa448d30d3fd2abf8f4`
**Implementation tip before this report:** `b69374524a74e855aa188a4f9e454ee64c3ef20e`

This report distinguishes implemented code, automated verification, native platform checks and human-domain approval.

## Repository evidence

- Repository baseline and remote were verified with `git fetch origin --prune`.
- `origin/main` remained at `faaf2110ca142338b8adcaa448d30d3fd2abf8f4`.
- No open pull requests were returned by the available GitHub CLI query.
- E08-A and E08-B history is represented by the local feature branch and E08-B commit `b693745`; E08-A is not an additional standalone checkpoint on the branch.
- Worktree changes are limited to the E08-C dashboard, Harmonic Map, test and documentation scope.

## Implemented

- The dashboard studio card now renders a real project piano-roll preview from session voicings and absolute chord timings.
- A transient preview is no longer cached as a project state: refresh keys include language, title, chords, timings and controller revision.
- The Harmonic Map retains deterministic heptatonic node placement and now exposes the same nodes in an accessible list.
- The Map provides keyboard selection, an explicit add action, a preview-only label and a text legend.
- DE and INT tonic option lists are separated from UI-language selection.
- Public Harmonic Map symbols are registered in the component traceability registry.

## Musical integrity

The parametrized Harmonic Map matrix covers all 84 combinations of 12 tonic pitch classes and seven supported diatonic modes:

`ionian`, `dorian`, `phrygian`, `lydian`, `mixolydian`, `aeolian`, `locrian`.

The tests verify seven scale notes, seven deterministic degrees, diatonic triad membership and seventh-chord pitch-class membership. The requested Golden Cases cover C-Ionian, A-Aeolian, D-Dorian, E-Phrygian, F-Lydian, G-Mixolydian and B-Locrian.

The displayed relations remain limited to `TONIC`, `DOMINANT_SIDE` and `DIATONIC`. These labels do not infer a universal function or harmonic confidence. No secondary-dominant, modal-interchange or tritone-substitution rule was introduced.

## Automated verification

Executed after E08-C changes:

```sh
python3 -B -m unittest discover -s tests -p 'test_*.py'
python3 -B scripts/check_glide_integration.py
python3 -B -m glide_shell.selftest
python3 -B -m glide_bento.selftest
python3 -B -m unittest tests.test_harmonic_map -v
```

The complete suite passed **1149 tests**, with **7 skipped**.

- Glide integration: PASS
- Glide Shell: 16/16
- Glide Bento: 16/16
- Harmonic Map matrix: PASS

The 7 skipped cases are platform- or dependency-gated. Platform-specific storage, PowerShell, Windows Git, Tk display and unavailable Hypothesis cases remain separate acceptance evidence, not passing product evidence.

## Native and external acceptance

| Area | Status | Evidence |
|---|---|---|
| macOS screenshots | NOT_RUN | No current STEPS window was discoverable through Computer Use; existing Python windows could not be unambiguously bound. |
| VoiceOver | NOT_RUN | Native screenreader tools were not available through an identifiable STEPS window. |
| Windows/Narrator/NVDA | NOT_RUN | No Windows runtime was available. |
| Linux/Orca | NOT_RUN | No Linux desktop runtime was available in this checkout session. |
| REAPER | NOT_RUN | `/Applications/REAPER.app` not found. |
| MuseScore | NOT_RUN | `/Applications/MuseScore.app` not found. |
| Ableton Live | NOT_RUN | `/Applications/Ableton Live.app` not found. |
| Logic Pro | NOT_RUN | `/Applications/Logic Pro.app` not found. |
| Music-theory expert review | BLOCKED | No independent human domain review was conducted. |

## Performance baseline

Environment: macOS, CPython 3.14, repository checkout.

- Headless app startup: `real 0.10 s`
- Harmonic Map: 8400 map constructions in `0.637641 s`, average `0.000075910 s` per construction

These are exploratory local measurements, not release thresholds or cross-platform benchmarks.

## Remaining governance decisions

- ADR-018 remains proposed: permanent Instrument Dock versus modal dialog.
- ADR-019 remains proposed: live audio and physical MIDI input remain out of scope.
- No managed Glide Shell or Bento source was changed.
- Existing schema version and 480-PPQ MIDI contracts were not changed.

## Recommendation

E08-C is technically implemented and locally verified. The branch is prepared for review. Native visual, accessibility and external DAW acceptance remain merge/release blockers requiring human or platform-specific execution.
