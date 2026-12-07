# Music keyboard – architecture, contracts and Bento handoff

**Status:** the original keyboard implementation merged in PR [#271](https://github.com/n05a-design/steps/pull/271). On 2026-12-07, [ADR-018](../../decisions/ADR-018-music-keyboard-domain.md) received **selective owner acceptance** for the architecture, persistent global dock, optional modal inspector, lifecycle, input, and domain-boundary contract (`E-ARCH-1`, `E-INPUT-1`, `E-G2-1`, `E-G2-2`). [ADR-019](../../decisions/ADR-019-live-audio-preview-and-midi-input.md) remains **proposed**. `AI_DRAFT_UNREVIEWED` practice content, independent human music-theory review (`M2`), and native accessibility/screen-reader review (`#154`) remain explicitly unapproved. The [MVVE V2 audit](../audit/2026-11-27/MVVE_V2.md) tracks the subsequent validation branch.
**Language:** English (AGENTS.md rule 12).

## 1. Layers

```
app/ui/keyboard_dock.py     Persistent app-shell host + C-to-C diagrams     (integration)
app/ui/keyboard_dialog.py   Optional Tk inspector using shared workbench   (presentation)
app/ui/keyboard_view.py     Tk canvas: draws a KeyboardViewModel           (presentation)
        │  reads only KeyboardViewModel / KeyVisual / KeyState
        ▼
src/steps/keyboard/workbench.py   UI-free controller + transient state     (mediation)
        │  reads ProgressionSession via provider; never writes it
        ▼
src/steps/keyboard/{model,chord_tones,state,recognition,voice_motion,input,practice}.py   (domain)
        │  reuse
        ▼
src/steps/theory/*  src/steps/progression/*  src/steps/ports/{audio,live}.py   (core + ports)
```

Rules (tested):

- `src/steps/**` imports no `tkinter`, `glide_shell` or `app` (`tests/test_glide_shell_integration.py`).
- `app/ui/keyboard_view.py` imports only `src.steps.keyboard.model` and `.state` from the music side (`tests/test_keyboard_dialog.py`), so the view cannot compute harmony.
- The only project mutation from the keyboard is `ProgressionSessionController.add_chord` (undoable).

## 2. Reuse matrix (inventory of `cd455e3`)

| Function | Existing module | Implementation | Status / tests | Reuse | Gap closed here | Reason |
|---|---|---|---|---|---|---|
| Pitch, MIDI, octave, A4 = 440 Hz | `theory/pitch.py` | `NoteSpelling.midi_number`, `midi_to_frequency` | `test_theory_core.py`, golden T01–T16 | direct | 88-key range, key numbers, black/white, viewport (`keyboard/model.py`) | core has MIDI 0–127 only |
| Pitch class | `theory/pitch.py` | `PitchClass` | `test_theory_core.py` | direct | – | – |
| Spelling, enharmonics, DE/INT | `theory/pitch.py` | `NoteSpelling.render`, `parse_spelling`, `transpose_diatonic` | `test_notation_contract.py`, `test_transpose_diatonic_strict.py` | direct | enharmonic list per key, `spell_at` (same letter, new octave) | keys needed all spellings of one pitch |
| Interval | `theory/interval.py` | `DiatonicInterval`, `directed_semitones` | `test_theory_core.py` | direct (`voice_motion`) | – | – |
| Chord qualities | `theory/chord.py` | `CHORD_TEMPLATES` (31 qualities, unreduced intervals) | `test_voicing_contract.py`, golden | direct | **role names** for each interval (`chord_tones.py`) | core stored semitones only |
| Chord symbol parse/print | `theory/chord.py` | `parse_chord`, `ChordDefinition.symbol` (INT) | `test_theory_core.py` | direct | DE rendering of a `ChordDefinition` (`render_chord_symbol`) | `.symbol` is INT only; session renders DE inline |
| Voicing types | `theory/chord.py` | `ChordDefinition.to_voicing` CLOSE/DROP2/SHELL/ROOTLESS, `Voicing.invert` | `test_voicing_contract.py`, `test_shell_voicings.py` | direct | labelling of each MIDI note (`label_voicing`) | – |
| Inversion / figured bass | `theory/inversion.py` | `detect_chord_inversion` | `test_chord_inversion.py` | direct | – | – |
| Progression voicings | `progression/session.py` | `ProgressionSession.get_voicings` (voice-led) | `test_progression_engine.py` | direct (keyboard shows exactly these) | – | single source of truth |
| Voice leading | `theory/voice_leading.py`, `progression/voice_leading.py` | `classify_voice_motion`, `absolute_semitone_distance` | `test_voice_leading_styles.py` | direct | per-voice HELD/SEMITONE/WHOLE_TONE/LEAP, unpaired sets (`voice_motion.py`) | lab reports only signed steps |
| Scales / modes | `theory/scale.py` | 15 `SCALE_TEMPLATES`, `construct_scale` | `test_scale.py` | direct | scale overlay layer | – |
| Harmonic function | `progression/harmony_analysis.py` | `format_harmonic_degree` via `session.harmonic_degree_at` | `test_harmonic_function_accuracy.py` | direct (shown as degree) | – | – |
| Chord recognition | – (only root deduction inside `inversion._deduce_triad_or_seventh_root`, single answer) | – | – | none | `recognition.py` returns **all** readings with reasons | existing helper picks one root; ambiguity must be kept |
| Session, undo/redo, save/load | `progression/session.py`, `storage/undo.py`, `app/ui/session_controller.py` | `ProgressionSession`, `UndoStack`, controller listeners | `test_vertical_slice_progression.py`, `test_desktop_project_workflow.py` | direct (read + `add_chord`) | `remove_listener` on the controller | dialogs must not leak listeners |
| Audio | `ports/audio.py` | `AudioBackendPort`, `NullAudioBackend`, scheduler | `test_audio_transport_ports.py` | adapter | `NotePreviewService` (`ports/live.py`) | note on/off without hung notes |
| MIDI input | – | – | – | – | `LiveNoteEvent`, `normalize_midi_message`, `MidiInputPort`, `ScriptedMidiInput` | spec only (ADR-019) |
| MIDI export | `midi/export_service.py` | ADR-017 export | `test_midi_export_service.py`, golden SHA | untouched | – | must stay regression-free |
| Knowledge library | `knowledge/adapter.py`, `knowledge/` | `KnowledgeAdapter` | `test_knowledge_adapter.py` | referenced only (`Exercise.knowledge_refs` = module ids) | – | no parallel library; see §7 |
| Localization | `app/i18n.py`, `app/locales/*.json` | `LocaleManager` | `test_i18n.py` | direct | 144 keys EN/DE | – |

## 3. Data contracts

**Physical key** – `PianoKey(midi, number 1..88 | None, octave, pitch_class, is_black)`. `number` is `None` for valid MIDI notes outside A0–C8.

**Sounding pitch** – the MIDI integer; frequency from the core (`A4 = 440 Hz`).

**Written spelling** – `NoteSpelling`, always from context: chord (`chord_tones`), scale (`ScaleDefinition.spellings`), recognised reading, or none. Without context a key shows no name (or, on request, *all* single-accidental names, e.g. `Cis/Des`).

**Musical meaning** – `ChordToneRole` (ROOT, MINOR_THIRD, …, THIRTEENTH, SLASH_BASS), scale degree, `is_root` and `is_bass` as separate flags (`VoicedNote`).

**Bass and figured bass** – `ChordDefinition.bass` belongs to the written symbol. `LabeledVoicing.bass` is the lowest sounding note. The latter's defined chord factor determines any conventional figure. Root, third, fifth and seventh keep the existing triad/seventh figures where applicable, including established shell voicings. A sixth or extension in the bass has no classical figure. The `slash` marker covers suspended or foreign bass in the existing presentation contract. For example, C7b5/Gb yields a fifth and C7#11/F# yields an altered eleventh despite the shared pitch class.

**Voice movement** – `held_pitches` is the intersection of the two concrete MIDI sets. `stationary_voices` reports register-paired voices with zero movement. A pitch shared between two different voices belongs only to the intersection.

**Visual state** – `KeyState` flags (§4), badges and label strings in `KeyVisual`; no colours.

**Input** – `KeyboardInputState.pressed` (temporary, with source and velocity), `.selected` (latched), `.sustained`; `InputSource` = MOUSE / COMPUTER_KEYBOARD / MIDI_DEVICE / PROGRAM.

**Practice** – `Exercise(id, topic, objective_key, prompt_key, difficulty, policy, expected_*, hint_keys, knowledge_refs, review_status, publishable, version)`; `PracticeFeedback(verdict, correct/missing/extra pitch classes, correct/missing/extra pitches, bass_correct, message_key)`.

## 4. State model and display priority

All flags of a key are kept in `KeyVisual.states`. Three display channels are derived deterministically:

| Channel | Rule |
|---|---|
| `fill` | first present state of `PRACTICE_WRONG > PRACTICE_MISSING > PRACTICE_CORRECT > PRESSED > SELECTED > CHORD_ROOT > CHORD_TONE > COMPARISON_HELD > COMPARISON > SCALE_ROOT > SCALE_TONE` |
| `outline` | `SCALE_ROOT`/`SCALE_TONE` whenever fill is not already a scale state |
| `badges` | role label (`1`, `b3`, `#11` …, `x` non-chord tone), `B` bass, `=` held / `·` previous-chord pitch, `▾` pressed, `●` selected, `(n)` scale degree (only on keys without a role label), `✓ ✗ ?` practice |

`CHORD_BASS` is never a fill, so the bass is always visible as a badge. The Tk view draws scale states as a ring only, so context never hides events. Information is never conveyed by colour alone (badges and text description).

## 5. Session synchronisation

| Event | Path |
|---|---|
| select / add / edit / remove / reorder / transpose / undo / redo / load / new / notation switch | controller `_notify` → dialog listener → `workbench.sync()` → redraw |
| persistent desktop dock | root-owned `KeyboardDock.sync()` reads the active session and selected chord through `KeyboardWorkbench`; harmony preview notifications update its transient preview |
| session replaced (`new_reviewed_project`) | workbench uses `lambda: controller.session`, so the new object is read |
| temporary voicing / inversion / scale / comparison / practice | workbench fields only; tested to leave `repr(session.state)`, dirty flag, undo stack and controller revision unchanged |
| real change | "Add to progression" → `controller.add_chord(symbol)` in project convention → undoable |

Automatic timed playback is **not** implemented (ADR-007/019).

## 6. Recognition principles

- All 31 qualities × 12 roots are compared against the played pitch-class set.
- Kinds: `EXACT`, `STANDARD_VOICING` (template's own voiced selection, e.g. C9 without 5th), `INCOMPLETE` (only the perfect fifth missing, root present).
- Status: `EMPTY`, `SINGLE_NOTE`, `INTERVAL`, `EXACT_MATCH`, `AMBIGUOUS`, `INCOMPLETE`, `UNSUPPORTED`.
- Reasons, not scores: `ROOT_IN_BASS`, `INVERSION_BASS`, `OMITS_FIFTH_BY_TEMPLATE`, `MISSING_TONE`, `DOUBLED_TONES`, `ROOT_IN_KEY`, `ALL_TONES_IN_KEY`, `TONES_OUTSIDE_KEY`.
- Deterministic order: complete before standard voicing before incomplete; root in bass first; then triad < sus < seventh < add < extended. This is a display order, not a harmonic verdict.
- Spelling: key scale if it contains the root pitch class, otherwise the documented default table (the same as `theory.beginner_voicing`), flagged as `DEFAULT_TABLE`.

## 7. Practice and knowledge

The pilot (six exercises) uses three policies: `EXACT_PITCHES`, `PITCH_CLASSES`, `PITCH_CLASSES_WITH_BASS`. Expected chord tones are derived from `parse_chord`, not typed by hand. All pilot items are `AI_DRAFT_UNREVIEWED` and `publishable=False`; the constructor rejects `publishable=True` for unreviewed items.

Knowledge integration (future): `knowledge_refs` holds module ids (`M01`, `M02`, `M04`). A later generator should read concepts and reviewed claims through `KnowledgeAdapter`, carry their review state into `Exercise.review_status`, and never mark generated content as verified. No second knowledge store was created.

## 8. Handoff specification for Glide Bento

Audience: the agent developing Glide Shell / Glide Bento. Nothing in this section was implemented in Glide.

**Public interfaces to consume**

| Interface | Module | Contract |
|---|---|---|
| `KeyboardWorkbench` | `src/steps/keyboard/workbench.py` | construct with `session_provider`; set `mode`, `selected_index`, `voicing_type`, `rotation`, `show_chord`, `show_scale`, `scale_name`, `compare_previous`, `show_all_names`, `viewport`, `auto_fit`; call `sync()` after every project notification; read `view_model()`, `chord_info()`, `comparison()`, `recognition()`, `exercise`, `feedback` |
| `KeyboardViewModel` | `state.py` | `viewport`, `keys: tuple[KeyVisual]`, `hidden_below`, `hidden_above`, `off_piano` |
| `KeyVisual` | `state.py` | `key: PianoKey`, `states`, `fill`, `outline`, `badges`, `label`, `description` |
| `KeyboardInputState` | `input.py` | `press/release/toggle_selected/clear_selected/release_all/apply(LiveNoteEvent)` |
| controller | `app/ui/session_controller.py` | `add_listener/remove_listener`, `add_chord`, `revision` |

**Interaction requirements** – pointer press/release per key (raised keys hit first); latched toggle in free/practice modes; computer-keyboard row `A W S E D F T G Y/Z H U J K` from the lowest visible C, auto-repeat ignored; `FocusOut` must call `release_all()`; `PageUp/PageDown` previous/next chord; `Left/Right` octave shift.

**Layout and viewport** – width scales with the number of natural keys (`len(viewport.white_keys())`); raised keys 60 % width and 60 % height; minimum one octave, default C3–C6; `fitted_to()` grows the range to show every on-piano voicing note; off-screen notes must be reported, never dropped. Re-layout only on viewport or size change; state changes only repaint (tested: `layout_count`).

**Semantic colour roles** (proposal for a Bento token set): `keyboard.natural`, `keyboard.raised`, `keyboard.edge` (instrument base, currently fixed hex in `keyboard_view.py` – **open question for the framework**), and one role per `KeyState`. Current mapping to STEPS theme tokens is in `keyboard_view.state_color`. Text on markers uses whichever of black/white has higher WCAG contrast.

**Typography** – note names and badges at `size_sm − 2` (min 7 pt), sans family from the theme; labels can be long in German (`Heses4`), so allow clipping/ellipsis.

**Accessibility** – badges duplicate every colour meaning; `KeyVisual.description` lists the state codes for tooltips or screen-reader text; canvas focus ring uses `border_focus`. No native screen-reader test has been run.

**Lifecycle** – remove controller listeners on close; release all input on close and focus loss; no timers are used.

**Possible Bento compositions** – keyboard tile + chord inspector tile; keyboard + progression strip (shared `selected_index`); practice tile (exercise list + keyboard + feedback); recognition tile for free input. Generic needs that could become framework features: a canvas-based "segmented instrument" widget with hit testing, a focusable canvas with roving key focus, and token roles for instrument surfaces. Musical components remain part of STEPS.

## 9. Advanced headless consumers, 30 November 2026

The workbench now exposes an optional typed report over its existing latched and active note state. Its supplemental interval readings, scale fits and extra-tone interpretations do not change the original recognition result. Generated exercises reuse the existing evaluation and reset contracts. Ordered and timed response policies run through the headless path. Device lifecycle integration remains governed by ADR-019. [Advanced implementation evidence](../audit/2026-11-30/ADVANCED_MUSIC_DEVELOPMENT.md)

## 10. Persistent desktop instrument dock

The desktop shell owns one `KeyboardDock` outside individual workspace views. It remains mounted while Home, Progressions, Harmony, Composition and Library change, and Settings does not destroy or recreate it. The dock uses the existing `KeyboardWorkbench` and `PianoKeyboardCanvas`; workspace content must not instantiate a second global keyboard. It targets roughly the lower fifth of the main window, with a minimum height, while the workspace viewport retains its own scrolling and horizontal layout.

The progression controller remains the source of project state. The dock reads the selected chord and harmonic context through the workbench, then renders `build_view_model(...)`. Its held-note map is transient; controller preview notifications update harmonic previews and do not write project state. A single preview listener is removed with the dock, and held visual notes are cleared on focus loss.

The C-to-C diagram helper folds chord tones into one pitch-class octave and duplicates C at the upper boundary for a readable loop. It is not a voicing display: register, inversion and note duration continue to come from actual progression/MIDI data. The piano-roll view remains the time/pitch renderer.

The dock's pointer and computer-key interaction provides visual feedback only. No soundfont, audio engine or live MIDI integration is implied; ADR-007 remains accepted and ADR-019 remains proposed. Native accessibility review, especially non-color state cues and screen-reader behavior, is still outstanding. Opening a modal Settings window may cover the dock temporarily, but does not change its shell ownership or lifecycle.

### Workspace and input contract

The active Shell workspace owns the displayed preview. Composition publishes its current palette choice, Harmony publishes the shared controller's harmonic preview, and Home and the progression editor display project selection. The host resolves the active preview after the new view's `on_show` completes. Leaving a workspace clears temporary held notes without changing the existing progression selection. Keyboard navigation focuses the selected workspace's navigation control or the progression list when entering the editor.

Only the focused instrument canvas interprets letter keys. Editor text controls keep their native editing shortcuts, and Control, Alt and Meta combinations pass through to Tk shortcut handling. Shift and lock state alone leave note entry available. The shared QWERTY/QWERTZ mapping treats Y and Z as equivalent notes with distinct held-key identities. Repeated presses of an already held key leave its state unchanged. Key release resolves the original hold even if a modifier is now down. Input for a modal belongs to its focused control, and the existing modal helper restores focus on close.

Window focus loss, workspace changes, opening Appearance and replacing or closing a project clear the Dock's temporary holds. Reopening or creating a project resets the guided exploration key to that project's key. Navigation and Settings preserve the mounted Dock and the session's project content and undo history. This contract covers discrete Tk input events and silent visual feedback. OS-specific repeat streams, assistive interaction and live devices still need their own acceptance evidence.

## 11. Universal piano and musical timeline (E10-B)

The persistent dock remains the single app-shell instrument, spans the available content width, and targets the lower fifth of the window. It shows the active key and selected chord (or an empty/preview context) and resynchronizes after workspace changes. Pointer and computer-key holds remain transient visual state. Settings may cover the dock without unmounting it.

`ChordKeyboardDiagram` reuses `PianoKeyboardCanvas` and the existing keyboard view model for compact C-to-C chord and scale diagrams. Pitch-class membership is folded into the octave, with C repeated at the upper boundary. Root, chord, scale, selected and held meanings retain visible text or shape cues in addition to colour.

`PianoRoll` is the shared time/pitch renderer for the progression, guided composition, harmonic variations, and voice-leading comparisons. It consumes actual MIDI pitches and event start/duration ticks; labels are derived from existing chord spellings and the project's notation convention. The ruler derives bar/beat positions from project PPQ and meter, and elapsed seconds from the session's piecewise `TempoMap`. It does not infer a new voicing or alter project data.

**E10-B.1 tempo-map integration (implemented on the follow-up branch; CI and owner acceptance remain separate gates).** `ProgressionSession` retains every normalized point in its undoable state and saves the complete map without changing the existing project schema. Tick-zero map tempo is authoritative and is mirrored in `tempo_bpm`. Global BPM changes proportionally scale the entire map while preserving ticks; the mutation is rejected before state changes if any point would leave the storage range. The existing `TempoMap` supplies piecewise elapsed-time conversion to the piano roll, and session MIDI export emits each point under ADR-017. The new report records reproduction, regression, CI and artifact evidence separately from human acceptance.

The report [`../audit/2026-12-03/E10-B_UNIVERSAL_PIANO_AND_MUSICAL_TIMELINE.md`](../audit/2026-12-03/E10-B_UNIVERSAL_PIANO_AND_MUSICAL_TIMELINE.md) records implementation scope, validation, artifacts, and outstanding human acceptance. ADR-018 remains proposed pending the required owner, music-theory, design, and accessibility reviews.
