# STEPS – Knowledge & Skill Validation Report (2026-11-29)

- **Repository:** `n05a-design/steps`
- **Base `main` commit:** `c00c7aaea3ec72ad908d24b30338d84d39105413`
- **Working branch:** `feat/steps-knowledge-skill-validation`
- **Scope:** MVVE Operational Closure (frozen v2.1 mutation cohort), Knowledge Inventory, 27 Open Knowledge Cases, Ontology/Graph & Skill Audit, A/B/C/D Benchmark Status, and Musical Acceptance Handoff.

---

## 1. MVVE Operational Closure

### 1.1 Versioned, SHA-256-Bound v2.1 Mutation Cohort
- **Artifacts added:**
  - `tests/fixtures/mvve/mutation_cohort_v21.json` (56 frozen AST mutations from `41acc91a11e56cb66291fbf2bb064654d44ab7b4`, `mvve-v2.1-ast-sampler-limit4`)
  - `tests/fixtures/mvve/mutation_cohort_v21.sha256` (`62be969fabb0c3aba77fc82680a29eb172153bc5af4e5d94e1ce9a1c5ebb8ed7`)
  - `tests/fixtures/mvve/README.md`
- **Runner & CI updates:**
  - `scripts/check_music_audit_mutations.py`: `--replay-v21` now verifies the SHA-256 digest of `mutation_cohort_v21.json`, validates all 56 entries/paths, and relocates each mutation uniquely via `source_context` (missing or ambiguous context explicitly fails as `NOT_APPLICABLE`, never silently skipped or substituted).
  - Dynamic weekly sampling (`--generated-per-module 4`) remains completely separate.
  - `.github/workflows/python-tests.yml`: removed the fragile `git fetch --no-tags --depth=1 origin 41acc91...` step; `--replay-v21` is now self-contained in any shallow checkout.
  - `tests/test_music_audit_harness.py`: added `FrozenMutationCohortTest` verifying 56 unique sites, tamper detection (`ValueError`), and ambiguous/missing relocation rejection.
- **Documented Survivors (unchanged, no unauthorized domain sign-off):**
  1. `AST-inversion-85-13-INTEGER` (`src/steps/theory/inversion.py`): Sus2 `{0, 2, 7}` → `{1, 2, 7}`. Open musical domain decision (Sus2/Sus4 prioritization); **not** excluded as equivalent.
  2. `AST-recognition-188-54-INTEGER` (`src/steps/keyboard/recognition.py`): standard-voicing tie-break sort value. Domain-bounded equivalence only (24,576-input probe).
  3. `AST-audit_randomized_music-386-107-INTEGER` (`scripts/audit_randomized_music.py`): runtime rounding `round(..., 3)` → `round(..., 4)`. Non-musical runtime precision outside the musical verification contract.

### 1.2 Nightly & Weekly Schedule Status
- Verified via `gh run list --limit 5` on 2026-11-29 05:32 CET: no calendar-triggered `schedule` run has executed yet.
- Nightly, Weekly, time-freshness, and revision-freshness remain **`NOT_RUN`**.

---

## 2. Knowledge Inventory & Coverage Matrix

| Layer / Component | Canonical Location | Status | Notes |
| --- | --- | --- | --- |
| Canonical Knowledge Base | `knowledge/` (137 files) | Active | Structured concepts, progressions, sources, benchmark, graph/ontology |
| Source Registry | `knowledge/sources/registry.yaml` | 9 `approved` | Rights-cleared product/pilot sources |
| Knowledge Adapter | `src/steps/knowledge/` + `scripts/evaluate_knowledge_adapter.py` | 25/25 runtime PASS, 13 coverage pending | Safe `NO_EVIDENCE` abstention on unapproved topics; `AMBIGUOUS_REJECTION` on bare `"B"` |
| Knowledge Benchmark | `knowledge/benchmark/cases.json` | 92 PASS, 0 FAIL, 27 PENDING (119 total) | Exact commit + case fingerprint required for manual approvals |
| Harmony Coach Skill | `skills/music-harmony-coach/2026-11-10 – music-harmony-coach/SKILL.md` | Unverified empirically | 12 `COACH-*` cases `PENDING`; A/B/C/D `NOT_RUN` |
| STEPS Knowledge Skill | `skills/steps-knowledge/SKILL.md` | Runtime verified, release `BLOCKED` | Groundedness, INT/DE notation, ambiguity & copyright rules defined |
| Project & Curation Skills | `SKILL.md`, `.agents/skills/steps-knowledge-curation/SKILL.md`, `.agents/skills/glide-shell/SKILL.md` | Active | Clear domain boundaries |
| Musical Release Gate | `scripts/verify_musical_release.py` | 2 `READY`, 10 `BLOCKED` | `theory-core` & `midi-export` technically `READY`; 10 areas `BLOCKED` |

---

## 3. Register of the 27 Open Knowledge Cases

All 27 `PENDING` cases in `knowledge/benchmark/cases.json` require external human, archive, rights, musical-practice, or authorized model-execution evidence. **No human approvals or model responses were simulated.**

| Group | Count | Canonical Case IDs | Responsible Role | Automatable Work | Required Manual / External Action | Status |
| --- | ---: | --- | --- | --- | --- | --- |
| Historical Provenance & Hash | 10 | `KB-HISTORY-F00412`, `KB-HISTORY-F00571`, `KB-HISTORY-F00704`, `KB-HISTORY-F00768`, `KB-HISTORY-F00937`, `KB-HISTORY-F01002`, `KB-HISTORY-PPR-MIDI-01`..`04` | Archive custodian & rights reviewer | SHA-256 verification once original files are provided | Match each original to registered digest, record edition/archive decision, separate usage/publication rights clearance | `PENDING` |
| Musical Practice | 3 | `KB-M08-METER`, `KB-M12-PLAYABILITY`, `KB-M09-LOOP-HEAR` | Independent musician / teacher | Review packet & fingerprint binding | Meter/accent check (12/8 vs 2×6/8), physical playability test (hand span/fingering/tempo), blind listening of two loop phrasings | `PENDING` |
| Source Curation | 1 | `KB-SRC-033-PROVENANCE` | Source curator | Registry & locator check | Verify author, work, locator, and applicability of the four-family claim | `PENDING` |
| Knowledge Graph | 1 | `KB-GRAPH-NODES` | Graph curator & domain reviewer | Structural integrity check | Bind unresolved historical endpoint IDs and relations to verifiable primary locators | `PENDING` |
| Coach & Skill Evaluation | 12 | `COACH-01` .. `COACH-12` | Benchmark operator & independent assessor | Calibration rubric & holdout hash verification | Run authorized model(s) in fresh contexts, capture raw outputs/usage/tools, blind rubric scoring | `PENDING` |

---

## 4. Empirical A/B/C/D Skill Benchmark Status

- **Status:** All four arms (**A**: Neutral, **B**: +STEPS Skill, **C**: +Read-only KnowledgeAdapter, **D**: +Audited read-only music tools) remain **`NOT_RUN`**.
- **Holdout Integrity Verified** (`POST_MERGE_SKILL_PREPARATION.json`):
  - `v21-skill-holdout-questions.json`: 1,367 bytes, SHA-256 `f90adb24780de146fc539474ba27c5a1e2e8f752da2a863a73617bdea1c227ee`
  - `v21-skill-holdout-key.json`: 2,175 bytes, SHA-256 `857921d10e1215dc3890074965f9179c36a74c6782e0842422e7e22ab47caad2`
- **Blocking Prerequisite:** Explicit owner authorization of model provider/revision, cost ceiling, tool scope, and independent blinded assessor. No simulated model answers were generated.

---

## 5. Musical Acceptance & Glide Shell Handoff

- **Musical Acceptance Packets:** Existing German practical review packets remain valid in `docs/audit/2026-11-28/MVVE_FACHABNAHME.md` (`MVVE21-J01`..`J10`, `MVVE22-J05b`), covering all 10 blocked release areas, the 3 musical practice cases, the 6 preliminary chord conventions, and Sus2/Sus4 prioritization.
- **Glide Shell Handoff:** Preserved unchanged (`POST_MERGE_GLIDE_SHELL_HANDOFF.md`, `docs/audit/2026-11-28/MVVE_SHELL_OWNER_HANDOFF.md`). No parallel Glide/Bento branches were modified; STEPS LF contract (`text eol=lf`) remains intact.
