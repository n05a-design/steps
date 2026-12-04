# E10-C/D: Dark Harmony and Relationship Review Gap

**Status:** `REVIEW_REQUIRED`; no new harmony claim or rule is approved by this
record. **E10-C/D baseline:** `74f37dc660ec0b23194bd628e614475eb014d993`
(2026-12-03). **Latest audited baseline:** `36c1eda38f8c4b7684371e080ed21e631337197c`
(2026-12-04).

## What exists

- `src/steps/theory/scale.py` defines harmonic-minor scale data.
- `src/steps/progression/guided.py` exposes exploratory palette candidates for
  harmonic minor, secondary diminished chords, and the Neapolitan sixth.
- `src/steps/progression/advanced_harmony.py` has explicit candidate projections
  for secondary dominants and parallel-mode interchange only. The guided
  secondary-diminished and Neapolitan calculations are not registered as
  advanced-harmony relation types.
- `src/steps/keyboard/harmony.py::chord_scale_fit` classifies chord tones as
  inside or outside one supplied scale. It does not establish a contextually
  correct chord-scale choice or harmonic function.
- The progression recommender supplies existing, bounded next-chord candidates;
  that API is not a closed model of extended dominant chains or their context.

The existing functional assertions in
`tests/test_glide_ecosystem.py::EmptyProjectRegression.test_guided_palettes_use_theory_and_project_notation`
verify selected outputs. They are not source-reviewed Golden Cases or
independent music-theory acceptance.

## Evidence limits

- `knowledge/sources/MUSIC_SOURCE_CLAIM_REGISTER.csv` records CLAIM-016
  (harmonic-minor mode-family statement) as `REVIEW_REQUIRED`, not approved.
- E10-F added proposed records `CLAIM-067`–`CLAIM-069` for harmonic-minor
  scale-form distinction, secondary diminished context, and classical
  Neapolitan scope. All remain `REVIEW_REQUIRED`; human review is outstanding.
  Do not infer approval from the implementation or source inspection.
- The local technical-support entry for `How to use chord files.txt`
  (inventory ID `F00621`, SHA-256
  `0615e69f0a5a5bc15bc386ba1380e9ddfaced8254871639972e5192526a91a2a`) is
  classified `OWN_PROJECT_TEXT_ASSUMED_UNVERIFIED` and `METADATA_ONLY`; its
  ownership and usage rights are unresolved. It was not used as authority for
  the implementation or this gap record.
- `docs/product/MARKET_AND_VALIDATION.md` states that current Chord Files
  product behavior is not fully verified. This report therefore compares the
  requirements named in the E10-C/D request with STEPS implementation evidence;
  it does not certify competitor behavior or reproduce protected product text
  or imagery.

## Required gates before expanding teaching claims

1. Register each proposed claim against an identified source edition and
   concrete page/section, with usage clearance, framework, applicability,
   counterexample or competing interpretation, and a named independent reviewer.
2. Add source-bound Golden Cases that include spelling under both `INT` and
   `DE`, musical context, negative/boundary cases, and alternative analyses
   where applicable. Keep computation tests separate from publication review.
3. Implement domain behavior only after its claim and acceptance criteria are
   reviewed. Keep it in `src/steps/`; UI must consume the domain result rather
   than recreate theory rules.
4. Do not change a claim to an approved status or publish definitive teaching
   copy until the designated human music review records acceptance. Translation,
   owner/product, accessibility, and platform reviews remain separate gates.

Related open work remains tracked by OA-0037 (knowledge review), OA-0038
(desktop MVP acceptance), and OA-0039 (localization/accessibility acceptance)
in the [canonical task register](../../docs/operations/OFFENE_ARBEITSAUFFORDERUNGEN.md).

The current source and coverage review is
[E10-F](E10-F_DARK_HARMONY_COVERAGE_AND_SOURCE_REVIEW.md); candidate Golden
Cases remain separate from the canonical master.
