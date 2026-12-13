# E13-E integrated desktop qualification

The baseline is STEPS [main `4cd4518`](https://github.com/n05a-design/steps/commit/4cd451811582a9c5ba33f655afd4fb53def46930) with E13-D integrated via [#330](https://github.com/n05a-design/steps/pull/330). The [scheduled run on that revision](https://github.com/n05a-design/steps/actions/runs/49010602023) passed Continuous and External Music Validation. The eight other jobs were skipped by design. E13-E is in [draft PR #331](https://github.com/n05a-design/steps/pull/331). The first implementation commit is `7d4974ada8e30bd6eed10bc27369fdfcb7598174`. Issues [#151](https://github.com/n05a-design/steps/issues/151), [#154](https://github.com/n05a-design/steps/issues/154) and [#149](https://github.com/n05a-design/steps/issues/149) remain open.

## Project integrity and instrument rendering

- A new project's first and second save produced different project IDs and creation timestamps. A corrupted primary with a readable ID consequently rejected its own previous backup. The session now retains the project template after a successful atomic write. The regression failed on the previous ID comparison and now verifies same-project backup recovery, chords and clean state. Failed writes leave the session and history unchanged. Existing files created by older builds may have preceding backups with unrelated IDs. The existing identity check still applies to those files.
- Native profiling showed repeated full keyboard repaints when the visual model was unchanged. The canvas now retains the newest view model and reconfigures only changed keys at the same viewport and geometry. Theme, badge and geometry changes still repaint as needed. An Aqua probe compared every item's configured drawing properties and coordinates for idle, pressed and released states. A regression also exercises color changes after a partial repaint.
- About and More Projects retained unreferenced native Tk logos after their views closed until cyclic garbage collection. Aqua reproduction with GC suspended showed one additional unused 86 px image per About close. The full Aqua suite and Ubuntu/Xvfb caught the same resource count delta. The STEPS host now owns these page images via the public Bento logo provider and deletes them when the page is destroyed. The focused regression retains the retired page objects and checks that every image created by the page is released. The archived resource paths and bytes are unchanged.
- The 24-event reference repeats Cmaj7–Am7–Dm7–G7, includes overlapping and irregular timings at the beginning, middle and end, and grows to 25 events through a split followed by a reorder. The desktop regression checks positional selection, a scrollable chord list, rendered event identity, undo/redo, a 3/4 meter at 96 BPM, Guided Composition, Harmony, Detailed Editor, settings, two language/theme cycles, new project, reopen and repeat save. The structured file comparison retains the project ID, creation date and all other stable data. CLOSE in SMF Format 0 and 1 and DROP2 exports are byte-identical across navigation and reopen. ROOTLESS is unavailable for this specific four-tone reference. Existing ADR-017 Goldens cover supported ROOTLESS cases.
- The existing [native dialog workflow](../../../tests/native_ui/README.md) covers the Reviewed Progression Library, recommendation adoption, Voice-Leading-Lab inspection, timing edits, MIDI options, save/reopen and failures. E13-C.2 and E13-D continue to supply the independent interaction regression evidence for those stages. The Reviewed Progression Library uses its existing published PROG-001 provenance. No source or claim was added.

## macOS measurement

Apple M2, macOS 27.2.1, arm64, Python 3.14.5, Tcl/Tk 9.0.3 Aqua. The built-in display is 2560×1664 Retina, with Tk scaling 1.335 and a 1024×720 initial window. Startup opened in Dark/EN with an isolated data directory. Five fresh processes per revision measure from imports through mapped Home and event drain. The filesystem page cache was uncontrolled. The workspace cycle traverses Guided, Detailed Editor and Harmony with an event drain after each transition. These observations measure the source app.

| Median (ms) | Main baseline | Initial candidate observation |
| --- | ---: | ---: |
| Fresh process, mapped Home | 1020.81 | 1209.42 |
| First Guided / Detailed Editor / Harmony | 116.57 / 327.61 / 105.80 | 124.96 / 341.56 / 128.95 |
| First Harmonic Map / Settings / About | 183.05 / 253.28 / 131.59 | 214.06 / 275.45 / 151.77 |
| Refresh 24 chords / theme / language | 156.41 / 360.44 / 390.90 | 180.57 / 390.27 / 401.59 |
| Resize / warm workspace cycle | 193.68 / 674.00 | 211.53 / 722.02 |

The candidate process measurements coincided with a separate CPU-intensive local test job. The table gives environment-specific observations and cannot establish a full-window before/after improvement. Across five cycles, both versions returned to 20 registered Tk images, zero pending callbacks at the sampled event drain, three project listeners and two preview listeners.

The paired paint probe interleaves the baseline Git blob and candidate keyboard classes in the same interpreter, theme, display and 49-key viewport (MIDI 36–84), after layout. Each result is five batches of 100 model updates. Event drain is outside the timings.

| Keyboard work | Baseline | E13-E |
| --- | ---: | ---: |
| Unchanged models, median | 101.358 ms | 0.211 ms |
| Unchanged models, Tk item writes | 24,500 | 0 |
| Alternating one held key, median | 104.037 ms | 5.617 ms |
| Alternating one held key, Tk item writes | 24,500 | 500 |

These results qualify the measured code path on Aqua/Tk 9. The host has no compatible native Aqua Tk 8.6 runtime for direct comparison. The Windows Tk 9 E13-D run and Linux/Xvfb evidence cover their documented scopes.

## Glide compatibility and known findings

STEPS uses Shell 0.17.0, Bento 0.8.0, Glide system V1.131.0 and catalog 2026.12.07. The [checkpoint](../../../GLIDE_INTEGRATION_MANIFEST.json) is `240d2b605216bc2def0dbe99bda8c7cc10f07cea28ac9f41aaddfb1a8726f3b9`, runtime source `3c43321bc1ffcee34e7ace57e9b0b2d587eb9f01` and standards source `28f17bacaf0c59ec8fd7f3728c23fe9b02e2cb23`.

D114/G6.1 at Glide [#249](https://github.com/n05a-design/glide-to-do/pull/249), canonical main `181a3df891dc60f09a48497b8480a56610a05777`, prepares the Glide host settings inventory and updates docs to system V1.132.0. The Git diff from the recorded runtime source shows only Markdown changes under both managed framework directories. The upstream integration manifest describes the settings adapter as prepared. Runtime and settings-view behavior therefore remain compatible. The 107 Glide Format-2 keys, host actions and renderer routes belong to the Glide product. STEPS already has its own typed registry, draft, localized labels, host actions, migration defaults and atomic preference persistence. Any future standards-only adoption can update the pinned documents and inventory jointly once their guidance applies to the host. A qualified framework checkpoint goes through the separate adoption contract.

The [upstream issues](../../governance/glide/UPSTREAM_REQUESTS.md) and [work order](../../governance/glide/GLIDE_WORK_ORDER_E13B.md) remain the sources for A–E. A (global wheel binding), B (compact header spacing) and E (fixed license wrapping) remain open. C (choice labels) and D (unlisted Settings workspace) retain their tested host adapters. E13-D's Windows/Tk 9.0.4 compact-header measurements were 13 px in EN and 0 px in DE against an 8 px minimum. Existing manifest resources and AutoCRLF attributes are unchanged.

## Acceptance and evidence

- The E13-D receipts bind all three successful [native packages](https://github.com/n05a-design/steps/actions/runs/48969309368) to tree `889404e6847cac0009586bcc6c9832eac9217cb0`, identical to the integrated main tree. The historical packages and receipts were verified against their stored SHA-256 manifest. The macOS development bundle passed deep signature, resource, EN/DE headless and parsed MIDI checks outside the source directory.
- Use the existing [G8/G11 checklist](../2026-12-10/E11_GUIDED_OWNER_ACCEPTANCE_CHECKLIST.md) and the companion OneDrive acceptance entry for the exact development package. A human records the result, locale, theme, display scale, source revision and archive SHA-256. Independent EN/DE terminology and native accessibility review are pending.
- The six existing [DAW fixtures](../../quality/MIDI_DAW_MANUAL_PROTOCOL.md) match their archived checksums. Independent DAW imports on this macOS host are `NOT_RUN`. No suitable installed DAW was found in the application directories, Spotlight index or mounted volumes checked.
- The [musical release report](../../governance/MUSICAL_RELEASE_ACCEPTANCE.md) marks theory-core and MIDI export READY on the baseline. The ten other areas require independent review, approved knowledge or both. The local pilot verifier confirms eight existing approvals. The separate GitHub pilot PR run on the initial head reported `startup_failure` and started zero jobs.
- The PR requires human technical review of the save/recovery change and a revision-bound owner merge decision. Product acceptance, localization, native accessibility, DAW, music and release approvals are separate.
