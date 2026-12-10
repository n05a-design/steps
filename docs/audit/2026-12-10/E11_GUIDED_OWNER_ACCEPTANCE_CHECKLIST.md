# STEPS E11 Guided Workflow Owner Acceptance Checklist

This checklist extends the [E09-B owner acceptance checklist](../2026-12-02/E09-B_OWNER_ACCEPTANCE_CHECKLIST.md) with the integrated E11 workflow and the E10-E.2 Guided Harmony follow-up ([PR #322](https://github.com/n05a-design/steps/pull/322)). It is the procedure for the personal product acceptance under [#151](https://github.com/n05a-design/steps/issues/151) and OA-0038. It does not replace the independent music review (OA-0037), localization review (OA-0039), DAW imports in two applications or native accessibility acceptance. Automated tests and CI are not acceptance evidence for these steps.

## Preparation

- Use a development bundle built from one exact source commit. Record the commit, the bundle receipt and the package SHA-256. Steps G3, G5 and G6 need a commit that contains PR #322; on an older commit record them as `NOT_RUN`.
- Use a new temporary folder for projects and exports. Do not use private projects.
- Run once in English with the Light theme and once in German with the Dark theme. Record the display scaling.

## Guided workflow

| ID | Action | Expected observation |
|---|---|---|
| G1 | Start the app with no project and open *Composition* (*Komposition*). | Steps 1–3 are visible. The progression area shows the empty-state text. Keyboard focus reaches the key selector. |
| G2 | Choose a different key and mode in step 1 without applying it. | The palette and chord preview follow the chosen key. The project key, the workspace subtitle and the progression stay unchanged. |
| G3 | With a preview key active, check the status text below the key controls. | The project key and the palette preview key are shown on separate lines. |
| G4 | Use *Use as project key* (*Als Projekttonart übernehmen*), then Undo and Redo. | The project key changes only on apply. Undo restores the previous key; Redo applies it again. |
| G5 | Use *Explore in Harmonic Map* (*In harmonischer Map erkunden*) with a minor key, then with a major key. | The Harmony Workspace opens with that tonic and Aeolian or Ionian mode. The project key label still shows the committed key. Other modes chosen in the Map do not change the project. |
| G6 | In step 2, open *More chord types…* in the Guided view, the Harmony Workspace and the standalone Harmonic Map dialog. Add one chord from each. | All three show the same 31 chord types. Each add appends exactly one chord and can be undone. |
| G7 | Add a first chord, then a second chord from step 2. | The chord appears in the progression and the piano roll. The next-chord list appears. |
| G8 | In *What could come next?* (*Wie könnte es weitergehen?*), use *Preview* (*Vorschau*) on two suggestions. | The list names the source chord and the project key. The preview shows the chord on the diagram and the global keyboard, the shared chord tones or “No shared chord tones”, and the model explanation or the review-pending note. The progression does not change. |
| G9 | Add a suggestion with its *+ chord* button, then Undo. | Exactly one chord is appended; Undo removes it. |
| G10 | Enter an invalid tempo in *Project BPM*, then a valid tempo, and apply. | The invalid value shows the tempo error and leaves the project tempo unchanged. The valid value changes the tempo; Undo restores it. |
| G11 | Click chords in the piano roll and use Left/Right. | The selection label, the diagram and the global keyboard follow the selected chord. |
| G12 | Build C, G, Am, F in C major. | *Reviewed examples for this progression* appears and opens PROG-001. A different key or order does not show the link. |

## Save, reopen and export

| ID | Action | Expected observation |
|---|---|---|
| S1 | Save the project in the temporary folder, open another project, and reopen the saved file. | Chords, key, tempo, timing and notation match. Guided returns to the project key; a previous preview key is not restored. |
| S2 | Export MIDI with the default settings from the Guided view. | The export confirmation names the file. The project is unchanged. |
| S3 | Import the exported file into the DAW (see [MIDI_DAW_MANUAL_PROTOCOL](../../quality/MIDI_DAW_MANUAL_PROTOCOL.md)). | No repair prompt. Tempo, chord count and track structure match the project. Record DAW name, version and file SHA-256. |

## Language, theme and keyboard

| ID | Action | Expected observation |
|---|---|---|
| L1 | Repeat G1–G10 in German with the Dark theme. | All visible text is German, with no clipped or overlapping labels. Note names follow the notation setting, which is independent of the UI language (`H` with DE notation). |
| L2 | Complete G2, G4, G7 and G9 with the keyboard only. | Every control is reachable, and the focus indicator stays visible. |

## Result record

Record `PASS`, `FAIL` or `NOT_RUN` for each ID. For each `FAIL`, give the window size, language, theme, display scaling and reproduction steps. Technical defects go to GitHub Issues with the `defect` label. The private owner register keeps the acceptance decision.

| Date | OS and display | App source commit | Package SHA-256 | Language/theme | ID | Status | Reproduction/evidence |
|---|---|---|---|---|---|---|---|
| | | | | | | | |
