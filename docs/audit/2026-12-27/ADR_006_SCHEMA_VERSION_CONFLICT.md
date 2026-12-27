# ADR-006 vs. Project `schema_version` Conflict Investigation (2026-12-27)

**Status:** Resolved via `OWNER-02` (Option A) – Integrated on `main` `0dd763d9` via PR [#341](https://github.com/n05a-design/steps/pull/341) (no project format change or migration executed).  
**Affected Artifacts:** [`decisions/ADR-006-json-mit-schema-version.md`](../../../decisions/ADR-006-json-mit-schema-version.md), [`src/steps/storage/project_io.py`](../../../src/steps/storage/project_io.py), [`schemas/project.schema.json`](../../../schemas/project.schema.json), [`docs/architecture/PROJECT_SCHEMA_MIGRATION.md`](../../architecture/PROJECT_SCHEMA_MIGRATION.md), [`tests/test_project_failure_states.py`](../../../tests/test_project_failure_states.py).

---

## 1. Nature of the Conflict

- **[ADR-006](../../../decisions/ADR-006-json-mit-schema-version.md)** (accepted `2026-11-17`) specifies:
  > "`schema_version` ist eine ganze Zahl, beginnend bei `1`, konsistent zum Bestand. Kein zweites Format wie `"0.1.0"`."
- **Actual Implementation (`src/steps/storage/project_io.py` & `schemas/project.schema.json`):**
  - `CURRENT_SCHEMA_VERSION: str = "1.0.0"`
  - `schemas/project.schema.json` requires `"type": "string"` matching `"^[0-9]+\\.[0-9]+\\.[0-9]+$"`.
  - `migrate_project_data()` and `load_project_with_status()` explicitly reject non-string values (`CorruptedProjectError: Project schema_version must be a string.`).

---

## 2. Historical & Repository Evidence

1. **Tag `v0.1.0` (`2026-11-17`):** `git show v0.1.0:src/steps/storage/project_io.py` and `git show v0.1.0:schemas/project.schema.json` confirm that both `CURRENT_SCHEMA_VERSION: str = "1.0.0"` and the three-part semver JSON Schema pattern were already present in the published `v0.1.0` release on the exact day ADR-006 was accepted.
2. **Existing Migrations (`MIG-001`–`MIG-007`):** [`docs/architecture/PROJECT_SCHEMA_MIGRATION.md`](../../architecture/PROJECT_SCHEMA_MIGRATION.md) and [`tests/test_storage_recovery_io.py`](../../../tests/test_storage_recovery_io.py) test `0.x` → `"1.0.0"` (`MIG-001 0.x-to-1.0.0`) and reject `"2.0.0"` / `"99.0.0"` via `UnsupportedSchemaVersionError`.
3. **Auxiliary JSON Files vs. Project Files:** Internal repository manifests, audit registers, and knowledge files (e.g., `reviewed_progressions.json` = `2`, `reviewed_progression_approvals.json` = `1`, `mutation_cohort_v21.json` = `1`) use integer `schema_version`, whereas `.stepsproj` project files have consistently used `"1.0.0"` since `v0.1.0`.
4. **Latent Test Coverage Gap Found & Fixed:** In [`tests/test_project_failure_states.py`](../../../tests/test_project_failure_states.py), the `"future"` (`999`) and `"unknown-chord"` (`1`) fixtures previously tripped the string-type check (`Project schema_version must be a string.`) before reaching `UnsupportedSchemaVersionError` or chord validation. We preserved those cases and added `"future-semver"` (`"99.0.0"`) and `"unknown-chord-semver"` (`"1.0.0"` with invalid chord `"Zzz9"`) so both paths are genuinely tested.

---

## 3. Reproducible Counterprobes (`46379777` Baseline)

| Input `schema_version` | `schemas/project.schema.json` | `load_project_with_status()` |
| --- | --- | --- |
| `1` (integer, per ADR-006) | `INVALID` (`expected type string, got int`) | `CorruptedProjectError: Project schema_version must be a string.` |
| `999` (integer) | `INVALID` (`expected type string, got int`) | `CorruptedProjectError: Project schema_version must be a string.` |
| `"0.9.0"` (string) | `VALID` | `LOADED` (`schema_version="1.0.0"`, `MIG-001 0.x-to-1.0.0`) |
| `"1.0.0"` (string) | `VALID` | `LOADED` (`schema_version="1.0.0"`) |
| `"2.0.0"` (string) | `VALID` | `UnsupportedSchemaVersionError` (higher major version rejected) |

---

## 4. Compatibility Impact & Owner Decision Options

Changing `.stepsproj` from `"1.0.0"` to integer `1` would break backward compatibility with every `.stepsproj` file created by `v0.1.0` and all `0.10.0-dev` builds unless a dual-read migration is introduced, and would invalidate `schemas/project.schema.json`, `MIG-001`, and existing round-trip/recovery tests.

- **Option A (Recommended): Amend or supersede ADR-006 for `.stepsproj` project files.**
  - Codify three-part semantic string `schema_version` (`"1.0.0"`) as the canonical `.stepsproj` format while keeping integer `schema_version` (`1`, `2`, ...) for internal audit/knowledge/benchmark manifests.
  - **Impact:** Zero breaking change for `v0.1.0` or `0.10.0-dev` user files; aligns ADR-006 with shipped code, schema, and `PROJECT_SCHEMA_MIGRATION.md`.
- **Option B: Controlled migration to integer `schema_version: 1`.**
  - Update `schemas/project.schema.json` and `project_io.py` to accept both `"1.0.0"` (migrating to `1`) and integer `1`, and write `1` going forward.
  - **Impact:** Breaks forward compatibility with existing `v0.1.0` / `0.10.0-dev` binaries (which reject integer `schema_version` as `CorruptedProjectError`) and requires updating `PROJECT_SCHEMA_MIGRATION.md` and storage tests.

**Pending Action:** Owner decision between Option A and Option B. Until decided, no format or schema version change is made.

---

## 5. Ready-to-Apply Option A Amendment Draft (`PENDING_OWNER_APPROVAL`)

If the Owner approves **Option A**, the following bounded documentation/decision updates are ready to apply without changing `.stepsproj` bytes or existing project files:

1. **Amendment to [`decisions/ADR-006-json-mit-schema-version.md`](../../../decisions/ADR-006-json-mit-schema-version.md) (or superseding ADR):**
   - Clarify that `.stepsproj` project files use a three-part semantic version string (`CURRENT_SCHEMA_VERSION: str = "1.0.0"`, validated by `schemas/project.schema.json` pattern `^[0-9]+\\.[0-9]+\\.[0-9]+$`) as shipped since `v0.1.0`.
   - Retain integer `schema_version` (`1`, `2`, ...) exclusively for internal repository manifests, audit logs, and knowledge/benchmark registers (`reviewed_progressions.json`, `mutation_cohort_v21.json`, etc.).
   - Preserve atomic writes, `MIG-001`–`MIG-007`, and `UnsupportedSchemaVersionError` for higher major versions.
2. **Update to [`decisions/DECISION_REGISTER.md`](../../../decisions/DECISION_REGISTER.md):**
   - Update the ADR-006 summary row to reference the Option A amendment (`"1.0.0"` semver for `.stepsproj`, integer `schema_version` for internal manifests) with the Owner approval date.

---

## Resolution Addendum (2026-12-27 – OWNER-02)

- **Decision:** `ACCEPTED_OPTION_A` (`OWNER-02`, 2026-12-27).
- **Applied Updates:**
  - Added dated amendment to [`ADR-006-json-mit-schema-version.md`](../../../decisions/ADR-006-json-mit-schema-version.md) preserving the 2026-11-17 decision text.
  - Updated [`DECISION_REGISTER.md`](../../../decisions/DECISION_REGISTER.md) and [`PROJECT_SCHEMA_MIGRATION.md`](../../architecture/PROJECT_SCHEMA_MIGRATION.md).
- **Invariants Preserved:** `CURRENT_SCHEMA_VERSION = "1.0.0"`, `schemas/project.schema.json`, atomic writes, `MIG-001`–`MIG-007`, recovery contracts, and all existing `.stepsproj` files remain untouched.
