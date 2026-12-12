# E13-D desktop qualification

The base is integrated main `81429838f2fb6b61a3d63c38fdda4be1ec757cad`. [#329](https://github.com/n05a-design/steps/pull/329) and its three [native packages](https://github.com/n05a-design/steps/actions/runs/48966664485) share tree `8afa5df5cfa22f44e352dca34e58e2eb8e8b5538`. [Post-merge CI](https://github.com/n05a-design/steps/actions/runs/48967724628) passed 16 jobs and skipped Continuous Music Validation. The [E13-C.2 workflow report](E13C2_MUSICAL_WORKFLOW_EVIDENCE.md) remains the evidence for that slice.

## Desktop deltas

| Product function | Existing UI and evidence | Gap and priority | E13-D qualification |
|---|---|---|---|
| Enter or replace a chord | Detailed editor, catalogue and desktop/i18n tests | The initial example occupied the editable field. An appended draft such as `Cmaj7Cmaj7` exposed parser text in English. Blank submissions gave no response. High. | The field opens blank and retains the example in the instruction. Return adds and selects the submitted text for the next edit. Empty and invalid drafts show actionable EN/DE feedback beside the entry, and focus returns directly to it. Editing again clears the validation message. |
| Inspect, delete and undo | Linked roll, list, keyboard and E13-C.2 regression | Deleting the final chord left its preview diagram and chord title in the editor. The existing empty roll could retain old-language text. High. | Empty state clears the editor chord diagram and redraws the roll on language change. Undo restores inspection. The dock continues to reflect the selected event. |
| Keyboard navigation | Standard Tk traversal, canvas paging and existing Piano Roll arrow bindings | Tab and Shift+Tab could move focus outside the visible composition canvas without scrolling. High. | The host viewport minimally reveals the focused descendant using the existing scoped bindtag. The 480 × 560 regression verifies the actual focus target, visible focus role, scroll position, and unchanged controller revision. |
| MIDI export | Shared studio, preview/revision guard and persistence tests | The desktop could offer to produce a file with no chord events. Medium. | The existing command explains how to proceed when empty. The non-empty studio, export and file-format contracts are retained. |
| Map, Explorer, Voice-Leading Lab, reviewed library | Existing harmonic, ecosystem and desktop workflow tests | Remaining product and native accessibility acceptance. | Related regression evidence stays in the existing modules, including G8/G11, save/reopen, stale MIDI preview and settings leave guard. |

The editor feedback regression drives EN/DE in both INT and DE notation. MIDI bytes and revision are compared while the active locale changes and malformed inputs are rejected. This evidence covers synthetic desktop mechanics. Screen-reader announcement, independent linguistic and music review and external DAW imports have their own acceptance gates.

## Framework evidence

At 480 px on Windows 11 10.0.26300, win32 Tcl/Tk 9.0.4 and Tk scaling 1.334, the Settings title uses Arial Bold 22 pt (ascent 27, descent 7, line space 34 px). The entry uses Arial 10 (line space 16 px), and the placeholder Arial 9 (line space 15 px).

| Locale | Title right edge | Search entry left edge | Placeholder left edge | Minimum gap |
|---|---:|---:|---:|---:|
| DE | 197 px | 234 px | 197 px | 0 px |
| EN | 121 px | 234 px | 134 px | 13 px |

The compact layout preconditions run for both languages. The measured rendering profile now requires the existing 8 px rule for EN and preserves the DE reproduction with a lower bound of 0 px against regressions. Other rendering profiles retain the existing expected-defect assertion and require qualification if the observation changes. A and E reproduced in their existing tests on this Windows host. Findings A, B and E remain open. C/D remain mitigated. Checkpoint `240d2b60`, runtime `3c43321b`, standards `28f17bac`. Canonical Glide main matched the handover at `fe6358af`.

The earlier #329 pilot starts received `pull_request_target` and ended before jobs were created. The workflow accepts the corresponding opened and ready-for-review events on main. Actions are enabled and the job requests scoped permissions. The local verifier and [post-merge pilot check](https://github.com/n05a-design/steps/actions/runs/48967724636) succeeded. The available GitHub evidence gives no reproducible repository-side cause for the original startup failures.

Tracking [#151](https://github.com/n05a-design/steps/issues/151), [#154](https://github.com/n05a-design/steps/issues/154), [#149](https://github.com/n05a-design/steps/issues/149). The [owner checklist](../2026-12-10/E11_GUIDED_OWNER_ACCEPTANCE_CHECKLIST.md) provides G8 and G11. Reuse the [DAW import protocol](../../quality/MIDI_DAW_MANUAL_PROTOCOL.md) and #329 fixtures. The E13-D PR and OneDrive handover contain the exact test and build results.
