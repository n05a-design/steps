# STEPS – Local & Cloud AI Evaluation Guide (Windows 11 / PowerShell 5.1)

For the measured public run and current model-recovery status, see the [local calibration and recovery checkpoint](LOCAL_AI_CALIBRATION_RECOVERY_CHECKPOINT.md).

## 1. Architecture & Provider Contract
`scripts/run_skill_benchmark_pilot.py` is the single canonical evaluation engine:
- **Primary Local Provider (`lm_studio`):** Loopback-only (`127.0.0.1`, `localhost`, `::1`), bypasses all HTTP proxies (`ProxyHandler({})`), blocks all HTTP 30x redirects (`_NoRedirectHandler`), **zero automatic cloud fallback**, external API cost `\$0.00`.
- **Optional Cloud Provider (`openai`):** Separate profile (`gpt-5.4-mini-2026-03-17`, `\$6.00` ceiling, `\$0.50` reserve), never invoked unless explicitly chosen with `--provider openai` and `OPENAI_API_KEY`.
- **Optional Future Local Provider (`ollama`):** Loopback-only adapter at `http://127.0.0.1:11434/v1`.

## 2. Active Model & Runtime Identity (`qwen/qwen3.8-27b`)
- **Primary Pilot Candidate:** `qwen/qwen3.8-27b` (`Q4_K_M`, GGUF, 17.74 GB in `E:\llama`, LM Studio `0.4.29`, llama.cpp Vulkan `2.83.0`). *(Note: `Qwen3.5 4B` is retained only as a historical/alternative lightweight fallback, not the active pilot model.)*
- **Verified vs. Documented Runtime Identity (`FINAL-002`):** Passing `-GgufPaths` hashes all GGUF shard file(s) once via streaming 4 MB chunks into `verified_automatically.gguf_weights_sha256`. Settings not exposed by the OpenAI-compatible `/v1/models` endpoint (`-LmStudioVersion`, `-LlamaCppVersion`, `-GpuBackend`, `-GpuOffload`, `-Quantization`, `-ChatTemplate`, `-CpuThreads`) are explicitly recorded under `manually_documented` (or `NOT_VERIFIED` if omitted).
- **Balanced Execution Order (`FINAL-010`):** Default `-ArmOrder latin_square` rotates `(A,B,C,D)` across questions and repeats and freezes `execution_plan_sha256` in `run_manifest.json`.
- **Holdout Separation:** Historical 8-question v2.1 files remain untouched; the active strict pilot enforces the 12-question v2.2 holdout (`8b44c2fc...`) + actual private key file verification (`-VerifyKeyFile`, `37e177e8...`, `FINAL-003`) = **96 planned responses**.

## 3. Verified PowerShell 5.1 Commands

```powershell
$py    = "$env:USERPROFILE\Documents\ChatGPT\Steps\MVVE-Nachweise-2026-11-27\venv\Scripts\python.exe"
$ev    = "$env:USERPROFILE\Documents\ChatGPT\Steps\MVVE-Nachweise-2026-11-27\knowledge-skill-validation-2026-11-29"
$q12   = "$ev\v22-skill-holdout-12-questions.json"
$k12   = "$ev\v22-skill-holdout-12-key.json"
# Explicitly pass exact GGUF shard path(s) — never blindly pick the first file if multiple models exist!
$ggufs = @("E:\llama\<exact-qwen3.8-27b-q4_k_m>.gguf")

# 1. Hardware, free RAM, and LM Studio models:
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action check-env

# 2. Verify LM Studio server & loaded model ID:
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action check-server -Python $py -Model "qwen/qwen3.8-27b"

# 3. Public calibration preflight (verifies exact tool arguments & results + measures local speed):
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action preflight `
  -Python $py -Model "qwen/qwen3.8-27b" -TimeoutSeconds 1800 -MaxContextTokens 8192

# 4. Strict 96-case Dry-Run (verifies manifest, hashes, blinding, zero API calls):
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action dry-run `
  -Python $py -Model "qwen/qwen3.8-27b" `
  -QuestionsPath $q12 -VerifyKeyFile $k12 -GgufPaths $ggufs `
  -GpuOffload "hybrid-vulkan" -CpuThreads "16" `
  -OutDir "$ev\pilot-qwen38-27b-dry-run-96"

# 5. Live 96-case Local A/B/C/D Pilot (dedicated live dir; safe to re-run to resume after interruption):
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action run-local-pilot `
  -Python $py -Model "qwen/qwen3.8-27b" `
  -QuestionsPath $q12 -VerifyKeyFile $k12 -GgufPaths $ggufs `
  -LmStudioVersion "0.4.29" -LlamaCppVersion "2.83.0" -GpuBackend "Vulkan" -GpuOffload "hybrid-vulkan" `
  -Quantization "Q4_K_M" -CpuThreads "16" -ArmOrder "latin_square" `
  -ManualWeightVerification "Verified in LM Studio UI that loaded qwen/qwen3.8-27b points to hashed E:\llama\Qwen3.8-27B-Q4_K_M.gguf" `
  -TimeoutSeconds 1800 -MaxRuntimeSeconds 172800 -MaxContextTokens 8192 `
  -OutDir "$ev\pilot-live-qwen38-27b-96"

# 6. Score completed independent human blinded reviews into paired A->B, B->C, C->D, A->D deltas:
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action score-reviews `
  -Python $py -OutDir "$ev\pilot-live-qwen38-27b-96"
```
