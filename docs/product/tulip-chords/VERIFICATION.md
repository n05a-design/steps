# TC-PRE verification and handover

**Audit date** 6 December 2026 (Europe/Berlin). **Audit base** `8f7001439cfe225e2a2a34415aa61a0df6d61717` (STEPS `0.10.0-dev`, Python package `0.10.0.dev0`). **Delivery** Documentation on local branch `docs/tulip-chords-preproduction`. Owner review remains open.

## Verified repository baseline

- Git fetch, remote refs, GitHub's main ref and the new clean worktree resolved to the same SHA. GitHub reported one live branch, `main`, and zero open PRs at the snapshot. Stale locally tracked refs for old delivery branches remain distinct from live remote heads.
- The OneDrive `main` checkout was at `5785d4df76d103695982788652600da9e1e44ced`, 0 ahead and 36 behind after fetch. Five untracked paths, including both assessment files, were observed and preserved. The clean E11 recovery checkout was on `e11-pr294-recovery` at `d01964568b405831e87b326e80da582f509aabf3`. Its local `main` at `cc5c20e` was 33 behind. The existing E11 integration, artwork and storage worktrees were inventoried. TC-PRE used a separate worktree based directly on verified remote main.
- E10-A through D arrived via #282–#285, with E10-F and the E10-G evidence via #287 and #288–#291. The [E10 status record](../../audit/2026-12-04/E10_G_FINAL_INTEGRATION_STATUS.md) still differentiates merged code and private technical evidence from E10-E.2 partial product coverage, owner acceptance and OneDrive sync.
- E11 #294–#299 are merged. [#300](https://github.com/n05a-design/steps/pull/300) adds cumulative integration, and [#301](https://github.com/n05a-design/steps/pull/301) is the merged rights cleanup at the baseline. This supersedes the assessments' earlier PR-state assumptions. PR #300 still records recovery of B2/B4 from the original Windows checkout or bundle, remaining product completion, independent review and DAW acceptance as open. Its historical PR-event pilot-policy blockage differs from the later successful main-branch pilot workflow.
- On the exact baseline, GitHub reported success for [Python Tests & Verification](https://github.com/n05a-design/steps/actions/runs/47607605496), [repository structure](https://github.com/n05a-design/steps/actions/runs/47607605499), [pilot evidence](https://github.com/n05a-design/steps/actions/runs/47607605454) and [secret guardrail](https://github.com/n05a-design/steps/actions/runs/47607605483). The Python workflow had 16 successful jobs and the Continuous music validation job was skipped on this push. PR #300 separately records same-tree three-platform development packages at its PR baseline. This report does not transfer that package evidence to the later main SHA.
- The [canonical work register](../../operations/OFFENE_ARBEITSAUFFORDERUNGEN.md) and [product target](../V1.0.0_PRODUCT_CONTRACT.md) cover the open work. Open issue snapshots were #149, #150, #151 and #154. TC-PRE also checked the [agent contract](../../../AGENTS.md), [Glide development contract](../../../GLIDE_DEVELOPMENT_CONTRACT.md), [integration manifest](../../../GLIDE_INTEGRATION_MANIFEST.json), [governance matrix](../../governance/CONTINUOUS_MAINTENANCE.md) and [decision register](../../../decisions/DECISION_REGISTER.md).
- STEPS pins Glide Shell **0.12.0**, Bento **0.5.1** and system **1.105** at source commit `e950875776234c7409f163f8f2fc3cb3c16b4d8c`. This is the adopted checkpoint for STEPS. TC-PRE uses the manifest, dependency boundary and matching self-tests as evidence.

## Executed checks

| Scope | Command and result |
| --- | --- |
| Local baseline on macOS, Python 3.14 | `python -B scripts/materialize_shell_check_resources.py` verified 47 resources. `PYTHONPATH=src python -B -m unittest discover -s tests -p 'test_*.py'` ran 1,251 cases, with 1,245 passed and 6 skipped. The existing E11 Python test environment supplied optional dependencies. |
| Musical acceptance report on baseline | `PYTHONPATH=src python -B scripts/verify_musical_release.py --report-only` reported `theory-core` and `midi-export` READY, and ten areas BLOCKED, including keyboard, desktop voicing, musical integration and recommendations. READY here is a project gate result. The separate manual DAW import remains open. |
| Documentation and links | `check_documentation_consistency.py --check`, `check_markdown_links.py --check` (496 active files), `check_release_consistency.py --check` PASS. |
| Reference and schema integrity | `verify_reference_integrity.py` PASS, including 19 ADR references and 198 unified Golden Case IDs. |
| Glide manifest and native framework checks | `check_glide_integration.py` PASS for pinned snapshot bytes, packages, catalogue, skills, adapters, layers and versions. `python -B -m glide_shell.selftest` and `python -B -m glide_bento.selftest` each passed 16/16. |
| Repository policy | `tools/validation/check_structure.py`, `verify_secret_remediation.py`, `validate_github_config.py` and `git diff --cached --check` PASS. The guardrail reports historical/owner security review as open. |
| Roadmap and scope | Local read-only assertion verified ten ordered TC packages, all 19 unique gate rows and their ratings, the single roadmap registration, the unchanged prior roadmap content and 13 Markdown-only changed paths. |

The rights review, Foundation-specific human musical review and owner scope decision remain open. No new installer builds, device tests, DAW import, screen-reader or manual translation checks were run for TC-PRE. E10/E11 acceptance evidence remains tied to the cited revisions.

## File inventory and governance

The initial TC-PRE commit updated 13 Markdown files. The subsequent handover commit archived both [German source assessments](RESEARCH_REFERENCES.md) and updated this report and the source references. The source copies match the inspected SHA-256 digests. The PR contains 15 changed paths overall.

- Added `docs/product/tulip-chords/{README,PRODUCT_DEFINITION,DEPENDENCY_REGISTER,FEATURE_GAP_MATRIX,ROADMAP,DECISIONS,READINESS_GATE,RESEARCH_REFERENCES,VERIFICATION}.md`.
- Added `research/gaps/TULIP_CHORDS_FOUNDATION_REVIEW.md` and indexed it in `research/gaps/README.md`.
- Updated `docs/roadmap/README.md` and `docs/roadmap/ROADMAP_AND_RESOURCE_PLAN.md` to register the future package under the existing roadmap.

Cross-domain review covers roadmap, architecture proposals, documentation, rights and QA. Runtime implementation, public APIs, app/UI strings, schemas, versions, changelog, active musical knowledge, bundled assets, manifests, product manuals, wiki and releases are unaffected by this documentation delta. Glide handover applies to requirements, architecture boundaries, design constraints, tests and regression evidence, storage safety, system and manifest validation, doc layout, plan, proposals, QA, handover, preservation and Git. Versioning, runtime changes, manuals, skill changes, resource changes and release notes are outside the documentation delta.

```yaml
project: STEPS
workstream: TC-PRE
starting_commit: 8f7001439cfe225e2a2a34415aa61a0df6d61717
current_branch: docs/tulip-chords-preproduction
ending_commit: recorded by the local branch tip
files_changed: use the file inventory above
source_ids_used: no knowledge-registry imports
claims_added_or_changed: []
checks_run: use the verification table above
checks_not_run: manual rights, musical, accessibility, translation, DAW and hardware acceptance
open_decisions: Foundation scope, ADR-018, ADR-019 scope, focus, capture and rights
blockers: use the TC-01 readiness gate
rollback_steps: revert the documentation delta on the feature branch if rejected
next_safe_action: stabilize the reused E10/E11 slice and authorize TC-00
owner_review_required: true
```

## TC-00 candidate evidence

The [E11 and TC-00 follow-up](https://github.com/n05a-design/steps/pull/303) starts from merged `c7f0bdf`, including TC-PRE. The original catalogue and contextual-example commits did not appear in the accessible Mac worktrees, Git refs, recovery bundles or prior unreachable-object inventory. The Windows source checkout was unavailable. The follow-up reconstructs only the two missing capabilities. The reviewed example catalogue, citations and publication controls stay authoritative.

- [Catalogue and voicing qualification](../../../tests/test_foundation_catalogue.py) covers 31 templates across 12 tonics in each notation, exact reviewed-library matching, deterministic bounded two-hand layouts, written slash bass and session isolation.
- [Native regressions](../../../tests/test_glide_ecosystem.py) cover catalogue preview/Add/Undo, library navigation, the shared Dock preview and selection roundtrip, modifier and modal routing, project reset and measured compact/wide action geometry in German and English.
- [Storage and MIDI tests](../../../tests/test_save_reopen_export_integrity.py) recheck the merged backup behaviour. ADR-017 MIDI overlap and the project schema retain their existing contract. Independent DAW, domain, accessibility, translation and owner acceptance remain open.

The [TC-00 decision review](DECISIONS.md) and [entry gate](READINESS_GATE.md) carry the current package status. The historical TC-PRE results above describe their own baseline.

## TC-00 integrated evidence

[PR #303](https://github.com/n05a-design/steps/pull/303) merged as [`ab0c815`](https://github.com/n05a-design/steps/commit/ab0c81523329409760222449bddf8992a09c7e2a). Git reports the same tree as the PR head `5fdf761` and the archived development packages' tested merge. The [three native packages](https://github.com/n05a-design/steps/actions/runs/47696877098) (macOS arm64, Windows x64, Linux x86_64) retain their original build receipts. Application development version is `0.10.0-dev`.

- Main push evidence is tracked in [Python & Verification](https://github.com/n05a-design/steps/actions/runs/47740838835), [Structure](https://github.com/n05a-design/steps/actions/runs/47740838812), [Configuration](https://github.com/n05a-design/steps/actions/runs/47740838768), [Secret Scanning](https://github.com/n05a-design/steps/actions/runs/47740838781) and [Pilot Review Evidence](https://github.com/n05a-design/steps/actions/runs/47740838760).
- [The PR Pilot Review workflow](https://github.com/n05a-design/steps/actions/runs/47696873182) was blocked before any job started by the [GitHub policy for public repositories](https://docs.github.com/en/actions/reference/security/securely-using-pull_request_target#default-policy-for-pull_request_target). The active ruleset did not require that automatic PR status. The base-equivalent verifier was run directly against the candidate and checked eight original GitHub approval records. The main push runs the dedicated check separately. Pilot Publication covers a different contract.
- An optional future automation is a maintainer-triggered `workflow_dispatch` that runs only on protected, trusted default-branch workflow code. Resolve and verify the current PR head and base, read only candidate data with the existing resolver, use minimum read permissions and publish to the exact head only if a status is needed. A dispatch from a different ref must fail closed. No privileged execution of candidate code is needed.
- The focused main regression covers catalogue entries, both notations and UIs, exact reviewed-library matching, workspace and Dock ownership, bounds and inversions, storage recovery, save/reopen, and MIDI Goldens. Human observation and independent DAW acceptance are separate under #151.
- Eight concrete voicing probes returned the expected MIDI pitches, repeated deterministically and left the session and undo state intact. They cover Cmaj7 CLOSE root position and three conventional inversions, DROP2 Ebmaj7/Bb, ROOTLESS Dm9/F, and G/B or G/H with fixed slash bass. Four negative probes reject an underspecified DROP2 triad, a reduction incompatible with the written bass, and bass octaves outside the input domain. The existing piano-layout regression verifies the bounded reference path Cmaj7–Am7–Dm7–G7 and rejection of an incompatible fixed bass. Foundation scope keeps rotation to CLOSE without an explicit slash bass, with the supported convention and range. The independent musical decision remains open.
