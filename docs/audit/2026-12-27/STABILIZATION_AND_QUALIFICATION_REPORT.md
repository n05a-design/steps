# STEPS Product Stabilization & Release Qualification Report (2026-12-27)

**Baseline `main`:** `4637977704fbf6310f6f5475f0f40c6b286e11bd` (including PR [#338](https://github.com/n05a-design/steps/pull/338) and PR [#339](https://github.com/n05a-design/steps/pull/339))  
**Productive Framework Pin (Unchanged):** Glide Shell `0.23.2`, Glide Bento `0.11.0`, Glide System `V1.141.21`, Checkpoint `c4f322ae26da1d21b410c47d52525995ed097c2180b85c2d8c5e2cf5adadb4dd` (`effa859ac649b7bea8a0a08b3ab7e3ef8f4ba643`)  
**Local Qualification Environment:** Windows 11 (`10.0.26300-SP0`, `AMD64`), Python `3.14.7`, Tk `9.0.4`  
**Development Version:** `0.10.0-dev` / `0.10.0.dev0` (published release: `v0.1.0`)

---

## 1. Work Package Summary & Status Separation

| Work Package | Scope | Status | Notes |
| --- | --- | --- | --- |
| **A1** | PR #339 settings keyboard focus verification | `VERIFIED` | `SettingsPanel._rebuild_view()` verified without re-implementation; added `test_settings_focus_edge_cases_and_state_preservation` in [`tests/test_settings_workspace.py`](../../../tests/test_settings_workspace.py) (16/16 pass). |
| **A2 / A3** | Isolated Glide `5ff854e6` (Shell `0.24.1` / Bento `0.12.0`) qualification | `QUALIFIED_ISOLATED` | Checkpoint `9ee8482e9dc6c52c` verified; Finding E and Finding F fixed upstream; productive pin kept at `0.23.2` / `0.11.0` pending owner adoption approval. See [GLIDE_0241_0120_QUALIFICATION.md](GLIDE_0241_0120_QUALIFICATION.md). |
| **B1 / B2** | Native Windows desktop UI & Instrument Dock qualification | `VERIFIED_NATIVE_WIN` | `test_universal_instrument`, `test_desktop_project_workflow`, `test_project_failure_states` (64 pass, 1 POSIX skip), `test_desktop_app_entrypoint` (6/6 pass). Zero widget/timer leaks across 5x settings open/close (`367 -> 367` widgets, `0 -> 0` `after` jobs). |
| **B3** | Native Windows performance measurements | `MEASURED_NATIVE_WIN` | 7-repeat medians recorded via `measure_glide_desktop.py` and dedicated settings probe (distinct from Linux Xvfb). |
| **C** | 15-step musical workflow E2E + ADR-015/016 audit | `VERIFIED` | End-to-end progression, transposition, voicing, keyboard recognition, preview isolation, undo/redo, save/reopen, backup recovery, deterministic MIDI export, and `SMFParser` decode passed. |
| **Special** | ADR-006 vs `schema_version` conflict | `DOCUMENTED` | Counterprobes executed; `test_project_failure_states.py` strengthened with valid-semver cases. Owner decision required ([ADR_006_SCHEMA_VERSION_CONFLICT.md](ADR_006_SCHEMA_VERSION_CONFLICT.md)). |
| **D** | Repository QA gates & packaging | `VERIFIED` (excl. PyInstaller / `audit_knowledge_coverage`) | `check_glide_integration.py`, `glide_shell.selftest` (16/16), `glide_bento.selftest` (16/16), `verify_reference_integrity.py`, `check_music_audit_mutations.py` (21/21), `audit_randomized_music.py` (1,024/1,024), UI/CLI/release/secret/register/doc/link checks, and isolated wheel build/install passed. Windows PyInstaller portable build `NOT_RUN` locally (`PyInstaller` not installed; covered by GitHub CI). `audit_knowledge_coverage.py --check` `BLOCKED` locally (requires `knowledge/benchmark/requirements.txt`). |
| **E** | Knowledge benchmark & external acceptance prep | `PREPARED` | `run_knowledge_benchmark.py`: 92 PASS, 0 FAIL, 27 PENDING. `verify_musical_release.py --report-only`: `theory-core` & `midi-export` `READY`, 10 areas `BLOCKED` on independent human review / approved content. Revision-bound templates generated for handover; DAW, VoiceOver/NVDA, EN/DE, and specialist reviews remain `EXTERNAL_ACCEPTANCE_OPEN`. |
| **F** | Tulip-Chords TC-01 readiness | `GATED` | Remains at 15 PASS, 3 PARTIAL (`R1`, `M2`, `G5`), 1 NOT VERIFIED (`G4`), 0 FAIL. TC-01 not started. |
| **G** | OA-0043 Independent Pre-Release Deep Audit prep | `PREPARED` | Candidate baseline, version axes, A01–A20 / U01–U15 evidence, and independent reviewer protocol documented below. |

---

## 2. Native Windows Desktop, Dock & Performance (B1–B3)

### B2 Instrument Dock Measurements (Windows 11, Tk 9.0.4)

The single `KeyboardDock` instance remains mounted at full window width across `home`, `workspace`, `harmony`, `guided`, and `settings`, preserves preview isolation, and releases held notes via `release_input()`.

| Window Geometry | Mode | Dock Height | Remaining `SettingsView` Canvas Height | Remaining Canvas Width |
| --- | --- | --- | --- | --- |
| `1100x760` | Normal | `152 px` | `318 px` | `830 px` |
| `860x700` | Normal min | `140 px` | `270 px` | `590 px` |
| `480x700` | Compact min | `140 px` | `274 px` | `214 px` |

No unauthorized hiding or removal of the dock was performed. These measurements support the pending owner decision on whether `270–318 px` of settings scroll height with the dock visible is sufficient.

### B3 Performance Measurements (7 Repeats, Windows 11, Python 3.14.7, Tk 9.0.4)

1. **`scripts/measure_glide_desktop.py --repeats 7` (32 chords, synthetic progression):**
   - `workspace_start_ms`: median `874.469 ms` (`765.292–2588.114 ms`)
   - `resize_ms`: median `595.065 ms` (`381.945–1838.668 ms`)
   - `theme_switch_ms`: median `215.572 ms` (`176.373–1123.429 ms`)
   - `keyboard_open_ms`: median `205.993 ms` (`149.549–644.223 ms`)
   - `first_home_ms`: median `435.591 ms` (`311.137–935.058 ms`)
   - `home_return_ms`: median `106.222 ms` (`63.032–241.294 ms`)
2. **Settings Operations Probe (7 repeats, `1100x760`):**
   - `startup_ms`: median `662.517 ms` (`420.959–1234.267 ms`)
   - `open_settings_ms`: median `367.379 ms` (`262.670–625.929 ms`)
   - `settings_theme_switch_ms`: median `390.554 ms` (`324.829–763.426 ms`)
   - `settings_language_switch_ms`: median `369.506 ms` (`327.944–720.239 ms`)

These native Windows 11 / Tk 9.0.4 measurements are reported separately from the preliminary Linux/Xvfb timings (`69–77 ms` settings, `232–246 ms` startup) recorded in E07-A. No speculative optimization was applied.

---

## 3. Musical Core E2E & ADR-015 / ADR-016 Coverage Audit (C)

- **15-Step E2E Scenario:** Passed.Verified project creation, `Cadd9`/`Cadd2`/`C13`/`C/E` editing, key/mode switching, transposition preserving tick positions, harmonic analysis and `explore_next_chords`, `CLOSE`/`DROP2`/`ROOTLESS` voicings, `recognize_chord([60, 64, 67, 71])` -> `EXACT_MATCH` (`Cmaj7`), `480 PPQ` timing, `propose_variation` preview isolation, undo/redo with redo-clear on divergent edit, `DE` notation (`H7`, `B`, `Fis`, `Es`), save/reopen round-trip, backup recovery from corrupted JSON, deterministic SMF Type 1 MIDI export (3 tracks, identical SHA-256 `73b371a2c42f242ce80948acae21132719b11b5bcfb9509ac2f5c5d798e58a47`), and `SMFParser.parse()` verification.
- **ADR-015 Clause Check:**
  - Unreduced intervals: `C9` = `[0, 4, 7, 10, 14]`, `C7(#11)` = `[0, 4, 7, 10, 18]` (`VERIFIED`).
  - `add2` / `add9`: both resolve to `[0, 4, 7, 14]` (`VERIFIED`).
  - `DROP2` on 13-chords (`C13`): produces `[57, 60, 64, 70]` (A3–C4–E4–B♭4, retaining the 13th) (`VERIFIED`).
  - Bare German note names (`Cis`, `Es`, `As`, `Fis`, `Ges`, `Des`, `H`, `B` in `convention="DE"`): all 8 parse cleanly (`VERIFIED`). Document-wide auto-locale detection remains separate from explicit `INT`/`DE` convention selection.
- **ADR-016 Clause Check:**
  - `G7(alt)` remains rejected by `parse_chord` (`ChordConstructionError`), consistent with the ADR-016 fallback clause until a scoped `V7alt` pitch-class/selection UI contract is implemented. Full `7alt` is not exposed.

---

## 4. Packaging & Verification Summary (D)

- **Wheel Build & Isolated Venv Smoke:** `steps_music-0.10.0.dev0-py3-none-any.whl` (`822,788` bytes, SHA-256 `c9034b3342d9f8ac1b3608dd2557e8a5cf787abb5aeded56f438a98f2f51c883`) built cleanly, installed with `--no-deps` into an isolated virtual environment outside the repository, imported `src.steps` (`0.10.0.dev0`) and `parse_chord('Cmaj7')`, and executed `steps.exe --help`.
- **Windows Portable Bundle (`build_windows_dev_portable.py`):** `NOT_RUN` locally (`PyInstaller` not installed in local Python 3.14.7; verified in GitHub CI run [`52026105665`](https://github.com/n05a-design/steps/actions/runs/52026105665) across Windows x64, Ubuntu 24.04 x86_64, and macOS).
- **Isolated Test Venv (`PyYAML==6.0.5` from existing `knowledge/benchmark/requirements.txt`):** `audit_knowledge_coverage.py --check` (`EXIT=0`) and all 3 YAML-dependent test modules (`12/12 PASS`) succeeded cleanly without modifying global Python.
- **Draft PR #340 CI Analysis (`b67fd46c`):** Run [`52026105643`](https://github.com/n05a-design/steps/actions/runs/52026105643) Attempt 1 had `Desktop UI smoke (macos-latest)` cancelled (`runner_name` unassigned, infrastructure allocation); Attempt 2 passed **17/17** jobs (`Unit Tests 3.11–3.14`, `Desktop UI smoke` on Ubuntu/Windows/macOS, `Python wheel artifact` on all 3 OSes, `Continuous music validation`, `External music validation`, `Knowledge coverage inventory`, `Pilot publication gate`, `Windows AutoCRLF`).

---

## 5. OA-0043 Deep Audit Readiness & OA-0042 Branch-Protection Recommendation (G / H7 / H8)

- **Proposed Audit Candidate:** Feature-freeze candidate on branch `product_stabilization_release_qualification` (post-merge `HEAD` after Draft PR #340 review and owner freeze confirmation).
- **Version Axes:** `VERSION` = `0.10.0-dev`, `pyproject.toml` / `src.steps.__version__` = `0.10.0.dev0`, `CURRENT_SCHEMA_VERSION` = `"1.0.0"`, published release = `v0.1.0`, Glide Shell `0.23.2`, Glide Bento `0.11.0`, Glide System `V1.141.21`.
- **Reviewer Independence Rule:** Per [`00_AUDIT_CHARTER.md`](../pre-release/00_AUDIT_CHARTER.md), neither Codex nor Claude nor Antigravity may act as an independent first-pass reviewer for code/changes it authored itself. Both independent first-pass reviewers must start from the identical frozen SHA, seal their initial reports with timestamps and digests before cross-reading, and run independent retests on the final candidate SHA and artifact hashes.
- **OA-0042 Concrete Branch-Protection Recommendation (for Owner/Admin):** Require Pull Requests on `main`, require at least 1 approval (`CODEOWNERS` for high-risk paths), and require status checks: `Unit Tests (Python 3.11)`–`3.14`, `Desktop UI smoke (Ubuntu/Xvfb)`, `Desktop UI smoke (windows-latest)`, `Desktop UI smoke (macos-latest)`, `Windows AutoCRLF shell and wheel integrity`, `structure`, `validate`, and `scan-secrets`.
- **Open Technical / Governance Prerequisites Before Freeze:**
  1. Owner decision on ADR-006 (`schema_version` string `"1.0.0"` vs integer `1`).
  2. Owner decision on Glide `0.24.1` / `0.12.0` adoption (resolves Findings E & F).
  3. Owner decision on Instrument Dock visibility in `SettingsView` (`270–318 px` scroll height).
  4. Owner confirmation of OA-0043 feature freeze, OA-0042 branch rules, and OA-0040 OneDrive cloud sync.
  5. External human acceptances (`DAW` import in 2 apps, `VoiceOver`/`NVDA`, `EN`/`DE` copy review, 10 blocked musical areas, owner acceptance under `#151`/`#154`).

---

## 6. Portable 22-Point Handover Checklist Summary

1. **Requirements:** Scoped to 2026-12-27 stabilization mandate; no unauthorized feature expansion.
2. **Implementation:** Only targeted regression test additions (`tests/test_settings_workspace.py`, `tests/test_project_failure_states.py`) and 2026-12-27 audit/governance documentation updates.
3. **Architecture:** `src/steps/` remains free of Tk/Glide; `glide_shell`/`glide_bento` pin untouched.
4. **Design system:** P1–P6, B11, B15, and owner action-label rules respected; no `...`/`…` suffixes added.
5. **Tests / 6. Regressions:** Full `unittest` suite, integration checks, mutation checks, and randomized music checks executed on final committed tree.
7. **Data integrity:** Project save/load, backup recovery, and deterministic MIDI export verified; ADR-006 conflict documented without breaking existing files.
8. **Versioning:** All version axes consistent (`0.10.0-dev` / `0.10.0.dev0` / `"1.0.0"`).
9. **System register / 10. Documentation / 16. Development plan / 17. Decisions:** Canonical docs (`OFFENE_ARBEITSAUFFORDERUNGEN.md`, `IMPLEMENTATION.md`, `ROADMAP_AND_RESOURCE_PLAN.md`, `UPSTREAM_REQUESTS.md`) synchronized.
11. **User manuals:** Unchanged (no user-facing feature change).
12. **Agent skills:** Pinned STEPS skills compared against Glide `5ff854e6` without unauthorized modification.
13. **Manifests / 14. Resources / 15. Project layout:** Preserved intact; `check_glide_integration.py` and `check_documentation_consistency.py --check` pass.
18. **Changelog:** Not applicable (no release tag created; Draft PR stabilization pass).
19. **QA / 20. Handover / 21. Backup / 22. Git & delivery:** Draft PR on GitHub + `STEPS-Übergaben/2026-12-27-<sha>/` bundle, patch, logs, wheel, templates, `AGENT_HANDOVER.md`, `FILE_INVENTORY.json`, and `SHA256SUMS.txt` (`LOCAL_VERIFIED`, `CLOUD_NOT_VERIFIED`).
