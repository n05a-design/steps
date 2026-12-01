# STEPS overnight development and readiness, 30 November 2026

Worktree branch: **codex/steps-overnight-readiness**. The preserved feature checkpoint is **3c24a3a5d8fa6175aab5c5cf509c7bd8b0b1e207**, with the historical public execution at **7972f1357f63bda05cd91f8aa8eaa8f2171e37e8**. Local main and origin/main pointed to **8338ebc089b1a96a234b8dd7b26a218bb861943a**. [PR #273](https://github.com/n05a-design/steps/pull/273) already showed Merged before this work. The scope and revision of each package are in the [machine-readable status matrix](OVERNIGHT_STATUS.json).

## Decisions

| Decision | Status | Evidence or dependency |
| --- | --- | --- |
| Storage | NOT_VERIFIED | F: reports NTFS Healthy / OK. The main GGUF was still a partial transfer. The earlier stornvme event 11 at 21:49 local is historical and does not identify F: as the faulting device. No integrity read or storage authorization exists for the replacement. |
| Privacy | PRIVACY_BLOCKED | Restrict legacy input and duplicated output ACLs. Verify actual runtime logging under the intended settings. |
| Model identity | NOT_VERIFIED | Main transfer incomplete at check, no current digest or loaded-instance binding. |
| Historical public calibration | HISTORICAL_PUBLIC_CALIBRATION_PASS | Four completed public cases and three correct tool calls. Historical CAL-02 source attribution still requires review. |
| Current public calibration | NOT_RUN | BLOCKED_ON_MODEL_RECOVERY. Loopback check returned SERVER_UNREACHABLE, exit 2. |
| Benchmark infrastructure | BENCHMARK_INFRASTRUCTURE_READY | Mock-transport and native Windows PowerShell 5.1 tests. Live validation remains open. |
| Final configuration | NOT_FROZEN | Original prompt/schema reference is pinned. Effective replacement settings and final live profile need verification. |
| Private pilot | PRIVATE_PILOT_NOT_READY | Privacy, storage and model identity, current public replay, final settings and explicit owner authorization remain open. |
| MTP, 9B and human scores | NOT_RUN | Public comparison and review procedures prepared. |

## Privacy

Saved LM Studio settings report loopback 127.0.0.1, file logging off, sensitive data logging disabled and incoming token logging disabled. No listener was present on 1234. Observed LM Studio processes included no active standalone CLI log stream. OneDrive and iCloud processes were running. Windows Documents resolves outside the inspected OneDrive roots and the selected LocalAppData output root is also separate. This path check does not establish absence of other backup or telemetry routing. The API prediction history packs directory contained no files at inspection. No live request was sent.

Historical server logs contain public payload traces. Counting known public markers without reproducing log content found eight lines with the German notation marker, four with the calibration abstention query, 22 with the knowledge tool name and 16 with the tool_calls field. The historical model NDJSON includes model output and statistics from public requests. These observations concern the earlier configuration. Current retention of prompt, answer, tool argument and result payloads is **PENDING_RUNTIME_VERIFICATION**. After storage/model authorization, use only public requests and compare changed files in server-logs, application logs, API prediction history and conversation storage. Verify no CLI log stream or unintended network export is active. Inspect live telemetry and forwarding state during the public run. Check that the server no longer persists response or tool data under the selected settings before enabling the private pilot. [LM Studio log streams](https://lmstudio.ai/docs/cli/serve/log-stream)

| Data | Observed handling or applicable boundary |
| --- | --- |
| Public cases and public model responses | Existing public evidence retained. New public development catalog stays separate from the canonical four public preflight cases. |
| Technical telemetry | Summarizer emits counts, statuses and measures. A raw runtime trace may contain text and remains access-controlled when any request is private. |
| Private questions and answer key | Current two input files inherit read access for the local CodexSandboxUsers group in addition to the owner, SYSTEM and administrators. Source ACLs need narrowing and re-verification. File contents were not opened. |
| Unblinded responses, blinded candidates and unblinding key | The intended empty LocalAppData run root has explicit owner/SYSTEM FullControl and no inherited ACL entries. Six prior dry-run manifests point to the strict question hash and have both journal and matrix files. The runner writes the question text into those outputs even during synthetic dry runs. The directories inherit the same additional read group. The owner needs to decide protection and retention for all six, including their unblinding maps. No historical files were changed. |
| Private aggregate results | Share separately after owner clearance. Keep question/answer rows, per-review IDs and keys in restricted evaluation storage. No private scores exist from this task. |

## Supplementary arm B and local recovery

The public arm-B API probe generated a complete answer. The recovered artifact records eosFound, 272 predicted tokens and 141.229 seconds. Its status is **supplemental export failed, answer recovered, precise original write exception unavailable**. The canonical four-case report was exported successfully. No evidence establishes a failure in the canonical writer for this incident, or identifies a filesystem, encoding or serialization cause. Preserve the recovered JSON and raw trace.

A separate reproducible runner defect allowed a local runtime/model failure to consume or poison a future resume slot. The runner now stops before recording that outcome. Prior valid entries survive. The journal writes full UTF-8 records followed by a newline and synchronizes live entries before continuing. Export failures are explicit and can be retried from the same journal. A truncated last row is rejected before further generation. Live timeouts carry a separate diagnosis and tool dispatches record their own duration. A physical write failure before durable capture still requires inspection of the journal and cannot guarantee recovery of an in-memory response.

## Performance and method

The [machine-readable public performance summary](evidence/local-qwen38/performance-summary.json) is sourced from the public preflight JSON, supplemental JSON, host CSV, model NDJSON and timing extract. Peak reported context use was 3,950 tokens per request. The model NDJSON has 10 requests, including the seven canonical requests, two cap probes and arm B. It is summarized separately from per-case timings because the input does not supply a stable join ID. The public runner measured 2.03 end-to-end completion tokens/s. The historic host trace has 79 samples and minimum free RAM of about 2.6 GiB. Dedicated and shared GPU peaks are NOT_AVAILABLE. Historical tool duration is unavailable for tool-bearing cases. Future runner records include dispatch time.

The direct 96-case estimate is about **4 h 26 min**, based on 665.444 seconds for four cases. Equal weighting at 24 cases per arm gives about **4 h 16 min**, using the arm-B supplement and the average of the available public case times per arm. The second figure mixes backend-observed arm-B time with runner wall time for the other arms. The small, uneven sample and longer potential answers make these planning estimates. Context false positives, missing runtime metrics and scoring limitations are recorded in the [evaluation protocol](BENCHMARK_REVIEW_PROTOCOL.md) and [skill candidates](SKILL_AND_PROVENANCE_CANDIDATES.md).

~~~powershell
$p = Join-Path $env:USERPROFILE 'Documents\ChatGPT\Steps\MVVE-Nachweise-2026-11-27\knowledge-skill-validation-2026-11-29\public-qwen38-20261129-210933'
python -B scripts/summarize_skill_benchmark_performance.py "$p.json" --host-csv "$p.host.csv" --runtime-ndjson "$p-model.ndjson" --timings "$p-runtime-timing.txt" --supplement "$p-supplement-recovered.json"
~~~

## Domain review and next operation

The 13 existing draft claims now have worked review examples and counterexamples. Concrete refinements include context-dependent enharmonic resolution, the tonicization versus modulation distinction, structural 480 PPQ versus elapsed time, and the version-specific license statement. The six historical graph proposals were inspected. Two gained contrastive checks, and source provenance and remaining barriers for the other four remain in the same register. The flags for production use and historical resolution remain false. The 15 public draft cases cover independent notation, harmony, meter, register, attribution and negative tool-use probes. Deterministic checks validated representative tone spellings, recognition, knowledge lookups and PPQ arithmetic. Independent musical and rights review remain mandatory.

The [owner review packet](FACHABNAHME_KLAVIERSPIELER_PAKET.md) connects the 27 pending cases, existing release gates and affected files. The [runbook](LOCAL_AI_EVALUATION_GUIDE.md) contains the Windows commands for server and identity checks, public replay, optional MTP trial and future authorized pilot operations. The next operation is to confirm backup and authorize the replacement storage after transfer completion, then verify the GGUF hashes sequentially and execute the public-only recovery and privacy checks.
