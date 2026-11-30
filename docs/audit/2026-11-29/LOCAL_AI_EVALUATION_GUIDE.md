# STEPS local evaluation runbook

## Provider boundary

The canonical provider uses loopback HTTP, bypasses proxies and refuses redirects. Existing OpenAI and Ollama profiles are separate configurations. The Windows wrapper selects LM Studio and has no automatic fallback.

## Reference

The historical public run used **7972f1357f63bda05cd91f8aa8eaa8f2171e37e8**. The local feature branch retains checkpoint **3c24a3a5d8fa6175aab5c5cf509c7bd8b0b1e207** with the same runner, skills, knowledge, tools and music engine. See the [public evidence ledger](LOCAL_AI_CALIBRATION_RECOVERY_CHECKPOINT.md). The overnight branch carries separate execution and documentation changes. Its technical fixes preserve the original prompts, schemas, 12-question holdout, 96-case ordering contract, rubric and music engine. Resume binds the full execution Git SHA and requires the same clean checkout.

| Input | SHA-256 from canonical fingerprint code |
| --- | --- |
| System prompt A | 96701c83b56608bcd2e89ea130c22206042191410fdc5958766180f384cdcc18 |
| System prompt B | 786fdf3cc1438f3a70834509cfe617248204696e52e7abb3bd273708bc491947 |
| System prompt C | 0895923142fa28580e6ecc1f96c46209b6bd8417de451e5170cfbeac749f88e5 |
| System prompt D | f909afb422f31ebd113ddc64fc1066312b75f9f6bb4abda475a7bafee4ce99df |
| Combined tool schemas | 321acb217ac1b5456f4d784de33baf790bc7c889ffc9ae40112dac2d1a0015c7 |

The runner applies its conservative pre-request context heuristic (serialized characters divided by three plus 512, then the requested completion limit). Per-request runtime token usage and truncation are separate observations. The final live configuration remains NOT_FROZEN. The historical calibration requested 2,048 output tokens and seed 42, whereas the wrapper defaults are 1,200 and unset. Use the explicit historical settings for the public recovery calibration. The private sample remains 12 questions × four arms × two repeats. The runner checks both expected holdout hashes and actual key IDs.

## Windows PowerShell 5.1

Run from the root of the clean execution checkout. The storage commands apply after completed download, confirmed backup and storage authorization. In LM Studio, verify the actual loaded path, 0.4.29, llama.cpp Vulkan AVX2 2.83.0, context 8192, 21 GPU layers, 8 threads, one prediction at a time, effective Flash Attention and MTP off. Use the explicitly loaded instance and a loopback listener.

~~~powershell
$base = Join-Path $env:USERPROFILE 'Documents\ChatGPT\Steps\MVVE-Nachweise-2026-11-27'
$ev = Join-Path $base 'knowledge-skill-validation-2026-11-29'
$py = Join-Path $base 'venv\Scripts\python.exe'
$lms = Join-Path $env:USERPROFILE '.lmstudio\bin\lms.exe'
$runner = (Resolve-Path -LiteralPath 'scripts\local_ai_benchmark.ps1').Path
$model = 'qwen/qwen3.8-27b'
$profile = @{
    Python = $py
    Model = $model
    BaseUrl = 'http://127.0.0.1:1234/v1'
    TimeoutSeconds = 1800
    MaxRuntimeSeconds = 172800
    MaxContextTokens = 8192
    MaxCompletionTokens = 2048
    MaxToolRounds = 6
    Temperature = 0
    Seed = '42'
}
$stamp = Get-Date -Format 'yyyyMMdd-HHmmss'
$publicDir = Join-Path $ev "recovery-public-$stamp"
New-Item -ItemType Directory -Path $publicDir -ErrorAction Stop | Out-Null
$weights = 'F:\llama\lmstudio-community\Qwen3.8-27B-GGUF'
$gguf = Join-Path $weights 'Qwen3.8-27B-Q4_K_M.gguf'
$mmproj = Join-Path $weights 'mmproj-Qwen3.8-27B-BF16.gguf'
$mainHash = (Get-FileHash -LiteralPath $gguf -Algorithm SHA256 -ErrorAction Stop).Hash
if ($mainHash -ne 'e00082f779fa385cee8c68a3ec8833a75778cc87272240b942f74e0b8243e520') { throw 'Main GGUF SHA-256 mismatch' }
$projectorHash = (Get-FileHash -LiteralPath $mmproj -Algorithm SHA256 -ErrorAction Stop).Hash
if ($projectorHash -ne '97ba9d70e7407f08c880def231fd360a312c76d0053387733f10dcf6affd75a1') { throw 'Projector GGUF SHA-256 mismatch' }
& $lms ps | Tee-Object -FilePath (Join-Path $publicDir 'loaded-models.txt')
if ($LASTEXITCODE -ne 0) { throw 'Could not list loaded models' }
& $runner -Action check-server @profile
if ($LASTEXITCODE -ne 0) { throw 'Loopback model check failed' }
Get-NetTCPConnection -State Listen -LocalPort 1234 | Select-Object LocalAddress, OwningProcess
~~~

A matching API identifier establishes server visibility. Verify the loaded instance's actual path against the checked file and capture the effective settings. For the privacy exercise, use the public preflight data under the intended settings and compare changed LM Studio files for newly persisted request, answer and tool markers. See the [privacy observations](OVERNIGHT_READINESS.md#privacy).

~~~powershell
$preflight = Join-Path $publicDir 'preflight-mtp-off.json'
& $runner -Action preflight @profile | Out-File -LiteralPath $preflight -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw 'Public calibration failed' }
(Get-Content -LiteralPath $preflight -Raw -Encoding UTF8 | ConvertFrom-Json) |
    Select-Object status, model, cases_completed, elapsed_seconds
[ordered]@{
    code = (git rev-parse HEAD | Select-Object -First 1)
    model = $model
    gguf_sha256 = $mainHash.ToLowerInvariant()
    projector_sha256 = $projectorHash.ToLowerInvariant()
    profile = $profile
    effective_runtime = (Read-Host 'Record actual runtime, threads, offload, context, MTP, reasoning, Flash Attention and chat template')
} | ConvertTo-Json -Depth 4 | Out-File -LiteralPath (Join-Path $publicDir 'recovery-profile.json') -Encoding utf8
~~~

For the optional public MTP comparison, change only MTP in the loaded model settings, verify its effective state and run the same public cases. Collect comparable host metrics. Restore the reference profile afterward.

~~~powershell
$mtpPreflight = Join-Path $publicDir 'preflight-mtp-on.json'
& $runner -Action preflight @profile | Out-File -LiteralPath $mtpPreflight -Encoding utf8
if ($LASTEXITCODE -ne 0) { throw 'MTP public calibration failed' }
& $py -B scripts\summarize_skill_benchmark_performance.py $preflight
& $py -B scripts\summarize_skill_benchmark_performance.py $mtpPreflight
~~~

## Future private execution after explicit authorization

Confirm privacy, runtime settings and the corrected input ACLs before this step. Use the same execution checkout, runtime, output directory and parameters on each resume.

~~~powershell
$privateRoot = Join-Path $env:LOCALAPPDATA 'STEPS-PrivatePilot-15fa987efbf6'
if (-not (Test-Path -LiteralPath $privateRoot -PathType Container)) { throw 'Private output root missing' }
$run = Join-Path $privateRoot 'pilot-qwen38-27b-96'
$pilot = @{
    QuestionsPath = (Join-Path $ev 'v22-skill-holdout-12-questions.json')
    VerifyKeyFile = (Join-Path $ev 'v22-skill-holdout-12-key.json')
    OutDir = $run
    GgufPaths = @($gguf)
    LmStudioVersion = '0.4.29'
    LlamaCppVersion = '2.83.0'
    GpuBackend = 'Vulkan AVX2'
    GpuOffload = '21'
    CpuThreads = '8'
    Quantization = 'Q4_K_M'
    ArmOrder = 'latin_square'
    ChatTemplate = (Read-Host 'Confirmed chat template identity')
    ManualWeightVerification = (Read-Host 'Confirmed loaded GGUF binding and effective runtime settings')
}
if (-not $pilot.ChatTemplate -or -not $pilot.ManualWeightVerification) { throw 'Runtime identity must be documented' }
& $runner -Action run-local-pilot @profile @pilot
~~~

Use **Ctrl+C** to interrupt. Wait for the runner to return. After a timeout, server stop or model identity failure, verify the same configuration and rerun the same command. The canonical runner exports the blinded matrix from its journal. After an export-only failure, resuming the completed journal retries export without new model generations. An incomplete initial write or corrupted journal needs inspection in the restricted directory before retrying. A disconnect can prevent durable capture of the last in-memory answer.

~~~powershell
$result = Get-Content -LiteralPath (Join-Path $run 'pilot_summary.json') -Raw -Encoding UTF8 | ConvertFrom-Json
$result | Select-Object status, planned, recorded, completed_clean, key_file_verified
if ($result.status -ne 'COMPLETED' -or $result.recorded -ne 96 -or $result.completed_clean -ne 96 -or -not $result.key_file_verified) {
    throw 'Pilot recorded an incomplete or unverified cohort'
}
Get-Item -LiteralPath (Join-Path $run 'blinded_review_matrix.json')
# After independent blinded review is saved to that matrix, the coordinator scores it locally.
& $runner -Action score-reviews -Python $py -OutDir $run
if ($LASTEXITCODE -ne 0) { throw 'Review scoring failed' }
(Get-Content -LiteralPath (Join-Path $run 'human_comparison_summary.json') -Raw -Encoding UTF8 | ConvertFrom-Json) |
    Select-Object run_id, human_evaluation_complete
~~~

The coordinator gives authorized reviewers the matrix alone. It contains private prompts and answers. Keep the input answer key and the separate unblinding key restricted. The scorer checks mapping integrity and rejects synthetic records. See the [review protocol](BENCHMARK_REVIEW_PROTOCOL.md).

## Multi-model comparison

For a separately authorized 9B trial, use Qwen3.5 9B Q4_K_M, the actual local API ID, its own verified GGUF arguments and separate public and private result directories. Reuse the same provider and A/B/C/D harness. Model ID, GGUF hashes and declared runtime metadata are bound by the manifest. Record effective runtime, quantization, context, sampling, reasoning, MTP, template and tool support. The OpenAI-compatible model list alone cannot attest effective runtime options.

Compare A/B/C/D within each model before comparing 9B D with 27B A on matched questions. Report latency, quality, source attribution, tool accuracy, abstention, completeness and memory. Treat differences in tool or context capability as design differences. Both profiles' comparison cells remain NOT_RUN.
