# STEPS Standard MIDI File Import — Specification & Owner Scope Decision

**Status:** `OWNER_SCOPE_DECISION_REQUIRED` (pure-domain service on `main` since 2027-01-02, PR #362; no entry point in the app or CLI; UI/CLI integration deferred pending owner decision; OA-0043 audit freeze and Release `HOLD` unchanged)

---

## 1. Domain Contract: Event Reconstruction vs. Musical Interpretation

Standard MIDI Files (`.mid`) encode timed note, tempo, and meter events — they do **not** carry unambiguous chord symbols. Accordingly, [`MidiImportService`](../../src/steps/midi/import_service.py) strictly separates two layers:

1. **Exact MIDI Event Reconstruction (`MidiEventSummary`):**
   - Preserves SMF Format 0/1 metadata, track/channel counts, exact harmonic vs. percussion (channel 9) note counts, tempo changes, time-signature events, PPQ scaling to canonical `480` PPQ (reporting `PPQ_SCALING_ROUNDED` when non-exact), and inter-slice rest gaps (`REST_GAPS_DETECTED`).
   - Enforces deterministic resource bounds (`MAX_FILE_BYTES = 5 MiB`, `MAX_TRACKS = 128`, `MAX_TOTAL_NOTES = 20_000`, `MAX_CHORD_SLICES = 4_000`).
2. **Ambiguity-Aware Musical Interpretation (`ImportedChordSlice`):**
   - `MidiImportReport.is_lossless_chord_reconstruction` is always `False`.
   - Uses `recognize_chord()` to retain all valid readings (`candidates`) and mark `is_ambiguous=True` (e.g., `C6` vs. `Am7/C`) without fabricating chords for single notes (`SINGLE_NOTE`), intervals (`DYAD_ONLY`), or unrecognized clusters (`UNRECOGNIZED_SLICE`).
   - Preserves `INT` vs. `DE` (`H`/`B` vs. `B`/`Bb`) notation conventions independently of UI language.

---

## 2. Owner Scope Decision Required

Per the existing STEPS roadmap and `OA-0043` pre-release audit freeze, MIDI import was scheduled post-`1.0.0`. Before any UI/CLI entry point is wired, an explicit owner decision is required:

- **Option 1 (Keep Post-1.0.0):** Keep the service as a pure-domain foundation without an entry point until after `1.0.0`, without altering the `1.0.0` / `OA-0043` scope.
- **Option 2 (Admit into Redefined Scope):** Explicitly authorize `MidiImportService` and its controlled UI/CLI workflow as an approved addition to the active development scope.

---

## 3. Planned Controlled UI/CLI Integration Workflow (Post-Approval Only)

Once Option 2 is explicitly authorized, UI/CLI integration must follow this 10-step contract inside the existing Glide design system (no parallel UI):

1. Select `.mid` file via native file dialog / CLI argument.
2. Validate file size, SMF chunk headers, and resource limits (`MidiParseError` -> localized DE/EN error without partial state mutation).
3. Extract `MidiEventSummary` and normalized `480` PPQ slices.
4. Present recognized chords, key-context selection, and ambiguous alternatives (`candidates`).
5. Display transparent loss/diagnostic warnings (percussion ignored, single-note/unrecognized slices skipped, PPQ rounding, multiple time signatures).
6. Show interactive import preview before modifying the active project.
7. Require explicit user confirmation (plus dirty-state leave guard if replacing an unsaved progression).
8. Apply import as a single atomic, undoable/redoable `ProgressionSession` mutation (`import_midi_file`).
9. Support `.stepsproj` save and reopen round-trip without schema version breakage (`1.0.0`).
10. Verify deterministic MIDI re-export (`MidiExportService`) and full accessibility/localization (DE/EN, keyboard navigation, no trailing `...`/`…` on static action labels).
