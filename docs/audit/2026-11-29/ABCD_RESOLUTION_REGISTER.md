# STEPS – A/B/C/D Benchmark Resolution Register (`ABCD-001` to `ABCD-012`)

- **Branch:** `feat/steps-knowledge-skill-validation` (Draft PR #273)
- **Authorized Model Snapshot:** `openai` / `gpt-5.4-mini-2026-03-17`
- **Hard Budget Ceiling:** \$6.00 USD (with \$0.50 safety reserve)
- **Live Execution Status:** `BLOCKED_NO_API_KEY` (`OPENAI_API_KEY` not present; all 4 arms remain `NOT_RUN`, \$0.00 billed)

| Finding | Root Cause | Fix Implemented | Affected Files | Regression Tests | Remaining Boundary |
| --- | --- | --- | --- | --- | --- |
| **ABCD-001** | API payload only sent `model`, `messages`, `max_completion_tokens`; `ArmToolDispatcher` was disconnected | Implemented OpenAI Chat Completions function-calling loop with JSON schemas (`knowledge_query` for C/D, `recognize_chord_midi` for D only, no tools for A/B), argument validation, permission enforcement, multi-round tool loop (`max_tool_rounds=6`), and tool-call logging | `scripts/run_skill_benchmark_pilot.py` | `test_abcd_012_distinct_arm_payloads_tool_loop_and_reasoning_billing`, `test_abcd_012_forbidden_tool_bad_args_and_tool_limit` | Live API execution awaits `OPENAI_API_KEY` |
| **ABCD-002** | `ChordCandidate.symbol` is a method, not a string attribute | Implemented `serialize_recognition_result()` calling `cand.symbol(convention=convention)` and serializing `root`, `quality`, `declared_bass`, `actual_bass_midi`, `bass_role`, `figured_bass`, `kind`, `missing_roles`, `reasons`, `spelling_basis`, `ambiguous` | `scripts/run_skill_benchmark_pilot.py` | `test_abcd_002_chord_serialization_c6_am7_and_sus2_sus4` | Sus2/Sus4 prioritization remains open domain decision |
| **ABCD-003** | `KnowledgeSource` uses `source_id`, not `id`; claims/alternatives/rights were incomplete | Implemented `serialize_knowledge_result()` serializing `source_id`, `title`, `authors`, `url`, `locator`, `rights_status`, `claims` (`claim_id`, `summary`, `citation`, `alternative_interpretations`), `alternatives`, and enforcing approved-only rights guard | `scripts/run_skill_benchmark_pilot.py` | `test_abcd_003_knowledge_serialization_and_rights_guard` | Unapproved/restricted claims remain blocked |
| **ABCD-004** | Resume could treat synthetic dry-run JSONL entries as completed live answers | Separated `run_mode` (`dry_run` vs `live`), `run_id`, manifest fingerprinting, explicit `CONFIG_MISMATCH` on any synthetic record in live mode; `billed_cost_usd: 0.0` separated from `planned_cost_estimate_usd` | `scripts/run_skill_benchmark_pilot.py` | `test_abcd_012_dry_run_isolation_config_mismatch_corrupt_jsonl_and_blinding` | Operators must still pass distinct `--out-dir` for dry-run vs live |
| **ABCD-005** | `reasoning_tokens` were added on top of `completion_tokens` (double-billing) | OpenAI `completion_tokens` already includes `reasoning_tokens`; `CostController.estimate_cost()` bills `prompt_tokens` + `completion_tokens` only and records `total_reasoning_tokens_subset` separately for analysis | `scripts/run_skill_benchmark_pilot.py` | `test_abcd_012_distinct_arm_payloads_tool_loop_and_reasoning_billing` | Verify final OpenAI invoice pricing before live run |
| **ABCD-006** | Static 4,000-token pre-call estimate ignored growing tool context and failed/uncertain requests | `CostController.conservative_call_cost()` dynamically estimates upper-bound input tokens from actual `messages + tools` JSON + `max_completion_tokens`, tracks `uncertain_reserved_usd` on network failures, and stops with `BUDGET_EXHAUSTED` before exceeding `ceiling_usd - safety_reserve_usd` | `scripts/run_skill_benchmark_pilot.py` | `test_abcd_012_budget_length_and_network_uncertain_billing` | Network-level double-billing cannot be 100% eliminated client-side; conservatively reserved |
| **ABCD-007** | Incomplete/error runs could appear completed | Defined explicit run statuses (`NOT_RUN`, `DRY_RUN_COMPLETE`, `BLOCKED_NO_API_KEY`, `CONFIG_MISMATCH`, `BUDGET_EXHAUSTED`, `PARTIAL`, `ERROR`, `COMPLETED`) and case statuses (`COMPLETED`, `INCOMPLETE_LENGTH`, `REFUSAL`, `TOOL_LIMIT_EXCEEDED`, `NETWORK_UNCERTAIN_BILLING`, `ERROR`); `COMPLETED` requires 100% clean `finish_reason == "stop"` | `scripts/run_skill_benchmark_pilot.py` | `test_abcd_012_budget_length_and_network_uncertain_billing`, `test_abcd_012_forbidden_tool_bad_args_and_tool_limit` | None |
| **ABCD-008** | No immutable run manifest, lock file, or corrupt-JSONL guard | Added `run_manifest.json` binding git SHA/dirty, model, prompt/skill/tool/question hashes, repeats, pricing, budget; exclusive `runner.lock`; corrupt/duplicate JSONL detection returning `ERROR` | `scripts/run_skill_benchmark_pilot.py` | `test_abcd_012_dry_run_isolation_config_mismatch_corrupt_jsonl_and_blinding` | Crash mid-HTTP-request leaves an uncertain-billing boundary |
| **ABCD-009** | Fixed public blinding seed (`20261129`) | Replaced with `secrets.SystemRandom()` + random hex `review_id`s (`REV-<12HEX>`); `unblinding_key.json` stored separately with SHA-256 recorded in `pilot_summary.json`; blinded matrix omits `arm`/`tool_calls`; re-export preserves filled `independent_human_review` entries | `scripts/run_skill_benchmark_pilot.py` | `test_abcd_012_dry_run_isolation_config_mismatch_corrupt_jsonl_and_blinding` | Indirect stylistic/citation cues inside answers remain documented |
| **ABCD-010** | Existing holdout only had 8 questions (64 responses instead of 96) | Preserved original 8-question `v21` files untouched; created versioned private `v22-skill-holdout-12-questions.json` (`8b44c2fc...`) and `v22-skill-holdout-12-key.json` (`37e177e8...`) outside repo; verified exact 96-record dry-run | Private evidence dir + `docs/audit/2026-11-29/ABCD_PILOT_EXECUTION_CONFIG.json` | 96-case dry-run (`planned=96, recorded=96`) | Independent human review of the 4 added holdout items recommended before live run |
| **ABCD-011** | Review matrix lacked full rubric & paired denominator tracking | `blinded_review_matrix.json` includes all 11 mandatory musical rubric fields per entry; `technical_summary.json` tracks `completed`, `failed_or_incomplete`, `missing`, and full denominators per arm for `A->B`, `B->C`, `C->D`, `A->D` | `scripts/run_skill_benchmark_pilot.py` | `test_abcd_012_dry_run_isolation_config_mismatch_corrupt_jsonl_and_blinding` | Independent human reviewer not yet assigned (`PENDING`) |
| **ABCD-012** | Only isolated dispatcher tests existed; no E2E transport tests | Added full Mock-API transport test suite covering all 22 contract items in `tests/test_skill_benchmark_runner.py` | `tests/test_skill_benchmark_runner.py` | `unittest tests.test_skill_benchmark_runner` (6/6 test methods covering all 22 contract points PASS) | Mock responses are technical fixtures only, never musical evaluation |

---

## Safe Local `OPENAI_API_KEY` Setup (No Credentials in Chat, Repo, or Logs)

When ready to execute the authorized live pilot (`gpt-5.4-mini-2026-03-17`, \$6.00 hard ceiling), set the environment variable **only in the local PowerShell session** (never commit or paste into chat):

```powershell
# Prompt securely without echoing to screen or shell history:
$sec = Read-Host -Prompt "OpenAI API Key" -AsSecureString
$env:OPENAI_API_KEY = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto(
    [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($sec)
)

# Run live pilot into a dedicated LIVE directory (never reuse a dry-run directory):
& $python -B scripts/run_skill_benchmark_pilot.py `
  --questions "$env:USERPROFILE\Documents\ChatGPT\Steps\MVVE-Nachweise-2026-11-27\knowledge-skill-validation-2026-11-29\v22-skill-holdout-12-questions.json" `
  --out-dir "$env:USERPROFILE\Documents\ChatGPT\Steps\MVVE-Nachweise-2026-11-27\knowledge-skill-validation-2026-11-29\pilot-live-96" `
  --repeats 2 --ceiling-usd 6.0

# Clear from session immediately afterward:
Remove-Item Env:OPENAI_API_KEY
```
