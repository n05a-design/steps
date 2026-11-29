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

## 3. Recommended Conservative Local Configuration
- **First Model Candidate:** `Qwen3.5 4B` GGUF, quantization `Q4_K_M` (~2.6–3.0 GB VRAM, fits comfortably in 8 GB VRAM with full GPU offload via Vulkan).
- **Context Size:** `8192` tokens (STEPS skills + tool schemas + tool results require ~3,500–5,500 tokens).
- **Concurrency:** 1 parallel request, 1 loaded model at a time.
- **Future Comparison Candidates (load one at a time):** `Qwen3 8B` (Q4_K_M ~5 GB), `Qwen3.5 9B` (Q4_K_M ~5.5–6 GB), `GPT-OSS 20B` (requires partial CPU offload on 8 GB VRAM; evaluate only after 4B/8B baseline).

## 4. Step-by-Step PowerShell 5.1 Commands

### A. Check local hardware & LM Studio
```powershell
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action check-env
```

### B. Download model to `E:\llama` & start LM Studio local server (Vulkan)
1. Open LM Studio (or run `lms get` for your chosen Qwen3.5 4B Q4_K_M GGUF into `E:\llama`).
2. In LM Studio: enable **Vulkan** GPU offload, set context length to **8192**, load the model, and start the Local Server on `127.0.0.1:1234`.
3. Verify server & model ID:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action check-server -Python <venv-python> -Model <exact-loaded-model-id>
```

### C. Run 96-case Dry-Run (zero model calls, verifies manifest/blinding/contract)
```powershell
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action dry-run `
  -Python <venv-python> -Model <exact-loaded-model-id> `
  -QuestionsPath <private-v22-12q.json> -OutDir <private-dry-run-dir>
```

### D. Execute or Resume the 96-case Local A/B/C/D Pilot
Use a **fresh, dedicated output directory** (never reuse a dry-run directory). Re-running the same command after an interruption safely resumes without duplicating completed cases:
```powershell
powershell -ExecutionPolicy Bypass -File scripts/local_ai_benchmark.ps1 -Action run-local-pilot `
  -Python <venv-python> -Model <exact-loaded-model-id> `
  -QuestionsPath <private-v22-12q.json> -OutDir <private-live-local-dir>
```
