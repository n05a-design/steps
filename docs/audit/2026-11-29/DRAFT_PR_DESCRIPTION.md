# Draft PR: MVVE Operational Closure & Knowledge/Skill Validation Baseline

- **Branch:** `feat/steps-knowledge-skill-validation`
- **Base:** `main` (`c00c7aaea3ec72ad908d24b30338d84d39105413`)
- **Status:** Draft — local commits verified, no unauthorized push/merge, musical release gates remain `BLOCKED`.

## Summary of Changes

1. **Persistent, SHA-256-Bound v2.1 Mutation Cohort (`feat(mvve): persist reproducible historical mutation cohort`):**
   - Added `tests/fixtures/mvve/mutation_cohort_v21.json` (56 frozen AST mutations from `41acc91a11e56cb66291fbf2bb064654d44ab7b4`), `mutation_cohort_v21.sha256`, and `README.md`.
   - Updated `scripts/check_music_audit_mutations.py` so `--replay-v21` verifies SHA-256 integrity and relocates uniquely via `source_context` without `git show 41acc91...`. Dynamic weekly sampling (`--generated-per-module`) remains separate.
   - Updated `.github/workflows/python-tests.yml` to remove the fragile `git fetch 41acc91...` step.
   - Added `FrozenMutationCohortTest` in `tests/test_music_audit_harness.py` (tamper detection + ambiguous/missing relocation rejection).
   - Verified full 77-mutation replay in a fresh shallow clone (`has_41acc91=False`), matching GitHub dispatch `#46182419161` 100% (`REVIEW_REQUIRED` preserved).

2. **Knowledge & Skill Validation Documentation (`docs(audit): add knowledge, skill, and acceptance validation baseline`):**
   - `docs/audit/2026-11-29/KNOWLEDGE_SKILL_VALIDATION_REPORT.md`: full 137-file knowledge inventory, 27-case open register, ontology/graph gap status (6 historical gaps in `NODE_DEFINITION_PROPOSALS.json`), skill audit, and release-gate status.
   - `docs/audit/2026-11-29/FACHABNAHME_KLAVIERSPIELER_PAKET.md`: plain-language German musical acceptance packets for piano players & domain reviewers.
   - `docs/audit/2026-11-29/ABCD_BENCHMARK_READINESS_AND_COST.md`: Arm A/B/C/D technical readiness, verified holdout hashes, and Pilot/Extended cost estimates (`NOT_RUN` until owner authorization).

## Verification
- `python -B -m unittest tests.test_music_audit_harness -v`: 14/14 PASS
- `python -B scripts/evaluate_knowledge_adapter.py --json`: 25/25 runtime PASS (0 FAIL, 13 coverage pending)
- `python -B scripts/run_knowledge_benchmark.py`: 92 PASS, 0 FAIL, 27 PENDING
- `python -B scripts/verify_musical_release.py --report-only`: 2 READY (`theory-core`, `midi-export`), 10 BLOCKED
- Fresh shallow clone (`has_41acc91=False`) full `--replay-v21 --strict-generated`: exact 77/77 match vs. GitHub dispatch `#46182419161`
- Secret/PII check on all newly added files: clean (no private holdout keys or secrets committed)
