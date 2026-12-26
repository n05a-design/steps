# Isolated Glide `0.24.1` / `0.12.0` Framework Qualification (2026-12-27)

**Scope:** Isolated pre-adoption qualification of Glide `main` [`5ff854e6dc72b87eccc541e2d1612a6e7126bc0a`](https://github.com/n05a-design/glide-to-do/commit/5ff854e6dc72b87eccc541e2d1612a6e7126bc0a) (Checkpoint `9ee8482e9dc6c52c`, Shell `0.24.1`, Bento `0.12.0`, Glide System `1.141.39`, Glide App `1.4.2`, 75 files; `glide_shell`/`glide_bento` bytes identical to `00980f87`).  
**Productive Pin Status:** **UNCHANGED** at Shell `0.23.2` / Bento `0.11.0` (`c4f322ae26da1d21b410c47d52525995ed097c2180b85c2d8c5e2cf5adadb4dd`). No productive adoption was performed; owner authorization is required before updating `GLIDE_INTEGRATION_MANIFEST.json` and `manifests/glide/CHECKPOINT.json`.

---

## 1. Upstream Findings Verification (A2)

| Finding | Pinned (`0.23.2` / `0.11.0`) on Windows 11 / Tk 9.0.4 | Isolated Staging (`0.24.1` / `0.12.0`) on Windows 11 / Tk 9.0.4 |
| --- | --- | --- |
| **Finding F** (Settings action row at `480 px`) | **Reproduced (`DE`):** `close_button` `(0,0, w=93)` and `defaults_button` `(0,0, w=196, reqw=197)` overlap (`overlap: true`, `ok: false`). `EN` fits on 1 row. | **Fixed (`DE` & `EN`):** `DE` wraps cleanly onto 2 rows without overlap (`close_button` `(0,0,93x34)`, `defaults_button` `(203,0,197x34)`, `discard_button` `(204,42,94x34)`, `save_button` `(306,42,94x34)`; `960 px` and `480 px` re-resize all `ok: true`). |
| **Finding E** (`LicenseView` wrap at `480 px`) | **Reproduced (`DE` & `EN`):** 4 fixed `wraplength=520` labels found, 3 clipped (`reqw` up to `468 px` vs `162 px` width). | **Fixed (`DE` & `EN`):** 0 fixed `wraplength=520` labels, 0 clipped labels (`test_glide_licence_view_text_is_clipped_at_the_compact_minimum` fails at its `known_defect` precondition, proving the fix). |
| **Unlisted workspaces** | `Workspace` has no `listed` parameter (`workspace_has_listed: false`); STEPS uses `_SettingsUnlistedRegistry`. | `Workspace` supports `listed=False` (`workspace_has_listed: true`). |
| **Choice labels (>4 options)** | Built-in control required STEPS `labeled_choice` renderer. | `glide_bento/settings_view.py` now renders `choice_labels` natively via `tk.Menubutton` + `tk.Menu`. |

---

## 2. 10-Point Adoption Rehearsal (A3)

Executed on an isolated staging copy outside the STEPS repository using Glide's `framework_checkpoint.py` and `shell_uebernehmen.py`:

1. **Provenance:** Checkpoint `9ee8482e9dc6c52c` built directly from `5ff854e6dc72b87eccc541e2d1612a6e7126bc0a` with `source_has_local_changes: false`.
2. **Checkpoint & Manifest Integrity:** `framework_checkpoint.py --pruefen` passed (`Format 2`, `posix-path-codepoint`, `75 Dateien`).
3. **File Hashes:** All 50 `glide_shell` and 21 `glide_bento` files matched manifests (`shell_uebernehmen.py --pruefen --mit-bento` exited `0`).
4. **Public Interfaces & Host Scan:** Recursive host scan over `app`, `src`, `design` passed with zero missing public APIs.
5. **Shell/Bento Compatibility:** Shell `0.24.1` (`compatible_since: 0.6.2`) satisfies Bento `0.12.0` (`shell_min_version: 0.24.0`).
6. **Productive Integration Sites:** All sites in `GLIDE_INTEGRATION_MANIFEST.json` (`StepsMainWindow`, `WorkspaceHost`, `SettingsView`, `LicenseView`, `Bento*`) operated cleanly.
7. **Staging Tests:** `glide_shell.selftest` (`0.24.1`: `16/16` PASS), `glide_bento.selftest` (`0.12.0`: `16/16` PASS), and `tests.test_settings_workspace` (`16/16` PASS) passed. Of the 40 tests in the 4 settings/integration modules, 36 passed; the 4 failures were solely hardcoded `"0.23.2"` assertions (2), the expected Finding E precondition disappearance (1), and an omitted launcher file `STEPS.pyw` in the minimal staging copy (1).
8. **Clean Backup & Rollback:** `shell_uebernehmen.py --mit-bento --sicherung` (`rc=0`) followed by `--zurueck` (`rc=0`) restored all 73 baseline `0.23.2`/`0.11.0` files byte-for-byte.
9. **Partial-Copy Failure Injection:** Injecting `OSError` on the 2nd `glide_bento` write left `glide_shell` at `0.24.1` and `glide_bento/__init__.py` partially written (`shell_uebernehmen.py` did not auto-rollback on exception; explicit `--zurueck` from the created backup is required to restore the baseline).
10. **Project & MIDI Invariance:** Exported MIDI bytes for `["Dm7", "G7", "Cmaj7", "C13"]` were byte-for-byte identical (`SHA-256: 35c6c1c61fd7f4567c38aaa91a0eae4ddff89ada94aa11c2515a4fc3a459e4b0`, `270` bytes) between pinned `0.23.2`/`0.11.0` and staging `0.24.1`/`0.12.0`.

---

## 3. Skill Comparison Note

Compared `.agents/skills/{design-richtlinien,glide-shell,glide-bento,glide-aufbau}/SKILL.md` in STEPS against Glide `5ff854e6`: STEPS's skills are thin host-bound wrappers pointing to the pinned STEPS manifests and contracts. They remain unchanged until an authorized checkpoint adoption is approved.
