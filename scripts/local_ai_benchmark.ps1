<#
.SYNOPSIS
  Windows PowerShell 5.1 helper for the STEPS Local & Cloud A/B/C/D AI Evaluation Engine.
  Default local model: qwen/qwen3.8-27b (Q4_K_M GGUF, LM Studio 0.4.29, llama.cpp Vulkan 2.83.0).
  Limits (TimeoutSeconds, MaxRuntimeSeconds) are safety ceilings, NOT guaranteed completion times.
  Never writes credentials or personal paths into the repository.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("check-env", "check-server", "preflight", "dry-run", "run-local-pilot", "score-reviews")]
    [string]$Action,

    [string]$Python = "python",
    [string]$Model = "qwen/qwen3.8-27b",
    [string]$BaseUrl = "http://127.0.0.1:1234/v1",
    [string]$QuestionsPath = "",
    [string]$OutDir = "",
    [string]$ExpectedQuestionsSha256 = "8b44c2fc6e48837ce3336eb538b2bdff974b2e4ca827434f33123082373d9bf2",
    [string]$KeySha256 = "37e177e83ea8c9d48bac093715e752b43ff7499828ed2b0959339b5bb52815c7",
    [string]$VerifyKeyFile = "",
    [string[]]$GgufPaths = @(),
    [string]$LmStudioVersion = "0.4.29",
    [string]$LlamaCppVersion = "2.83.0",
    [string]$GpuBackend = "Vulkan",
    [string]$GpuOffload = "",
    [string]$Quantization = "Q4_K_M",
    [string]$ChatTemplate = "",
    [string]$CpuThreads = "",
    [string]$ManualWeightVerification = "",
    [ValidateSet("latin_square", "fixed")]
    [string]$ArmOrder = "latin_square",
    [int]$TimeoutSeconds = 1800,
    [double]$MaxRuntimeSeconds = 172800,
    [int]$MaxCompletionTokens = 1200,
    [int]$MaxToolRounds = 6,
    [int]$MaxContextTokens = 8192,
    [double]$Temperature = 0.0,
    [string]$Seed = "",
    [string]$ReasoningEffort = ""
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$commonArgs = @(
    "--provider", "lm_studio",
    "--base-url", $BaseUrl,
    "--model", $Model,
    "--timeout-seconds", $TimeoutSeconds,
    "--max-completion-tokens", $MaxCompletionTokens,
    "--max-tool-rounds", $MaxToolRounds,
    "--max-context-tokens", $MaxContextTokens,
    "--temperature", $Temperature
)
if ($Seed -ne "") { $commonArgs += @("--seed", $Seed) }
if ($ReasoningEffort -ne "") { $commonArgs += @("--reasoning-effort", $ReasoningEffort) }

$pilotExtraArgs = @(
    "--arm-order", $ArmOrder,
    "--lm-studio-version", $LmStudioVersion,
    "--llama-cpp-version", $LlamaCppVersion,
    "--gpu-backend", $GpuBackend,
    "--quantization", $Quantization
)
if ($GpuOffload -ne "") { $pilotExtraArgs += @("--gpu-offload", $GpuOffload) }
if ($ChatTemplate -ne "") { $pilotExtraArgs += @("--chat-template", $ChatTemplate) }
if ($CpuThreads -ne "") { $pilotExtraArgs += @("--cpu-threads", $CpuThreads) }
if ($ManualWeightVerification -ne "") { $pilotExtraArgs += @("--manual-weight-verification", $ManualWeightVerification) }
if ($VerifyKeyFile -ne "") { $pilotExtraArgs += @("--verify-key-file", $VerifyKeyFile) }
foreach ($gp in $GgufPaths) {
    if ($gp -ne "") { $pilotExtraArgs += @("--gguf-path", $gp) }
}

switch ($Action) {
    "check-env" {
        $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1 Name, NumberOfCores, NumberOfLogicalProcessors
        $ramGb = [math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 2)
        $ramFreeGb = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 2)
        $vulkan = Test-Path "$env:SystemRoot\System32\vulkan-1.dll"
        $lmsExe = Join-Path $env:LOCALAPPDATA "Programs\LM Studio\LM Studio.exe"
        $lmsCli = Join-Path $env:USERPROFILE ".lmstudio\bin\lms.exe"
        Write-Output "CPU: $($cpu.Name) ($($cpu.NumberOfCores)C/$($cpu.NumberOfLogicalProcessors)T)"
        Write-Output "RAM: $ramGb GB total, $ramFreeGb GB free"
        Write-Output "Vulkan DLL present: $vulkan"
        Write-Output "LM Studio installed: $(Test-Path $lmsExe)"
        Write-Output "LM Studio CLI (lms.exe) present: $(Test-Path $lmsCli)"
        if (Test-Path $lmsCli) { & $lmsCli ls }
    }

    "check-server" {
        & $Python -B scripts/run_skill_benchmark_pilot.py --provider lm_studio --base-url $BaseUrl --model $Model --timeout-seconds $TimeoutSeconds --check-server
    }

    "preflight" {
        & $Python -B scripts/run_skill_benchmark_pilot.py @commonArgs --preflight
    }

    "dry-run" {
        if (-not $QuestionsPath -or -not $OutDir) {
            throw "Parameters -QuestionsPath and -OutDir are required for dry-run."
        }
        & $Python -B scripts/run_skill_benchmark_pilot.py @commonArgs @pilotExtraArgs `
            --questions $QuestionsPath --out-dir $OutDir `
            --dry-run --strict-pilot --repeats 2 `
            --expected-questions-sha256 $ExpectedQuestionsSha256 `
            --key-sha256 $KeySha256 `
            --max-runtime-seconds $MaxRuntimeSeconds
    }

    "run-local-pilot" {
        if (-not $QuestionsPath -or -not $OutDir -or -not $VerifyKeyFile) {
            throw "Parameters -QuestionsPath, -VerifyKeyFile, and -OutDir are required for run-local-pilot."
        }
        & $Python -B scripts/run_skill_benchmark_pilot.py @commonArgs @pilotExtraArgs `
            --questions $QuestionsPath --out-dir $OutDir `
            --strict-pilot --repeats 2 `
            --expected-questions-sha256 $ExpectedQuestionsSha256 `
            --key-sha256 $KeySha256 `
            --max-runtime-seconds $MaxRuntimeSeconds
    }

    "score-reviews" {
        if (-not $OutDir) {
            throw "Parameter -OutDir is required for score-reviews."
        }
        & $Python -B scripts/run_skill_benchmark_pilot.py --score-reviews $OutDir
    }
}
