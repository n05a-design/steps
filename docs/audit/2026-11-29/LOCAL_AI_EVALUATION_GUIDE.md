# STEPS – Local & Cloud AI Evaluation Guide (Windows 11 / PowerShell 5.1)

## 1. Architecture Overview
`scripts/run_skill_benchmark_pilot.py` provides a single, provider-independent evaluation engine:
- **Primary Local Provider (`lm_studio`):** Connects exclusively to loopback (`http://127.0.0.1:1234/v1`, `localhost`, or `::1`). Non-loopback hosts are rejected; **no automatic cloud fallback** ever occurs. External API cost is always `\$0.00`.
- **Optional Cloud Provider (`openai`):** Retained with its separate `\$6.00` hard budget ceiling (`gpt-5.4-mini-2026-03-17`), never triggered unless explicitly selected with `--provider openai` and `OPENAI_API_KEY`.
- **Optional Future Local Provider (`ollama`):** Loopback adapter ready at `http://127.0.0.1:11434/v1`.

## 2. Verified Hardware & Runtime Baseline (2026-11-29)
- **OS / Shell:** Windows 11 Pro x64 · Windows PowerShell 5.1
- **CPU:** AMD Ryzen 7 5800X3D (8 Cores / 16 Threads)
- **RAM:** 31.93 GB DDR4 (6.82 GB free at inspection time — close memory-heavy apps before loading >8B models)
- **GPU:** AMD Radeon RX 6650 XT (8 GB physical VRAM, AMD Driver `32.0.21045.29003`, `vulkan-1.dll` present)
- **LM Studio:** Installed (`%LOCALAPPDATA%\Programs\LM Studio\LM Studio.exe` + `%USERPROFILE%\.lmstudio\bin\lms.exe`), model folder configured to `E:\llama` (~497 GB free on `E:`, whereas `C:` only has ~3.5 GB free — keep models on `E:`).
- **Currently Installed Models:** Only `text-embedding-nomic-embed-text-v1.5` (84.11 MB). No chat/LLM GGUF model is downloaded yet, and the local server is currently stopped (`SERVER_UNREACHABLE`).

## 3. Active Local Model Configuration (`qwen/qwen3.8-27b`)
- **Primary Model:** `qwen/qwen3.8-27b` (`Q4_K_M`, GGUF, 17.74 GB in `E:\llama`, LM Studio `0.4.29`, llama.cpp Vulkan `2.83.0`).
- **Hybrid CPU/GPU Execution:** With 8 GB VRAM (RX 6650 XT) + 19+ GB free DDR4 RAM, LM Studio offloads partial layers to Vulkan GPU and runs remaining layers on Ryzen 7 5800X3D.
- **Timeouts & Ceilings (safety ceilings, NOT guaranteed completion times):**
  - HTTP timeout: `1800` seconds per request (`-TimeoutSeconds 1800`)
  - Max total runtime: `172800` seconds (48 h ceiling, `-MaxRuntimeSeconds 172800`); if interrupted, completed cases are preserved and remaining cases stay pending for clean resume.
  - Context length: `8192` tokens (`-MaxContextTokens 8192`), 1 parallel request, 1 loaded model.
- **Loopback Security:** Local provider bypasses all HTTP proxies (`ProxyHandler({})`) and rejects all HTTP 30x redirects (`_NoRedirectHandler`).

## 4. Step-by-Step PowerShell 5.1 Commands

### A. Check local hardware, free RAM & LM Studio models
```powershell
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action check-env
```

### B. Verify LM Studio server & loaded `qwen/qwen3.8-27b`
```powershell
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action check-server -Python <venv-python> -Model "qwen/qwen3.8-27b"
```

### C. Run public calibration preflight & performance estimate (never uses private holdout)
```powershell
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action preflight -Python <venv-python> -Model "qwen/qwen3.8-27b"
```

### D. Run strict 96-case Dry-Run (verifies mandatory SHA-256 holdout & key hashes)
```powershell
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action dry-run `
  -Python <venv-python> -Model "qwen/qwen3.8-27b" `
  -QuestionsPath <private-v22-12q.json> -OutDir <private-dry-run-dir>
```

### E. Execute or Resume the 96-case Local A/B/C/D Pilot
Use a **fresh, dedicated output directory** (never reuse a dry-run directory). Re-running the same command safely resumes remaining cases:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action run-local-pilot `
  -Python <venv-python> -Model "qwen/qwen3.8-27b" `
  -QuestionsPath <private-v22-12q.json> -OutDir <private-live-local-dir>
```
