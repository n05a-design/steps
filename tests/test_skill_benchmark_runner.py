"""End-to-end API contract and regression tests for scripts/run_skill_benchmark_pilot.py.

Covers all 22 contract points of ABCD-012 plus ABCD-002 (C6/Am7/C & Csus2/Gsus4)
and ABCD-003 (KnowledgeSource.source_id & rights enforcement).
All mock API responses are strictly synthetic technical test fixtures.
"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from scripts import run_skill_benchmark_pilot as runner


def _make_questions(tmp: Path, n: int = 1) -> Path:
    p = tmp / f"holdout_{n}.json"
    p.write_text(
        json.dumps([{"id": f"HQ-{i:02d}", "prompt": f"Test question {i}"} for i in range(1, n + 1)]),
        encoding="utf-8",
    )
    return p


def _stop_response(text: str, prompt_tokens: int = 100, completion_tokens: int = 50, reasoning_tokens: int = 20, model: str | None = None) -> dict:
    return {
        "model": model or runner.DEFAULT_CLOUD_MODEL,
        "choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": text}}],
        "usage": {
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "completion_tokens_details": {"reasoning_tokens": reasoning_tokens},
        },
    }


def _tool_call_response(call_id: str, name: str, arguments: str, prompt_tokens: int = 120, completion_tokens: int = 40, model: str | None = None) -> dict:
    return {
        "model": model or runner.DEFAULT_CLOUD_MODEL,
        "choices": [{
            "finish_reason": "tool_calls",
            "message": {
                "role": "assistant",
                "content": None,
                "tool_calls": [{"id": call_id, "type": "function", "function": {"name": name, "arguments": arguments}}],
            },
        }],
        "usage": {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens},
    }


class SkillBenchmarkContractTest(unittest.TestCase):
    # ABCD-002: ChordCandidate.symbol() & ambiguous C6/Am7/C and Csus2/Gsus4
    def test_abcd_002_chord_serialization_c6_am7_and_sus2_sus4(self):
        disp = runner.ArmToolDispatcher("D")
        res_c6 = disp.call("recognize_chord_midi", {"midi_notes": [48, 52, 55, 57], "convention": "INT"})
        # Must be strictly JSON-serializable (no bound method objects)
        roundtrip = json.loads(json.dumps(res_c6))
        symbols = [c["symbol"] for c in roundtrip["candidates"]]
        self.assertIn("C6", symbols)
        self.assertIn("Am7/C", symbols)
        self.assertTrue(roundtrip["ambiguous"])
        self.assertEqual(roundtrip["actual_bass_midi"], 48)
        self.assertIn("bass_role", roundtrip["candidates"][0])
        self.assertIn("figured_bass", roundtrip["candidates"][0])

        res_sus = disp.call("recognize_chord_midi", {"midi_notes": [48, 50, 55], "convention": "INT"})
        sus_symbols = [c["symbol"] for c in json.loads(json.dumps(res_sus))["candidates"]]
        self.assertIn("Csus2", sus_symbols)
        self.assertIn("Gsus4/C", sus_symbols)
        self.assertTrue(res_sus["ambiguous"])

    # ABCD-003: KnowledgeSource.source_id, claims, statuses & rights guard
    def test_abcd_003_knowledge_serialization_and_rights_guard(self):
        disp = runner.ArmToolDispatcher("C")
        res = disp.call("knowledge_query", {"query": "ii-V-I", "convention": "INT"})
        self.assertEqual(res["status"], "GROUNDED")
        self.assertTrue(res["found"])
        self.assertTrue(all(s["source_id"] is not None for s in res["sources"]))
        self.assertTrue(all(s["rights_status"] == "approved" for s in res["sources"]))
        self.assertTrue(len(res["claims"]) >= 1 and res["claims"][0]["claim_id"])

        res_amb = disp.call("knowledge_query", {"query": "B"})
        self.assertEqual(res_amb["status"], "AMBIGUOUS_REJECTION")
        res_none = disp.call("knowledge_query", {"query": "nonexistent_topic_xyz"})
        self.assertEqual(res_none["status"], "NO_EVIDENCE")

        # Rights guard strips unapproved sources
        class _FakeSource:
            source_id = "UNAPPROVED-1"
            title = "Restricted"
            authors = ["X"]
            url = None
            locator = "p. 1"
            rights_status = "restricted"
            is_product_source = False

        class _FakeResult:
            found = True
            status = "GROUNDED"
            explanation = "Secret"
            claims = []
            sources = [_FakeSource()]
            alternatives = ()

        guarded = runner.serialize_knowledge_result(_FakeResult())
        self.assertEqual(guarded["status"], "RESTRICTED_LOCAL")
        self.assertFalse(guarded["found"])
        self.assertEqual(guarded["sources"], [])

    # ABCD-012 (points 1-9, 12, 15): Distinct arm payloads, tool schemas, real multi-round tool calls, reasoning billing
    def test_abcd_012_distinct_arm_payloads_tool_loop_and_reasoning_billing(self):
        captured_payloads = []
        tool_call_counts = {}

        def mock_transport(payload: dict, api_key: str) -> dict:
            captured_payloads.append(json.loads(json.dumps(payload)))
            sys_msg = payload["messages"][0]["content"]
            tools = [t["function"]["name"] for t in payload.get("tools", [])]
            has_tool_reply = any(m.get("role") == "tool" for m in payload["messages"])

            # Arm D: perform 2 tool rounds (knowledge_query then recognize_chord_midi), then stop
            if "recognize_chord_midi" in tools:
                tool_replies = [m for m in payload["messages"] if m.get("role") == "tool"]
                if len(tool_replies) == 0:
                    return _tool_call_response("tc_1", "knowledge_query", json.dumps({"query": "ii-V-I", "convention": "INT"}))
                if len(tool_replies) == 1:
                    return _tool_call_response("tc_2", "recognize_chord_midi", json.dumps({"midi_notes": [48, 52, 55, 57]}))
                # Verify tool results were actually serialized and returned to model
                c_res = json.loads(tool_replies[0]["content"])
                d_res = json.loads(tool_replies[1]["content"])
                self.assertEqual(c_res["status"], "GROUNDED")
                self.assertIn("C6", [c["symbol"] for c in d_res["candidates"]])
                return _stop_response("Final Arm D answer", prompt_tokens=300, completion_tokens=100, reasoning_tokens=60)

            # Arm C: 1 tool round (knowledge_query)
            if "knowledge_query" in tools and not has_tool_reply:
                return _tool_call_response("tc_c1", "knowledge_query", json.dumps({"query": "ii-V-I", "convention": "INT"}))

            return _stop_response(f"Final answer tools={tools}", prompt_tokens=100, completion_tokens=100, reasoning_tokens=80)

        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            q_file = _make_questions(tmp_path, n=1)
            out_dir = tmp_path / "live_run"
            summary = runner.run_pilot(
                q_file, out_dir, dry_run=False, provider="openai", repeats=1, ceiling_usd=6.0,
                transport=mock_transport, api_key_override="test-only-dummy",
            )
            self.assertEqual(summary["status"], "COMPLETED")
            self.assertEqual(summary["planned"], 4)
            self.assertEqual(summary["completed_clean"], 4)

            # Verify Arm A/B have NO tools, Arm C has ONLY knowledge_query, Arm D has both
            first_calls = [p for p in captured_payloads if len(p["messages"]) == 2]
            self.assertEqual(len(first_calls), 4)
            self.assertNotIn("tools", first_calls[0])  # Arm A
            self.assertNotIn("tools", first_calls[1])  # Arm B
            self.assertNotEqual(first_calls[0]["messages"][0]["content"], first_calls[1]["messages"][0]["content"])
            self.assertEqual([t["function"]["name"] for t in first_calls[2]["tools"]], ["knowledge_query"])
            self.assertEqual([t["function"]["name"] for t in first_calls[3]["tools"]], ["knowledge_query", "recognize_chord_midi"])

            # Verify ABCD-005: reasoning_tokens are NOT double-billed!
            cc = runner.CostController(is_local=False)
            expected_billed = round(cc.estimate_cost(summary["total_input_tokens"], summary["total_completion_tokens"]), 6)
            self.assertAlmostEqual(summary["billed_usd"], expected_billed, places=6)
            self.assertGreater(summary["total_reasoning_tokens_subset"], 0)

    # ABCD-012 (points 10, 11, 13): Forbidden tool call, bad tool args, tool-round limit exceeded
    def test_abcd_012_forbidden_tool_bad_args_and_tool_limit(self):
        def bad_tool_transport(payload: dict, api_key: str) -> dict:
            tools = [t["function"]["name"] for t in payload.get("tools", [])]
            tool_replies = [m for m in payload["messages"] if m.get("role") == "tool"]
            if tools == ["knowledge_query"] and len(tool_replies) == 0:
                # Arm C tries to call forbidden recognize_chord_midi
                return _tool_call_response("tc_forb", "recognize_chord_midi", json.dumps({"midi_notes": [60, 64, 67]}))
            if "recognize_chord_midi" in tools:
                if len(tool_replies) == 0:
                    # Bad arguments (out of range MIDI note)
                    return _tool_call_response("tc_bad", "recognize_chord_midi", json.dumps({"midi_notes": [999]}))
                # Keep requesting tools forever to trigger TOOL_LIMIT_EXCEEDED
                return _tool_call_response(f"tc_loop_{len(tool_replies)}", "knowledge_query", json.dumps({"query": "ii-V-I"}))
            return _stop_response("ok")

        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            q_file = _make_questions(tmp_path, n=1)
            out_dir = tmp_path / "out"
            summary = runner.run_pilot(
                q_file, out_dir, dry_run=False, provider="openai", repeats=1, max_tool_rounds=2,
                transport=bad_tool_transport, api_key_override="test-only-dummy",
            )
            # Arm D hit TOOL_LIMIT_EXCEEDED -> overall run MUST NOT be COMPLETED!
            self.assertEqual(summary["status"], "PARTIAL")
            rows = [json.loads(l) for l in (out_dir / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
            by_arm = {r["arm"]: r for r in rows}
            self.assertEqual(by_arm["C"]["tool_calls"][0]["status"], "REJECTED")
            self.assertEqual(by_arm["C"]["tool_calls"][0]["result"]["error_type"], "PermissionError")
            self.assertEqual(by_arm["D"]["tool_calls"][0]["status"], "REJECTED")
            self.assertEqual(by_arm["D"]["tool_calls"][0]["result"]["error_type"], "ValueError")
            self.assertEqual(by_arm["D"]["status"], "TOOL_LIMIT_EXCEEDED")

    # ABCD-012 (points 14, 19, 20, 21): Budget exhaustion mid-chain, finish_reason=length, network drop uncertain billing
    def test_abcd_012_budget_length_and_network_uncertain_billing(self):
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            q_file = _make_questions(tmp_path, n=1)

            # 1) Budget exhaustion (cloud provider)
            s_budget = runner.run_pilot(
                q_file, tmp_path / "b_out", dry_run=False, provider="openai", repeats=1,
                ceiling_usd=0.504, safety_reserve_usd=0.50,
                transport=lambda p, k: _stop_response("x"), api_key_override="dummy",
            )
            self.assertEqual(s_budget["status"], "BUDGET_EXHAUSTED")

            # 2) finish_reason=length & network failure -> never COMPLETED
            call_i = {"n": 0}
            def flaky_transport(payload: dict, api_key: str) -> dict:
                call_i["n"] += 1
                if call_i["n"] == 1:
                    return {"model": runner.DEFAULT_CLOUD_MODEL, "choices": [{"finish_reason": "length", "message": {"role": "assistant", "content": "cut off"}}], "usage": {"prompt_tokens": 50, "completion_tokens": 1200}}
                if call_i["n"] == 2:
                    raise TimeoutError("simulated socket drop")
                return _stop_response("ok")

            s_flaky = runner.run_pilot(
                q_file, tmp_path / "f_out", dry_run=False, provider="openai", repeats=1,
                transport=flaky_transport, api_key_override="dummy",
            )
            self.assertEqual(s_flaky["status"], "PARTIAL")
            self.assertGreater(s_flaky["uncertain_reserved_usd"], 0.0)
            rows = [json.loads(l) for l in (tmp_path / "f_out" / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(rows[0]["status"], "INCOMPLETE_LENGTH")
            self.assertEqual(rows[1]["status"], "NETWORK_UNCERTAIN_BILLING")

    # ABCD-012 (points 16, 17, 18, 22): Dry-run isolation, config mismatch, corrupt JSONL, blinding preserves human review
    def test_abcd_012_dry_run_isolation_config_mismatch_corrupt_jsonl_and_blinding(self):
        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            q_file = _make_questions(tmp_path, n=12)
            dry_dir = tmp_path / "dry"

            # Dry-run produces 96 synthetic records with $0.00 billed_usd
            s_dry = runner.run_pilot(q_file, dry_dir, dry_run=True, repeats=2, ceiling_usd=6.0)
            self.assertEqual(s_dry["status"], "DRY_RUN_COMPLETE")
            self.assertEqual(s_dry["planned"], 96)
            self.assertEqual(s_dry["billed_usd"], 0.0)

            # Live run into same dry-run directory MUST fail with CONFIG_MISMATCH
            s_mix = runner.run_pilot(
                q_file, dry_dir, dry_run=False, provider="openai", repeats=2, ceiling_usd=6.0,
                transport=lambda p, k: _stop_response("ok"), api_key_override="dummy",
            )
            self.assertEqual(s_mix["status"], "CONFIG_MISMATCH")

            # Live run with different repeats into existing live dir -> CONFIG_MISMATCH
            live_dir = tmp_path / "live"
            q1 = _make_questions(tmp_path, n=1)
            s_live = runner.run_pilot(
                q1, live_dir, dry_run=False, provider="openai", repeats=1,
                transport=lambda p, k: _stop_response("ok"), api_key_override="dummy",
            )
            self.assertEqual(s_live["status"], "COMPLETED")
            s_mismatch = runner.run_pilot(
                q1, live_dir, dry_run=False, provider="openai", repeats=2,
                transport=lambda p, k: _stop_response("ok"), api_key_override="dummy",
            )
            self.assertEqual(s_mismatch["status"], "CONFIG_MISMATCH")

            # Blinding: verify no 'arm' or 'tool_calls' in blinded matrix, and human review is preserved on re-export
            m_path = live_dir / "blinded_review_matrix.json"
            matrix = json.loads(m_path.read_text(encoding="utf-8"))
            self.assertTrue(all("arm" not in e and "tool_calls" not in e for e in matrix["entries"]))
            matrix["entries"][0]["independent_human_review"]["status"] = "REVIEWED"
            matrix["entries"][0]["independent_human_review"]["reviewer"] = "Human Expert"
            m_path.write_text(json.dumps(matrix, indent=2), encoding="utf-8")
            rows = [json.loads(l) for l in (live_dir / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
            runner.export_blinded_review(rows, live_dir)
            matrix_after = json.loads(m_path.read_text(encoding="utf-8"))
            reviewed = [e for e in matrix_after["entries"] if e["independent_human_review"]["status"] == "REVIEWED"]
            self.assertEqual(len(reviewed), 1)
            self.assertEqual(reviewed[0]["independent_human_review"]["reviewer"], "Human Expert")

            # Corrupt JSONL line must fail with ERROR
            with (live_dir / "responses.jsonl").open("a", encoding="utf-8") as fh:
                fh.write("{corrupt json\n")
            s_corrupt = runner.run_pilot(
                q1, live_dir, dry_run=False, provider="openai", repeats=1,
                transport=lambda p, k: _stop_response("ok"), api_key_override="dummy",
            )
            self.assertEqual(s_corrupt["status"], "ERROR")

    # Section 15 & Section 8 A-G: Local LM Studio provider, loopback guard, model binding, mixed rights, paired comparisons
    def test_local_lm_studio_loopback_zero_api_cost_and_integrity_guards(self):
        # Loopback enforcement: local provider must reject external URLs (no cloud fallback)
        with self.assertRaises(ValueError):
            runner.validate_loopback_url("https://api.openai.com/v1")
        with self.assertRaises(ValueError):
            runner.validate_loopback_url("http://192.168.1.50:1234/v1")
        self.assertEqual(runner.validate_loopback_url("http://127.0.0.1:1234/v1/"), "http://127.0.0.1:1234/v1")

        # Claim-level mixed approved/unapproved rights guard (Section 8 D)
        class _Src:
            def __init__(self, sid, rights):
                self.source_id = sid
                self.title = sid
                self.authors = ["A"]
                self.url = None
                self.locator = "p.1"
                self.rights_status = rights
                self.is_product_source = True

        class _Claim:
            def __init__(self, cid, cit):
                self.claim_id = cid
                self.summary = f"summary-{cid}"
                self.kind = "fact"
                self.citation = cit
                self.citations = [cit]
                self.verified = True
                self.alternative_interpretations = []

        class _MixedRes:
            found = True
            status = "GROUNDED"
            explanation = "Combined explanation containing secret unapproved text"
            alternatives = ["Secret alternative"]
            sources = [_Src("OK-1", "approved"), _Src("BAD-1", "restricted")]
            claims = [_Claim("C-OK", _Src("OK-1", "approved")), _Claim("C-BAD", _Src("BAD-1", "restricted"))]

        mixed = runner.serialize_knowledge_result(_MixedRes())
        self.assertEqual([c["claim_id"] for c in mixed["claims"]], ["C-OK"])
        self.assertNotIn("secret unapproved text", mixed["explanation"])
        self.assertEqual(mixed["alternatives"], [])

        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            q1 = _make_questions(tmp_path, n=1)

            # Strict 12q/2r/96c pilot contract rejects 1-question file (Section 8 B)
            s_strict = runner.run_pilot(q1, tmp_path / "strict", dry_run=True, enforce_pilot_contract=True)
            self.assertEqual(s_strict["status"], "CONFIG_MISMATCH")

            # Holdout SHA-256 mismatch rejected (Section 8 B)
            s_sha = runner.run_pilot(q1, tmp_path / "sha", dry_run=True, expected_questions_sha256="0" * 64)
            self.assertEqual(s_sha["status"], "CONFIG_MISMATCH")

            # Local LM Studio run: $0.00 external API cost + real paired comparisons (Section 8 F & G)
            lm_dir = tmp_path / "lm_live"
            s_lm = runner.run_pilot(
                q1, lm_dir, dry_run=False, provider="lm_studio", model="qwen3.5-4b-q4_k_m", repeats=1,
                transport=lambda p, k: _stop_response("local answer", model="qwen3.5-4b-q4_k_m"),
            )
            self.assertEqual(s_lm["status"], "COMPLETED")
            self.assertEqual(s_lm["external_api_cost_usd"], 0.0)
            self.assertEqual(s_lm["billed_usd"], 0.0)
            tech = json.loads((lm_dir / "technical_summary.json").read_text(encoding="utf-8"))
            self.assertEqual(tech["paired_comparisons"]["A->D"]["both_completed"], 1)
            self.assertEqual(len(tech["paired_comparisons"]["A->D"]["cases"]), 1)

            # Model mismatch detected (Section 8 E)
            s_mm = runner.run_pilot(
                q1, tmp_path / "lm_mm", dry_run=False, provider="lm_studio", model="qwen3.5-4b-q4_k_m", repeats=1,
                transport=lambda p, k: _stop_response("wrong model", model="some-other-model"),
            )
            self.assertEqual(s_mm["status"], "MODEL_MISMATCH")
            self.assertEqual((tmp_path / "lm_mm" / "responses.jsonl").read_bytes(), b"")

            # Context limit guard (Section 15)
            s_ctx = runner.run_pilot(
                q1, tmp_path / "lm_ctx", dry_run=False, provider="lm_studio", model="qwen3.5-4b-q4_k_m",
                repeats=1, max_context_tokens=500,
                transport=lambda p, k: _stop_response("ok", model="qwen3.5-4b-q4_k_m"),
            )
            self.assertEqual(s_ctx["status"], "ERROR")
            ctx_rows = [json.loads(l) for l in (tmp_path / "lm_ctx" / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(ctx_rows[0]["status"], "CONTEXT_EXCEEDED")

    def test_qwen38_27b_hardening_no_redirect_strict_hashes_runtime_resume_and_preflight(self):
        import urllib.error, urllib.request

        # 1) _NoRedirectHandler blocks redirects on local loopback
        handler = runner._NoRedirectHandler()
        req = urllib.request.Request("http://127.0.0.1:1234/v1/chat/completions")
        with self.assertRaises(urllib.error.HTTPError):
            handler.redirect_request(req, None, 302, "Found", {}, "https://evil.example/exfil")

        with TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            q12 = _make_questions(tmp_path, n=12)
            q12_sha = runner.sha256_file(q12)

            # 2) Strict pilot requires BOTH expected_questions_sha256 and key_sha256
            s_missing_key = runner.run_pilot(
                q12, tmp_path / "s1", dry_run=True, enforce_pilot_contract=True,
                expected_questions_sha256=q12_sha, key_sha256=None,
            )
            self.assertEqual(s_missing_key["status"], "CONFIG_MISMATCH")

            # 3) Manifest catches timeout_seconds / temperature drift on resume
            s_ok = runner.run_pilot(
                q12, tmp_path / "s2", dry_run=True, enforce_pilot_contract=True,
                expected_questions_sha256=q12_sha, key_sha256="a" * 64,
                timeout_seconds=1800, temperature=0.0,
            )
            self.assertEqual(s_ok["status"], "DRY_RUN_COMPLETE")
            s_drift = runner.run_pilot(
                q12, tmp_path / "s2", dry_run=True, enforce_pilot_contract=True,
                expected_questions_sha256=q12_sha, key_sha256="a" * 64,
                timeout_seconds=900, temperature=0.0,
            )
            self.assertEqual(s_drift["status"], "CONFIG_MISMATCH")
            self.assertIn("timeout_seconds", s_drift["mismatched_fields"])

            # 4) Runtime limit stops cleanly WITHOUT writing unexecuted cases as failed answers
            q1 = _make_questions(tmp_path, n=1)
            rt_dir = tmp_path / "rt"
            s_rt = runner.run_pilot(
                q1, rt_dir, dry_run=False, provider="lm_studio", model="qwen/qwen3.8-27b",
                repeats=1, max_runtime_seconds=0.0,
                transport=lambda p, k: _stop_response("ok", model="qwen/qwen3.8-27b"),
            )
            self.assertEqual(s_rt["status"], "RUNTIME_LIMIT_EXCEEDED")
            self.assertEqual(s_rt["recorded"], 0)
            self.assertEqual((rt_dir / "responses.jsonl").read_text(encoding="utf-8").strip(), "")

            # 5) FINAL-001: Public calibration preflight MUST FAIL if model skips tools OR passes WRONG tool arguments!
            pf_no_tools = runner.run_preflight(
                provider="lm_studio",
                model="qwen/qwen3.8-27b",
                transport=lambda p, k: _stop_response("plain text without calling tools", model="qwen/qwen3.8-27b"),
            )
            self.assertEqual(pf_no_tools["status"], "PREFLIGHT_FAILED")
            self.assertEqual(pf_no_tools["cases_tool_contract_passed"], 0)  # Even CAL-01 fails without H/B vs B/Bb distinction

            def wrong_args_transport(payload: dict, api_key: str) -> dict:
                user_text = payload["messages"][1]["content"]
                tool_replies = [m for m in payload["messages"] if m.get("role") == "tool"]
                if not tool_replies:
                    if "ii-V-I" in user_text:
                        # Wrong query: 'notation' instead of 'ii-V-I'
                        return _tool_call_response("wa1", "knowledge_query", json.dumps({"query": "notation", "convention": "INT"}), model="qwen/qwen3.8-27b")
                    if "[48, 52, 55, 57]" in user_text:
                        # Wrong MIDI notes: Csus2 [48, 50, 55] instead of [48, 52, 55, 57]
                        return _tool_call_response("wa2", "recognize_chord_midi", json.dumps({"midi_notes": [48, 50, 55]}), model="qwen/qwen3.8-27b")
                    if "nonexistent_quantum_harmony_xyz" in user_text:
                        return _tool_call_response("wa3", "knowledge_query", json.dumps({"query": "other_unknown"}), model="qwen/qwen3.8-27b")
                return _stop_response("In German H is natural and B is Bb.", model="qwen/qwen3.8-27b")

            pf_wrong_args = runner.run_preflight(
                provider="lm_studio",
                model="qwen/qwen3.8-27b",
                transport=wrong_args_transport,
            )
            self.assertEqual(pf_wrong_args["status"], "PREFLIGHT_FAILED")
            self.assertEqual(pf_wrong_args["cases_tool_contract_passed"], 1)  # Only CAL-01 passes

            # 6) FINAL-001: Public calibration preflight PASSES when exact required args & results match
            def preflight_tool_transport(payload: dict, api_key: str) -> dict:
                user_text = payload["messages"][1]["content"]
                tool_replies = [m for m in payload["messages"] if m.get("role") == "tool"]
                if not tool_replies:
                    if "ii-V-I" in user_text:
                        return _tool_call_response("pf1", "knowledge_query", json.dumps({"query": "ii-V-I", "convention": "INT"}), model="qwen/qwen3.8-27b")
                    if "[48, 52, 55, 57]" in user_text:
                        return _tool_call_response("pf2", "recognize_chord_midi", json.dumps({"midi_notes": [48, 52, 55, 57]}), model="qwen/qwen3.8-27b")
                    if "nonexistent_quantum_harmony_xyz" in user_text:
                        return _tool_call_response("pf3", "knowledge_query", json.dumps({"query": "nonexistent_quantum_harmony_xyz"}), model="qwen/qwen3.8-27b")
                return _stop_response("German H equals international B; German B equals international Bb.", model="qwen/qwen3.8-27b")

            pf_ok = runner.run_preflight(
                provider="lm_studio",
                model="qwen/qwen3.8-27b",
                transport=preflight_tool_transport,
            )
            self.assertEqual(pf_ok["status"], "PREFLIGHT_PASS")
            self.assertTrue(pf_ok["is_calibration_only"])
            self.assertTrue(pf_ok["tool_contract_all_ok"])
            self.assertEqual(pf_ok["cases_tool_contract_passed"], 4)
            self.assertEqual(pf_ok["musical_review_status"], "PENDING_HUMAN_REVIEW")

            # 7) FINAL-002..012: Multi-shard GGUF, strict live key file check, stale lock, foreign record, missing model, Latin square, human review scoring
            q12 = _make_questions(tmp_path, n=12)
            q12_sha = runner.sha256_file(q12)
            k12 = tmp_path / "private_key.json"
            k12.write_text(json.dumps([{"id": f"HQ-{i:02d}", "criteria": ["secret"]} for i in range(1, 13)]), encoding="utf-8")
            k12_sha = runner.sha256_file(k12)
            shard1 = tmp_path / "qwen3.8-27b-00001-of-00002.gguf"
            shard2 = tmp_path / "qwen3.8-27b-00002-of-00002.gguf"
            shard1.write_bytes(b"SHARD1-V1")
            shard2.write_bytes(b"SHARD2-V1")

            # FINAL-003: Strict LIVE pilot without verify_key_file MUST fail
            s_no_kf = runner.run_pilot(
                q12, tmp_path / "live_nokf", dry_run=False, enforce_pilot_contract=True,
                expected_questions_sha256=q12_sha, key_sha256=k12_sha,
                verify_key_file=None,
                transport=lambda p, k: _stop_response("ok", model="qwen/qwen3.8-27b"),
            )
            self.assertEqual(s_no_kf["status"], "CONFIG_MISMATCH")

            # FINAL-002: Multi-shard GGUF swap detected
            gguf_dir = tmp_path / "gguf_run"
            s1 = runner.run_pilot(
                q12, gguf_dir, dry_run=True, enforce_pilot_contract=True,
                expected_questions_sha256=q12_sha, key_sha256=k12_sha,
                verify_key_file=k12, gguf_paths=[shard1, shard2],
            )
            self.assertEqual(s1["status"], "DRY_RUN_COMPLETE")
            shard2.write_bytes(b"SHARD2-V2-TAMPERED")
            s2 = runner.run_pilot(
                q12, gguf_dir, dry_run=True, enforce_pilot_contract=True,
                expected_questions_sha256=q12_sha, key_sha256=k12_sha,
                verify_key_file=k12, gguf_paths=[shard1, shard2],
            )
            self.assertEqual(s2["status"], "CONFIG_MISMATCH")
            self.assertIn("runtime_metadata", s2["mismatched_fields"])

            # FINAL-005: Stale lock recovery when PID is dead
            stale_dir = tmp_path / "stale_lock"
            stale_dir.mkdir()
            (stale_dir / "runner.lock").write_text(json.dumps({"pid": 99999999, "created_utc": "2026-01-01T00:00:00Z"}), encoding="utf-8")
            q1 = _make_questions(tmp_path, n=1)
            s_stale = runner.run_pilot(q1, stale_dir, dry_run=True, repeats=1)
            self.assertEqual(s_stale["status"], "DRY_RUN_COMPLETE")
            self.assertTrue(s_stale["stale_lock_recovered"])

            # FINAL-004: Foreign run_id in responses.jsonl rejected on resume
            rows = [json.loads(l) for l in (stale_dir / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
            rows[0]["run_id"] = "foreign-run-999"
            (stale_dir / "responses.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
            s_foreign = runner.run_pilot(q1, stale_dir, dry_run=True, repeats=1)
            self.assertEqual(s_foreign["status"], "CONFIG_MISMATCH")

            # FINAL-007: Missing 'model' field in API response fails with MODEL_IDENTITY_MISSING
            s_nomodel = runner.run_pilot(
                q1, tmp_path / "nomodel", dry_run=False, provider="lm_studio", model="qwen/qwen3.8-27b", repeats=1,
                transport=lambda p, k: {"choices": [{"finish_reason": "stop", "message": {"role": "assistant", "content": "hi"}}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}},
            )
            self.assertEqual(s_nomodel["status"], "MODEL_IDENTITY_MISSING")
            self.assertEqual((tmp_path / "nomodel" / "responses.jsonl").read_bytes(), b"")

            # FINAL-009 & FINAL-010: Balanced Latin-square plan & human review scoring
            plan_ls = runner.build_plan([{"id": f"Q{i}", "prompt": "p"} for i in range(4)], repeats=1, arm_order_mode="latin_square")
            first_arms = [plan_ls[i * 4]["arm"] for i in range(4)]
            self.assertEqual(first_arms, ["A", "B", "C", "D"])

            rev_dir = tmp_path / "rev_score"
            runner.run_pilot(
                q1, rev_dir, dry_run=False, provider="lm_studio", model="qwen/qwen3.8-27b", repeats=1,
                transport=lambda p, k: _stop_response("ok", model="qwen/qwen3.8-27b"),
            )
            m_path = rev_dir / "blinded_review_matrix.json"
            mat = json.loads(m_path.read_text(encoding="utf-8"))
            for idx, entry in enumerate(mat["entries"]):
                entry["independent_human_review"]["status"] = "REVIEWED"
                entry["independent_human_review"]["reviewer"] = "Musician A"
                entry["independent_human_review"]["decision"] = "PASS"
                for f in runner.RUBRIC_FIELDS:
                    entry["independent_human_review"]["rubric"][f] = False if f == "unsupported_claims_detected" else (3 + (idx % 2))
            m_path.write_text(json.dumps(mat, indent=2), encoding="utf-8")
            scored = runner.score_blinded_reviews(rev_dir)
            self.assertTrue(scored["human_evaluation_complete"])
            self.assertEqual(scored["paired_human_comparisons"]["A->D"]["both_human_reviewed_valid"], 1)

            # GAP-002 negative tests: incomplete rubric -> not complete; dry-run dir -> ValueError; tampered key -> ValueError
            mat["entries"][0]["independent_human_review"]["rubric"]["musical_correctness"] = 99  # out of 0..5 range
            m_path.write_text(json.dumps(mat, indent=2), encoding="utf-8")
            scored_bad = runner.score_blinded_reviews(rev_dir)
            self.assertFalse(scored_bad["human_evaluation_complete"])
            self.assertTrue(scored_bad["validation_errors"])

            with self.assertRaises(ValueError):
                runner.score_blinded_reviews(gguf_dir)  # dry-run excluded

            ub_path = rev_dir / "unblinding_key.json"
            ub_path.write_text(ub_path.read_text(encoding="utf-8") + " ", encoding="utf-8")
            with self.assertRaises(ValueError):
                runner.score_blinded_reviews(rev_dir)  # tampered unblinding key SHA-256

    def test_local_runtime_stop_and_export_failure_resume_without_duplicate_requests(self):
        from unittest.mock import patch

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            questions = root / "questions.json"
            questions.write_text(json.dumps([{"id": "PUBLIC-SYNTH", "prompt": "Test."}]), encoding="utf-8")
            out = root / "out"
            calls = []

            def transport(payload, _key):
                calls.append(payload)
                if len(calls) == 2:
                    raise TimeoutError("synthetic timeout")
                if len(calls) == 3:
                    return {"model": "unexpected-model"}
                return {
                    "model": runner.DEFAULT_LOCAL_MODEL,
                    "choices": [{"finish_reason": "stop", "message": {"content": "Fis\u2028Ges"}}],
                }

            kwargs = {"dry_run": False, "repeats": 1, "transport": transport}
            first = runner.run_pilot(questions, out, **kwargs)
            self.assertEqual(first["status"], "SERVER_UNREACHABLE")
            self.assertEqual(first["transport_failure_type"], "TIMEOUT")
            self.assertEqual(first["recorded"], 1)
            mismatch = runner.run_pilot(questions, out, **kwargs)
            self.assertEqual(mismatch["status"], "MODEL_MISMATCH")
            self.assertEqual(mismatch["recorded"], 1)
            journal = out / "responses.jsonl"
            with patch.object(runner, "export_blinded_review", side_effect=PermissionError("locked")):
                second = runner.run_pilot(questions, out, **kwargs)
            self.assertEqual(second["status"], "EXPORT_FAILED")
            self.assertEqual(second["recorded"], 4)
            self.assertEqual(len(calls), 6)
            before = journal.read_bytes()
            third = runner.run_pilot(questions, out, **kwargs)
            self.assertEqual(third["status"], "COMPLETED")
            self.assertEqual(len(calls), 6)
            self.assertEqual(journal.read_bytes(), before)
            journal.write_bytes(before.rstrip(b"\n"))
            fourth = runner.run_pilot(questions, out, **kwargs)
            self.assertEqual(fourth["status"], "ERROR")
            self.assertIn("unterminated", fourth["reason"])
            self.assertEqual(len(calls), 6)

    def test_gap_001_native_two_process_stale_lock_race(self):
        import subprocess, sys
        with TemporaryDirectory() as tmp:
            lock_path = Path(tmp) / "runner.lock"
            # Seed a dead-PID stale lock
            lock_path.write_text(json.dumps({"pid": 99999999, "token": "dead", "created_utc": "2026-01-01T00:00:00Z"}), encoding="utf-8")
            worker_code = (
                "import json, sys, time; from pathlib import Path; "
                "sys.path.insert(0, '.'); from scripts import run_skill_benchmark_pilot as r; "
                "lp = Path(sys.argv[1]); ok, stale, msg, tok = r._acquire_runner_lock(lp); "
                "print(json.dumps({'ok': ok, 'stale': stale})); sys.stdout.flush(); "
                "time.sleep(0.6) if ok else None; "
                "r._release_runner_lock(lp, tok) if ok else None"
            )
            p1 = subprocess.Popen([sys.executable, "-B", "-c", worker_code, str(lock_path)], stdout=subprocess.PIPE, text=True)
            p2 = subprocess.Popen([sys.executable, "-B", "-c", worker_code, str(lock_path)], stdout=subprocess.PIPE, text=True)
            out1, _ = p1.communicate(timeout=10)
            out2, _ = p2.communicate(timeout=10)
            r1, r2 = json.loads(out1.strip()), json.loads(out2.strip())
            # Exactly ONE of the two concurrent processes must win the lock while the other is rejected!
            self.assertEqual(int(r1["ok"]) + int(r2["ok"]), 1)
            self.assertFalse(lock_path.exists())


if __name__ == "__main__":
    unittest.main()
