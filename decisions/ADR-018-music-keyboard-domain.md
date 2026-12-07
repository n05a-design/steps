# ADR-018: Central music keyboard – domain contract and integration

**Status:** accepted (selective architecture, lifecycle, input, and domain-boundary scope; 2026-12-07)
**Date:** 2026-11-26 (selective acceptance recorded 2026-12-07)
**Decision owner / evidence:** On 2026-12-07, the owner explicitly approved the selective architecture, persistent-dock, lifecycle, input, and domain-boundary provisions of this ADR (`E-ARCH-1`, `E-INPUT-1`, `E-G2-1`, `E-G2-2`) on integrated `main` (`0403bc9e3180713f0c0f9450fd5e3fef9566759c`). The original implementation is described in [`docs/audit/2026-11-26/MUSIC_KEYBOARD_REPORT.md`](../docs/audit/2026-11-26/MUSIC_KEYBOARD_REPORT.md); E10-B follow-up evidence is in [`docs/audit/2026-12-03/E10-B_UNIVERSAL_PIANO_AND_MUSICAL_TIMELINE.md`](../docs/audit/2026-12-03/E10-B_UNIVERSAL_PIANO_AND_MUSICAL_TIMELINE.md).

> **Selective acceptance boundary (2026-12-07):** This ADR is **not** blanket-approved.
> - **Accepted:** Single STEPS app, existing Glide Shell, one registered Tulip-Chords workspace, single Tk root, permanent full-width global Instrument Dock in the bottom fifth of the main window, optional separate modal inspector, pure keyboard domain (`src/steps/keyboard/` separated from Glide/Tk infrastructure), shared keyboard visualization and fixed C-to-C pitch-class diagrams, preview isolation (temporary previews never mutate project or undo state), explicit undoable session commands, shared `PianoRoll`, E10-B.1 proportional `TempoMap` contract, and the TC-00 12-point focus and input contract (clauses 1–8 technical core, 9, 10, E10-B.1, and TC-00 note).
> - **Explicitly NOT approved / deferred:** `AI_DRAFT_UNREVIEWED` practice exercises, unreviewed musical interpretations and independent music-theory acceptance (`M2`), native accessibility and screen-reader acceptance (`#154`), physical-keyboard / OS key-repeat acceptance, and live audio or productive MIDI device adapters (`ADR-019` remains `proposed`; `ADR-007` and `ADR-017` remain unchanged).

## Context

STEPS has a tested theory core (`src/steps/theory`), a progression session with undo/redo (`src/steps/progression/session.py`) and several analysis views (Next Chord Explorer, Voice Leading Lab). There is no common place where chords, scales, voicings, input and practice meet on an instrument. A parallel workstream develops Glide Shell and Glide Bento; STEPS must not compete with that UI framework.

Alternatives considered:

1. **Draw a piano inside the existing piano roll.** Rejected: the piano roll is a time/pitch plot; it has no key identity, spelling or input model.
2. **Create a separate keyboard for every workspace.** Rejected: conflicts with the owner requirement for one shared instrument and would duplicate transient state.
3. **Put keyboard logic into the Tk widget.** Rejected: violates AGENTS.md rule 4 and could not be reused by Bento.
4. **Separate pure keyboard domain + thin views (chosen proposal).**

## Proposed decision

1. A new pure package `src/steps/keyboard/` (no `tkinter`, `glide_shell` or `app` imports, enforced by `tests/test_glide_shell_integration.py`) contains:
   - `model` – 88-key piano (A0 = MIDI 21 … C8 = MIDI 108), key identity, viewport; MIDI 0–127 remains the general domain;
   - `chord_tones` – roles (root, 3rd, 7th, 9th, …) of the existing `CHORD_TEMPLATES` intervals, contextual spelling via `NoteSpelling.transpose_diatonic`, voicing labels via `detect_chord_inversion`;
   - `state` – semantic key states, a fixed fill priority and a renderer-neutral `KeyboardViewModel`;
   - `recognition` – ambiguity-aware chord recognition (all supported readings with reasons, no confidence numbers);
   - `voice_motion` – comparison of two concrete voicings (register pairing only for equal voice counts);
   - `input` – pressed vs. selected notes, one entry point for virtual and future physical input;
   - `practice` – exercise contract, per-type scoring policies and a six-exercise pilot marked `AI_DRAFT_UNREVIEWED`;
   - `workbench` – UI-free controller that reads the leading `ProgressionSession` through a provider.
2. Physical key identity, sounding pitch, written spelling, musical meaning and visual state are separate data. A key never derives its spelling from its MIDI number alone.
3. The keyboard **reads** the project. Previews (voicing type, inversion rotation, scale overlay, comparison, practice) never write session state. The only project change offered is "add recognised chord", which uses the existing undoable `ProgressionSessionController.add_chord`.
4. The desktop app shell owns one persistent instrument dock outside the workspace views. It spans the available app width, targets roughly the lower fifth of the main window, has a useful minimum height and remains mounted when switching between Home, Progressions, Harmony, Composition and Library. Opening Settings must not destroy or recreate it; a modal Settings window may temporarily cover it. The dock reuses the existing `KeyboardWorkbench` and `PianoKeyboardCanvas`; it is not instantiated once per workspace and does not change the app's horizontal layout.
5. The dock reads the active project and selection through the existing progression controller and workbench. Pressed keys and harmonic previews are transient presentation/input state; previewing a note or chord does not dirty the project or enter undo history. Adding a recognized chord remains an explicit, undoable project action.
6. Compact C-to-C keyboard diagrams show pitch-class membership, not a concrete voicing or octave placement. Voicing and register continue to come from the actual MIDI notes in the progression and piano roll.
7. The keyboard gives immediate visual feedback for pointer and computer-key interaction only. This is not authorization for internal audio, soundfont bundling or physical MIDI input. Those remain governed by ADR-007 and ADR-019.
8. The dock registers its preview listener with the controller and removes it when destroyed; held visual input is cleared on focus loss. The canvas is keyboard-focusable. Accessibility acceptance still requires checking focus, non-color state cues, labels and native screen-reader behavior; no screen-reader approval is claimed here.
9. Glide Bento may provide layout and host surfaces, but STEPS retains the keyboard's musical domain, project data and interaction semantics. The handoff contract is [`docs/architecture/KEYBOARD_ARCHITECTURE.md`](../docs/architecture/KEYBOARD_ARCHITECTURE.md) §8.
10. The shared piano roll derives note pitches, spellings, event positions and durations from the selected progression's actual MIDI voicings and event ticks. Bar/beat labels use the project's PPQ and meter; elapsed-time labels use the project's piecewise tempo map. An empty progression has an explicit localized state.

**E10-B.1 implementation note (2026-12-03):** `ProgressionSession` snapshots retain the normalized `TempoPoint` sequence. `tempo_bpm` mirrors the point at tick zero; when a legacy scalar disagrees with a valid map, the map is authoritative. Changing project BPM scales every point proportionally without moving its tick; the operation is rejected atomically if any result would leave 20–400 BPM. The existing `TempoMap` model performs piecewise tick-to-seconds conversion. Session MIDI export writes every tempo point to the conductor track under ADR-017. The existing project fields are sufficient; no schema migration or second tempo engine is added.

**TC-00 implementation and selective acceptance note (2026-12-07).** The application mounts the owner-approved full-width global Dock outside Shell workspaces and sizes it to about 20% of available window height, with a usable minimum. The existing keyboard dialog remains an optional separate modal inspector. The [workspace and input contract](../docs/architecture/KEYBOARD_ARCHITECTURE.md#workspace-and-input-contract) is accepted as the binding technical interaction contract (`E-INPUT-1`). `AI_DRAFT_UNREVIEWED` practice content, independent music-theory review (`M2`), native accessibility/screen-reader acceptance (`#154`), and live audio/MIDI devices (`ADR-019`) remain explicitly excluded from this acceptance.

## Consequences

- No new dependency, asset, soundfont or schema change; project files are unchanged (`schema_version` untouched).
- Recognition returns several readings for symmetric or overlapping sets (C6/Am7, dim7, aug, sus2/sus4). Users see that ambiguity; the order is deterministic, not a truth ranking.
- Practice content is an unreviewed AI draft and must not be published or labelled as approved before human music-theory review (OA-0038 style acceptance).
- The project format already accepts `time_settings.tempo_points`; E10-B.1 closes the session round-trip gap without changing the schema. `SessionState` includes the full tempo sequence, so undo/redo preserves it; save/reopen preserves all normalized points and the tick-zero scalar mirror; the shared piano roll projects physical elapsed time through `TempoMap`. Global BPM edits use the owner-selected proportional `scale_map` behavior and validate the entire result before adding one undo entry. The B.1 report records tests, CI and artifact evidence separately from human acceptance.
- Rollback: remove the menu/sidebar entries and the `src/steps/keyboard` package; no data migration is involved.

## Links

- [ADR-001](ADR-001-ein-fenster-zwei-bereiche.md), [ADR-007](ADR-007-audio-nur-dateiexport-v01.md), [ADR-014](ADR-014-theorie-perspektiven-und-kontext.md), [ADR-015](ADR-015-kernvertraege-intervalle-voicing-notation.md), [ADR-019](ADR-019-live-audio-preview-and-midi-input.md)
