# E08-E: Voicing, Arrangement and Studio Integration

**Date:** 2026-12-01
**Status:** Implemented and locally verified; native, DAW and human-domain acceptance remain open.

## A. Repository

- Starting SHA: `852430f5708efd45a9362999df7466b9f7ede91f`
- Remote main at inventory: `3cf9452a432063b2622081f4ba471967aad59784`
- Branch: `it568-feat-steps-integrated-composition-studio`
- Worktree: clean at branch start
- Remote push: NOT_PERFORMED
- Release: NOT_PERFORMED

## B. Product development

- Extracted a reusable `InstrumentPanel` using the existing `PianoKeyboardCanvas` and `KeyboardWorkbench`.
- Retained the existing modal keyboard entry and embedded the panel in the Harmony Workspace.
- Added a UI-independent Voicing Inspector for project events and preview symbols.
- Added diagnostic CLOSE, DROP2 and ROOTLESS variant comparisons using existing domain operations.
- Added root, actual bass, inversion, figured-bass, voice count, MIDI notes and register output.
- Kept voicing preview changes outside project state, dirty state and undo history.
- Added concrete held-pitch and lowest-to-highest movement summaries for adjacent project voicings.
- Added a 480-PPQ timeline roll to the composition workspace, synchronized with event selection.
- Kept gaps and overlaps in event timing and used existing session timing commands.

## C. Architecture and persistence

- Reused `ChordDefinition.to_voicing`, `LabeledVoicing`, `Voicing.invert`, `detect_chord_inversion`, `KeyboardWorkbench` and `compare_voicings`.
- No per-event voicing fields or project schema fields were introduced.
- Individual persistent voicings remain out of scope until ADR-018/019 or a dedicated schema decision supplies compatibility and migration requirements.
- MIDI export continues to use the existing session chords, timings and global export voicing parameters.

## D. Verification

Passed:

- `python3 -B -m unittest discover -s tests -p 'test_*.py'` — 1158 run, 7 skipped, 0 failures
- `python3 -B scripts/check_glide_integration.py`
- `python3 -B -m glide_shell.selftest` — 16/16
- `python3 -B -m glide_bento.selftest` — 16/16
- `git diff --check`

Targeted native and keyboard workflow tests passed after integration fixes. Platform and human acceptance remain separate:

- Native screenshots: NOT_RUN
- Screen readers: NOT_RUN
- External DAWs: NOT_RUN
- Independent music-theory review: BLOCKED

## E. Remaining work

P0:
1. Owner decision on individual persistent Voicings and ADR/schema migration.
2. Independent native keyboard, accessibility and DAW acceptance.
3. Owner decision on permanent Instrument Dock integration (ADR-018).
