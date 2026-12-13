# Audit scope and acceptance cases

The [charter](00_AUDIT_CHARTER.md) governs execution. Apply all domains to the owner-confirmed release scope, including the source tree, shipped packages and active knowledge. Record which rows apply to native platforms, builds, window sizes, scale factors, locales and project states before execution. Cover every supported OS and advertised architecture with its native build. Choose explicit cases for minimum and wide windows, fresh and migrated profiles, clean and dirty projects, and long sessions.

| ID | Domain | Priority | Minimum probes |
| --- | --- | --- | --- |
| A01 | Repository integrity | Critical | Branches and PRs, revision and version consistency, provenance of builds and CI |
| A02 | Software architecture | Critical | Import boundaries, responsibilities, dependency direction, contract drift |
| A03 | Code quality | High | Static analysis, duplication, unreachable paths, maintenance cost and change risk |
| A04 | Music theory engine | Critical | Pitch classes, intervals, keys, spelling, parser, extensions and scales |
| A05 | Harmony and progressions | Critical | Function and ambiguity, secondary dominants, modal interchange, tritone substitution and graph reachability where scoped |
| A06 | Voicing and voice leading | Critical | Inversions, bass, register, reductions, voice assignment, movement and score |
| A07 | MIDI engine | Critical | SMF structure, note pairing, overlaps, timing, metadata and byte determinism |
| A08 | Knowledge base | High | Claims, locators, source rights, graph relationships, publication and review states |
| A09 | Storage | Critical | JSON/schema, old projects, migration, atomic saves, rollback and recovery |
| A10 | Desktop application | Critical | Integrated workflows U01–U15 and state preservation |
| A11 | Glide Shell | High | API compatibility, isolation, modal and window lifecycles |
| A12 | Glide Bento | High | Components, layout constraints, resize and design tokens |
| A13 | UI/UX | High | Visual regressions, information hierarchy, discoverability, actionable errors |
| A14 | Accessibility | High | Keyboard-only use, focus, contrast and scaling, separate native assistive-technology evidence |
| A15 | Internationalization | High | EN/DE catalogs, truncation, fallback and independent INT/DE notation |
| A16 | Performance | High | Cold/warm startup, memory slope, repeated resize, interaction latency and long projects |
| A17 | Security | Critical | Defensive static and dependency review, trust and file access boundaries, malformed input handling |
| A18 | Cross-platform | Critical | Native Windows/macOS/Linux, architecture, Python/Tk and installer matrix |
| A19 | Governance and licensing | Critical | ADR ownership, asset and dependency provenance, distribution obligations |
| A20 | Release engineering | Critical | Build provenance, fresh installation, upgrades, uninstallation and recovery |

## Test effectiveness

Apply static analysis and dependency audits to code and packaging boundaries. Trace requirements to asserted outcomes and inspect whether negative paths and failures are visible. Use targeted mutation tests on critical assertions, adjudicating surviving, equivalent and inconclusive mutants individually. Record sampled locations and denominators. Consult the existing `scripts/check_music_audit_mutations.py`, `scripts/music_audit_references.py` and `scripts/music_audit_oracles.py` after deriving independent expectations. Test cross-layer assumptions with independently sourced oracles, recorded reference versions and explicitly justified semantic differences.

Use seeded property-based tests and benign malformed-input fuzzing on chord notation and corrupted project fixtures. Apply differential and metamorphic tests to independent musical and MIDI references and relationships such as transposition. Use E2E and visual regression for user-visible behavior. Run stress tests and performance benchmarks with pinned workloads and environments. Use isolated fault injection for save errors and interrupted writes. Use clean-room first passes and adversarial review through independent counterexamples and failure cases. Bind every mandatory test to requirements and preserved evidence. Record baseline and candidate comparisons with comparable environments and workloads.

## Music and ADR probes

| Contract | Independent expectations and checks |
| --- | --- |
| [ADR-014](../../../decisions/ADR-014-theorie-perspektiven-und-kontext.md) | Analyze an ambiguous progression in several applicable contexts. Adding, switching or clearing one perspective preserves the others. Exercise recommendations and alternative readings, goal resolution for secondary dominants, borrowed chords and voice-leading implications of scoped substitutions. |
| [ADR-015](../../../decisions/ADR-015-kernvertraege-intervalle-voicing-notation.md) | Compare simple and compound intervals, add2/add9, true DROP2 on a concrete closed voicing, H/B versus B/Bb, enharmonic spelling and MIDI-pitch preservation under respelling. |
| [ADR-016](../../../decisions/ADR-016-v7alt-alterierte-dominante.md) | Distinguish altered pitch-class material, admissible chord tones and exact emitted voicing. Check register, bass, reductions and alternatives under the operative contract. |
| [ADR-017](../../../decisions/ADR-017-midi-export-v01.md) | Pin the operative export parameters at the audited revision. Compare repeated bytes and independently decoded SMF tempo, resolution, event order, duration, channels, velocity and metadata. Record separate DAW evidence. |

For every ADR record its normative statements, dated status, superseding decisions, live code and user entry points, independent oracle and observed evidence. Distinguish implemented, narrowed, superseded, divergent and missing clauses. Include independently derived cases for pitch-class/MIDI arithmetic, enharmonic contexts, chord aliases and identity, 7/9/11/13 and alterations, modes, voice assignment and score, graph edges and reachability, alternate recognition readings, and source-backed learning claims. Keep note spelling, pitch and harmonic interpretation distinct across transforms and locale changes.

## End-to-end matrix

| ID | Action | Observable outcome |
| --- | --- | --- |
| U01 | Launch with a fresh profile | App opens to a usable default state with working focus and settings |
| U02 | Create a project | Clean project gets its own identity, with dirty-state protection for any prior project |
| U03 | Build a pop progression | Chord order and timing agree across editor, keyboard and analysis |
| U04 | Build a jazz progression with extensions | Supported extensions survive editing, preview and save/reopen |
| U05 | Enter German chord notation | H/B use the documented pitches and remain distinct from INT notation |
| U06 | Transpose a progression | Pitches and contextual spelling follow the operative contract; timing is preserved |
| U07 | Compare voicings | Register, inversion and selected bass match preview and diagnostics |
| U08 | Explore harmonic alternatives | Preview preserves the source and confirmed application changes the intended events |
| U09 | Use the instrument and chord recognition | Entered pitches and recognized alternatives agree with input and context |
| U10 | Switch workspaces | Project identity, edits and applicable navigation state are preserved |
| U11 | Save, close and reopen | Project identity, timing, metadata and edits survive round-trip |
| U12 | Undo and redo multiple edits | Both directions restore the expected states and a divergent edit clears redo as specified |
| U13 | Export MIDI and import externally | Independent SMF inspection agrees with export parameters; external DAW import receives its own reviewer record |
| U14 | Open a corrupted project | Recover or report the error; preserve original bytes and the open project |
| U15 | Change language, theme and scale mid-session | Controls remain reachable, display updates consistently and musical content remains stable |

Technical MIDI evidence for U13 is mandatory. The DAW leg remains in the external acceptance handover and is tracked separately from the technical E2E denominator. For each cell record input fixture, actions, expected and actual output, platform and profiles, result, revision, reviewer and evidence. Document existing capability gaps against the confirmed scope.
