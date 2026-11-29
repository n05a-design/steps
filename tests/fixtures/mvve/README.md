# MVVE v2.1 Frozen Mutation Cohort (`mutation_cohort_v21.json`)

This directory stores the versioned, SHA-256-bound reference for the 56 generated AST mutations originally sampled from historical commit `41acc91a11e56cb66291fbf2bb064654d44ab7b4` (`mvve-v2.1-ast-sampler-limit4`).

## Purpose

- Decouples `--replay-v21` in `scripts/check_music_audit_mutations.py` from `git show 41acc91a11e56cb66291fbf2bb064654d44ab7b4`, ensuring deterministic replay in shallow checkouts even if historical unreachable objects are pruned.
- Preserves dynamic Weekly mutation sampling (`--generated-per-module 4`) as a separate, independent check.

## Integrity & Relocation Contract

1. `mutation_cohort_v21.sha256` binds the **LF-normalized bytes** (`\r\n` → `\n`) of `mutation_cohort_v21.json` (not raw platform-dependent CRLF line endings). Any content tampering or drift causes `--replay-v21` to fail immediately with a `ValueError`.
2. Each entry records `id`, `source_revision`, `path`, `original`, `replacement`, `source_span`, `source_lines`, `source_context` (`text` + `relative_span`), `source_sha256`, `operator`, `witnesses`, and `generator_version`. The loader explicitly validates `schema_version == 1`, unique non-empty IDs, relative POSIX paths without traversal, supported operators (`INTEGER`, `RELATION`), and required fields.
3. By default, `--replay-v21` uses each entry's **frozen `witnesses`** (`MVVE-REF-001`) so historical replay remains reproducible independently of later `GENERATED_TARGETS` edits. Pass `--current-witnesses` to evaluate the same 56 frozen sites against current `GENERATED_TARGETS`.
4. Relocation against the current working tree requires an **exact, unique** match of `source_context.text` where the slice at `relative_span` equals `original`. If the context is missing or matches more than once, the mutation is marked `NOT_APPLICABLE` (explicit failure, never silently skipped or substituted).

## Documented Survivors on `main` (`c00c7aaea3ec72ad908d24b30338d84d39105413`)

Outcomes belong in execution reports, not in this fixture. For traceability, the three survivors observed on `main` (GitHub Actions dispatch `#46182419161`) are:

1. `AST-inversion-85-13-INTEGER` (`src/steps/theory/inversion.py`): mutates Sus2 interval set `{0, 2, 7}` to `{1, 2, 7}`. Requires musical domain decision on Sus2/Sus4 prioritization; **not** excluded as equivalent.
2. `AST-recognition-188-54-INTEGER` (`src/steps/keyboard/recognition.py`): mutates a standard-voicing tie-break sort value. Exhaustive 24,576-input equivalence probe showed no output change in the tested domain; domain-bounded equivalence only.
3. `AST-audit_randomized_music-386-107-INTEGER` (`scripts/audit_randomized_music.py`): mutates `round(monotonic() - start, 3)` to `round(monotonic() - start, 4)`. Non-musical runtime rounding precision outside the musical verification contract.
