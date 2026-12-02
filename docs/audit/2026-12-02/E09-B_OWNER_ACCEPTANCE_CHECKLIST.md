# STEPS Owner Acceptance Checklist

Use the isolated development bundle; it does not replace or overwrite an installed STEPS application. Save test projects and exports under a new temporary folder.

1. Start `STEPS-Dev.app` in German or English. Confirm the application opens without a terminal or repository checkout.
2. Review the dashboard, navigation, labels, focus visibility and any clipping at the current display scale.
3. Create a short chord progression and confirm the project remains unchanged until an explicit apply action.
4. Open Harmony Workspace. Try tonic, mode, chord type, relationship and origin-mode controls; check the controls remain reachable in the two-row layout.
5. Inspect the progression with the Instrument Panel and Voicing Inspector. Confirm the displayed analysis follows the selected event.
6. Create a Creative Variation. Compare original and alternative rolls; change the project using another command and confirm stale rolls disappear and Apply/Discard are disabled. Recreate a variation, then explicitly Apply and separately test Discard.
7. Save the project to the temporary folder, close or open another project, and reopen the saved file. Confirm chords, timing and notation remain as expected.
8. Export MIDI to the temporary folder. Confirm the file exists and opens in the DAW without a repair prompt.
9. In a separate DAW document, import the ten `Golden_MIDI` files and the six `DAW_Import_Protocol` probes. Follow `MIDI_DAW_MANUAL_PROTOCOL.md`; record application/version, fixture hashes and any mismatch.
10. Record PASS, FAIL or NOT_RUN for each observation. Attach screenshots for visual issues, include window size, language, theme, display scaling and exact reproduction steps. Do not include private project content in shared evidence.

## Result record

| Date | OS and display | App source commit | Language/theme | Workflow step | Status | Reproduction/evidence |
|---|---|---|---|---|---|---|
| | | | | | | |
