# STEPS Independent Pre-Release Deep Audit

**State** — Proposed quality gate, awaiting owner adoption and feature freeze. Audit execution and human acceptance are pending.

## Assignment for a fresh auditor

Verify the entire scoped STEPS product after E13-E and before human acceptance. Establish what works, where the qualification evidence is weak, and which defects or missing evidence block a Technical Acceptance Candidate. Work from the [scope and test matrix](02_AUDIT_SCOPE.md) and produce the evidence specified below.

Read the [repository contract](../../../AGENTS.md), [STEPS project skill](../../../SKILL.md), relevant repository skills, the [Glide development contract](../../../GLIDE_DEVELOPMENT_CONTRACT.md), [integration manifest](../../../GLIDE_INTEGRATION_MANIFEST.json), [product contract](../../product/V1.0.0_PRODUCT_CONTRACT.md), and [musical release acceptance rules](../../governance/MUSICAL_RELEASE_ACCEPTANCE.md). Resolve requirements and status against the pinned tree and record any conflicts. Preserve the existing authority for knowledge curation, licensing, native platform checks and external acceptance.

## Entry and independence

1. Ask the coordinator for the owner-confirmed freeze, release scope, target platform and artifact matrix, and assignments. E13-E was integrated through [PR #331](https://github.com/n05a-design/steps/pull/331) at `df11e5a968b03cccaa2f3fa389f4faedfe21fc02`. This is the verified planning reference. Establish the audit SHA at freeze and record it in the manifest.
2. Use clean isolated checkouts of the same full SHA. Record the tree, version and package versions, pending branches and PRs, CI and artifacts bound to revisions, lockfiles, platform/OS/architecture, Python/Tk and tool versions, fixture sources and hashes, run commands, seeds and evidence locations.
3. Assign two fresh first-pass reviewers, proposed Codex for technical execution and Claude for architecture and counter-review. Neither reviewer may have implemented the features under review. Both receive the same baseline, contracts and scope and record their own hypotheses, expected results and findings before seeing each other's output or previous audit conclusions. Preserve both signed-off first-pass records with timestamps and digests before comparison. If a reviewer is unavailable, record the dependency and obtain a genuinely independent replacement before closing the gate.
4. The coordinator (proposed ChatGPT) reconciles the original reports by evidence and preserves dissent. GitHub Actions provides SHA-bound repeatability. LM Studio provides supplementary local source checks and counterexamples after first-pass reports are sealed. Record the backend, model and build, configuration, prompt and corpus hashes, and output evidence. Use authorized data and local inference, with provider availability and findings independently verified. The Product Owner controls scope, residual-risk acceptance and release decisions. Musical, accessibility, translation, DAW, rights and product acceptance retain their designated human or external reviewers.

## Execution and disposition

Keep the frozen source read-only. Add fixtures and diagnostic harnesses in audit workspaces. Record expectation, observed result, affected scope, evidence, reproducibility and severity per finding. Record platform and environment limitations explicitly. Compare prior evidence with the independently derived cases only after initial findings are recorded. Freeze mandatory case IDs, skip rules, benchmark workloads and thresholds before seeing results.

| Severity | Meaning | Release impact |
| --- | --- | --- |
| P0 | Data loss, critical security defect or fundamental calculation error | Blocks |
| P1 | Broken or unusable core feature | Blocks |
| P2 | Functional restriction with workaround | Blocks unless individually accepted by the responsible authority |
| P3 | Minor functional or visual deviation | Track |
| P4 | Enhancement | Track |

A Technical Acceptance Candidate requires zero open P0/P1, zero undocumented or undispositioned P2, zero failing or missing mandatory tests, zero unresolved license violations in scope, zero orphaned active knowledge references, and zero undocumented architecture departures. Every mandatory E2E matrix cell must pass, every critical check must be independently reproducible, and every finding must trace to evidence and disposition. Use `PASS`, `FAIL`, `BLOCKED`, `NOT_RUN` or `NOT_APPLICABLE` with evidence or rationale. A mandatory blocked or unrun cell leaves the gate open. Scope exclusions require a recorded owner decision. An empty evidence denominator cannot pass.

Route corrections through separate changes linked to findings. Preserve failing baseline evidence and run the same oracle against the correction. A reviewer independent of the fix retests all findings claimed fixed, the affected regression surfaces, and the complete mandatory matrix on the exact candidate SHA and artifact hashes. A changed candidate requires updated evidence. Close a finding only with linked fix and independent retest or an authorized disposition. Stop with a blocked report when a required dependency is unavailable. Hand off a Technical Acceptance Candidate only after the technical gate passes, with a checklist of pending human and external approvals. The Product Owner decides acceptance and any later Release Candidate designation.

## Run evidence

Keep candidate-specific outputs under `docs/audit/pre-release/<audit-id>/` when suitable for the repository. Record links and hashes for restricted evidence in its authorized storage. Create the following numbered run records as work progresses.

| Records | Contents |
| --- | --- |
| 00–03 | Run charter and deviations, baseline manifest, frozen scope/platform matrix, requirements traceability CSV |
| 04–09 | Architecture, code quality, music theory, knowledge, MIDI and storage reports |
| 10–17 | UI/UX including Shell and Bento, accessibility, localization, performance, security, native platform matrix, licensing and release engineering |
| 18–20 | Test effectiveness, independent first passes and reconciliation, findings register CSV |
| 21–25 | Remediation plan, independent retest, residual risks, final audit report, human acceptance handover |

Use one traceability row per requirement and applicable check, with requirement/source revision, domain, contract or entry point, case ID, runner, baseline and candidate SHA, evidence, and status. Use one finding row per defect or evidence gap with stable ID, linked requirements and cases, severity, environment, expected and actual behavior, reproducer, evidence, owner, fix revision, independent retest and disposition. Record the gate numerators, denominators and missing evidence in the final report.

## Planning

The requested estimates are 30–57 agent-hours and 2–3 optimistic, 4–7 likely or 8–14 conservative calendar days. The eleven detailed estimates sum to 30–63 hours, including 5–15 hours for fixes and retests. Use 30–63 for capacity planning until the scope and native environments are confirmed. The initial December planning windows are freeze 15–16 December, audit 16–22 December, corrections and retests 22–28 December, and handover near year-end. Human acceptance and any release candidate depend on reviewers and results. January 2027 is an indicative release window subject to approval.

Potential Glide ecosystem reuse is a separate adoption decision. The proposed cadence is Micro Audit per PR, Integration Audit per milestone, Release Audit per public version, Deep Audit per major version, and Human Acceptance for product and publication approval.
