# STEPS Open Work Register

**Authority:** This is the single active, versioned register for STEPS tasks and owner decisions.
**Effective date:** 2026-11-21.
**Source baseline:** GitHub `main` at `3a5db64b6131806c432b7b38dca60680c5a57d9b` (previous baseline `e2faf276adf6d65caf81fe28f38521a176e0c283`).
**Operating model:** One repository backlog, following Glide's single-plan model. GitHub issues provide linked discussion/evidence; this register is the active status authority.

## Migration boundary

The former external register was not configured or available during the audit. The dated [`OFFENE_ARBEITSAUFFORDERUNGEN_SNAPSHOT.md`](OFFENE_ARBEITSAUFFORDERUNGEN_SNAPSHOT.md) preserves 33 legacy IDs, but it does not establish their current status. Its three `DONE_VERIFIED` entries also lack the evidence fields required by the current validator. Do not silently import those statuses or infer completion; reconcile them under OA-0034.

New active IDs continue after the legacy range. Dated plans and audit reports remain historical evidence, not parallel active task lists.

## Active tasks

### OA-0034: Reconcile legacy task IDs with current evidence
- **Kategorie:** Register migration · **Status:** `BLOCKED` · **Ursprung:** EXPLICIT
- **Beschreibung:** Reconcile legacy OA-0001–OA-0033 from the dated snapshot against current code, GitHub issues, and human decisions. The prior external register was unavailable, so its possible updates cannot be recovered from this audit.
- **Quellen:** [Historical register snapshot](OFFENE_ARBEITSAUFFORDERUNGEN_SNAPSHOT.md); [open STEPS issues](https://github.com/n05a-design/steps/issues)
- **Blocker:** No source copy of the former external register; legacy statuses are stale and three historical `DONE_VERIFIED` entries lack required evidence.
- **Abnahmekriterien:** Every legacy ID is either mapped to a current register item/issue, verified with commit-level evidence, or explicitly retained as historical/superseded. Do not duplicate issue work or infer completion.

### OA-0035: Establish the versioned repository register as canonical
- **Kategorie:** Governance / Dokumentation · **Status:** `DONE_VERIFIED` · **Ursprung:** EXPLICIT
- **Beschreibung:** Implement the owner-directed Glide-style authority model: a single versioned STEPS task register in this repository, with the old external path contract removed from active tooling.
- **Quellen:** User decision on 2026-11-19; [register protocol](../../.agents/skills/steps-knowledge-curation/references/work_instructions_protocol.md)
- **Commit:** `5c3e829d53e8f2cfc609eddd0d3c597c862a9698`
- **Prüfung:** `python3 -B -m unittest discover -s .agents/skills/steps-knowledge-curation/tests/ -q` — 40 tests passed; `python3 .agents/skills/steps-knowledge-curation/scripts/validate_register.py` — 7 tasks, 0 errors.
- **Abnahmebeleg:** PR [#209](https://github.com/n05a-design/steps/pull/209) merged; `test_default_register_is_repository_canonical_and_ignores_legacy_env` passed; the dated snapshot is unchanged since the migration.
- **Abnahmekriterien:** Default helpers resolve this file independent of the working directory and ignore the legacy environment variable; skill and operations documentation identify it as the sole active authority; validation and recovery tests pass; dated snapshots remain unchanged.

### OA-0036: Complete repository truth and documentation sync
- **Kategorie:** Dokumentation / Governance · **Status:** `OPEN` · **Ursprung:** EXPLICIT
- **Beschreibung:** Finish the remaining repository-truth and documentation work without treating merged implementation or passing tests as owner acceptance.
- **Quellen:** [Issue #149](https://github.com/n05a-design/steps/issues/149); [implementation status](../IMPLEMENTATION.md); [roadmap](../roadmap/ROADMAP_AND_RESOURCE_PLAN.md)
- **Fortschritt 2026-11-21:** The roadmap, implementation status, 1.0 readiness matrix and project overview are synchronized to `3a5db64` (875 tests). A relative Markdown link check now runs in CI. GitHub epics and release labels are tracked under OA-0041.
- **Fortschritt 2026-12-07:** E11-B2/B4 und TC-00 sind mit [#303](https://github.com/n05a-design/steps/pull/303) auf [`ab0c815`](https://github.com/n05a-design/steps/commit/ab0c81523329409760222449bddf8992a09c7e2a) integriert. Die kanonischen Implementierungs- und Roadmap-Einträge führen die technische Integration und die ausstehende fachliche Abnahme getrennt. Das übrige Epic #149 bleibt offen.
- **Nächster Nachweis (13.12.2026):** E13-E ist laut GitHub über [#331](https://github.com/n05a-design/steps/pull/331) in main `df11e5a` integriert. Der Merge belegt die Integration. Die Abnahmekriterien und offenen Owner-Nachweise gelten weiter.
- **Fortschritt 2026-12-27:** Auf `main` [`0dd763d9`](https://github.com/n05a-design/steps/commit/0dd763d97123469c81aa56a3c23134cac6ec9aff) sind PR [#340](https://github.com/n05a-design/steps/pull/340) (`34a56ad8`), PR [#342](https://github.com/n05a-design/steps/pull/342) (`f7149490`, Glide `0.24.1`/`0.12.0`) und PR [#341](https://github.com/n05a-design/steps/pull/341) (`0dd763d9`, ADR-006 Option A) integriert (`52116427716` grün: `16/17 PASS`, 1 bedingter Skip); PR #341 und #342 wurden ohne formelle GitHub-PR-Reviews gemergt (6-stufig in [FEATURE_FREEZE_DOSSIER.md](../audit/2026-12-27/FEATURE_FREEZE_DOSSIER.md) eingeordnet). Gemäß `OWNER-12` ersetzt `0.10.0-dev` das historische E2-Ziel `0.2.0`. Offen zur Merge-Freigabe: [glide-to-do#322](https://github.com/n05a-design/glide-to-do/pull/322) (`f0c0b711`, R1–R4 behoben, CI & `@codex review` ausstehend) und PR [#343](https://github.com/n05a-design/steps/pull/343). Epic #149 bleibt offen.
- **Abnahmekriterien:** Current public claims and linked GitHub status agree with observed evidence; stale issue notes are either corrected or explicitly retained as history; required owner actions remain open until approved.

### OA-0037: Close knowledge-base provenance and review gaps
- **Kategorie:** Wissensbasis / Provenienz · **Status:** `OPEN` · **Ursprung:** EXPLICIT
- **Beschreibung:** Continue source, rights, graph, and domain review only with provenance-bound evidence. The benchmark rechecked on the desktop evolution branch reports 92 passed, 0 failed and 27 pending (15 manual evidence checks and 12 coach assessments).
- **Fortschritt 2026-12-04:** E10-F records a verified, link-only Hutchinson source and adds `CLAIM-067`–`CLAIM-069` as `REVIEW_REQUIRED`; candidate Dark Harmony Golden Cases remain outside the canonical master. `CLAIM-016` is unchanged. Independent music review, product/owner review, and publication approval remain outstanding.
- **Fortschritt 2026-12-05:** The E11-B8 review package adds link-only sources `SRC-0053`–`SRC-0058`, `CLAIM-070`–`CLAIM-075` as `REVIEW_REQUIRED`, 14 Golden Case candidates outside the master, and six findings for the music reviewer. `CLAIM-016` and `CLAIM-067`–`CLAIM-069` remain locked.
- **Quellen:** [Issue #150](https://github.com/n05a-design/steps/issues/150); [open research gaps](../../research/gaps/OPEN_GAPS.md)
- **Nächster Nachweis (13.12.2026):** Die zuständigen Fachprüfer verwenden je offenem Bereich die [kanonische Review-Vorlage](../governance/MUSICAL_RELEASE_ACCEPTANCE.md#record-independent-musical-evidence) am stabilisierten Kandidaten. Review und Quellenlocator gehören in revisionsgebundene Evidenz. Ausstehende Inhalte und Fachurteile bleiben offen.
- **Fortschritt 2026-12-27:** Auf `main` `0dd763d9` getrennt verifiziert: (1) `audit_knowledge_coverage.py --check` (`PASS`, Coverage-Inventar), (2) `run_knowledge_benchmark.py` (`92 PASS`, `0 FAIL`, `27 PENDING` — 15 manuelle Evidenzprüfungen, 12 Coach-Assessments) und (3) `verify_musical_release.py --report-only` (`theory-core` und `midi-export` `READY`, 10 Bereiche `BLOCKED` wegen ausstehender unabhängiger Fachprüfung bzw. freigegebener Inhalte). Keine unüberprüften Inhalte freigegeben.
- **Abnahmekriterien:** Each published claim has an allowed source, locator, scope, and recorded review state; pending cases are not promoted to pass without evidence and required human review.

### OA-0038: Complete desktop MVP acceptance
- **Kategorie:** Produkt / Desktop · **Status:** `OPEN` · **Ursprung:** EXPLICIT
- **Beschreibung:** Continue the desktop workflow toward owner-approved MVP acceptance. The [native widget workflow](../../tests/native_ui/README.md) now covers the library, recommendations, style preview/application, MIDI options and save/reopen. The local macOS development bundle has a reproducible build recipe. Reproducible DAW fixtures and a manual import protocol exist (PR #240), and the local macOS bundle build is logged (PR #262). The 875-test pass at `main` `3a5db64` and ADR-017 export checks do not replace independent DAW, native accessibility, platform, installer, or user acceptance.
- **Quellen:** [Issue #151](https://github.com/n05a-design/steps/issues/151); [1.0 readiness contract](../product/V1.0.0_PRODUCT_CONTRACT.md); [handover audit](../handover/MASTER_UEBERGABE_2026-11-19.md)
- **Fortschritt 2026-12-10:** Die [integrierte E11-Basis und der Folgeumfang E10-E.2](../IMPLEMENTATION.md#e11-abschluss-und-tc-00) führen technische CI, vorhandene Abnahmepakete und offene persönliche sowie unabhängige Prüfungen getrennt. OA-0036, OA-0037 und OA-0039 bleiben für ihre jeweiligen Abnahmen offen.
- **Nächster Nachweis (13.12.2026):** G8 und G11 aus der [Guided-Checkliste](../audit/2026-12-10/E11_GUIDED_OWNER_ACCEPTANCE_CHECKLIST.md) ausführen. Source-SHA, Paket-SHA-256, Plattform, Skalierung, Sprache, Theme und Beobachtung protokollieren. Die bestehenden [DAW-Fixtures](../quality/MIDI_DAW_MANUAL_PROTOCOL.md) in zwei unabhängigen Anwendungen prüfen. Persönlicher und externer Status bleiben offen.
- **Fortschritt 2026-12-27:** Native Windows-11-/Tk-9.0.4-Desktop-, Instrument-Dock- und Performance-Messungen sowie der 15-stufige musikalische E2E- und Wheel-Nachweis liegen vor ([Qualifikationsbericht](../audit/2026-12-27/STABILIZATION_AND_QUALIFICATION_REPORT.md)). Persönliche Owner-Abnahme, Accessibility und externe DAW-Abnahmen bleiben offen.
- **Fortschritt 2027-01-01:** Songabschnitte mit freier Position, Speichern, Undo/Redo und Markern im Desktop-Export (Format 0 und 1) sind umgesetzt. Die acht DAW-Fixtures sind in LMMS 1.2.2 und Ardour 8.4 unter Linux importiert ([Protokoll](../quality/MIDI_DAW_MANUAL_PROTOCOL.md#result-recording)). Ardour zeigt Marker nur aus Format 0. Die Importe hat Claude ausgeführt; die Gegenprobe des Inhabers in seiner DAW und die persönliche Abnahme bleiben offen.
- **Abnahmekriterien:** Required human and platform checks are recorded for the approved scope; DAW imports are verified independently; owner decisions and release boundaries remain explicit.

### OA-0039: Complete independent localization acceptance
- **Kategorie:** Lokalisierung / Accessibility · **Status:** `OPEN` · **Ursprung:** EXPLICIT
- **Beschreibung:** Complete independent English/German translation and native accessibility/platform review. The recommendation presentation is covered in all four UI-language and notation combinations. Independent translation and accessibility reviewers still need to assess the visible workflow.
- **Quellen:** [Issue #154](https://github.com/n05a-design/steps/issues/154); [internationalization contract](../engineering/INTERNATIONALIZATION.md)
- **Nächster Nachweis (13.12.2026):** Unabhängige Prüfer erfassen EN/DE-Fachtexte, dynamische Statuszeilen, native Dialoge, sichtbaren Tastaturfokus, Screenreader, Skalierung und Kontrast am identifizierten Paket. Projekt- und MIDI-Daten bleiben bei UI-Sprachwechsel stabil. Abweichungen mit Locale, Notation, Theme, OS und Szenario an [#154](https://github.com/n05a-design/steps/issues/154) zuordnen.
- **Fortschritt 2026-12-27:** UI-/CLI-Inventarprüfungen und die erweiterten A1-Fokus-Regressionstests auf Windows 11 / Tk 9.0.4 bestehen. Unabhängige EN/DE-Übersetzungs- und Screenreader-Abnahmen (VoiceOver/NVDA) bleiben offen.
- **Abnahmekriterien:** Translation review and supported-platform/accessibility acceptance are recorded separately from automated test status; UI language remains independent of `INT`/`DE` notation.

### OA-0040: Verify OneDrive cloud synchronization
- **Kategorie:** Projektablage / Owner action · **Status:** `OWNER_DECISION_REQUIRED` · **Ursprung:** EXPLICIT
- **Beschreibung:** Confirm through the OneDrive client or another authoritative sync indicator that the approved project workspace and pushed branch have completed cloud synchronization. A local path under OneDrive is placement evidence only.
- **Quellen:** [handover audit](../handover/MASTER_UEBERGABE_2026-11-19.md); current project worktree is under the configured OneDrive project tree.
- **Nächster Nachweis (13.12.2026):** Den E13-E-Ordner anhand des lokalen Inventars und `SHA256SUMS` auf einer unabhängig zugänglichen OneDrive-Kopie bestätigen und Sync-Konflikte dokumentieren. Lokal verifizierte Dateien belegen die Cloud-Kopie erst nach diesem Abgleich.
- **Abnahmekriterien:** Record the verified sync result and any pending/conflict state without copying or deleting files to force synchronization.

### OA-0041: Align GitHub labels and epics with the repository state
- **Kategorie:** GitHub / Governance · **Status:** `DONE_UNVERIFIED` · **Ursprung:** EXPLICIT
- **Beschreibung:** Create the label taxonomy in [`.github/labels.yml`](../../.github/labels.yml), including the categories that [`release.yml`](../../.github/release.yml) expects, apply it to issue templates and open epics, and record the current state in issues #149, #150, #151 and #154.
- **Quellen:** User request on 2026-11-21; [GitHub and CI overview](../../.github/GITHUB_UND_CI.md); [roadmap §0](../roadmap/ROADMAP_AND_RESOURCE_PLAN.md#0-aktueller-stand-und-nächste-etappen-21112026)
- **Fortschritt 2026-11-21:** All 23 taxonomy labels were created or updated with `gh label create --force`; epics #149, #150, #151 and #154 carry epic/area/state labels and a dated status comment. Independent review of the label scheme and PR #266 is pending.
- **Fortschritt 2026-12-27:** GitHub-Prüfung auf `n05a-design/steps` bestätigt 32 aktive Labels (inkl. aller Taxonomie-Labels) sowie offene Epics #149, #150, #151 und #154; unabhängiges Review von PR #266 / Schema bleibt offen (`DONE_UNVERIFIED`).
- **Abnahmekriterien:** Every label in the versioned taxonomy exists on GitHub; issue templates reference only existing labels; each open epic carries its area and epic labels and a dated status comment; no issue is closed without owner acceptance.

### OA-0042: Protect `main` with required checks and review
- **Kategorie:** GitHub / Owner action · **Status:** `OWNER_DECISION_REQUIRED` · **Ursprung:** EXPLICIT
- **Beschreibung:** On 2026-12-09 the effective rules endpoint for `main` returned active Copilot code review (ruleset 26983173). No required status checks or code-owner approvals were listed in that response. The repository contract governs agents independently of GitHub enforcement.
- **Quellen:** `gh api repos/n05a-design/steps/rules/branches/main`; [CODEOWNERS](../../.github/CODEOWNERS); [review matrix](../governance/CONTINUOUS_MAINTENANCE.md#review-and-authorization).
- **Abnahmekriterien:** The owner records the intended required checks, PR and review settings, including any code-owner requirements. An authorized administrator verifies the effective settings and evidence for the desired PR-only merge path. Check that the selected GitHub configuration supports the intended low-risk route while preserving required human gates. If it imposes a stricter rule on a PR, that rule governs the merge.
- **Empfehlung 2026-12-27:** Aktuelle Prüfung am 27.12.2026 bestätigt unverändert nur Ruleset `26983173` (`basic`, `copilot_code_review`, `bypass_actors: []`), während `branches/main/protection` HTTP 404 (`Branch not protected`) liefert. Konkreter Vorschlag für erforderliche Status-Checks (reale Job-Namen ohne bedingtes `Continuous music validation`) im [Feature-Freeze-Dossier](../audit/2026-12-27/FEATURE_FREEZE_DOSSIER.md) dokumentiert; keine administrativen Änderungen ausgeführt.

### OA-0043: Independent Pre-Release Deep Audit
- **Kategorie:** Release qualification · **Status:** `OPEN` · **Ursprung:** EXPLICIT
- **Beschreibung:** Proposed technical quality gate after E13-E and feature freeze, before human acceptance.
- **Quellen:** [Audit charter](../audit/pre-release/00_AUDIT_CHARTER.md), [scope and cases](../audit/pre-release/02_AUDIT_SCOPE.md), [E13-E merge](https://github.com/n05a-design/steps/pull/331).
- **Nächster Nachweis (13.12.2026):** Owner confirmation of the gate, release scope and feature freeze. Record the frozen SHA, test matrix and independent reviewers in run evidence. Audit execution is `NOT_RUN`.
- **Fortschritt 2026-12-27:** Technisches Audit-Readiness-Dossier, A01–A20/U01–U15-Prüfmatrix, K4-Artefaktmatrix und Unabhängigkeitsvorgaben sind im [Feature-Freeze-Dossier](../audit/2026-12-27/FEATURE_FREEZE_DOSSIER.md) auf Basis von `main` `0dd763d9` vorbereitet (`OWNER-02`–`OWNER-06` umgesetzt). Die Owner-Bestätigung für den finalen Feature-Freeze sowie die Durchführung von OA-0043 stehen aus; die Audit-Ausführung bleibt `NOT_RUN`.
- **Abnahmekriterien:** Two independent first-pass records, traceable evidence for all mandatory domains and cases, zero open P0/P1, documented P2 decisions, independent full candidate retest, and human acceptance handover with pending approvals identified.

### OA-0044: Continue the deferred MIDI import
- **Kategorie:** Produkt / MIDI · **Status:** `BLOCKED` · **Ursprung:** EXPLICIT
- **Beschreibung:** MIDI import is deferred by the owner instruction of 2027-01-01 and is not part of the current milestone. The pure-domain service, 272 lines of tests and the specification are kept in draft PR [#362](https://github.com/n05a-design/steps/pull/362), branch `feat/midi-import-service`, commit `d462b75ff04c7c8385cb903e24d97bf2442782f9`. The branch must not be deleted or merged before the scope decision.
- **Quellen:** [Draft PR #362](https://github.com/n05a-design/steps/pull/362); [specification at the pinned commit](https://github.com/n05a-design/steps/blob/d462b75ff04c7c8385cb903e24d97bf2442782f9/docs/music/MIDI_IMPORT_SPEC_AND_SCOPE_DECISION.md); [roadmap §0.2](../roadmap/ROADMAP_AND_RESOURCE_PLAN.md#02-etappen-bis-10)
- **Stand 2027-01-01:** A trial merge with `main` `bcab8f2` has no conflicts; its import tests and the song-section tests pass. The service has no UI or CLI entry point.
- **Weiterführung:** After the scope decision, merge `main` into the branch, read marker events (`FF 06`) as song sections so that an exported STEPS file keeps them, then build the import dialog with preview and confirmation described in section 3 of the specification. Musical interpretation of the recognized chords needs independent review.
- **Blocker:** Owner scope decision (after 1.0 or as an approved addition).
- **Abnahmekriterien:** The scope decision is recorded; import runs through the desktop UI as one undoable step; sections, tempo and meter survive export and re-import or the dialog names the loss; damaged files leave the project unchanged.
