# Readiness gate for TC-01

**Assessment** 6 December 2026 on main `c7f0bdf` and the [TC-00 technical candidate](https://github.com/n05a-design/steps/pull/303). **Recommendation** Keep TC-01 gated until the open scope, rights and acceptance decisions are recorded.

PASS means the criterion has qualifying evidence for its stated scope. PARTIAL means some evidence exists and the row lists a remaining requirement. FAIL means an observed gap contradicts a required condition. NOT VERIFIED means qualifying evidence is unavailable. NOT APPLICABLE requires an approved scope exclusion with rationale. All applicable criteria must be PASS on the revision proposed for TC-01. The gate is a proposed entry contract and is evaluated by the owner after TC-00. No applicability exclusions are assumed here.

| ID | Entry criterion and evidence | Status |
| --- | --- | --- |
| R1 | The E11-B2/B4 targeted completion is in [PR #303](https://github.com/n05a-design/steps/pull/303). The two original commits remain unavailable. The technical work needs integration and review of the reused slice. | PARTIAL |
| R2 | The existing E10/E11 integration and TC-PRE are in main at `c7f0bdf`. The current E11 follow-up remains R1 work. | PASS |
| R3 | Pinned main passed [Python and Verification](https://github.com/n05a-design/steps/actions/runs/47617500115) and repository checks. Candidate CI and native evidence are attached to [PR #303](https://github.com/n05a-design/steps/pull/303). | PASS |
| R4 | TC-00 uses the existing package sequence and records the current closure in this gate and the decision review. OA-0036 and the broader public-record sync remain under #149. | PARTIAL |
| M1 | Canonical chord definition and notation of the supported Foundation slice have Golden/core coverage. `theory-core` reports READY. Full `7alt` is outside the verified subset and needs a scope disposition before exposure. | PASS |
| M2 | The tested subset uses CLOSE and valid DROP2/ROOTLESS diagnostic variants. The reference voicing path has deterministic bounded output, including an explicit slash-bass constraint. Independent review of the proposed Foundation presentation remains open. | PARTIAL |
| M3 | The staged context uses explicit commit for major/minor and keeps other modes in Harmonic Map exploration. Guided preview and exact library matching distinguish explored from committed context. No mode or notation migration is required for this subset. | PASS |
| M4 | Guided Composition and categorized next chords are integrated. [PR #294](https://github.com/n05a-design/steps/pull/294), native guided smoke and dedicated recommendation tests cover the existing route. Independent musical approval of recommendations remains a scope/release requirement. | PASS |
| M5 | Session controller supports explicit project writes and isolated preview with save/reopen/export integrity. Existing controller, lifecycle and storage regression tests pass. TC-00 will specify Tulip capture semantics using this baseline. | PASS |
| M6 | The shared session and controller implement undo/redo with passing edit, preview and timing regressions. TC-04 will add scenario evidence for the new capture commands. | PASS |
| U1 | Pinned Shell/Bento manifests and self-tests pass. [Main CI](https://github.com/n05a-design/steps/actions/runs/47607605496) includes native display and checkout evidence. | PASS |
| U2 | The global Dock survives existing workspace switches, Settings and resize under [native test coverage](../../../tests/test_universal_instrument.py). Pending ADR and Tulip lifecycle questions are tracked in G2 and U4. | PASS |
| U3 | Native tests enter Guided, verify its active preview, return to the editor and verify the same Dock and selected event. Project replacement resets exploration. The future Tulip view will need its own end-to-end test. | PASS |
| U4 | The [shared input contract](../../architecture/KEYBOARD_ARCHITECTURE.md#workspace-and-input-contract) and native tests cover focus ownership, modifier routing, repeat presses, QWERTZ/QWERTY aliases, modal transfer, project replacement and note release. Assistive and physical-keyboard acceptance remains separate. | PASS |
| G1 | The [Foundation definition](PRODUCT_DEFINITION.md) and [package sequence](ROADMAP.md) document boundaries, shared state and future scope with references to both assessments. | PASS |
| G2 | ADR-018 records the implemented permanent Dock and shared input contract. Remaining proposed provisions await owner disposition. | PARTIAL |
| G3 | TC-00 documents the silent ADR-007 Foundation and standard file export. Owner scope approval remains open. Production audio and live device routing stay in TC-06 and proposed ADR-019. | PARTIAL |
| G4 | The [scope-specific technical comparison](../../../research/gaps/TULIP_CHORDS_FOUNDATION_REVIEW.md#tc-00-technical-comparison) is recorded. Target jurisdictions, independent rights assessment and owner disposition are still needed. | NOT VERIFIED |
| G5 | The owner authorized TC-00 technical preparation. Acceptance of the result and explicit entry approval are still open. | PARTIAL |

**Totals** 12 PASS, 6 PARTIAL, 0 FAIL, 1 NOT VERIFIED, 0 NOT APPLICABLE.

## Recommended sequence

1. Close or explicitly scope out the remaining E11-B2/B4 questions. Carry E11-B1/B3 guided key/next chords and E11-B7 save/reopen/export through relevant product acceptance. Reuse E11 Bento verification and E10-B/B.1 Dock/timing and E10-C/D guidance. Stabilize the relevant E10-E.2 partial capabilities or exclude them explicitly from Foundation. Align the baseline and its acceptance evidence in the owning STEPS work.
2. Run TC-00 against that revision. Reconcile ADR-018 with the mounted Dock, document the silent ADR-007 baseline alongside proposed ADR-019, approve focus and command rules, and qualify the exact reused voicing/context scope. Resolve the Foundation rights review and document the owner's gate decision.
3. Start TC-01 after those checks pass. TC-04 is the checkpoint for complete capture and byte-stable file export. Independent DAW, native accessibility, localization and musical release claims require their corresponding acceptance evidence. TC-06 requires a separate live-device decision.
