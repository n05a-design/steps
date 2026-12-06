# Tulip-Chords product definition

**Status** Proposed Foundation scope for TC-01 through TC-04.

Tulip-Chords will let a STEPS user explore a chord, see its pitches and harmonic context, and capture it in the active progression. The STEPS progression editor remains the shared editing surface. The product targets one permanent workspace within the existing application root and uses the shared Instrument Dock.

## Foundation workflow

1. Choose a tonic and supported context, or explore chromatically. Choose a root and a supported quality or modifier using the canonical chord catalogue.
2. See the chord symbol, spelled intervals, concrete voicing and separate bass role. Change register, inversion or supported voicing. Inspect the result through the existing keyboard and harmonic preview contracts.
3. Preview leaves the project, history and saved bytes untouched. Apply a supported chord explicitly as append, insert or replace through the shared controller. A step-length preference is a proposed TC-04 contract.
4. Edit or undo the capture in the same project, save and reopen it, then use the existing ADR-017 MIDI-file export. Foundation can operate with a silent visual preview.

| Proposed surface | Integration rule |
| --- | --- |
| Session header and chord controls | Show active project context and clearly label exploration context. Use shared Shell navigation and Bento layout. |
| Voicing and bass | Present the actual available voicing, spelling and bass policy. Advertise only supported and reviewed combinations. |
| Instrument Dock | Keep one mounted dock and preserve its lifecycle during workspace changes. Separate local preview from active progression selection. |
| Capture and inspector | Keep capture explicit. Expose relevant analysis with the existing contextual evidence and use shared commands and undo history. |
| Display and input | Establish focus restoration, shortcut precedence and QWERTZ/QWERTY behavior. Verify resizing, DPI, theme changes and screen-reader access. Separate EN/DE UI language from INT/DE note spelling. |

The concept's Play, Advanced and Theory views are proposed presentations of the same state. TC-01 validates the shared surface and the basic workflow. Advanced controls enter as their contracts and tests become available. An illustrative Foundation acceptance sequence uses Cmaj7–Am7–Dm7–G7 in C major, with separate INT/DE spelling cases. Compare preview versus captured project state, confirm insert/replace timing and undo/redo, and verify deterministic MIDI-file output after reopening. Extend the test set with enharmonic spelling, an unsupported chord modifier, a slash-bass chord and a focused text field during workspace change.

TC-05 covers deterministic temporal transformations, TC-06 covers approved real-time input and output, and TC-07 covers recording, presets and advanced exploration. Drums are governed separately by ADR-013. Proprietary assets, factory content and interface replication are outside scope. A custom synth and plugin formats are separate product decisions.
