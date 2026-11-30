"""Native Windows round trip using dummy names and content only."""

import shutil
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest


class PilotAclTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("powershell.exe"), "Windows PowerShell required")
    def test_scope_contents_and_rollback(self):
        script = Path(__file__).resolve().parents[1] / "scripts" / "protect_local_pilot_acl.ps1"
        with TemporaryDirectory() as tmp:
            temp = Path(tmp)
            data = temp / "evidence"
            data.mkdir()
            backup = temp / "restricted"
            backup.mkdir()
            for filename in ("v22-skill-holdout-12-key.json", "v22-skill-holdout-12-questions.json"):
                (data / filename).write_text("synthetic", encoding="ascii")
            for name in ("dry-run-verify-9a56a8b", "pilot-dry-run-96", "pilot-final-dry-run-96",
                         "pilot-local-lmstudio-dry-run-96", "pilot-qwen38-27b-dry-run-96",
                         "port1234-offline-dry-run-fd651b91"):
                (data / name).mkdir()
                (data / name / "responses.jsonl").write_text("synthetic", encoding="ascii")
            unrelated = data / "public.txt"
            unrelated.write_text("public", encoding="ascii")
            ps = temp / "test.ps1"
            ps.write_text(r"""
param($Script,$Data,$Backup)
$ErrorActionPreference = 'Stop'
$before = ([IO.File]::GetAccessControl((Join-Path $Data 'public.txt'))).GetSecurityDescriptorSddlForm('Access')
$s = [System.Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$acl = [IO.Directory]::GetAccessControl($Backup, 'Access')
$acl.SetSecurityDescriptorSddlForm("D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;$s)", 'Access')
$acl.SetAccessRuleProtection($true,$false)
[IO.Directory]::SetAccessControl($Backup, $acl)
$saved = Join-Path $Backup 'rollback.json'
$inspection = @(& $Script -EvidenceRoot $Data)
if ($inspection.Count -ne 14) { throw 'Wrong initial scope' }
$applied = @(& $Script -EvidenceRoot $Data -Mode Apply -BackupPath $saved)
if (@($applied | Where-Object {-not $_.Protected -or -not $_.OwnerAndSystemOnly}).Count) {throw 'DACL unchanged'}
$restored = @(& $Script -EvidenceRoot $Data -Mode Restore -BackupPath $saved)
if ($restored.Count -ne $inspection.Count) { throw 'Wrong restore scope' }
if (([IO.File]::GetAccessControl((Join-Path $Data 'public.txt'))).GetSecurityDescriptorSddlForm('Access') -ne $before) { throw 'Unrelated ACL changed' }
""", encoding="ascii")
            result = subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                 str(ps), str(script), str(data), str(backup)],
                capture_output=True, text=True, timeout=30,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual((data / "v22-skill-holdout-12-key.json").read_bytes(), b"synthetic")
            self.assertEqual(unrelated.read_text(encoding="ascii"), "public")
