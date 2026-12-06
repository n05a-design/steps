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

All rows above are proposals. TC-00 determines whether each needs a new ADR, a follow-up to an open ADR, or a test-backed clarification of an existing contract.
