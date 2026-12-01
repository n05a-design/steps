# Candidate changes for a second STEPS model evaluation

Status: DRAFT_UNAPPROVED. Empirical effect: NOT_RUN. The first pilot is bound to the reference in the [execution guide](LOCAL_AI_EVALUATION_GUIDE.md). Use the [independent public cases](PUBLIC_MUSIC_THEORY_CASES.json) for development.

## CAL-02 attribution

The [public result](evidence/local-qwen38/preflight.json) includes three claims from the same tool call. The production catalog explicitly identifies the register-specific moves as STEPS derivations. The runner serializer exports claim ID, kind, summary and a citation locator. There is no explicit per-claim relation to the cited source or catalog prose that explains the distinction. The common citation displayed across the three claims makes a shared attribution plausible. The public contract checks arguments, claims and presence of sources. Attribution in the final prose needs a separate check. A model-only causal diagnosis requires an ablation.

| Claim | Attribution to test |
| --- | --- |
| PROG-003-HARMONY | Paraphrase of the source's major ii–V–I schema, with the documented locator. |
| PROG-003-VOICE-II-V | STEPS derivation of C4→B3 (DE H3). The source supplies the schema. |
| PROG-003-VOICE-V-I | STEPS derivation of F4→E4. A different octave placement changes the interval. |

Candidate representation: structured claim origin with values direct source statement, source paraphrase, deterministic derivation, reviewed interpretation or draft. Attach verified locators to direct statements and paraphrases. For a derivation, link supporting claim/source and record the computation separately. Record review and rights separately from origin. Leave unknown origin explicit. Draft claims stay outside adapter results.

## Compact skill candidate

> Start with the result and the notation convention. In DE, an isolated B is B♭ in INT and H is B in INT. Expand the symbol into spelled tones and label chord roles before assigning harmonic function. Use letter distance and semitone distance for a written interval. Keep the chord root, sounding bass, key, scale degree and harmonic function separate. State which notes and registers justify a voice-leading claim. If several readings fit, give the relevant alternatives and what context would distinguish them.
>
> Use a permitted deterministic tool for supported MIDI recognition. Validate input before calling. Preserve its candidates and actual bass. Use the knowledge tool for a source-dependent claim if available. Give the returned claim ID and distinguish the source statement from a STEPS computation or interpretation. If the required evidence is missing, say what is missing and answer any independently supportable part. Use the capabilities announced for the arm. Include one short example when it helps test the answer.

| Failure or uncertainty | Candidate test |
| --- | --- |
| Notation and chord-role confusion | Require an explicit chord-role label before explanation. Use NOTE, SPELL and SEVENTH. |
| Degree treated as function | Require established key and target before assigning applied function. Test APPLIED and CENTER. |
| Motion inferred from pitch classes | Require signed MIDI movement for named voices in VOICE and GROUND. |
| Ambiguity flattened | Preserve candidates and sounding bass and justify any preference in BASS and DIM. |
| Inadequate source tagging | Compare an instruction-only variant and a structured-origin variant on GROUND and SCOPE. |
| Missing data or misuse | Validate tool input, honor rejected results and abstain on unsupported portions in INVALID and SCOPE. |
| Prompt overhead | Remove repeated capability clauses and repository navigation from the compact candidate. Measure against the same public cases and configuration. |

The reference system prompts have 291 / 8,907 / 8,928 / 8,892 characters per arm. Tool JSON is absent for A/B and uses 507 / 1,061 characters for C/D with Python's standard separators. These are character counts. The full skills contain repository navigation and capability instructions also present in the arm notices. The user question stays in context after tool calls. Tool arguments and results enlarge follow-up requests. Summed prompt tokens can exceed peak context. Exact per-component token counts and chat-template overhead are NOT_AVAILABLE.

Distinguish model behavior, skill ambiguity, absent knowledge, missing origin, absent tool capability, incorrect invocation or use, context overhead, musical ambiguity and answer strategy. Test candidates independently on public data under the same decoding profile before measuring interactions.
