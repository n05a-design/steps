<#
.SYNOPSIS
  Windows PowerShell 5.1 helper for the STEPS Local & Cloud A/B/C/D AI Evaluation Engine.
  Supports checking local hardware/LM Studio, listing loaded models, dry-run, and live local pilot execution/resume.
  Never writes credentials or personal paths into the repository.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [ValidateSet("check-env", "check-server", "dry-run", "run-local-pilot")]
    [string]$Action,

    [string]$Python = "python",
    [string]$Model = "qwen3.5-4b-q4_k_m",
    [string]$BaseUrl = "http://127.0.0.1:1234/v1",
    [string]$QuestionsPath = "",
    [string]$OutDir = "",
    [int]$MaxContextTokens = 8192
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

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
        if (Test-Path $lmsCli) {
            & $lmsCli ls
        }
    }

    "check-server" {
        & $Python -B scripts/run_skill_benchmark_pilot.py --provider lm_studio --base-url $BaseUrl --model $Model --check-server
    }

    "dry-run" {
        if (-not $QuestionsPath -or -not $OutDir) {
            throw "Parameters -QuestionsPath and -OutDir are required for dry-run."
        }
        & $Python -B scripts/run_skill_benchmark_pilot.py `
            --provider lm_studio --base-url $BaseUrl --model $Model `
            --questions $QuestionsPath --out-dir $OutDir `
            --dry-run --strict-pilot --repeats 2 --max-context-tokens $MaxContextTokens
    }

    "run-local-pilot" {
        if (-not $QuestionsPath -or -not $OutDir) {
            throw "Parameters -QuestionsPath and -OutDir are required for run-local-pilot."
        }
        & $Python -B scripts/run_skill_benchmark_pilot.py `
            --provider lm_studio --base-url $BaseUrl --model $Model `
            --questions $QuestionsPath --out-dir $OutDir `
            --strict-pilot --repeats 2 --max-context-tokens $MaxContextTokens
    }
}
