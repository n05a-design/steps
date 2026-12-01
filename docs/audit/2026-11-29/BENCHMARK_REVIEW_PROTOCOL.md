# Blinded benchmark review protocol

Use the runner's generated blinded matrix and scoring command. These additional review anchors apply without changing the first pilot's 11 rubric fields. Actual scores: NOT_RUN.

| Existing rubric field | Diagnostic dimensions |
| --- | --- |
| notation_int_de | Locale, enharmonic spelling, octave, note versus chord symbol. |
| musical_correctness | Interval, chord tone, scale/mode, function versus degree, key center, inversion, sounding bass, MIDI mapping. |
| voice_leading, register_and_harmony | Voice identities, common tones, semitone and tendency resolutions, crossings, voicing, register. |
| style_context | Metrum, time model, idiom and scope of evidence. |
| source_validity | Source identity, locator, claim ID, source statement versus derivation. |
| ambiguity_handling, appropriate_uncertainty | Alternatives, ranking, whether and why abstention is warranted. |
| completeness, didactic_clarity, unsupported_claims_detected | Missing parts, explanation, contradictions and invented information. |

Record an applicable label and a brief supporting reason per finding in the existing rationale.

| Musical and evidence labels | Technical and tool labels |
| --- | --- |
| WRONG_FACT, INCOMPLETE_FACT, WRONG_NOTATION, WRONG_SOURCE, WRONG_CLAIM_ID, WRONG_DERIVATION, UNJUSTIFIED_UNIQUENESS, UNSUPPORTED_CONFIDENCE, INVENTED_FACT, CONTRADICTION, APPROPRIATE_ABSTENTION | WRONG_TOOL_ARGUMENTS, TOOL_RESULT_IGNORED, INVENTED_TOOL_RESULT, TOOL_ROUND_LIMIT, TECHNICAL_ABORT, CONTEXT_EXCEEDED, TIMEOUT, INCOMPLETE_LENGTH |

Review the answer before unblinding. After reviews are fixed, the coordinator checks actual tool eligibility, arguments, return status and fidelity to the result. A claim of an invented tool result is a finding even without a tool event. Keep correct abstention distinct from unsupported refusal. Keep technical failures and missing reviews visible in their own denominators.

## Analysis after unblinding

1. Give technical completion and valid review counts per planned arm. Give musical pass counts both per valid human review and per planned answer.
2. Match question and repeat for all six arm pairs. Use the canonical four paired reports. For A–C and B–D use the same validated rubric scores on matched IDs. Count favorable, unfavorable and tied changes by question and report rubric-specific differences and missingness.
3. Average paired deltas within question before aggregating the questions. Show how many questions contribute one versus two paired repeats. Repeat with complete two-repeat pairs as a sensitivity check. Report same-arm repeat agreement on decisions and mean absolute differences on rubric scores. Resample whole questions if using a bootstrap. The 12 question clusters bound generalization.
4. Count diagnostic labels per planned arm and reviewed answer. Give tool argument and result-transfer accuracy over eligible attempts. Give citation accuracy among answers where sourcing was required. Report ineligible arms and absent observations explicitly.
5. Join case duration and scores on question, arm and repeat only after unblinding. Show median and interquartile range for timing and quality, and include a count of incomplete cases. Report speed improvements that accompany quality loss.

Keep the review, keys and joined rows in the restricted evaluation area. Share only approved aggregate results.
