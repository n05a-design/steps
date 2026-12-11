# Continuous Repository Maintenance Contract

**Status:** Repository operating guidance. The canonical agent authority remains the root [`AGENTS.md`](../../AGENTS.md); this document explains its repeatable review and evidence steps.

## 1. Required cross-domain review for every change

For each pull request, assess the domains below. Update only affected sources of truth; record `Not applicable` in the PR when a domain is not affected.

| Domain | Review question | Evidence or update |
|---|---|---|
| Product behavior | Did the actual user-visible capability or its limits change? | Update `docs/IMPLEMENTATION.md`, user docs, and affected roadmap/issue status. |
| UI/CLI language | Did a user-facing string, error, help entry, accessibility label, or public message change? | Add/update all required `en`/`de` catalog entries and run catalog parity checks once the i18n system exists. |
| Music knowledge | Did a claim, concept, interpretation, example, or source status change? | Preserve source IDs, locators, scope, rights, and independent domain-review state; use the knowledge curation workflow. |
| Architecture/API/schema | Did an import, public function, project format, enum, setting, or compatibility contract change? | Update the canonical engineering contract, generated reference, schema/migration tests, and ADR where a decision is required. |
| Documentation | Did instructions, screenshots, setup, supported platforms, or status change? | Update the relevant canonical document and its language/status metadata; do not create a competing register. |
| Issue/roadmap | Is the tracked objective, dependency, or completion state now inaccurate? | Reference the existing issue/epic and report evidence; do not close work merely because code exists. |
| Release | Is this user-facing or release-note-worthy? | Add a changelog entry or mark `Not applicable`; do not claim a release before a tag and artifact exist. |
| Security/licensing | Are dependencies, external content, assets, permissions, or data flows affected? | Review provenance/license and least-privilege implications; keep unresolved legal or owner decisions open. |
| Wiki/community | Is approved public content changed or a GitHub-only action required? | Identify the canonical source and required owner action. A merged PR is not proof of wiki/discussion/project configuration. |

## 2. Pull request and merge lifecycle

1. Link the PR to an existing issue or explain why no issue is needed. Use a non-closing reference when the work does not complete the entire issue.
2. Keep implementation, automated test results, human/domain review, publication, and release status separate.
3. Before merge, verify the diff, changed-file list, relative links and generated artifacts; report every relevant test command and result, plus `NOT_RUN` checks.
4. Apply the review matrix below and verify GitHub's effective rules and required checks on the actual merge base. Integrate through the PR with explicit owner authorization. Direct writes to `main`, administrative bypasses and fabricated approvals are prohibited.
5. After merge, the repository owner or an explicitly authorized integration may update issue/project status and publish the wiki. Do not run write-side actions from untrusted pull-request code.
6. Technical defects are tracked as GitHub issues labeled `defect`, with the stable original defect ID in the title (`[ID] short technical description`). The issue tracker is the only technical defect register; do not add a parallel Markdown table. The owner's complete acceptance register stays private and offline (no screenshots, local paths, personal assessments or acceptance decisions in issues).

### Review and authorization

Record the PR, exact head, tested base or merge tree, risk category and rationale, technical reviewer and findings, CI links, and the decision source. Record only the statuses supported by that evidence. An effective GitHub rule or a stricter domain contract always applies in addition to this matrix.

| Status | Evidence |
| --- | --- |
| `AGENT_REVIEWED` | An identifiable agent reviewed the exact diff, recorded scope, findings and their resolution or disposition. |
| `CI_VERIFIED` | All required checks passed on evidence applicable to the exact head and integration base. Record any skips and why they are permitted. |
| `OWNER_REVIEWED` | The owner personally reviewed the exact scope and recorded the result and revision. |
| `MERGE_AUTHORIZED` | The owner explicitly authorized integration of the identified PR and revision or tree, with any conditions and merge order recorded. |
| `INTEGRATED` | GitHub records the PR as merged and the resulting commit and tree are reachable from the target branch. Report post-merge CI separately. |
| `PRODUCT_ACCEPTED` | The owner or designated product acceptor personally exercised and accepted the identified build and scenarios. |
| `EXTERNAL_VERIFIED` | An independent qualified reviewer or assessor verified the specified domain, rights, security or external acceptance scope. Record the evidence and independence required by that gate. |
| `RELEASE_APPROVED` | The owner explicitly approved publication of the exact version, artifact hashes and channel after the applicable release gates passed. |

An agent review is recorded as `AGENT_REVIEWED`. Use a technical review report or a clearly attributed PR comment. Human review, product acceptance, external verification, and release approval each require their own evidence. An owner message can record multiple decisions only when it explicitly supports each one. An authorization tied only to a branch name or to an earlier revision cannot authorize materially changed work. After a head or base change, recheck the effective diff, review scope and required CI. Carry evidence forward only when its scope remains demonstrably unchanged and GitHub still accepts it. Review new conflict resolutions and any changed requirements before merge; obtain updated owner authorization when the authorized scope changes.

#### Risk matrix

Every PR needs traceable technical review, `CI_VERIFIED`, `MERGE_AUTHORIZED` and every applicable GitHub gate. A human technical review can supply the technical review evidence and is recorded with its actual reviewer. `AGENT_REVIEWED` can satisfy the technical-review requirement for low-risk changes. Apply the strictest applicable row to mixed or uncertain changes.

| Category | Low-risk route | Elevated risk and additional evidence |
| --- | --- | --- |
| Documentation | Editorial corrections, links and clarifications that preserve obligations, claims and rights. | Governance, policy, rights or externally consequential claims require human review by the responsible owner or specialist. Approval of a governance change must identify its exact revision. |
| Localization | Copy-only changes with key and placeholder parity, unchanged meaning and no critical user action. | Changes to meaning, musical terminology, consent, accessibility-critical instructions or destructive actions require the relevant human linguistic, domain or accessibility review. |
| Defect fixes | Narrow, reversible, regression-tested corrections that preserve interfaces and data contracts. | Changes with data loss, persistence or migration implications, cross-cutting regressions, or security impact require human technical review and the relevant specialist evidence. |
| Product features | Bounded, reversible presentation or interaction changes with targeted evidence, preserved behavior and no affected critical contract. | New workflows, substantial behavior or material accessibility or usability impact require human technical or specialist review as applicable. Personal product acceptance remains a separate gate for claiming acceptance, promotion or release. |
| Architecture | Editorial clarification with no change to a technical contract. | Dependency boundaries, public APIs, schemas, migrations and runtime or packaging architecture require an ADR or equivalent evidence and human technical review. |
| Security and rights | Editorial work that changes neither controls nor obligations. | Changes to CI gates, permissions, credentials, signing, privacy, provenance, licenses or redistribution require responsible human review and independent security or legal evidence where the governing contract requires it. |
| Music domain | Editorial changes preserving the underlying claims, behavior and publication rights. | Changes to musical claims, interpretations, algorithms, teaching material or approved content require the applicable independent music and rights review. |
| Releases | Internal candidate evidence follows the risk of the underlying changes. | Public tags, artifacts and release promotion require all applicable product, platform, rights, security and music gates, plus `RELEASE_APPROVED`. |

For a different project, adopt the status definitions and evidence rules, then map its own CODEOWNERS, branch rules, risk categories and specialist gates. A project gains this policy through its own authorized contract change. The active contract on the target branch governs the PR that changes it. Follow the existing review requirements and obtain explicit owner approval of the replacement text before integrating that PR. The replacement takes effect once it is merged to the target branch.

## 3. Documentation and localization lifecycle

- `AGENTS.md` is the canonical agent contract; `docs/engineering/`, `docs/product/`, and `docs/governance/` own their respective technical, product, and operational details.
- New public documentation is authored in English by default. A German counterpart must link to the same concepts and be labeled with its translation/review status.
- Do not translate archived source documents, original quotations, or legally sensitive statements in place.
- Catalog changes require valid JSON, key parity, placeholder parity, no empty required values, and an updated language coverage report once the runtime catalogs are introduced.
- A UI translation review does not certify a music-theory claim. A domain review does not certify translation quality.

## 4. Knowledge and publication lifecycle

- Treat files under `research/` as source-bound research unless their review and publication state explicitly says otherwise.
- Preserve exact source identity, hashes, rights classification, claim locators, and historic review artifacts.
- Publish only reviewed, rights-cleared content through the existing knowledge adapter. Do not create a second active claim or work-instruction register.
- A generated report is evidence for its exact commit and command, not a standing assertion that later commits have passed.

## 5. GitHub-only operations and owner actions

Repository files can prepare a process but cannot by themselves create or authorize GitHub settings. Project boards, discussion categories, the separate Wiki repository, sponsor accounts, branch protection/rulesets, required reviewers, secret scopes, and repository-wide security toggles require the relevant owner/admin permissions.

For any such operation, record:

- the exact GitHub object or setting to create/change;
- the required permission or credential scope, without storing credentials;
- a dry-run or reviewable diff where supported;
- the observed result after an authorized action.

If permission or configuration is missing, mark the operation `OWNER_ACTION_REQUIRED`. Do not report a configuration file as an activated GitHub feature.

## 6. Release maintenance

Before any release, validate the code/package version, `VERSION`, changelog, schema compatibility, English/German catalogs, user documentation, knowledge publication status, CI, packaging, notices, and platform-specific acceptance. Create release candidates separately from publication. Record `RELEASE_APPROVED` from the owner for the exact version, assets and channel before creating immutable version tags or publishing public artifacts.

Run the [musical acceptance gates](MUSICAL_RELEASE_ACCEPTANCE.md) for every area included in the release. Open mandatory cases block approval of their assigned area.

The proposed product-specific gates are listed in [STEPS 1.0.0 Product Target and Readiness](../product/V1.0.0_PRODUCT_CONTRACT.md).

## 7. Shared development state and agent handover

Owner rule (2026-12-08, permanent): a locally implemented change is not complete until it is transferable by any agent on any machine.

- **GitHub is canonical** for source code, versioned documentation, commits, branches, pull requests and CI evidence. Record the authorized merge and post-merge CI. Unfinished but relevant work goes to a pushed branch as a WIP commit or draft PR with known defects listed.
- **OneDrive (`STEPS-Übergaben`) is the shared backup and working area**: source snapshot or git bundle, patches, non-reproducible files, native builds, reports, screenshots, test logs and SHA-256 sums, named by revision. Never sync `.git` directories, virtual environments, caches or credentials.
- **Handover**: after each work package update `AGENT_HANDOVER.md` and `FILE_INVENTORY.json` in the current handover folder (project, task, main revision, branch, full commit hash, PR URL, integration status, framework checkpoint, changes, test status, known defects, OneDrive path, file hashes, cloud-sync status, next task). `STEPS-Übergaben/INDEX.md` links all handover folders; do not create competing structures.
- **Branch lifecycle**: `main` is the integrated development base. Start new work on a PR branch from current `main` and push relevant local commits without delay. After the authorized merge and successful post-merge CI, and once the revision is archived in `STEPS-Übergaben` with its hash, delete the remote and local branch and record the deletion in the handover. A closed acceptance candidate keeps its revision in a git bundle and report; its branch may then be deleted. Before deleting a local branch, check `git worktree list` and leave branches checked out in another worktree to their owner. At the end of a sprint, `main` should be the only remote branch; list any remaining branch with its reason and owner in the handover. Changes to GitHub branch protection or rulesets need separate owner authorization.
- **Status words**: report `LOCAL_VERIFIED` after checking local files and hashes. Record `CLOUD_VERIFIED` only with independent cloud evidence under [OA-0040](../operations/OFFENE_ARBEITSAUFFORDERUNGEN.md#oa-0040-verify-onedrive-cloud-synchronization); otherwise use `CLOUD_NOT_VERIFIED`. Use "fully integrated" only after merge and post-merge CI are shown; otherwise `PARTIAL` or `BLOCKED` with a concrete cause.
- No non-public research, third-party protected content, personal data or secrets in the public repository.
