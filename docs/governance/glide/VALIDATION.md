# E07-A validation and handover

This delivery is an integration increment for STEPS. The [adoption matrix](ADOPTION_MATRIX.md) records current scope and outstanding entry-level review. The [upstream requirements](UPSTREAM_REQUESTS.md) describe gaps in the shared public APIs.

## Revision and version axes

| Axis | Verified baseline | Integration |
| --- | --- | --- |
| STEPS | `0.8.0-dev` | `0.10.0-dev` |
| PEP 440 package | `0.8.0.dev0` | `0.10.0.dev0` |
| Glide Shell | `0.6.2` | `0.12.0`, compatibility floor `0.6.2` |
| Glide Bento | Absent | `0.5.0`, Shell minimum `0.12.0` |
| Shared catalog and system | Absent | Catalog `2026.11.29`, system `1.103` |
| Musical formats and skills | Current STEPS contracts | Existing schema and skill versions |

Baseline `e7989b2a30e21a64bb767a9c6958729afbc8522b` matched the current STEPS remote main at integration start. An independently verified Git bundle preserves it. Existing worktrees, private model artifacts, benchmark source, knowledge and MVVE fixtures were left in their existing workspaces. The [integration manifest](../../../GLIDE_INTEGRATION_MANIFEST.json) pins runtime source `93bd1124a8d5e275edbe3d09365154b9ce327049` and the full 69-file snapshot. It also distinguishes the process and design source `9ec8f323709de1fe16f89d05de62b21a32e4115a`.

## Checkpoint and regression evidence

- Both portable packages passed preflight and 16 of 16 self-checks each. The recursive production scan checks Shell interfaces from the new checkpoint, with build outputs and links excluded.
- The isolated adoption simulated an error during the second Bento write. The original CLI completed Shell first and refused rollback against the incomplete Bento package. After quarantining the partial output in the disposable test directory, the supplied tool restored every one of the 24 original framework files byte for byte. A normal combined adoption and rollback produced the same byte comparison. The actual worktree adoption succeeded using a separate external backup.
- The Windows baseline ran 1,085 tests with 1,083 passes and two skips. Product revision `422d9ecbfb253425298981c957cd43a05132d139` ran 1,091 with 1,089 passes and two skips under Python 3.14.7 and Tk 9.0.4. The comparative runs used distinct synthetic profiles, the same locale and a clean Git configuration environment. The historical published v0.1.0 tag was read back from GitHub for the existing release consistency check.
- The STEPS MVVE PR profile returned 9,923 passes over 14 areas, plus six oracle self-checks. The knowledge curation suite ran 88 tests with 85 passes and three skips. External music comparators and private model evaluation were not part of this verification.
- Strict V2.1 replay ran on the baseline and on clean integration revision `0d1ab85bd0783ab2c8a1db23026c831ff4d50467`. Both runs recorded 77 cases, with 61 detected, 12 product exceptions, one product-load exception and three survivors. Every case had the same status on both revisions. The curated gate passed and the strict generated gate remains `REVIEW_REQUIRED` with process exit 1.
- Nine isolated contract mutations exercised missing Bento, changed logo, missing skill, broken design file, missing home binding, inconsistent version, invalid exception, altered Shell manifest and illegal musical-layer import. The live integration check passed. The added short-term project regression tests first-chord insertion for all supported index shapes in an empty session and checks undo.

## Windows desktop and resources

The regular application start creates a clean project and opens Home. Use `--workspace` for direct composition entry. Home links to the existing keyboard, harmony lab, reviewed progression library and settings. The live menu-based action picker is available from View and Ctrl+Shift+P on Windows. Help opens the shared offline software catalog, local system diagnostics and component gallery.

The desktop test exercised 1, 2 and 3 Bento columns; switching workspace, language and theme; all three logos; the full German and English copy; and an explicit, intercepted HTTPS link callback. Only STEPS was marked as the current application. Native screenshots use synthetic data, including the empty German narrow Home, populated English wide Home, both portfolio layouts and the interactive keyboard. They were reproduced from the installed wheel outside the checkout.

## Performance

Nine Windows runs per revision with a 32-chord synthetic progression and fresh Tk windows. The harness measures through Tk's event loop and emits individual values and medians. These are isolated desktop operations, with no background performance claims for project import, audio or MIDI timing.

| Operation | Baseline median | Integrated median |
| --- | ---: | ---: |
| Composition workspace creation | 379.56 ms | 292.82 ms |
| Resize to 880 × 650 | 247.75 ms | 359.23 ms |
| Switch theme | 241.84 ms | 201.22 ms |
| Open interactive keyboard | 136.90 ms | 150.49 ms |
| First transition to Home | Unavailable | 144.03 ms |
| Return to retained Home | Unavailable | 54.73 ms |

The resize median increased about 45%. Keyboard open increased about 10%. Retained rendering, repeated resize, piano roll and library workload need wider profiling before performance acceptance.

## Artifacts and acceptance

All three artifacts were built from `0d744dab54c76cd280d28c5de99c6d4e5bb792f5`. The two commits between the desktop regression and artifact source change the Windows builder and its documentation only. The subsequently hardened release renderer and its tests leave the artifact payload unchanged. Readback reproduced the existing draft byte for byte with the three artifacts and their exact source revision.

| Artifact | Independent proof |
| --- | --- |
| Python wheel | Installed and opened outside the checkout. Both framework layers, catalog, assets and live Tk UI exercised. |
| Source TAR.GZ | Extracted outside the checkout. German and English headless entry ran and the copied framework manifest checked 47 Shell files and Bento version. |
| Windows x64 development ZIP | Asset byte verification, DE/EN headless execution and synthetic MIDI export passed. The extracted `STEPS.exe` opened a German window and exited 0 after a regular close request. Authenticode status `NotSigned`. |

The local SHAYE release draft lists those exact artifact names and hashes. The local evidence directory contains raw suite logs, performance JSON, screenshots, the PyInstaller build log and resource-digest sidecar, the three deliverables, the Glide v1.2.1 release text and the STEPS draft. The [package and release instructions](RELEASE_AND_PACKAGING.md) connect each proof to its builder. macOS packaging changes passed shell syntax validation. No Linux runtime was available on the Windows host.

The complete E07-A definition of done remains open. See [the working inventory](INVENTORY.json) for per-entry review, [upstream API requests](UPSTREAM_REQUESTS.md) for missing portable capabilities, and the [integration manifest](../../../GLIDE_INTEGRATION_MANIFEST.json) for quality and release gates. Outstanding product work includes full navigation parity, the remaining editor and settings-dialog migrations, symbol-picker use in real workflows, additional Bento visualizations and profiling. Release acceptance also requires native macOS/Linux evidence where applicable, the Windows installer and distribution-license audit, human keyboard/accessibility and musical review, remote CI, and owner release authorization.

## Stage A: checkpoint `c4f322ae` (2026-12-25)

Shell 0.23.2 and Bento 0.11.0 replace Shell 0.17.0 and Bento 0.8.0. The [stage A record](../../audit/2026-12-25/E07A_STAGE_A_FRAMEWORK_ADOPTION.md) lists scope, checks, open acceptance and rollback. The E07-A evidence above belongs to the earlier checkpoint.
