# E10-C/D: Chord Files Coverage and Guided UX

**Status:** implementation and evidence draft; no product, music, translation,
accessibility, or release acceptance is implied. **Qualified baseline:** `main`
at `74f37dc660ec0b23194bd628e614475eb014d993` (E10-B.1, PR #284, 2026-12-03).
This assessment preserves that baseline and records the limited Guided
Composition changes in this branch.

## Scope and evidence boundary

This is an implementation comparison against the Chord Files product
requirements named in the E10-C/D assignment. It does not certify third-party
product behavior or reproduce protected source text or imagery. Existing STEPS
domain, `SessionController`, project format, MIDI export, global keyboard,
mini-keyboards, progression editor, and Piano Roll are reused; this work does
not replace or migrate them.

`How to use chord files.txt` is listed locally as inventory item `F00621`,
SHA-256 `0615e69f0a5a5bc15bc386ba1380e9ddfaced8254871639972e5192526a91a2a`,
with rights `OWN_PROJECT_TEXT_ASSUMED_UNVERIFIED` and use `METADATA_ONLY`.
It was not used as authority. `docs/product/MARKET_AND_VALIDATION.md` also
states that current Chord Files behavior is not fully verified.

## Requirement coverage

| Requirement | Status | Current evidence and limit |
|---|---|---|
| Main Chords | **IMPLEMENTED** | The guided palette and harmonic map provide diatonic chord choices from the project key (`src/steps/progression/guided.py`, `src/steps/keyboard/harmony.py`). |
| Key selection | **PARTIAL** | Guided Composition previews a tonic and major/minor mode; applying the choice to the project is a separate explicit action. This branch labels the selector “Key” / “Tonart”; it does not change preview or apply semantics. |
| Chord families | **PARTIAL** | Guided triad/seventh choices and the broader 31-template catalogue exist, but they are not one complete, consistent, reviewed domain palette. |
| Secondary Dominants | **IMPLEMENTED** | Existing domain/guided candidate projections are present in `src/steps/progression/advanced_harmony.py` and the guided progression layer. Their existence is not independent music-review approval. |
| Modal Interchange | **IMPLEMENTED** | Existing parallel-mode borrowing projections and guided choices are present. The exposed mode breadth varies by view; no new theory rules are added here. |
| Next-Chord Recommendations | **PARTIAL** | The session recommender supplies bounded candidates and its no-candidate state has non-empty explanatory text. Candidate context and an obvious next action are not consistently explained in the guided view. |
| Dark Harmony | **BLOCKED** | Exploratory palette groups exist, but approved teaching claims are blocked pending source, rights, Golden Case, and independent music review. |
| Mini-Keyboards | **IMPLEMENTED** | Existing chord/scale keyboard diagrams are reused. This branch makes the existing localized C–C diagram legend visible in Guided Composition. |
| Global Keyboard | **IMPLEMENTED** | Existing app-wide keyboard remains available; it is not rebuilt here. |
| Progression Editing | **IMPLEMENTED** | Existing progression/session editing remains the action path after adding a chord. |
| Piano Roll | **IMPLEMENTED** | Existing MIDI-derived Piano Roll is reused; no alternate note or export representation is introduced. |
| Contextual Learning Hints | **PARTIAL** | Guided palette hints and previews exist, but coverage and recommendation explanations are not consistently contextual. This branch corrects the misleading key label and exposes the diagram legend without adding unreviewed theory copy. |

### Advanced domain coverage

These are implementation capabilities, not reviewed or publishable theory
claims:

| Area | Status | Evidence limit |
|---|---|---|
| Harmonic minor | **PARTIAL** | Scale data and exploratory guided candidates exist; CLAIM-016 remains `REVIEW_REQUIRED`. |
| Secondary diminished chords | **PARTIAL** | Guided candidates exist, but are not registered as explicit `advanced_harmony.py` relation types; no matching reviewed claim was found in the targeted claim-register check. |
| Neapolitan harmony | **PARTIAL** | An exploratory Neapolitan-sixth palette group exists; no matching reviewed claim was found in the targeted claim-register check. |
| Extended dominant relationships | **PARTIAL** | The recommender has bounded options, not a closed, context-reviewed model of extended dominant chains. |
| Chord/scale relationships | **PARTIAL** | `chord_scale_fit` identifies chord tones inside or outside one supplied scale. It does not choose a contextually correct scale or establish harmonic function. |

No item marked `IMPLEMENTED` means that musical, product, or translation
acceptance has been granted. `BLOCKED` applies to publishing advanced harmony
as reviewed teaching content; it does not claim that the exploratory UI is
absent.

## Guided workflow and native observation

The existing workflow remains: choose or preview a key, discover and preview a
chord, inspect its keyboard diagram, add it, use session recommendations,
edit the progression, and export MIDI through the established editor/export
path. Key preview remains separate from applying the project key. The
additional diagram legend is explanatory only and does not alter chord
calculation.

A macOS arm64 development app was built and its built-in verification
completed. A native screenshot at 1024×752 showed the Guided Composition
surface with the “Choose a key” step, chord palette and preview, visible
diagram legend, add action, and global keyboard. Direct native control clicks
did not visibly change state in the available computer-use interaction, so an
end-to-end native manual run through progression editing and MIDI export was
**not** observed. The screenshot is a session observation, not a checked-in
image artifact or human acceptance. Desktop regression tests provide
automated interaction evidence separately.

The build receipt at `/tmp/STEPS-E10C-macos-arm64/STEPS-Dev-verification.json`
records checkout revision `74f37dc660ec0b23194bd628e614475eb014d993`,
`checkout_has_tracked_changes: true`, and executable SHA-256
`95ff9115fe75b581dd213383217ce2432d97b207b7b9af67bdb157b3cd8baa4f`.
The development bundle is 31 MiB; aggregate SHA-256 over its sorted files is
`79c4614141dd5828de25dd6fbe3fb1bf814e5ea7e0b783cc1c94e2bab40fc658`.
These temporary build artifacts are not included in the repository.

## Verification evidence

The focused checks and regression gates run for this branch are recorded here
as automated evidence, not as human acceptance:

| Command | Result |
|---|---|
| `python3 -B scripts/check_glide_integration.py` | PASS |
| `python3 -B -m glide_shell.selftest` | PASS, 16/16 |
| `python3 -B -m glide_bento.selftest` | PASS, 16/16 |
| `python3 -B .agents/skills/steps-knowledge-curation/scripts/validate_register.py --json` | PASS, 9 work items, 0 validation errors |
| `python3 -B .agents/skills/steps-knowledge-curation/scripts/check_reference_ids.py --json` | PASS, 392 identities checked, no errors or warnings |
| `python3 -B -m unittest discover -s .agents/skills/steps-knowledge-curation/tests -v` | PASS, 88 tests |
| `python3 -B scripts/audit_knowledge_coverage.py --write` followed by `--check` | PASS; refreshed the generated inventory for the newly added research-gap file (research inventory 1,790 → 1,791); no claim or review status changed. |
| `python3 -B scripts/run_knowledge_benchmark.py --scope pilot` | PASS, 8/8 |
| `python3 -B scripts/run_knowledge_benchmark.py --scope publication` | PASS, 3/3 |
| `python3 -B scripts/render_reviewed_progressions.py --check` | PASS, exit 0 |
| `STEPS_REQUIRE_DESKTOP_TK=1 python3 -B -m unittest discover -s tests -p 'test_*.py'` | PASS, 1,196 tests, 7 skipped. The first run preceded creation of this report and failed only on its then-missing relative link; the rerun after adding it passed. |

The focused guided UI and locale tests passed before the full suite:

- `STEPS_REQUIRE_DESKTOP_TK=1 python3 -B -m unittest tests.test_glide_ecosystem.GlideEcosystemDesktop.test_guided_composition_scroll_harmony_and_polyphonic_keyboard -v`
- `python3 -B -m unittest tests.test_i18n.TestLocaleManager.test_guided_key_and_diagram_labels_are_localized tests.test_i18n.TestLocaleManager.test_catalogs_have_identical_keys_and_placeholders -v`
- `python3 -B -m unittest tests.test_glide_ecosystem.EmptyProjectRegression.test_guided_palettes_use_theory_and_project_notation -v`
- `python3 -B scripts/check_documentation_consistency.py --check` — PASS.
- `git diff --check` — PASS.

## Outstanding human review

- **Music/knowledge:** OA-0037; CLAIM-016 remains `REVIEW_REQUIRED`. Source
  edition, concrete locators, rights, competing analyses, source-bound Golden
  Cases, and an independent reviewer are still required before expanding
  teaching claims.
- **Owner/product and desktop MVP:** OA-0038 and open issue #151 remain open.
  The manual first-time flow and product acceptance are not claimed here.
- **Localization/accessibility:** OA-0039 and open issue #154 remain open.
  Catalog parity and automated UI checks do not replace native translation,
  keyboard/focus, contrast, or accessibility review.
- **Release/platform:** no release or publication is authorized. Signing,
  notarization, cross-platform package proof, and owner acceptance remain
  separate gates.

Related open work: [#151](https://github.com/n05a-design/steps/issues/151)
and [#154](https://github.com/n05a-design/steps/issues/154).
