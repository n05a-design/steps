# Readiness gate for TC-01

**Assessment** 6 December 2026 on [baseline `8f70014`](VERIFICATION.md). **Recommendation** Keep TC-01 gated. TC-00 is the next review package after stabilization of the reused STEPS slice and owner authorization.

PASS means the criterion has qualifying evidence for its stated scope. PARTIAL means some evidence exists and the row lists a remaining requirement. FAIL means an observed gap contradicts a required condition. NOT VERIFIED means qualifying evidence is unavailable. NOT APPLICABLE requires an approved scope exclusion with rationale. All applicable criteria must be PASS on the revision proposed for TC-01. The gate is a proposed entry contract and is evaluated by the owner after TC-00. No applicability exclusions are assumed here.

| ID | Entry criterion and evidence | Status |
| --- | --- | --- |
| R1 | Close the E11 integration decision for the reused Foundation scope. The cumulative merge is present, but B2/B4 recovery and the scope/acceptance disposition remain open in [PR #300](https://github.com/n05a-design/steps/pull/300). | PARTIAL |
| R2 | Required implemented PRs are in `main`. E10-B/B.1 and E10-C/D plus E11 #294–#301 are present. Unrecovered B2/B4 remain in R1. | PASS |
| R3 | Combined automated baseline passes on the pinned main. Local suite ran 1,251 cases with 6 skips. [Main CI](https://github.com/n05a-design/steps/actions/runs/47607605496) includes native smoke and packaging-related checks. | PASS |
| R4 | Operational roadmap and Foundation dependencies agree with current evidence. TC-PRE records the E11 merge, but OA-0036 and the broader public-record sync remain under [#149](https://github.com/n05a-design/steps/issues/149). | PARTIAL |
| M1 | Canonical chord definition and notation of the supported Foundation slice have Golden/core coverage. `theory-core` reports READY. Full `7alt` is outside the verified subset and needs a scope disposition before exposure. | PASS |
| M2 | Approve the supported calling contract for voicing, including bounds, inversion, bass, reduction and stable output. Implemented contracts have regression evidence. Desktop voicing still needs independent review and a mapped Foundation subset. | PARTIAL |
| M3 | Tonic and mode management work for the Foundation scope. Current key versus explored-mode behavior exists and the map tests seven modes. Confirm the scope and rules for keeping a mode in preview versus saving it to the project. | PARTIAL |
| M4 | Guided Composition and categorized next chords are integrated. [PR #294](https://github.com/n05a-design/steps/pull/294), native guided smoke and dedicated recommendation tests cover the existing route. Independent musical approval of recommendations remains a scope/release requirement. | PASS |
| M5 | Session controller supports explicit project writes and isolated preview with save/reopen/export integrity. Existing controller, lifecycle and storage regression tests pass. TC-00 will specify Tulip capture semantics using this baseline. | PASS |
| M6 | The shared session and controller implement undo/redo with passing edit, preview and timing regressions. TC-04 will add scenario evidence for the new capture commands. | PASS |
| U1 | Pinned Shell/Bento manifests and self-tests pass. [Main CI](https://github.com/n05a-design/steps/actions/runs/47607605496) includes native display and checkout evidence. | PASS |
| U2 | The global Dock survives existing workspace switches, Settings and resize under [native test coverage](../../../tests/test_universal_instrument.py). Pending ADR and Tulip lifecycle questions are tracked in G2 and U4. | PASS |
| U3 | Existing navigation and some preview/selection behaviors have native and controller tests. TC-00 must specify one roundtrip that proves the required focus, selection and preview cleanup across the Foundation boundary. | PARTIAL |
| U4 | Existing command and focus mechanisms are present. A single agreed keyboard/shortcut precedence, text-input focus and release contract for the new workspace is missing. | FAIL |
| G1 | The [Foundation definition](PRODUCT_DEFINITION.md) and [package sequence](ROADMAP.md) document boundaries, shared state and future scope with references to both assessments. | PASS |
| G2 | [ADR-018](../../../decisions/ADR-018-music-keyboard-domain.md) remains proposed despite the merged global Dock. Owner disposition and a written integration contract are pending. | PARTIAL |
| G3 | [ADR-007](../../../decisions/ADR-007-audio-nur-dateiexport-v01.md) supports a file-export Foundation, and ADR-019 is proposed. Approve the silent Foundation boundary and shared implementation ownership. Live backend selection can remain open until TC-06. | PARTIAL |
| G4 | A scoped [rights checklist](../../../research/gaps/TULIP_CHORDS_FOUNDATION_REVIEW.md) is prepared. No recorded Foundation-specific patent, brand or third-party rights disposition was available. | NOT VERIFIED |
| G5 | No TC-00 owner authorization or audit acceptance was available. Record authorization, then accept the audit output before opening TC-01. | NOT VERIFIED |

**Totals** 9 PASS, 7 PARTIAL, 1 FAIL, 2 NOT VERIFIED, 0 NOT APPLICABLE.

## Recommended sequence

1. Close or explicitly scope out the remaining E11-B2/B4 questions. Carry E11-B1/B3 guided key/next chords and E11-B7 save/reopen/export through relevant product acceptance. Reuse E11 Bento verification and E10-B/B.1 Dock/timing and E10-C/D guidance. Stabilize the relevant E10-E.2 partial capabilities or exclude them explicitly from Foundation. Align the baseline and its acceptance evidence in the owning STEPS work.
2. Run TC-00 against that revision. Reconcile ADR-018 with the mounted Dock, document the silent ADR-007 baseline alongside proposed ADR-019, approve focus and command rules, and qualify the exact reused voicing/context scope. Resolve the Foundation rights review and document the owner's gate decision.
3. Start TC-01 after those checks pass. TC-04 is the checkpoint for complete capture and byte-stable file export. Independent DAW, native accessibility, localization and musical release claims require their corresponding acceptance evidence. TC-06 requires a separate live-device decision.
