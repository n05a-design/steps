import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import run_skill_benchmark_pilot as runner


class SkillBenchmarkRunnerTest(unittest.TestCase):
    def test_arm_tool_isolation_and_read_only_tools(self):
        for arm in ("A", "B"):
            disp = runner.ArmToolDispatcher(arm)
            with self.assertRaises(PermissionError):
                disp.call("knowledge_query", {"query": "ii-V-I"})
            with self.assertRaises(PermissionError):
                disp.call("recognize_chord_midi", {"midi_notes": [48, 52, 55, 57]})

        disp_c = runner.ArmToolDispatcher("C")
        res_c = disp_c.call("knowledge_query", {"query": "ii-V-I", "convention": "INT"})
        self.assertTrue(res_c["found"])
        with self.assertRaises(PermissionError):
            disp_c.call("recognize_chord_midi", {"midi_notes": [48, 52, 55, 57]})

        disp_d = runner.ArmToolDispatcher("D")
        res_d = disp_d.call("recognize_chord_midi", {"midi_notes": [48, 52, 55, 57]})
        self.assertGreaterEqual(len(res_d["candidates"]), 2)

    def test_cost_controller_enforces_ceiling_and_reserve(self):
        cc = runner.CostController(ceiling_usd=6.0, safety_reserve_usd=0.5)
        self.assertTrue(cc.can_afford(4000, 1500))
        cc.spent_usd = 5.499
        self.assertFalse(cc.can_afford(4000, 1500))

    def test_dry_run_96_records_resume_and_blinding(self):
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            q_file = tmp_path / "holdout_12.json"
            q_file.write_text(
                json.dumps({"questions": [{"id": f"HQ-{i:02d}", "question": f"Q{i}"} for i in range(1, 13)]}),
                encoding="utf-8",
            )
            out_dir = tmp_path / "out"
            s1 = runner.run_pilot(q_file, out_dir, dry_run=True, repeats=2, ceiling_usd=6.0)
            self.assertEqual(s1["status"], "DRY_RUN_COMPLETE")
            self.assertEqual(s1["planned"], 96)
            self.assertEqual(s1["recorded"], 96)

            # Resume must not duplicate records
            s2 = runner.run_pilot(q_file, out_dir, dry_run=True, repeats=2, ceiling_usd=6.0)
            self.assertEqual(s2["recorded"], 96)
            lines = (out_dir / "responses.jsonl").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 96)

            # Blinded review matrix must not contain 'arm'
            matrix = json.loads((out_dir / "blinded_review_matrix.json").read_text(encoding="utf-8"))
            self.assertEqual(matrix["count"], 96)
            self.assertTrue(all("arm" not in entry for entry in matrix["entries"]))
            key = json.loads((out_dir / "unblinding_key.json").read_text(encoding="utf-8"))
            self.assertEqual(key["count"], 96)


if __name__ == "__main__":
    unittest.main()
