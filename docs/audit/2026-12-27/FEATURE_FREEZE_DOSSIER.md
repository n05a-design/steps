# Feature-Freeze Dossier – STEPS Pre-Release Deep Audit (OA-0043)

**Date:** 2026-12-27  
**Status:** `OWNER_DECISION_REQUIRED` (Technical qualification of `main` `0dd763d9` complete; Feature-Freeze, TAC, and RC NOT yet declared; OA-0043 execution `NOT_RUN`)  
**Basis:** [Audit Charter](../pre-release/00_AUDIT_CHARTER.md), [Audit Scope](../pre-release/02_AUDIT_SCOPE.md), [Continuous Maintenance](../../governance/CONTINUOUS_MAINTENANCE.md)

---

## 1. Non-Circular Candidate Reference & State Distinction
- **Integrated `main`:** `0dd763d97123469c81aa56a3c23134cac6ec9aff` (tree `0dd2ad96903834603426452fe4dc88428d0ef9a2`, after PR [#340](https://github.com/n05a-design/steps/pull/340) → `34a56ad8`, PR [#342](https://github.com/n05a-design/steps/pull/342) → `f7149490`, PR [#341](https://github.com/n05a-design/steps/pull/341) → `0dd763d9`).
- **Pending Consolidation PR (`docs/k-main-qualification-freeze-dossier`):** Updates documentation & this dossier on top of `0dd763d9` (zero production code changes). Because a commit cannot non-circularly embed its own post-commit SHA, the final frozen SHA is recorded externally in `FREEZE_MANIFEST.json` (in the OneDrive handover) once the Owner merges this PR and confirms the freeze.
- **Upstream Companion PR (Glide):** [`glide-to-do#322`](https://github.com/n05a-design/glide-to-do/pull/322) (`fix/shell-uebernehmen-atomic-rollback`, head `2efc6053857000905afa0999504e49b548275b94`, `V1.141.43`, pending Glide owner review/merge; affects `shell_uebernehmen.py` tooling only, no runtime dependency in STEPS).
- **Stage Distinction:** Integrated `main` (`0dd763d9`) != Confirmed Freeze != Audit Candidate != Technical Acceptance Candidate (`TAC`) != Release Candidate (`RC`).

## 2. Governance Reconstruction (PR #341 & PR #342)
- **Merge Order:** PR #342 (`feat/glide-0241-0120-adoption`, head `652bf17af7bc971b986b7b2c160ea3290b4bfc5c`, tree `f2e2963f9e44a0b9ec594a8fe17646783e8ae995`) merged first into `main` at `f714949069ed7d39d2fe4fb0b0d8158c62198b1f` (2026-12-27T13:34:16Z; PR CI runs `52039295411` & `52039295440` completed successfully). PR #341 (`docs/adr-006-option-a-schema-version`, updated head `45e30df79893bed9c1f6362ac0a3b499b5a79dc1`) merged second into `main` at `0dd763d97123469c81aa56a3c23134cac6ec9aff` (2026-12-27T13:34:57Z).
- **Review Evidence:** Neither PR #341 nor PR #342 has a formal GitHub PR review record (`reviews: []`, `comments: []`). No retroactive approval is claimed; both remain subject to independent technical verification on `0dd763d9` and human acceptance under OA-0043 / E3.

## 3. Product & Framework Versions
- **STEPS (`VERSION` / `pyproject.toml` / `v0.1.0` / `.stepsproj`):** `0.10.0-dev` / `0.10.0.dev0` / `v0.1.0` / `"1.0.0"` (Python >= `3.11`).
- **Productive Glide Pin:** Shell `0.24.1` (`shell_compat_since: 0.6.2`, 50 files, `SHELL_MANIFEST.json` SHA-256 `df0a7037e5f2a71f363d7489cb17dbee2fae4cc4235f66f730e01ebb49c41278`) · Bento `0.12.0` (`bento_shell_min: 0.24.0`, 21 files, `BENTO_MANIFEST.json` SHA-256 `fe4cf78fdd68dbc674f53ebc49ab429cbdc124252668925422097f72f0ee42df`) · Glide System `1.141.39` · Catalog `2026.12.25` · Runtime source `5ff854e6dc72b87eccc541e2d1612a6e7126bc0a` · Checkpoint `9ee8482e9dc6c52c0efa99850dcc32098b790084186d4e1cacc33224b3dd5c07` · Standards Pin `28f17bacaf0c59ec8fd7f3728c23fe9b02e2cb23` (`v1.2.1`).

## 4. Applicable ADRs & Product Boundaries
- **Accepted:** `ADR-001`, `ADR-003`, `ADR-004`, `ADR-006` + `OWNER-02` Option A (2026-12-27), `ADR-007`, `ADR-013`–`ADR-017`, `ADR-018` (selective 2026-12-07). **Proposed:** `ADR-019`.
- **In Scope:** Chord progression editing/transposition, harmonic map/next-chord exploration, voicing comparison, Piano Roll & permanent `KeyboardDock` (`OWNER-05`), timing/tempo-map editing, preview isolation, undo/redo, atomic `.stepsproj` save/open/recovery, deterministic SMF Type 1 MIDI export, EN/DE localization, Glide `0.24.1`/`0.12.0`.
- **Explicit Exclusions:** Tulip-Chords `TC-01` (`R1`/`M2`/`G4`/`G5` gated), live audio synthesis, hardware MIDI input, standalone drum editor, competing music engine/project format, license changes, public release.

## 5. K4 Artifact & Provenance Matrix

| Artifact / Platform | Source / Tree / Run | Package File | Size (Bytes) | Inner Package SHA-256 | Outer GitHub Digest / Signing / Expiry |
| --- | --- | --- | --- | --- | --- |
| **Linux x86_64** (`ubuntu-24.04`, Py `3.12.3`, Tk `8.6.14`, PyInstaller `6.22.3`) | `8ec494d8` / tree `f2e2963f` / Run [`52039295440`](https://github.com/n05a-design/steps/actions/runs/52039295440) (ID `17947956715`) | `STEPS-0.10.0-dev-linux-x86_64.tar.gz` | `14,483,695` | `7974d434240eb92e929badcd98134e16b7d3ab5966d35b89bf77db122c34e72b` | `sha256:01f02756f5876e47bd8034cbecf6f9ea90ff1564a88fefc86381f28fc78f7885` · `unsigned-development-artifact` · exp `2027-01-10` |
| **macOS arm64** (`macOS-26.7.3`, Py `3.14.5`, Tk `9.0.3`, PyInstaller `6.22.3`) | `8ec494d8` / tree `f2e2963f` / Run [`52039295440`](https://github.com/n05a-design/steps/actions/runs/52039295440) (ID `17978499044`) | `STEPS-Dev-macos.zip` | `13,492,747` | `6c3baa996c15d56216e548433aa7cb016207fda22fbaaadca1fba2f57254e4c3` | `sha256:215e0df05fa15d9e554bb864dcc7d5c90b8e9bca8650a9e223f83b526488ce69` · `ad-hoc-development-signature` · exp `2027-01-10` |
| **Windows x64** (`Windows-2022Server`, Py `3.14.5`, Tk `8.6.15`, PyInstaller `6.22.3`) | `8ec494d8` / tree `f2e2963f` / Run [`52039295440`](https://github.com/n05a-design/steps/actions/runs/52039295440) (ID `17946709308`) | `STEPS-0.10.0-dev-windows-x64.zip` | `14,879,949` | `a0802280838ebc6ec62cac119f5fcea5534a0711f1fffa174e4bc0a060a815de` | `sha256:3cb02e07b947d9ebc9c8e130c3400eaac8771e569e9165182c84eecfbe9a6bb6` · `unsigned-development-artifact` · exp `2027-01-10` |
| **Python Wheel (`0dd763d9` K3)** (`Windows 11`, Py `3.14.7`, Tk `9.0.4`) | `0dd763d9` / tree `0dd2ad96` / local isolated venv | `steps_music-0.10.0.dev0-py3-none-any.whl` | local build | `9387401a27b70a417048e2f5f40e804af026557e2a7a9be4bbb596113ebfda74` | `N/A` (local wheel + headless smoke `RC=0`; prior `e1efaf87` wheel was `8a10a472...`) |

All native builds carry verified inner receipts (`STEPS-Dev-{linux,macos,windows}-receipt.json`) and remain unsigned/unnotarized development artifacts, NOT public releases or human platform acceptances.

## 6. Operationalized Pre-Audit Matrix (A01–A20 & U01–U15)
- **Domains A01–A20 (per [02_AUDIT_SCOPE.md](../pre-release/02_AUDIT_SCOPE.md)):**
  - `A01`–`A03`, `A19`–`A20`: clean frozen checkout, `check_glide_integration.py`, `check_documentation_consistency.py --check`, `check_markdown_links.py --check`, `check_release_consistency.py --check`, `scan-secrets`, wheel/receipts.
  - `A04`–`A08`: `scripts/check_music_audit_mutations.py`, `scripts/music_audit_references.py`, `scripts/music_audit_oracles.py`, 4-project MIDI/JSON invariance, `audit_knowledge_coverage.py --check`, `run_knowledge_benchmark.py`, `verify_musical_release.py --report-only`.
  - `A09`–`A15`: `test_storage_recovery_io.py`, `test_project_failure_states.py`, `glide_shell.selftest` (16/16), `glide_bento.selftest` (16/16), `test_settings_workspace.py`, `test_settings_framework_defects.py`, `check_ui_text_inventory.py`, `check_cli_text_inventory.py`. Window sizes: `480x700` (compact), `860x700` (normal min), `1100x760` (standard); locales `de`/`en` × notations `INT`/`DE`; fresh & migrated (`0.x` → `1.0.0`) profiles; clean & dirty projects.
  - `A16`–`A18`: pinned A/B desktop startup/settings/resize benchmark, static AST/import boundary checks, Windows 11 + CI Ubuntu/macOS/Windows runners.
- **E2E Cells `U01`–`U15`:** Mandatory 100% pass for all non-skipped automated checks (skips strictly platform/dependency-bound, e.g., POSIX `fcntl`/`chmod 0o555` under Windows); `U13` DAW leg tracked separately in external acceptance handover.

## 7. Five-Way Music & Knowledge Gate Separation
1. **Knowledge Coverage Inventory (`audit_knowledge_coverage.py --check`):** `PASS` (structural provenance/coverage check on `0dd763d9`).
2. **Knowledge Benchmark (`run_knowledge_benchmark.py`):** `92 PASS`, `0 FAIL`, `27 PENDING` (15 manual evidence checks + 12 coach assessments) on `0dd763d9`.
3. **Musical Release Gate (`verify_musical_release.py --report-only`):** `theory-core` & `midi-export` `READY`; 10 domains `BLOCKED` pending independent review (`desktop-voicing`, `keyboard`, `recognition`, `keyboard-practice`, `musical-integration`, `recommendations`, `learning-pilot`, `knowledge-adapter`, `harmony-coach`, `research-library`).
4. **External Musical Domain Acceptance (`E3`/`E4`):** `NOT_RUN` / `BLOCKED` (canonical `--area <AREA> --template` files generated on `0dd763d9`).
5. **Content Publication Approval (`E4`):** Zero unreviewed claims promoted.

## 8. Roadmap E1–E6 & OA-0043 Alignment
- `E1` (Repository Truth): `PARTIAL` (PR #341/#342 merged; K5/K7 PR synchronizes `0dd763d9`).
- `E2` (Development Candidate): `OWNER_DECISION_REQUIRED` — resolve `0.2.0` vs `0.10.0-dev` candidate designation without downgrading to `0.2.0` or jumping to `1.0`.
- `E3`–`E6`: `OPEN` / `BLOCKED` on independent DAW, VoiceOver/NVDA, EN/DE, musical, owner, and packaging gates. `OA-0043` is an additional technical pre-acceptance gate and does not replace `E1`–`E6`.

## 9. OA-0042 Concrete GitHub Branch Protection Recommendation
- **Observed state (2026-12-27):** Ruleset `26983173` (`basic`, `bypass_actors: []`) enforces only `copilot_code_review`; `branches/main/protection` returns `404 Branch not protected`.
- **Recommended checks (no admin changes executed):** `Unit Tests (Python 3.11)`–`(3.14)`, `Desktop UI smoke (Ubuntu/Xvfb)`, `Desktop UI smoke (windows-latest)`, `Desktop UI smoke (macos-latest)`, `Python wheel artifact (ubuntu-latest)`/`(windows-latest)`/`(macos-latest)`, `Windows AutoCRLF shell and wheel integrity`, `Knowledge coverage inventory`, `Pilot publication gate`, `structure`, `validate`, `scan-secrets` (do NOT require conditional `Continuous music validation`).

## 10. OA-0043 Independent Reviewer Eligibility & Conflict-of-Interest Matrix
- **Non-Self-Review Rule:** No agent or reviewer may perform an independent first-pass audit of code they authored.
  - **Antigravity:** Disqualified as independent reviewer (implemented stabilization tests, `ADR-006` Option A docs, Glide `0.24.1`/`0.12.0` adoption, and K5/K7 consolidation).
  - **Codex / Claude:** Disqualified from auditing features/PRs they implemented; eligible only for strictly uninvolved scopes or replaced by independent external technical reviewers.
- **Required Audit Protocol:** Identical frozen SHA, clean isolated checkouts, independent hypotheses/expectations, sealed timestamped SHA-256-hashed first-pass reports before cross-reading, downstream evidence reconciliation preserving dissent, and independent retest of any fix. Local LM Studio checks are strictly supplementary after first-pass reports are sealed.
