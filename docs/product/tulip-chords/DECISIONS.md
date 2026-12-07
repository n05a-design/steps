# Tulip-Chords architecture decision review

Status was checked in the [decision register](../../../decisions/DECISION_REGISTER.md) and individual records at the [baseline](VERIFICATION.md).

| Record | Current status | Consequence for Tulip-Chords |
| --- | --- | --- |
| [ADR-001](../../../decisions/ADR-001-ein-fenster-zwei-bereiche.md) | accepted | One application root with workspace and information areas. Document native tab lifecycle within the existing Shell. |
| [ADR-003](../../../decisions/ADR-003-glide-nur-shell-und-infrastruktur.md) | accepted | Keep music logic in `src/steps`. Use public Shell and Bento integration APIs in `app/`. |
| [ADR-004](../../../decisions/ADR-004-lizenz-und-marke.md) | accepted | MPL-2.0 for compatible STEPS code and CC BY 4.0 for own knowledge data. Verify each third-party grant and brand use. |
| [ADR-006](../../../decisions/ADR-006-json-mit-schema-version.md) | accepted | Shared versioned JSON and atomic persistence. Any added event or preset fields require compatibility and migration evidence. |
| [ADR-007](../../../decisions/ADR-007-audio-nur-dateiexport-v01.md) | accepted | The file-export baseline supports a visual Foundation. Any live backend awaits a separately approved decision. |
| [ADR-013](../../../decisions/ADR-013-v01-umfang-akkorde-und-midi-export.md) | accepted | Chords and MIDI-file export remain the Foundation. Drum scope is separate. |
| [ADR-014](../../../decisions/ADR-014-theorie-perspektiven-und-kontext.md) | accepted | Preserve contextual interpretations and provenance. Verify the actual context interfaces in TC-00 before promising a new API. |
| [ADR-015](../../../decisions/ADR-015-kernvertraege-intervalle-voicing-notation.md) | accepted, implementation marked open | Existing tests verify parts of the contract, including reduction before DROP2. Reconcile supported interval, alias and notation cases against the complete ADR before extending availability. |
| [ADR-016](../../../decisions/ADR-016-v7alt-alterierte-dominante.md) | accepted, implementation marked open | Treat `7alt` as a scale/chord contract with explicit voicing. Existing explicit alterations alone do not satisfy it. |
| [ADR-017](../../../decisions/ADR-017-midi-export-v01.md) | accepted, implemented, DAW acceptance open | Preserve profiles, deterministic event timing and standard SMF behavior. Keep performance export opt-in under its own future contract. |
| [ADR-018](../../../decisions/ADR-018-music-keyboard-domain.md) | proposed, underlying code merged | Obtain owner disposition and reconcile the original modal-dialog wording with the mounted global Dock and persistent workspace lifecycle shipped in E10. |
| [ADR-019](../../../decisions/ADR-019-live-audio-preview-and-midi-input.md) | proposed, test adapters present | Document visual preview and file-export boundaries for Foundation. Select any real-time backend and driver separately before TC-06. |

## TC-00 proposals for review

| Proposal | Owner decision and evidence required |
| --- | --- |
| Workspace, input and focus ownership | Confirm one registered workspace and one Dock. Specify workspace enter/leave, text-input precedence, selection preservation, key release and recovery. Verify native mouse/keyboard, focus, contrast and resize scenarios. |
| Shared chord interaction and context | Define supported root/quality/modifier mappings against `ChordDefinition`, errors for unrepresentable combinations and preview/session context. Prefer the existing notation and tonal contracts. Decide compatibility if arbitrary project modes need persistence. |
| Progression capture and state | Use the existing controller and session history. Specify preview identity, stale selection, insertion position, duration, undo grouping, serialization and recovery. Defer custom voicing storage until an explicit, migratable schema is reviewed. |
| Performance and future device contracts | Specify immutable voicing plus timing input to timed note-event output. Use deterministic ticks and seeds, then attach approved outputs later. Keep scheduler, dependency licensing and packaging decisions in the ADR-019 workstream. |
| Rights and naming | Apply existing ADR-004 and the [rights review gap](../../../research/gaps/TULIP_CHORDS_FOUNDATION_REVIEW.md). Record the Foundation scope and specialist/owner outcome before implementation of affected interactions. |

## TC-00 integration contract on the existing STEPS path

| Boundary | Qualified component and scope |
| --- | --- |
| Host and shared state | `WorkspaceRegistry` and `WorkspaceHost` use the existing application root and Bento context. The app owns one mounted `KeyboardDock` and one `ProgressionSessionController`. The current `ProgressionSession`, its single history, written notation, timeline, tempo map and versioned project file remain authoritative. The [workspace and input contract](../../architecture/KEYBOARD_ARCHITECTURE.md#workspace-and-input-contract) specifies focus, preview and departure. |
| Chord identity and context | `CHORD_TEMPLATES`, `ChordDefinition`, `parse_chord` and the shared `chord_catalog` govern supported identities. `construct_scale`, `build_harmonic_map` and `guided_recommendations` handle context. Only an explicit context command persists tonic and major/minor. Other modes stay in exploration; changing them never transposes existing events. Distinguish pitch-class membership, candidate function and creative suggestion. Full `7alt` and unreviewed Dark Harmony material stay outside this contract. |
| Voicing | `ChordDefinition.to_voicing` supplies CLOSE, supported DROP2/ROOTLESS and bound checks. `inspect_voicing` and `compare_voicing_variants` describe actual notes without writing session state. Treat a written slash bass as a constraint. For Foundation, allow rotated CLOSE only without an explicit slash bass, and use a successful compatible base voicing for other profiles. Handle empty/unsupported candidates explicitly. `piano_layouts` filters by register, fixed outer voices and hand spans; `optimize_piano_path`, `generate_bassline_candidates`, `generate_top_voice_candidates`, `compare_voicings` and `optimize_smooth_voice_leading` are bounded diagnostic or candidate tools. Their use in the future surface needs profile-specific input validation and independent domain review. Concrete preview voicings are separate from the chord symbol and do not become saved or exported voicings. |
| Capture | TC-04 must bind proposed commands to the existing session methods for append, insert and replace. Bind the preview to the session identity, controller revision, selected event and musical context. Reject stale or invalid selections before mutation. The existing recommendation apply path already accepts an expected revision. Reuse the session rule for event timing; replacement preserves duration and timing. A successful command adds one undo entry. Keep saved data at the existing schema, including the 480-PPQ baseline and normalized tempo map. |
| File export and later performance | `MidiExportService.export_progression_adr017`, `SMFParser` and `PianoRoll` use the shared timing and standard export path. TC-05 may propose a deterministic transform from concrete pitches and `TimelineEvent` data to timed notes, with an explicit seed and balanced note lifetime, using `TempoMap` and `ExpressionProfile`. Preserve the source progression and ADR-017 export. A performance profile needs its own contract and Goldens. |
| Live and audio | The visual Foundation follows ADR-007. `MidiInputPort`, `ScriptedMidiInput`, `NotePreviewService`, `AudioBackendPort`, `NullAudioBackend` and `MonotonicPlaybackScheduler` remain abstractions and test paths. Real devices, routing, native packaging and dependency or asset rights belong to TC-06 and the separate ADR-019 decision. |

TC-00 qualifies existing behavior and records constraints for later consumers. Scope approval, acceptance of the remaining ADR-018 provisions, specialist rights review and the TC-01 entry decision remain with the owner and relevant reviewers.

## Owner and specialist decisions for TC-01

| Decide or commission | Proposed decision | Evidence to record |
| --- | --- | --- |
| Accept the reused E11 slice | Use the integrated catalogue, context-linked reviewed examples and shared keyboard path. Confirm the scenarios in #151. | Owner acceptance of catalogue, examples, focus and compact native operation, with any approved exclusions. |
| Approve the remaining Foundation scope in ADR-018 | Use the existing STEPS Shell and one registered Tulip-Chords workspace. Keep one permanent global Instrument Dock across the available width in the bottom fifth of the application. Use one leading `ProgressionSession`, one controller and one undo/redo history. Keep temporary previews separate. Mutate the project only through explicit commands. Reuse shared focus and input rules. | Disposition of the listed ADR-018 provisions. Verify the 20% full-width layout in TC-01 across supported sizes, UI scales and themes. Record any separately accepted deviation. |
| Approve the silent Foundation boundary | Use visual chord preview and existing MIDI-file export. Keep the saved tonic and major/minor. Explore other modes temporarily. Show custom voicings as diagnostic previews. Preserve the existing schema, ADR-007 and ADR-017. Defer live MIDI, internal audio and SoundFonts. Evaluate ADR-019 separately in TC-06. | Owner-approved scope. A music reviewer confirms the proposed CLOSE, supported DROP2/ROOTLESS, inversion, bass, register and notation cases. |
| Commission independent patent and naming review | Confirm intended markets and commission review of the [technical flow and claim leads](../../../research/gaps/TULIP_CHORDS_FOUNDATION_REVIEW.md#independent-patent-and-name-review-brief). | Dated specialist opinion for the agreed jurisdictions and flow, followed by the owner's disposition. |
| Approve TC-01 entry | Start TC-01 after every applicable criterion passes. | Explicit owner approval tied to the accepted revision and any approved scope exceptions. |
