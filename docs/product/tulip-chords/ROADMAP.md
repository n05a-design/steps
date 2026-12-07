# Tulip-Chords package roadmap

**Status** Proposed sequence under the [STEPS roadmap](../../roadmap/ROADMAP_AND_RESOURCE_PLAN.md). E11 stabilization retains priority. TC-PRE is integrated. TC-00 technical integration is complete on main. Production work begins after the owner accepts the TC-01 gate.

| Package | Scope and exit evidence | Dependency |
| --- | --- | --- |
| TC-PRE · Pre-Production & Readiness | Register the package and verify baseline, reuse, gaps, rights questions and entry criteria. | Current STEPS baseline and the two assessments. |
| TC-00 · Architecture & Integration Audit | Re-pin shared baseline and resolve contracts for workspace/dock, focus, chord commands, context, capture, export and rights. Produce acceptance tests and a scope decision. | TC-PRE and stable relevant E10/E11 slice. Owner approval to start the audit. |
| TC-01 · Workspace & Bento Integration | Permanent native workspace with shared navigation, Dock, localization, themes and tested focus/resize rules. | TC-00 and the [production readiness gate](READINESS_GATE.md). |
| TC-02 · Interactive Chord Engine | Root, quality and supported modifier selection backed by canonical definitions, with correct spelling and a visual preview. | TC-01 and qualified chord subset. |
| TC-03 · Harmonic Context & Voicing | Reuse scales, harmonic relationships, applicable voicing, bass and theory views. Test context switch and previews. | TC-02. Existing core qualification can occur in parallel. |
| TC-04 · Progression Capture | Append, insert, replace and qualified step capture through one controller and history, save/reopen and standard MIDI-file export. | TC-01–03 plus capture, timing and notation contracts. Foundation exit. |
| TC-05 · Performance Transformation Engine | Deterministic Direct, Strum and Arpeggio tick transforms, followed by patterns and seeded variation under explicit profiles. | Qualified Foundation voicing and timeline. Offline design is separable from driver work. |
| TC-06 · Keyboard, Audio & Live-MIDI | Qualified input mappings, audible preview and approved MIDI routes with input lifecycle and packaging evidence. | ADR-019 outcome and shared note-event contract. TC-05 profile tests before live performance routing. |
| TC-07 · Recording, Presets & Advanced Exploration | Versioned presets, advanced exploration and recording/overdub under an accepted transport and capture contract. | TC-05/06 for live capture. Preset and exploration design can be reviewed independently. |
| TC-08 · Product Integration & Release Qualification | End-to-end musical, native platform, DAW, accessibility, localization and rights acceptance on the release candidate. | The packages included by the approved release scope. |
