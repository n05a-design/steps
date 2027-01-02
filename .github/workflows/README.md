# Automated GitHub checks

The workflows validate different properties of the exact revision under test.

| Workflow | Purpose |
|---|---|
| [Python tests](python-tests.yml) | Python 3.11–3.14, curation tests, API/Golden checks, pilot publication, knowledge coverage and technical music validation. |
| [Repository structure](structure-check.yml) | Directory structure, JSON, and the root test suite on every pull request to `main`; pushes to `main` keep their path filter, so a PR head carries a single `structure` check. |
| [Pilot evidence](pilot-evidence.yml) | Validates GitHub approval evidence using the base-commit verifier. |
| [Musical release acceptance](musical-release.yml) | Runs the technical and independent review gates for the selected release area on STEPS main. |
| [Secret scanner](secret-scan.yml) | Checks changes for accidentally committed credentials. |
| [Repository configuration](repository-config.yml) | Parses GitHub YAML, checks issue-form structure, and validates Dependabot/release configuration on every pull request to `main`. |

[Local checks](../../tests/README.md) · [GitHub Actions](https://github.com/n05a-design/steps/actions)

Music validation runs in the PR test matrix. The `Continuous music validation` job also runs on every pull request to `main`: [`music_validation_scope.py`](../../scripts/music_validation_scope.py) compares the PR with its base; changes under `src/`, `app/`, `knowledge/`, `schemas/`, `tests/`, packaging metadata or the validation tooling run the `pr` profile plus the stateful Hypothesis tests, all other changes end with an explicit `NOT_APPLICABLE` report. A diff error fails closed and runs the validation; the job therefore checks out the full history (`fetch-depth: 0`). Do not make the depth conditional with `cond && 0 || 1`: `0` is falsy in GitHub expressions, the expression always yields `1`, the base commit is missing and every PR runs the full validation. The job therefore always reaches a terminal state and is never reported as skipped on a PR. The default-branch schedule runs at 03:24 UTC and manual dispatch accepts a profile, seed or finite reference case. The run stores separate JSON evidence; the stateful tests run on the schedule and on every relevant pull request. Sunday runs include curated mutation checks. Inspect the latest scheduled job with `python -B scripts/check_music_audit_freshness.py`. A missing, stale, failed or skipped scheduled job returns a nonzero exit status. The musical release workflow continues to require its independent evidence on STEPS main. [MVVE operating instructions](../../docs/audit/2026-11-27/MVVE_V2.md)

The pilot-evidence workflow uses the trusted base resolver
`scripts/resolve_pilot_review_revision.py`. If the pull-request merge ref has
disappeared, it accepts only a verified completed merge with the expected event
parents. API or identity errors fail closed; target code is not executed by the
resolver.

[GitHub and CI overview](../GITHUB_UND_CI.md)

## SHAYE V1

[Verbindliche Paketprüfung](../../BUILD.md) für heruntergeladene native Pakete. Quelltests allein reichen nicht. Musikalische Freigaben bleiben eigenständig.
