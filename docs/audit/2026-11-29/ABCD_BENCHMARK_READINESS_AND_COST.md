# STEPS – Empirical A/B/C/D Skill Benchmark Readiness & Cost Plan (2026-11-29)

- **Execution Status:** **A = `NOT_RUN` · B = `NOT_RUN` · C = `NOT_RUN` · D = `NOT_RUN`**
- **No simulated model answers or synthetic ratings were created.**
- **Base revision:** `c00c7aaea3ec72ad908d24b30338d84d39105413` (`feat/steps-knowledge-skill-validation`)

---

## 1. Technical Readiness of All Four Arms (Verified Locally, Zero Paid API Calls)

| Arm | Configuration | Technical Verification Status | Evidence |
| --- | --- | --- | --- |
| **A** | Neutral model (baseline) | Ready (awaiting model/budget authorization) | Protocol frozen in `docs/audit/2026-11-28/MVVE_SKILL_BENCHMARK.md` |
| **B** | A + frozen STEPS Skill | Ready | `skills/steps-knowledge/SKILL.md` + `skills/music-harmony-coach/.../SKILL.md` audited; no parallel theory engine inside skills |
| **C** | B + read-only `KnowledgeAdapter` | **Verified** | `KnowledgeAdapter().query("ii-V-I", convention="INT")` → `found=True, sources=2`; `query("B")` → `AMBIGUOUS_REJECTION`; unknown query → `NO_EVIDENCE`; `evaluate_knowledge_adapter.py`: 25/25 runtime PASS |
| **D** | C + audited read-only STEPS music tools | **Verified** | `src.steps.theory` (94 exports) and `src.steps.keyboard.recognition.recognize_chord([48,52,55,57])` → 2 exact candidates (`C6`, `Am7/C`), deterministic & read-only |

---

## 2. Holdout & Isolation Verification

Both private holdout files in `$env:USERPROFILE\Documents\ChatGPT\Steps\MVVE-Nachweise-2026-11-27` were verified by SHA-256 without exposing key contents into the repository:

| File | Bytes | Verified SHA-256 | Matches `POST_MERGE_SKILL_PREPARATION.json` |
| --- | ---: | --- | --- |
| `v21-skill-holdout-questions.json` | 1,367 | `f90adb24780de146fc539474ba27c5a1e2e8f752da2a863a73617bdea1c227ee` | Exact match |
| `v21-skill-holdout-key.json` | 2,175 | `857921d10e1215dc3890074965f9179c36a74c6782e0842422e7e22ab47caad2` | Exact match |

**Isolation guarantees:**
- Fresh context per question and per arm.
- Holdout answer key remains outside the repository and inaccessible to tested models.
- Blinded arm IDs during human rubric scoring; unblinding only after case-level scoring is complete.

---

## 3. Concrete Cost & Resource Estimation (Planning Values)

| Scenario | Models | Questions | Repeats | Total Responses (4 Arms) | Est. Input Tokens | Est. Output Tokens | Est. API Cost (Mid-Tier Model*) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Pilot (Recommended First Run)** | 1 | 12 calibration (`COACH-01..12`) + holdout set | 1 | ~60–80 | ~300k–400k | ~90k–120k | ~\$2 – \$6 |
| **Standard Holdout (1 Model)** | 1 | 30 independent holdout | 2 | 240 | ~1.2M | ~360k | ~\$8 – \$20 |
| **Extended Multi-Model** | 2–3 | 30 independent holdout | 2 | 480–720 | ~2.4M–3.6M | ~720k–1.08M | ~\$16 – \$60 |

*\*Planning estimates assuming typical frontier/mid-tier API pricing (\$2–\$5 / 1M input tokens, \$10–\$15 / 1M output tokens), excluding human reviewer time.*

## 4. Required Owner Authorization Before Execution
1. Exact model provider(s) and pinned model revision(s).
2. Hard spend ceiling (e.g., \$10 for Pilot).
3. Named independent blinded assessor(s).
