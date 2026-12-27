# Feature-Freeze Dossier – STEPS Pre-Release Deep Audit (OA-0043)

**Date:** 2026-12-27  
**Status:** `OWNER_DECISION_REQUIRED` (Technical qualification of `main` `0dd763d9` complete; Feature-Freeze, TAC, and RC NOT yet declared; OA-0043 execution `NOT_RUN`)  
**Basis:** [Audit Charter](../pre-release/00_AUDIT_CHARTER.md), [Audit Scope](../pre-release/02_AUDIT_SCOPE.md), [Continuous Maintenance](../../governance/CONTINUOUS_MAINTENANCE.md)

---

## 1. Non-Circular Candidate Reference & State Distinction
- **Integrated `main`:** `0dd763d97123469c81aa56a3c23134cac6ec9aff` (tree `0dd2ad96903834603426452fe4dc88428d0ef9a2`, after PR [#340](https://github.com/n05a-design/steps/pull/340) → `34a56ad8`, PR [#342](https://github.com/n05a-design/steps/pull/342) → `f7149490`, PR [#341](https://github.com/n05a-design/steps/pull/341) → `0dd763d9`). Post-merge CI [`52116427716`](https://github.com/n05a-design/steps/actions/runs/52116427716): `16/17 PASS`, 1 expected conditional skip (`Continuous music validation`), all 3 `macos-latest` jobs green.
- **Pending Consolidation PR ([#343](https://github.com/n05a-design/steps/pull/343), `docs/k-main-qualification-freeze-dossier`):** Updates documentation & this dossier on top of `0dd763d9` (zero production code changes; cross-platform CI runs on the new PR #343 head). Because a commit cannot non-circularly embed its own post-commit SHA, the final frozen SHA is recorded externally in `FREEZE_MANIFEST.json` (in the OneDrive handover) once the Owner merges PR #343 (`OWNER-13` exact-revision approval) and confirms the freeze.
- **Upstream Companion PR (Glide):** [`glide-to-do#322`](https://github.com/n05a-design/glide-to-do/pull/322) (`fix/shell-uebernehmen-atomic-rollback`, head `9c968ccbd4d5987e81a9f762c8c038add6b779af` (`9c968ccb`), `V1.141.43`, L1/L2 fixed, local Windows tests green `68/68` with 1 POSIX skip + `34/34` `test_standpruefung.py`, CI & fresh `@codex review` pending, not merged per `OWNER-14`; affects `shell_uebernehmen.py` tooling only, no runtime dependency in STEPS).
- **Stage Distinction:** Integrated `main` (`0dd763d9`) != Confirmed Freeze != Audit Candidate != Technical Acceptance Candidate (`TAC`) != Release Candidate (`RC`).

## 2. Six-Way Governance Disposition (PR #341 & PR #342)
- **Merge Order:** PR #342 (`feat/glide-0241-0120-adoption`, head `652bf17af7bc971b986b7b2c160ea3290b4bfc5c`, tree `f2e2963f9e44a0b9ec594a8fe17646783e8ae995`) merged first into `main` at `f714949069ed7d39d2fe4fb0b0d8158c62198b1f` (2026-12-27T13:34:16Z; PR CI runs `52039295411` & `52039295440` completed successfully). PR #341 (`docs/adr-006-option-a-schema-version`, updated head `45e30df79893bed9c1f6362ac0a3b499b5a79dc1`) merged second into `main` at `0dd763d97123469c81aa56a3c23134cac6ec9aff` (2026-12-27T13:34:57Z).
- **Six-Way Separation (L5):**
  1. **Prior Merge Authorization:** `OWNER-02` authorized creating PR #341 only (explicitly not its merge); `OWNER-03` required submitting the final checkpoint hash and PR #342 head for merge authorization prior to merging.
  2. **Pre-Merge Technical Reviews:** None formally recorded on GitHub (`reviews: []`, `comments: []`) for PR #341 or PR #342.
  3. **Pre-Merge Required Human Architecture/Governance Reviews:** Missing prior to merge (open governance deviation; NOT silently cured by OA-0043 or later product acceptance).
  4. **Post-Merge Technical Verification:** `PASS` on `0dd763d9` (`52116427716` CI green + local 1,344-test suite / Glide selftests / release gate checks).
  5. **Post-Merge Owner Disposition:** `OWNER_DECISION_REQUIRED` — submitted to Owner for explicit governance disposition of the missing pre-merge reviews (no retroactive certification, no automatic revert of technically sound changes).
  6. **Independent Product Acceptance:** `OPEN` under `E3` and `OA-0043`.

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

All native builds carry verified inner receipts (`STEPS-Dev-{linux,macos,windows}-receipt.json`) and remain unsigned/unnotarized development artifacts, NOT public releases or human platform acceptances. **Provenance Boundary (L6):** Run `52039295440` built CI merge commit `8ec494d84a1133053b81609d9df03964eea6e0bd` (identical tree `f2e2963f9e44a0b9ec594a8fe17646783e8ae995` to `652bf17a`/`f7149490`). Subsequent ADR-006 doc merge `0dd763d9` produced tree `0dd2ad96903834603426452fe4dc88428d0ef9a2`, and PR #343 produces a doc-only tree on top of `0dd763d9`. Therefore, `52039295440` is preserved as historical build evidence; the final frozen `main` SHA after PR #343 merge requires fresh post-merge CI wheel + native bundle receipts (or explicit build-input-identity proof across all packaging inputs).

## 6. Operationalized Pflichtfallmatrix (A01–A20 & U01–U15)
Per [02_AUDIT_SCOPE.md](../pre-release/02_AUDIT_SCOPE.md), every applicable domain (`A01`–`A20`) and E2E case (`U01`–`U15`) is pre-operationalized below. All supported productive features (including all MIDI export variants, Guided-Harmony workflows, chord recognition, library/learning functions, and productive knowledge contents) are explicitly covered without silent exclusions; independent reviewers form their own hypotheses prior to inspecting external results.

### 6.1 Audit Domains A01–A20

| ID | Req Ref | Object Under Test | Fixture & Hash / Source | Platform / Arch | Profile / Locale × Notation / Window | Steps & Expected Behavior | Metrics / Thresholds | Skip Rules | Evidence Path |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `A01` | Charter §4, OA-0043 | Frozen checkout, `VERSION`, `pyproject.toml` | Frozen `main` SHA (`FREEZE_MANIFEST.json`) | Win11 / Ubuntu 24.04 / macOS arm64 | N/A | Clean `git clone`, verify `0.10.0-dev` / `0.10.0.dev0` | Exit `0`, clean tree | None | `FREEZE_MANIFEST.json` |
| `A02` | `GLIDE_INTEGRATION_MANIFEST.json` | `check_glide_integration.py`, selftests | `9ee8482e` (50 Shell + 21 Bento files) | Win11 / Ubuntu / macOS | Separate processes (`python -B`) | Verify manifest hashes, `glide_shell.selftest` (16/16), `glide_bento.selftest` (16/16) | 0 drift, 100% pass | None | `logs/glide_integration.log` |
| `A03` | `CONTINUOUS_MAINTENANCE.md` | Doc/link/release/register/secret checks | `docs/`, `decisions/`, `schemas/` | Win11 / Ubuntu | N/A | Run `check_documentation_consistency.py --check`, `check_markdown_links.py --check`, `validate_register.py`, `check_release_consistency.py --check`, `scan-secrets` | 0 broken links, 0 secrets | None | `logs/doc_governance.log` |
| `A04` | `MUSICAL_RELEASE_ACCEPTANCE.md` | `src/steps/theory/` core harmony, H/B vs B/Bb, enharmonics | `tests/test_theory_*.py`, `music_audit_oracles.py` | Win11 / Ubuntu / macOS | `INT` & `DE` notation | Run unit tests + oracle checks; verify `7alt` stays gated | 0 fail, 0 `7alt` leak | None | `logs/theory_core.log` |
| `A05` | `ADR-015`, `ADR-016` | Chord recognition, voicings (`DROP2` 13th, `add2`/`add9`), style context | `tests/test_voicing_*.py`, `tests/test_chord_recognition*.py` | Win11 / Ubuntu | `INT` & `DE` notation | Compare voicings/recognition outputs; verify unreduced intervals & ambiguity preservation | 0 fail | None | `logs/voicing_recognition.log` |
| `A06` | `ADR-013`, `ADR-017` | Deterministic SMF Type 1 MIDI export (all variants: default/full-chord, 4-voice/voicing_only, optional export modes) | 4 canonical projects + 10 golden SMFs (`tests/test_midi_*.py`) | Win11 / Ubuntu / macOS | Tempo maps, 480 PPQ, slash bass | Export all variants, parse with independent `SMFParser`, verify byte-determinism & Note-off order | Identical SHA-256 across runs | None | `logs/midi_export.log` |
| `A07` | `MUSICAL_RELEASE_ACCEPTANCE.md`, MVVE | Mutation & randomized music verification | `check_music_audit_mutations.py`, `music_audit_references.py` | Ubuntu / Win11 | N/A | Run mutation & reference checks | 0 surviving critical mutants | None | `logs/mvve_mutations.log` |
| `A08` | `OA-0037`, `E4` | Knowledge coverage, benchmark, productive knowledge contents, library/learning functions | `knowledge/`, `tests/test_knowledge_*.py`, `tests/test_learning_*.py` | Win11 / Ubuntu | `de` & `en` | Run `audit_knowledge_coverage.py --check`, `run_knowledge_benchmark.py`, `verify_musical_release.py --report-only` | 0 fail (92 PASS, 27 `PENDING` expected), 0 unreviewed promotion | None | `logs/knowledge_release_gate.log` |
| `A09` | `ADR-006` + `OWNER-02` | `.stepsproj` v`"1.0.0"` atomic save/open, migrations, recovery | `tests/test_storage_recovery_io.py`, `tests/test_project_failure_states.py` | Win11 / Ubuntu | Fresh & `0.x`→`"1.0.0"` migrated profiles; clean & dirty | Test corrupt JSON, future semver (`UnsupportedSchemaVersionError`), invalid chord, backup recovery | 0 fail, dirty state preserved | POSIX `fcntl`/`chmod 0o555` skipped on Win32 only | `logs/storage_recovery.log` |
| `A10` | `GLIDE_DEVELOPMENT_CONTRACT.md` | Desktop startup, single `Tk()` root, `WorkspaceRegistry` (`_SettingsUnlistedRegistry`) | `tests/test_desktop_*.py`, `tests/test_settings_workspace.py` | Win11 / Ubuntu Xvfb / macOS | `480x700`, `860x700`, `1100x760`; `de` & `en` | Launch app, switch workspaces/themes/locales, verify focus restore & history | 0 fail, focus preserved | Headless display requires Xvfb on Linux | `logs/desktop_shell.log` |
| `A11` | Findings E & F | `SettingsView` actions, `labeled_choice`, `LicenseView` wrap | `tests/test_settings_framework_defects.py` | Win11 / Ubuntu Xvfb / macOS | `480x700` ↔ `960x700` resize; `de` & `en` | Inspect button wrap/visibility, label wrap, zero clipping/overlap | 0 clipped/overlapped widgets | Same as `A10` | `logs/settings_defects.log` |
| `A12` | `OWNER-05`, `ADR-018` | Permanent `KeyboardDock`, Piano Roll, held-key release on focus loss | `tests/test_keyboard_*.py`, `tests/test_piano_roll*.py` | Win11 / Ubuntu Xvfb / macOS | `480x700`, `860x700`, `1100x760` | Verify permanent bottom dock, shared musical session, preview isolation, focus-out release | 0 fail, no second root/session | Same as `A10` | `logs/instrument_dock.log` |
| `A13` | `TC-00`, E10-E.2 | Guided-Harmony workflows, harmonic map, next-chord explorer, library/learning UI | `tests/test_guided_harmony*.py`, `tests/test_library_*.py` | Win11 / Ubuntu Xvfb | `de`/`en` × `INT`/`DE` | Preview vs explicit apply, undo/redo, catalog/example integration; `TC-01` remains gated | 0 fail, preview non-mutating | Same as `A10` | `logs/guided_harmony.log` |
| `A14` | `AGENTS.md` §11, Owner 15.12. | Localization (`de`/`en`), `INT`/`DE` notation separation, no `...`/`…` action suffixes | `check_ui_text_inventory.py`, `check_cli_text_inventory.py` | Win11 / Ubuntu | `de` & `en` | Scan all static UI/CLI action labels & i18n keys | 0 untranslated keys, 0 forbidden suffixes | None | `logs/localization_inventory.log` |
| `A15` | `design-richtlinien` | Themes, contrast, keyboard-only navigation, modals, nested scroll, DPI scaling | `tests/test_theme_*.py`, manual Win11 DPI/macOS check | Win11 (100%/150% DPI) / macOS / Ubuntu | Light/Dark/Glass themes; `480x700`–`1100x760` | Navigate via Tab/Shift-Tab/Arrows/Esc, verify modal focus & scroll bounds | Visible focus ring, no trapped focus | Native macOS/DPI checks recorded as platform-specific | `logs/ux_a11y.log` |
| `A16` | Work package B3 / H5 | Desktop startup, workspace switch, settings rebuild, resize latency | Pinned A/B benchmark script (identical HW/OS/Tk) | Win11 (Py 3.14.7, Tk 9.0.4) | `1100x760` ↔ `480x700` | Measure cold/warm medians & spread over repeated runs | No unexplained regression vs `0.24.1`/`0.12.0` baseline | Linux/Xvfb reported separately | `logs/perf_benchmark.log` |
| `A17` | `AGENTS.md` §4 | Domain boundary (`src/steps/` free of `tkinter`/`glide_*`) | AST / import boundary tests | Win11 / Ubuntu | N/A | Static AST scan of `src/steps/` | 0 UI/Tk imports in `src/steps/` | None | `logs/architecture_boundary.log` |
| `A18` | `OA-0043` | Cross-platform full unit & smoke suite (`1,344`+ tests) | `python -B -m unittest discover -s tests -p "test_*.py"` | Win11 / Ubuntu / macOS (Py 3.11–3.14) | Clean isolated venv + CI | Full discovery run | 0 FAIL, 0 ERROR | Platform-bound skips <= 5 documented | `logs/full_unittest.log` |
| `A19` | `K4` / Packaging | Wheel build, isolated `pip install`, headless smoke, Windows AutoCRLF | `pyproject.toml`, `scripts/build_wheel*` | Win11 / Ubuntu / macOS | Clean venv | Build wheel, install into fresh venv, launch headless smoke | `RC=0`, valid hashes | None | `logs/wheel_packaging.log` |
| `A20` | `K4` / Native Bundles | PyInstaller dev bundles & receipts (Linux/macOS/Windows) | CI workflow artifacts + inner `*-receipt.json` | Ubuntu 24.04 / macOS arm64 / Win2022 | Unsigned / ad-hoc signed dev builds | Verify inner SHA-256, outer GitHub digest, smoke run | 0 smoke fail (dev artifacts only) | Local packaging skips refer to exact-SHA CI | `logs/native_bundles.log` |

### 6.2 End-to-End Cases U01–U15

| Case | Workflow Step | Precondition / Profile / Locale | Steps & Expected Behavior | Verification / Evidence |
| --- | --- | --- | --- | --- |
| `U01` | Create new project | Clean/dirty prompt, `de`/`en` | New project resets session cleanly; dirty prompt cancels/saves/discards safely | `test_desktop_workflow.py` |
| `U02` | Enter, edit, remove chords | `INT` & `DE` (`H`/`B` vs `B`/`Bb`), `480x700` & `1100x760` | Chords added/edited/removed; `add2`/`add9`, `DROP2` 13th, slash bass preserved | `test_desktop_workflow.py`, `test_chord_recognition*.py` |
| `U03` | Key & allowed modes | Major/minor & modal contexts | Key/mode change updates harmonic context without corrupting existing events | `test_theory_*.py` |
| `U04` | Transpose progression | Enharmonic edge cases (`F#`/`Gb`, `B`/`H`) | Chromatic/diatonic transposition preserves interval spelling rules | `test_theory_*.py` |
| `U05` | Harmonic relations & next-chord explorer | Guided-Harmony & map | Candidate next chords & functions displayed with ambiguity preserved | `test_guided_harmony*.py` |
| `U06` | Voicing & voice-leading comparison | `DROP2`, style context | Compare voicings side-by-side without mutating project | `test_voicing_*.py` |
| `U07` | Piano Roll, KeyboardDock & library/learning | Permanent dock (`OWNER-05`), library examples | Click/key input, focus-out releases held notes, learning examples load cleanly | `test_keyboard_*.py`, `test_learning_*.py` |
| `U08` | Timing & tempo-map editing | Bar:beat:tick, tempo changes | Edit start ticks, durations, tempo map; overlaps handled deterministically | `test_timing_*.py` |
| `U09` | Preview variants without mutation | Preview active | Project dirty flag & saved model unchanged during preview | `test_preview_isolation*.py` |
| `U10` | Explicitly apply variant | Undoable command | Applying variant mutates project cleanly & pushes undo entry | `test_desktop_workflow.py` |
| `U11` | Undo & Redo | Multi-step edit history + settings rebuild | Undo/Redo restores exact chord/timing/selection state across rebuilds | `test_settings_workspace.py`, `test_desktop_workflow.py` |
| `U12` | Save & reopen `.stepsproj` | Schema `"1.0.0"`, fresh & migrated | Atomic write, reopen restores identical project identity & musical state | `test_storage_recovery_io.py` |
| `U13` | Corrupt files, backups & external DAW leg | Corrupt JSON, future semver, invalid chord | Rejects invalid data without mutating open project; DAW import tracked manually in `MIDI_DAW_MANUAL_PROTOCOL.md` | `test_project_failure_states.py` + `E3` manual DAW |
| `U14` | Export MIDI (all supported variants) | Default, 4-voice/voicing_only, optional modes | Deterministic SMF Type 1, 480 PPQ, valid Note-off ordering, slash bass | `test_midi_*.py` (4-project invariance) |
| `U15` | Independent MIDI analysis | Exported `.mid` files | Independent `SMFParser` & oracle inspection verify tick/pitch/tempo fidelity | `test_midi_golden*.py`, `music_audit_oracles.py` |

## 7. Five-Way Music & Knowledge Gate Separation
1. **Knowledge Coverage Inventory (`audit_knowledge_coverage.py --check`):** `PASS` (structural provenance/coverage check on `0dd763d9`).
2. **Knowledge Benchmark (`run_knowledge_benchmark.py`):** `92 PASS`, `0 FAIL`, `27 PENDING` (15 manual evidence checks + 12 coach assessments) on `0dd763d9`.
3. **Musical Release Gate (`verify_musical_release.py --report-only`):** `theory-core` & `midi-export` `READY`; 10 domains `BLOCKED` pending independent review (`desktop-voicing`, `keyboard`, `recognition`, `keyboard-practice`, `musical-integration`, `recommendations`, `learning-pilot`, `knowledge-adapter`, `harmony-coach`, `research-library`).
4. **External Musical Domain Acceptance (`E3`/`E4`):** `NOT_RUN` / `BLOCKED` (canonical `--area <AREA> --template` files generated on `0dd763d9`).
5. **Content Publication Approval (`E4`):** Zero unreviewed claims promoted.

## 8. Roadmap E1–E6 & OA-0043 Alignment
- `E1` (Repository Truth): `PARTIAL` (PR #341/#342 merged; PR #343 synchronizes `0dd763d9`).
- `E2` (Development Candidate): `OWNER-12` decided — historical `0.2.0` target retired; `0.10.0-dev` (`0.10.0.dev0`) is the active internal development candidate (no automatic release, no downgrade to `0.2.0`, no premature jump to `1.0`; product acceptance remains open).
- `E3`–`E6`: `OPEN` / `BLOCKED` on independent DAW, VoiceOver/NVDA, EN/DE, musical, owner, and packaging gates. `OA-0043` is an additional technical pre-acceptance gate and does not replace `E1`–`E6`.

## 9. OA-0042 Concrete GitHub Branch Protection Recommendation
- **Observed state (2026-12-27):** Ruleset `26983173` (`basic`, `bypass_actors: []`) enforces only `copilot_code_review`; `branches/main/protection` returns `404 Branch not protected`.
- **Recommended checks (no admin changes executed):** `Unit Tests (Python 3.11)`–`(3.14)`, `Desktop UI smoke (Ubuntu/Xvfb)`, `Desktop UI smoke (windows-latest)`, `Desktop UI smoke (macos-latest)`, `Python wheel artifact (ubuntu-latest)`/`(windows-latest)`/`(macos-latest)`, `Windows AutoCRLF shell and wheel integrity`, `Knowledge coverage inventory`, `Pilot publication gate`, `structure`, `validate`, `scan-secrets` (do NOT require conditional `Continuous music validation`).

## 10. OA-0043 Independent Reviewer Eligibility & Conflict-of-Interest Matrix
- **Non-Self-Review Rule:** No agent or reviewer may perform an independent first-pass audit of code they authored.
  - **Antigravity:** Disqualified as independent reviewer (implemented stabilization tests, `ADR-006` Option A docs, Glide `0.24.1`/`0.12.0` adoption, and K5/K7 consolidation).
  - **Codex / Claude:** Disqualified from auditing features/PRs they implemented; eligible only for strictly uninvolved scopes or replaced by independent external technical reviewers.
- **Required Audit Protocol:** Identical frozen SHA, clean isolated checkouts, independent hypotheses/expectations, sealed timestamped SHA-256-hashed first-pass reports before cross-reading, downstream evidence reconciliation preserving dissent, and independent retest of any fix. Local LM Studio checks are strictly supplementary after first-pass reports are sealed.
