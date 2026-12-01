# E08-F: Advanced Harmony and Creative Exploration

**Date:** 2026-12-01
**Status:** Implemented and locally verified; native, DAW and independent musical acceptance remain open.

## A. Repository

- Starting SHA: `7af1670d4bab8387d8932aa42cfcfffce7232b72`
- Remote main at inventory: `3cf9452a432063b2622081f4ba471967aad59784`
- Branch: `it568-feat-steps-integrated-composition-studio`
- Worktree: clean at branch start
- Remote push: NOT_PERFORMED
- PR, merge, release and schema migration: NOT_PERFORMED

## B. Product development

- Added a pure advanced-harmony projection for secondary dominants and modal interchange.
- Reused existing Roman-numeral, scale, chord and pitch-class domain APIs.
- Added relationship perspectives to the Harmony Workspace.
- Added origin-mode selection for parallel modal interchange.
- Added candidate lists and canvas nodes for advanced candidates.
- Added append, insert and replace preview actions through existing session commands.
- Candidate previews update the existing instrument preview and remain outside project state.

## C. Musical integrity

Verified C-major secondary-dominant relationships:

- A7 — V7/ii — target Dm
- B7 — V7/iii — target Em
- C7 — V7/IV — target F
- D7 — V7/V — target G
- E7 — V7/vi — target Am

Verified C-Aeolian borrowed triads/seventh chords:

- Eb — bIII
- Fm — iv
- Ab — bVI
- Bb — bVII
- Dm7b5 — iiø7

The regular G7 dominant is not duplicated as a secondary-dominant candidate. Candidates contain pitch classes, active-scale/common tones and outside tones. No confidence, quality score or forced modulation/resolution is inferred.

## D. Verification

Passed:

- `python3 -B -m unittest discover -s tests -p 'test_*.py'` — 1163 run, 7 skipped, 0 failures
- `python3 -B -m unittest tests.test_harmonic_map -v`
- `python3 -B scripts/check_glide_integration.py`
- `python3 -B -m glide_shell.selftest` — 16/16
- `python3 -B -m glide_bento.selftest` — 16/16
- `git diff --check`

Musical release report-only output retains independent-review blockers for manual musical areas. Native screenshots, external DAW imports and independent music-theory review remain NOT_RUN or BLOCKED.

## E. Governance

- ADR-014 is respected: relationships remain contextual and descriptive.
- ADR-017 remains unchanged.
- ADR-018 and ADR-019 remain proposed.
- No individual persistent voicing storage or project schema migration was added.
- No tritone-substitution, modulation or style-ranking engine was added.
- The cumulative E08-D/E08-E/E08-F branch remains a strong candidate for Draft-PR consolidation before further large features.
