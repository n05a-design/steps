# Scoped Windows ACL handoff for the private pilot

Status: BLOCKED_PRIVACY. The [prior observations](../2026-11-29/OVERNIGHT_READINESS.md#privacy) identify two private input files and six prior strict dry-run trees. The trees contain copied private questions in their journals and blinded matrices, plus derived maps, manifests and summaries. The private answer key is separate from the unblinding maps. Treat each complete tree as restricted. Public calibration evidence remains outside the ACL targets.

The owner needs to select the retention policy for those six historical trees, confirm the current evidence location and authorize narrowing read access for the known inputs and trees. The procedure below retains the data and records the original access rules for rollback. The target access list is current owner and Windows SYSTEM. Windows accounts with administrative takeover rights are outside the guarantees of a file ACL. Use a separately restricted backup directory outside the evidence tree. The new output root was checked separately in the earlier review. Review-by-role and effective logging remain separate. Repeat the local privacy exercise with public requests after recovery.

The following commands assume a Windows PowerShell 5.1 session running under the intended evidence owner's Windows account. Run from the repository root. Inspect is read-only. Apply and Restore are owner operations. Stop consumers of the target evidence so the tree stays constant through the operation.

~~~powershell
$root = Join-Path $env:USERPROFILE 'Documents\ChatGPT\Steps\MVVE-Nachweise-2026-11-27\knowledge-skill-validation-2026-11-29'
$secured = Join-Path $env:LOCALAPPDATA 'STEPS-PrivatePilot-15fa987efbf6'
$backup = Join-Path $secured 'v22-pilot-dacl-rollback.json'
$script = (Resolve-Path -LiteralPath 'scripts\protect_local_pilot_acl.ps1').Path
& $script -EvidenceRoot $root -Mode Inspect | Format-Table -Wrap
~~~

After confirming the listed targets and authorization:

~~~powershell
$changed = @(& $script -EvidenceRoot $root -Mode Apply -BackupPath $backup)
$changed | Format-Table Relative, Protected, OwnerAndSystemOnly
if ($changed.Count -eq 0 -or @($changed | Where-Object {-not $_.Protected -or -not $_.OwnerAndSystemOnly}).Count) {
    throw 'Private ACL verification failed'
}
~~~

The helper validates all targets before writing, rejects reparse points, requires a protected backup location with effective owner/SYSTEM access, and creates a fresh backup file before touching target DACLs. It does not read holdout contents. It also reviews children of the six selected trees for explicit or inherited access. It never modifies Documents, the evidence root itself or unrelated siblings. Keep the backup under restricted access. Any partial failure after backup creation can be rolled back using the same scope and account.

~~~powershell
& $script -EvidenceRoot $root -Mode Restore -BackupPath $backup |
    Format-Table Relative, Protected, OwnerAndSystemOnly
~~~

Restore checks the scope, account and expected inheritance. It restores the saved DACL, regenerates inherited rules from the unchanged parent where required, and compares effective entries and protection state. It leaves the backup for subsequent review. The native Windows regression creates only dummy input files and output trees, verifies owner/SYSTEM protection, restores the original DACL and checks an unrelated sibling and synthetic file bytes.
