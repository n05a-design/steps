# Draft PR: MVVE Reproducible Mutation References, Provider-Independent Local/Cloud AI Evaluation Engine & System Readiness Registers

- **Branch:** `feat/steps-knowledge-skill-validation`
- **Base:** `main` (`c00c7aaea3ec72ad908d24b30338d84d39105413`)
- **Status:** Draft — **Empirical A/B/C/D knowledge & skill validation (`qwen/qwen3.8-27b`) is NOT YET EXECUTED (`NOT_RUN`), and all 10 musical release areas remain `BLOCKED`.**

## Complete Scope of Changes on This Branch

1. **MVVE Operational Closure (`02bba8a`, `ec97eb3`):**
   - Added SHA-256-bound frozen 56-site mutation cohort (`tests/fixtures/mvve/mutation_cohort_v21.json`, `.sha256`, `README.md`) decoupled from `git show 41acc91...`.
   - Resolved `MVVE-REF-001` (frozen witnesses by default, `--current-witnesses` opt-in) and `MVVE-REF-002` (strict schema/ID/path validation, LF-normalized SHA-256 documented).
   - Verified full 77/77 shallow-clone replay (`has_41acc91=False`) matching GitHub dispatch `#46182419161` 100% (`REVIEW_REQUIRED` preserved).

2. **Provider-Independent Local & Cloud AI Evaluation Engine (`7d451e0`, `81c4bda`, `877e2ce`, `8463293`, `FINAL-001..012`):**
   - Implemented `scripts/run_skill_benchmark_pilot.py`, Windows PowerShell 5.1 helper `scripts/local_ai_benchmark.ps1`, and full mock-transport E2E contract tests `tests/test_skill_benchmark_runner.py`.
   - Primary local provider: `LMStudioProvider` (`http://127.0.0.1:1234/v1`, loopback-only, no-proxy, no-redirect, zero automatic cloud fallback, `\$0.00` external API cost) configured for `qwen/qwen3.8-27b` (`Q4_K_M`, 8192 context, 1800s timeout, 172800s max runtime).
   - Optional cloud provider: `OpenAIProvider` (`gpt-5.4-mini-2026-03-17`, hard `\$6.00` ceiling, `\$0.50` reserve) retained separately.
   - Resolved all 24 concrete benchmark/preflight findings (`ABCD-001..012` and `FINAL-001..012`): real OpenAI-compatible function calling, `ChordCandidate.symbol()` & `KnowledgeSource.source_id` serialization, claim-level mixed-rights suppression, strict preflight arg/result checks, multi-shard GGUF streaming SHA-256, mandatory live private key file verification, per-record resume validation, stale lock PID recovery, cumulative metrics, strict model-identity enforcement, balanced Latin-square arm ordering, atomic writes, and blinded human rubric scoring.

3. **Machine-Readable System, Knowledge, Graph, Skill & Interface Registers (`docs/audit/2026-11-29/`):**
   - `registers/master_requirements_coverage_matrix.json` (30 sections × 17 mandatory fields)
   - `registers/knowledge_137_files_register.json` (all 137 files under `knowledge/`)
   - `registers/graph_97_relations_and_6_gaps_register.json` (all 97 relations + 6 historical definition gaps)
   - `registers/open_27_cases_and_13_adapter_causes.json` (all 27 `PENDING` cases + 13 `EVAL-*` root causes + 13 `DRAFT_UNAPPROVED` pilot claim candidates; `DOC-GAP-002` & `DOC-GAP-003` reconciled)
   - `registers/skills_6_runtime_boundary_audit.json` (all 6 `SKILL.md` files + `ARM_RUNTIME_NOTICES` runtime contract)
   - `registers/system_interfaces_and_perf_register.json` (all 12 productive interface pairs + measured timings)
   - Reconciled `FINAL_SYSTEM_READINESS_REPORT.md`, `MASTER_ASSIGNMENT_COMPLETENESS_AUDIT.md`, `LOCAL_AI_EVALUATION_GUIDE.md`, `ABCD_PILOT_EXECUTION_CONFIG.json`, and `FACHABNAHME_KLAVIERSPIELER_PAKET.md`.

4. **Canonical Documentation, Component Traceability & Version Integrity (`DOC-GAP-001..003`):**
   - Added `docs/engineering/COMPONENT_TRACEABILITY_REGISTRY.json` covering all 13 canonical components (all 8 `src/steps/*` subpackages, `app`, `glide_shell`, MVVE cohort, AI benchmark runner, PowerShell wrapper) + explicit classification of all 17 auxiliary/historical scripts + 29 Python↔PowerShell CLI parity flags.
   - Extended `scripts/check_documentation_consistency.py` with pure-AST symbol, doc/test path, allowed-status, unregistered-package, and Python↔PowerShell CLI-parity checks + positive & negative regression tests in `tests/test_documentation_consistency.py`.
   - Fixed `DOC-GAP-001` (`-ManualWeightVerification` in `scripts/local_ai_benchmark.ps1` + guide), `DOC-GAP-002` (`CAND-ALT-005` `Db7=[1,5,8,11]` vs 5th-omitted voicing `[1,5,11]`), `DOC-GAP-003` (reconstructed actual registered & `b42a9906` historical SHA-256 digests for all 10 `KB-HISTORY-*` cases).
   - Synchronized `docs/IMPLEMENTATION.md`, `docs/roadmap/ROADMAP_AND_RESOURCE_PLAN.md`, and `docs/project/PROJECT_OVERVIEW.md` with verified `main` `c00c7aa` and passed GitHub Actions `schedule` run `#46260905902` (`2026-11-29T12:10:46Z`).

## Verification Evidence
- `python -B -m unittest discover -s tests` (on `a7bf1fb` full suite baseline): **1,083 executed, 1,081 passed, 2 skipped, 0 failed**
- `tests.test_documentation_consistency` + `tests.test_skill_benchmark_runner` + `FrozenMutationCohortTest`: **16/16 PASS** (0 skipped)
- `scripts/check_documentation_consistency.py --check`: **PASS** (version axes + snapshot commits + AST traceability & CLI parity)
- `scripts/check_release_consistency.py --check`: **PASS** (`VERSION=0.8.0-dev`, `pyproject=0.8.0.dev0`, `src.steps=0.8.0.dev0`, `published-tag=v0.1.0`)
- `scripts/check_markdown_links.py --check`: **PASS** (423 active Markdown files)
- `python -B -m glide_shell.selftest`: **13/13 PASS** (23/23 LF manifest files)
- GitHub Actions `schedule` run `#46260905902` on `main` `c00c7aa`: **PASS** (`check_music_audit_freshness.py` `status=PASS`, `age_hours=3.36`)
- `scripts/evaluate_knowledge_adapter.py --json`: **25/25 runtime PASS** (13 `coverage_pending`, 0 defects)
- `scripts/run_knowledge_benchmark.py`: **92 PASS, 0 FAIL, 27 PENDING**
- `scripts/verify_musical_release.py --report-only`: **2 technical READY** (`theory-core`, `midi-export`), **10 BLOCKED**
- Pre-push security scan of all newly reachable git blobs: **0 secrets, 0 PII, 0 local user paths, 0 private holdout keys**
