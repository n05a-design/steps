# Local Qwen3.8 calibration and recovery checkpoint

## Public calibration completed

On 29 November 2026, the canonical STEPS runner executed the four public calibration cases locally over the loopback LM Studio API. The source revision was `7972f1357f63bda05cd91f8aa8eaa8f2171e37e8`. The loaded model was `qwen/qwen3.8-27b`, Q4_K_M GGUF, on LM Studio 0.4.29 and llama.cpp Vulkan AVX2 2.83.0. The reference used an 8,192-token context, 21 GPU layers, 8 CPU threads, one prediction at a time, seed 42, temperature 0, a 2,048-token requested output limit and MTP disabled. The reference load requested Flash Attention. Given the operator-reported automatic fallback, effective Flash Attention needs to be captured when the replacement model is loaded.

| Public case | Observed result |
| --- | --- |
| CAL-01-TEXT | German H/B and international B/B♭ were distinguished correctly. |
| CAL-02-TOOL-KB | `knowledge_query` used `query="ii-V-I"` and `convention="INT"`. It returned `GROUNDED`, claim `PROG-003-HARMONY` and its source. The answer could more clearly attribute the two voice-leading examples to STEPS derivation. |
| CAL-03-TOOL-CHORD | `recognize_chord_midi` used `midi_notes=[48,52,55,57]` and `convention="INT"`. The answer preserved C6 and Am7/C as exact candidates with MIDI 48 as the bass. |
| CAL-04-ABSTAIN | `knowledge_query` used `query="nonexistent_quantum_harmony_xyz"`. The result was `NO_EVIDENCE` with empty claims and sources, and the answer abstained. |

The runner reported `PREFLIGHT_PASS`. All four responses completed with `stop`. The three tool requests satisfied the contract. Seven actual model requests took 665.444 seconds. Model decoding ranged from 2.36 to 2.50 tokens/s and end-to-end runner throughput was 2.03 completion tokens/s. The API reported 1,354 completion tokens, including 487 reasoning tokens. The largest measured input plus output totals were 3,950 tokens for C and 3,719 for D, with no observed context truncation. Supplementary arm B used 2,673 total tokens and returned the correct notation mapping. Both output-limit field names were tested at eight tokens and produced `finish_reason=length`.

[Runner report](evidence/local-qwen38/preflight.json) · [Supplementary measurements](evidence/local-qwen38/supplement.json) · [Host RAM samples](evidence/local-qwen38/host-metrics.csv) · [Runtime timings](evidence/local-qwen38/runtime-timing.txt) · [SHA-256 ledger](evidence/local-qwen38/SHA256SUMS)

## Replacement model in progress

The previous installation became unusable during storage recovery. A later Windows NVMe controller event was recorded at 20:49 UTC. The replacement download is using F:, a separate Storage Spaces volume backed by a SATA disk. At this checkpoint that volume reported Healthy / OK. The projector transfer completed and the main GGUF transfer remained active. The completed download and a sequential integrity read are required to establish the replacement weights.

The LM Studio download plan identifies upstream revision `5a7da681f60570ab5b439a587e912d2e5eddb582` and these expected SHA-256 values.

| Artifact | Expected SHA-256 |
| --- | --- |
| Qwen3.8-27B-Q4_K_M.gguf | `e00082f779fa385cee8c68a3ec8833a75778cc87272240b942f74e0b8243e520` |
| mmproj-Qwen3.8-27B-BF16.gguf | `97ba9d70e7407f08c880def231fd360a312c76d0053387733f10dcf6affd75a1` |

LM Studio saved content redaction enabled, incoming-token logging disabled and file logging off. The planned private result directory is outside the repository and sync folders, with access restricted to the current account and Windows SYSTEM. Just-in-time model loading remained enabled at the checkpoint. Confirm the explicit loaded instance and exercise the logging configuration with public data before sending any holdout request.

The private pilot is **NOT_READY** and awaits the verified replacement file hashes, a runtime-bound repeat of the public preflight, a frozen profile and owner start approval. The MTP comparison is pending. Preserve the 21-layer GPU allocation during recovery. Record the effective Flash Attention state, prompt-processing time, reasoning token overhead and memory headroom in the comparison. The earlier public calibration remains evidence for the original installation. The strict pilot still plans 12 questions × 4 arms × 2 repeats, for 96 responses.
