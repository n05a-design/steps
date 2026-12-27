# Feature-Freeze Dossier – STEPS Pre-Release Deep Audit (OA-0043)

**Date:** 2026-12-27  
**Status:** `OWNER_DECISION_REQUIRED` (Technical preparation complete; Feature-Freeze, TAC, and RC NOT yet declared)  
**Basis:** [Audit Charter](../pre-release/00_AUDIT_CHARTER.md), [Audit Scope](../pre-release/02_AUDIT_SCOPE.md), [Continuous Maintenance](../../governance/CONTINUOUS_MAINTENANCE.md)

---

## 1. Repository & Pending Merge Sequence
- **Current integrated `main` SHA:** `34a56ad85dcd56f6d875c8c785e8e6a16f3be952` (PR [#340](https://github.com/n05a-design/steps/pull/340) merged under `OWNER-01`, 23/23 CI PASS).
- **Pending PRs requiring Owner merge authorization before Feature-Freeze:**
  1. **PR #341 (`docs/adr-006-option-a-schema-version`):** ADR-006 Option A amendment (`OWNER-02`), head `8d20d4043d27005faa72383266907e4b3af0849f`.
  2. **I3 Adoption PR (`feat/glide-0241-0120-adoption`):** Glide Shell `0.24.1` / Bento `0.12.0` adoption (`OWNER-03`/`OWNER-04`/`OWNER-05`).
- **Upstream Companion PR (Glide):** [`glide-to-do#322`](https://github.com/n05a-design/glide-to-do/pull/322) (`fix/shell-uebernehmen-atomic-rollback`, head `3eb1638c471f6816c719d1e1b3d8583d8c9b957d`, `OWNER-06`, pending Glide owner merge).

## 2. Product Versions
- **STEPS application version (`VERSION`):** `0.10.0-dev`
- **Python package version (`pyproject.toml`, `src/steps/__init__.py`):** `0.10.0.dev0`
- **Latest public release tag:** `v0.1.0`
- **Project file schema (`CURRENT_SCHEMA_VERSION`):** `"1.0.0"` (SemVer string per ADR-006 + `OWNER-02` Option A)

## 3. Framework Versions & Provenance
- **Glide Shell:** `0.24.1` (`shell_compat_since`: `0.6.2`, 50 files)
- **Glide Bento:** `0.12.0` (`bento_shell_min`: `0.24.0`, 21 files)
- **Glide System:** `1.141.39` · **Glide App:** `1.4.2` · **Ecosystem Catalog:** `2026.12.25`
- **Glide Source Commit:** `5ff854e6dc72b87eccc541e2d1612a6e7126bc0a`
- **Standards Pin (unchanged):** `28f17bacaf0c59ec8fd7f3728c23fe9b02e2cb23` (`v1.2.1`)

## 4. Full Checkpoint & Manifest Hashes
- **Checkpoint `snapshot_id` (`manifests/glide/CHECKPOINT.json`):** `9ee8482e9dc6c52c0efa99850dcc32098b790084186d4e1cacc33224b3dd5c07`
- **`glide_shell/SHELL_MANIFEST.json` SHA-256:** `df0a7037e5f2a71f363d7489cb17dbee2fae4cc4235f66f730e01ebb49c41278`
- **`glide_bento/BENTO_MANIFEST.json` SHA-256:** `fe4cf78fdd68dbc674f53ebc49ab429cbdc124252668925422097f72f0ee42df`

## 5. Applicable ADRs
- **Accepted:** `ADR-001` (Single root, two panes), `ADR-003` (Glide shell/infrastructure only), `ADR-004` (MPL-2.0 code / CC BY 4.0 own knowledge), `ADR-006` + `OWNER-02` Option A (`.stepsproj` `"1.0.0"` SemVer string, internal manifests integer, atomic writes, `MIG-001`–`MIG-007`), `ADR-007` (file export only), `ADR-013` (v0.1 chord focus, drum editor in v2), `ADR-014` (`StyleContext` & paradigm separation), `ADR-015` (core theory contracts), `ADR-016` (`V7alt`), `ADR-017` (SMF Type 1 deterministic export), `ADR-018` (selective: `src/steps/keyboard`, permanent `KeyboardDock`, preview isolation, undo commands, `TC-00` focus/input).
- **Proposed (not accepted):** `ADR-019` (live audio preview / hardware MIDI input).

## 6. Included Scope & Explicit Exclusions
- **Included:** Chord progression creation/editing/transposition, harmonic map/next-chord exploration, voicing/voice-leading comparison, Piano Roll & permanent `KeyboardDock`, timing/tempo-map editing, preview isolation + explicit apply, undo/redo, atomic `.stepsproj` save/open/recovery, deterministic SMF Type 1 MIDI export, EN/DE localization, Glide `0.24.1`/`0.12.0` desktop shell/bento.
- **Explicit Exclusions:** Tulip-Chords `TC-01` (held at Readiness Gate until `R1`/`M2`/`G4`/`G5`), live in-app audio synthesis, hardware MIDI input, standalone drum editor, competing music engine or project format, license changes, public release.

## 7. Mandatory Test Matrix & Thresholds
- `check_glide_integration.py`: PASS (0 errors)
- `glide_shell.selftest`: 16/16 PASS (`0.24.1`, isolated process)
- `glide_bento.selftest`: 16/16 PASS (`0.12.0`, isolated process)
- Full `unittest` suite (`tests/test_*.py`): **1,344 tests** (`1,339 PASS`, `5 SKIP`, `0 FAIL`, `0 ERROR` on Windows 11 / Python 3.14.7 / Tk 9.0.4; 0 FAIL, 0 ERROR; skips strictly platform/dependency-bound)
- `verify_musical_release.py --report-only`: `theory-core` & `midi-export` `READY` (10 domains `BLOCKED` pending human/external review)
- `audit_knowledge_coverage.py --check`: PASS (92 PASS, 0 FAIL, 27 PENDING)
- `check_documentation_consistency.py --check`, `check_markdown_links.py --check`, `validate_register.py`: PASS (0 errors)
- Project/MIDI invariance across 4 synthetic projects (`34a56ad8` vs I3 candidate): identical MIDI SHA-256 & canonical JSON

## 8. Platform & Artifact Matrix
- **Local verified platform:** Windows 11 (`win32`, x86_64), Python 3.14.7, Tk 9.0.4 (`PyYAML==6.0.5` in isolated venv)
- **CI verified platforms:** `ubuntu-latest` (Xvfb), `windows-latest`, `macos-latest` (Python 3.11–3.14, Wheel artifact, Native Development Builds)
- **I5 Wheel artifact:** Built & smoke-tested in isolated venv (`steps_music-0.10.0.dev0-py3-none-any.whl`, `829,359` bytes, SHA-256 `8a10a47227160aa49fb94146ae85ab047b0d95f32506af306ba2be55b4867ec7`)

## 9. Known Findings & Accepted Constraints
- **Compact Settings Scroll Height (`OWNER-05`):** With permanent `KeyboardDock` at `480x700`, Settings scroll viewport is ~232–318 px; accepted for current qualification, final ergonomic product acceptance remains open.
- **Retained Host Adapters (`OWNER-04`):** `_SettingsUnlistedRegistry` and `labeled_choice` remain active on `0.24.1`/`0.12.0` pending upstream API parity.
- **Glide Upstream Rollback Fix (`OWNER-06`):** Addressed in [`glide-to-do#322`](https://github.com/n05a-design/glide-to-do/pull/322); external `--sicherung` + clean Git checkout remains mandatory until merged.

## 10. Open Human & External Gates (Separate from Technical Audit)
- Independent DAW import verification in two applications (`ADR-017`, e.g., Reaper + MuseScore 4)
- Independent native Accessibility / screenreader review (VoiceOver + NVDA, `#154`)
- Independent EN/DE translation review (`#154`)
- Independent musical domain review for the 10 blocked areas (`OA-0037`)
- Personal Owner desktop MVP & ergonomic acceptance (`OA-0038`)
- Rights, licensing, signing/notarization, and packaging acceptance
- Independent verification of OneDrive cloud synchronization (`OA-0040`: currently `LOCAL_VERIFIED` · `CLOUD_NOT_VERIFIED`)

## 11. OA-0042 Concrete GitHub Branch Protection Recommendation (No Admin Changes Applied)
- **Required PR & Review:** Require pull request before merging to `main`; require >= 1 approving review (non-author where applicable); dismiss stale approvals on new commits; disallow force-pushes and branch deletion.
- **Recommended Required Status Checks (exact observed CI check names):**
  - `Unit Tests (Python 3.11)`, `Unit Tests (Python 3.12)`, `Unit Tests (Python 3.13)`, `Unit Tests (Python 3.14)`
  - `Desktop UI smoke (Ubuntu/Xvfb)`, `Desktop UI smoke (windows-latest)`, `Desktop UI smoke (macos-latest)`
  - `Python wheel artifact (ubuntu-latest)`, `Python wheel artifact (windows-latest)`, `Python wheel artifact (macos-latest)`
  - `Windows AutoCRLF shell and wheel integrity`
  - `Knowledge coverage inventory`, `Pilot publication gate`
  - `structure`, `validate`, `scan-secrets`
- **Do NOT mark as required check without always-run gate:** `Continuous music validation` (skips conditionally on non-music PRs and runs on schedule).

## 12. OA-0043 Prerequisites & Independent Reviewer Proposal
- **Prerequisites before Audit Start:**
  1. Owner merges PR #341 (`ADR-006` Option A) and I3 Glide Adoption PR into `main`.
  2. Post-merge `main` CI passes 100% on all platforms.
  3. Owner confirms Feature-Freeze on that exact frozen `main` SHA (`OWNER-07`).
- **Independence Rule (Non-Self-Review):** Antigravity (which implemented the stabilization, ADR-006, and Glide `0.24.1`/`0.12.0` adoption PRs) MUST NOT act as an independent auditor of its own changes.
- **Proposed Two Independent Initial Reviewers:**
  1. **Initial Reviewer 1:** Clean **OpenAI Codex** session (or independent external engineer) initialized strictly from the frozen `main` SHA, without prior Antigravity session context.
  2. **Initial Reviewer 2:** Clean **Anthropic Claude** session (or second independent external engineer) initialized strictly from the same frozen `main` SHA, without access to Reviewer 1's report.
- **Protocol:** Both produce sealed, timestamped, SHA-256-hashed first-pass reports against [`00_AUDIT_CHARTER.md`](../pre-release/00_AUDIT_CHARTER.md) and [`02_AUDIT_SCOPE.md`](../pre-release/02_AUDIT_SCOPE.md) before cross-reading or consolidation.
