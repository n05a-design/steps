<#
Windows PowerShell 5.1. Operates only on the known v2.2 input and dry-run paths
beneath an explicit evidence root. The default mode reports metadata only.
Use a separately secured directory for the DACL backup.
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)] [string]$EvidenceRoot,
    [ValidateSet('Inspect','Apply','Restore')] [string]$Mode = 'Inspect',
    [string]$BackupPath
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$ownerSid = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$allowedSids = @($ownerSid, 'S-1-5-18')
$section = [System.Security.AccessControl.AccessControlSections]::Access

function Get-CheckedItem([string]$Path) {
    $item = Get-Item -LiteralPath $Path -Force
    if ($item.PSProvider.Name -ne 'FileSystem' -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'Only ordinary filesystem items are supported.'
    }
    return $item
}

function Get-CheckedContainer([string]$Path) {
    $item = Get-CheckedItem $Path
    if (-not $item.PSIsContainer) { throw 'Expected a directory.' }
    $parent = $item.Parent
    while ($null -ne $parent) {
        $null = Get-CheckedItem $parent.FullName
        $parent = $parent.Parent
    }
    return $item
}

function Read-Dacl($Item) {
    if ($Item.PSIsContainer) { return [IO.Directory]::GetAccessControl($Item.FullName, $section) }
    return [IO.File]::GetAccessControl($Item.FullName, $section)
}

function Write-Dacl($Item, $Acl) {
    if ($Item.PSIsContainer) { [IO.Directory]::SetAccessControl($Item.FullName, $Acl) }
    else { [IO.File]::SetAccessControl($Item.FullName, $Acl) }
}

function Get-RuleSids($Acl) {
    return $Acl.GetAccessRules($true, $true, [System.Security.Principal.SecurityIdentifier])
}

function Get-DaclSignature($Acl) {
    return @((Get-RuleSids $Acl) | ForEach-Object {
        '{0}/{1}/{2}/{3}/{4}/{5}' -f $_.IdentityReference.Value, $_.AccessControlType,
            [int]$_.FileSystemRights, $_.IsInherited, $_.InheritanceFlags, $_.PropagationFlags
    } | Sort-Object)
}

function Test-PrivateDacl($Acl) {
    $rules = @(Get-RuleSids $Acl)
    $principals = @($rules | ForEach-Object { $_.IdentityReference.Value } | Sort-Object -Unique)
    if ($principals.Count -ne 2 -or @($principals | Where-Object { $_ -notin $allowedSids }).Count -gt 0) {
        return $false
    }
    foreach ($rule in $rules) {
        if ($rule.AccessControlType -ne 'Allow' -or
            ($rule.FileSystemRights -band [System.Security.AccessControl.FileSystemRights]::FullControl) -ne
                [System.Security.AccessControl.FileSystemRights]::FullControl) { return $false }
    }
    return $true
}

$root = Get-CheckedContainer $EvidenceRoot
$inputNames = @('v22-skill-holdout-12-questions.json', 'v22-skill-holdout-12-key.json')
$directoryNames = @(
    'dry-run-verify-9a56a8b', 'pilot-dry-run-96', 'pilot-final-dry-run-96',
    'pilot-local-lmstudio-dry-run-96', 'pilot-qwen38-27b-dry-run-96',
    'port1234-offline-dry-run-fd651b91'
)
$prefix = $root.FullName.TrimEnd('\') + '\'
$targets = [ordered]@{}
foreach ($name in $inputNames + $directoryNames) {
    $start = Get-CheckedItem (Join-Path $root.FullName $name)
    if ($start.PSIsContainer -ne ($name -in $directoryNames)) { throw 'Unexpected target type.' }
    $queue = New-Object 'System.Collections.Generic.Queue[string]'
    $queue.Enqueue($start.FullName)
    while ($queue.Count -gt 0) {
        $item = Get-CheckedItem ($queue.Dequeue())
        if (-not $item.FullName.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
            throw 'Target is outside the named evidence root.'
        }
        $relative = $item.FullName.Substring($prefix.Length)
        $targets[$relative] = $item
        if ($item.PSIsContainer) {
            foreach ($child in Get-ChildItem -LiteralPath $item.FullName -Force) { $queue.Enqueue($child.FullName) }
        }
        if ($targets.Count -gt 1000) { throw 'Unexpectedly large evidence tree; inspect it separately.' }
    }
}

if ($Mode -ne 'Inspect') {
    if (-not $BackupPath) { throw 'An explicit backup file path is required.' }
    $safeParent = Get-CheckedContainer (Split-Path -Parent $BackupPath)
    if ($safeParent.FullName -eq $root.FullName -or
        $safeParent.FullName.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw 'The backup must live outside the evidence tree.'
    }
    if (-not (Test-PrivateDacl (Read-Dacl $safeParent))) {
        throw 'The backup directory must grant full control only to the current owner and SYSTEM.'
    }
    $file = Join-Path $safeParent.FullName (Split-Path -Leaf $BackupPath)
}

if ($Mode -eq 'Apply') {
    $rows = @(foreach ($relative in $targets.Keys) {
        $acl = Read-Dacl $targets[$relative]
        [pscustomobject]@{ Relative = $relative; Dacl = $acl.GetSecurityDescriptorSddlForm($section) }
    })
    $backup = [ordered]@{ Version = 1; EvidenceRoot = $root.FullName; OwnerSid = $ownerSid; Items = $rows }
    $json = $backup | ConvertTo-Json -Depth 5
    $bytes = [Text.Encoding]::UTF8.GetBytes($json)
    $stream = [IO.File]::Open($file, 'CreateNew', 'Write', 'None')
    try { $stream.Write($bytes, 0, $bytes.Length); $stream.Flush($true) }
    finally { $stream.Dispose() }
    foreach ($item in $targets.Values) {
        $acl = Read-Dacl $item
        $acl.SetAccessRuleProtection($true, $false)
        foreach ($rule in @(Get-RuleSids $acl)) { $acl.RemoveAccessRuleSpecific($rule) }
        $inheritance = [System.Security.AccessControl.InheritanceFlags]::None
        if ($item.PSIsContainer) {
            $inheritance = [System.Security.AccessControl.InheritanceFlags]'ContainerInherit,ObjectInherit'
        }
        foreach ($sid in $allowedSids) {
            $identity = [System.Security.Principal.SecurityIdentifier]::new($sid)
            $rule = [System.Security.AccessControl.FileSystemAccessRule]::new(
                $identity, [System.Security.AccessControl.FileSystemRights]::FullControl,
                $inheritance, [System.Security.AccessControl.PropagationFlags]::None,
                [System.Security.AccessControl.AccessControlType]::Allow)
            $acl.AddAccessRule($rule)
        }
        Write-Dacl $item $acl
        if (-not (Test-PrivateDacl (Read-Dacl $item))) {
            throw 'ACL verification failed. Use the saved rollback with the same paths.'
        }
    }
}

if ($Mode -eq 'Restore') {
    $backupItem = Get-CheckedItem $file
    if ($backupItem.PSIsContainer -or -not (Test-PrivateDacl (Read-Dacl $backupItem))) {
        throw 'Expected the protected backup file from Apply.'
    }
    $backup = Get-Content -LiteralPath $file -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($backup.Version -ne 1 -or $backup.EvidenceRoot -ne $root.FullName -or
        $backup.OwnerSid -ne $ownerSid -or @($backup.Items).Count -ne $targets.Count) {
        throw 'Backup does not describe the current evidence tree and account.'
    }
    $saved = @{}
    foreach ($row in $backup.Items) {
        if (-not $targets.Contains($row.Relative) -or $saved.ContainsKey($row.Relative)) {
            throw 'Unexpected or duplicate item in backup.'
        }
        $descriptor = [System.Security.AccessControl.RawSecurityDescriptor]::new([string]$row.Dacl)
        if ($null -eq $descriptor.DiscretionaryAcl) { throw 'Backup contains an unrestricted DACL.' }
        $saved[$row.Relative] = $row.Dacl
    }
    foreach ($relative in $targets.Keys) {
        $item = $targets[$relative]
        $acl = Read-Dacl $item
        $original = [System.Security.AccessControl.RawSecurityDescriptor]::new([string]$saved[$relative])
        $protected = [bool]($original.ControlFlags -band [System.Security.AccessControl.ControlFlags]::DiscretionaryAclProtected)
        $acl.SetSecurityDescriptorSddlForm($saved[$relative], $section)
        $expectedRules = (Get-DaclSignature $acl) -join '|'
        if (-not $protected) {
            # Restore explicit rules and let Windows regenerate inherited ACEs from the parent.
            $acl.SetAccessRuleProtection($true, $false)
            $acl.SetAccessRuleProtection($false, $false)
        }
        Write-Dacl $item $acl
        $restored = Read-Dacl $item
        if ($restored.AreAccessRulesProtected -ne $protected -or
            ((Get-DaclSignature $restored) -join '|') -ne $expectedRules) {
            throw "Restored DACL differs from backup for $relative; review before proceeding."
        }
    }
}

foreach ($relative in $targets.Keys) {
    $acl = Read-Dacl $targets[$relative]
    [pscustomobject]@{
        Relative = $relative
        Protected = $acl.AreAccessRulesProtected
        OwnerAndSystemOnly = (Test-PrivateDacl $acl)
        Principals = @((Get-RuleSids $acl) | ForEach-Object { $_.IdentityReference.Value } | Sort-Object -Unique)
    }
}
