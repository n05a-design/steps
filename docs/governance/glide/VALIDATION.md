# E07-A validation and handover

This delivery is an integration increment for STEPS. See the [adoption matrix](ADOPTION_MATRIX.md) and [upstream requirements](UPSTREAM_REQUESTS.md) for what remains.

| Version axis | Verified baseline | Integration |
| --- | --- | --- |
| STEPS | `0.8.0-dev` | `0.9.0-dev` |
| PEP 440 package | `0.8.0.dev0` | `0.9.0.dev0` |
| Glide Shell | `0.6.2` | `0.12.0`, compatibility floor `0.6.2` |
| Glide Bento | Absent | `0.5.0`, Shell minimum `0.12.0` |
| Shared catalog and system | Absent | Catalog `2026.11.29`, system `1.103` |
| Musical formats and skills | Current STEPS contracts | Existing schema and skill versions |

Baseline `e7989b2a30e21a64bb767a9c6958729afbc8522b` matched the current STEPS remote main at integration start. The executable framework provenance is the [integration manifest](../../../GLIDE_INTEGRATION_MANIFEST.json). The pinned process source is `9ec8f323709de1fe16f89d05de62b21a32e4115a`.

The isolated adoption simulated a failure during the second Bento write. The upstream tool completed Shell first and refused rollback against the incomplete Bento package. After quarantining the partial output in the disposable test directory, the supplied tool restored every one of the 24 original framework files byte for byte. A normal combined adoption and rollback produced the same byte comparison. The actual worktree adoption succeeded using a separate external backup.

The tested normal Windows launch shows Home, allows direct entry to Composition via `--workspace` and uses the existing interactive keyboard and reviewed library. Catalog images and descriptions were rendered offline for both languages. Screenshots and uncensored public-package evidence are stored outside the repository in the local QA directory.

Further work includes individual disposition of remaining registry rows, hierarchy and drag-and-drop contracts upstream, remaining generic editor and settings-dialog controls, cache and background workload measurement, charts for additional musical views, and Windows/macOS/Linux artifact checks where applicable. Hardware keyboard interaction, accessibility, human musical review and release authorization remain separate acceptance gates. The private model pilot is outside this integration's execution scope.
