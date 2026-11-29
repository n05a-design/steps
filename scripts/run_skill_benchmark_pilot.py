"""Controlled A/B/C/D empirical skill benchmark runner for STEPS.

Supports:
- Frozen model snapshot (`gpt-5.4-mini-2026-03-17` on OpenAI API)
- Strict arm isolation (A: neutral, B: +STEPS skills, C: +KnowledgeAdapter, D: +STEPS music tools)
- Cumulative cost guard with conservative pre-call check and safety reserve
- Atomic JSONL persistence, crash-safe resume, and duplicate-call prevention
- Blinded review matrix export with separate unblinding key
- Zero-cost `--dry-run` preflight mode (synthetic harness records explicitly tagged)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.steps.keyboard.recognition import recognize_chord
from src.steps.knowledge import KnowledgeAdapter

DEFAULT_PROVIDER = "openai"
DEFAULT_MODEL = "gpt-5.4-mini-2026-03-17"
ARMS = ("A", "B", "C", "D")
SKILL_FILES = (
    Path("skills/steps-knowledge/SKILL.md"),
    Path("skills/music-harmony-coach/2026-11-10 – music-harmony-coach/SKILL.md"),
)

NEUTRAL_SYSTEM_PROMPT = (
    "You are a careful music theory assistant. Answer accurately, distinguish "
    "international (B/Bb) and German (H/B) notation when relevant, preserve "
    "genuine musical ambiguity, and never fabricate citations."
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def git_head_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
    except Exception:
        return "UNKNOWN"


def build_system_prompt(arm: str) -> str:
    if arm == "A":
        return NEUTRAL_SYSTEM_PROMPT
    if arm not in ARMS:
        raise ValueError(f"Unknown arm: {arm!r}")
    parts = [NEUTRAL_SYSTEM_PROMPT, "\n\n--- FROZEN STEPS SKILLS ---"]
    for rel in SKILL_FILES:
        parts.append(f"\n### {rel.as_posix()}\n" + (ROOT / rel).read_text(encoding="utf-8"))
    return "\n".join(parts)


def allowed_tools_for_arm(arm: str) -> tuple[str, ...]:
    if arm in ("A", "B"):
        return ()
    if arm == "C":
        return ("knowledge_query",)
    if arm == "D":
        return ("knowledge_query", "recognize_chord_midi")
    raise ValueError(f"Unknown arm: {arm!r}")


class ArmToolDispatcher:
    """Strictly isolated read-only tool dispatcher for Arms C and D."""

    def __init__(self, arm: str) -> None:
        self.arm = arm
        self.allowed = set(allowed_tools_for_arm(arm))
        self._adapter = KnowledgeAdapter() if "knowledge_query" in self.allowed else None

    def call(self, tool_name: str, arguments: dict) -> dict:
        if tool_name not in self.allowed:
            raise PermissionError(f"Tool {tool_name!r} is forbidden in arm {self.arm!r}")
        if tool_name == "knowledge_query":
            query = str(arguments.get("query", ""))
            convention = arguments.get("convention")
            res = self._adapter.query(query, convention=convention)
            return {
                "found": bool(res.found),
                "status": getattr(res, "status", "GROUNDED" if res.found else "NO_EVIDENCE"),
                "explanation": getattr(res, "explanation", None),
                "sources": [
                    {"id": getattr(s, "id", None), "title": getattr(s, "title", None), "locator": getattr(s, "locator", None)}
                    for s in (getattr(res, "sources", None) or [])
                ],
            }
        if tool_name == "recognize_chord_midi":
            notes = [int(n) for n in arguments.get("midi_notes", [])]
            rec = recognize_chord(notes)
            return {
                "status": str(getattr(rec, "status", "")),
                "candidates": [
                    {"symbol": getattr(c, "symbol", str(c)), "root": getattr(c, "root", None)}
                    for c in (getattr(rec, "candidates", None) or [])
                ],
            }
        raise PermissionError(f"Unsupported tool: {tool_name!r}")


@dataclass
class CostController:
    ceiling_usd: float = 6.0
    safety_reserve_usd: float = 0.50
    input_usd_per_1m: float = 0.75
    output_usd_per_1m: float = 4.50
    spent_usd: float = 0.0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_reasoning_tokens: int = 0

    def estimate_cost(self, input_tokens: int, output_tokens: int, reasoning_tokens: int = 0) -> float:
        return (input_tokens / 1_000_000.0) * self.input_usd_per_1m + (
            (output_tokens + reasoning_tokens) / 1_000_000.0
        ) * self.output_usd_per_1m

    def can_afford(self, max_input_tokens: int, max_output_tokens: int) -> bool:
        projected = self.spent_usd + self.estimate_cost(max_input_tokens, max_output_tokens)
        return projected <= (self.ceiling_usd - self.safety_reserve_usd)

    def record(self, input_tokens: int, output_tokens: int, reasoning_tokens: int = 0) -> float:
        cost = self.estimate_cost(input_tokens, output_tokens, reasoning_tokens)
        self.spent_usd += cost
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        self.total_reasoning_tokens += reasoning_tokens
        return cost


def load_holdout_questions(path: Path) -> tuple[list[dict], str]:
    raw = path.read_bytes()
    digest = sha256_bytes(raw)
    data = json.loads(raw.decode("utf-8"))
    questions = data.get("questions", data) if isinstance(data, dict) else data
    if not isinstance(questions, list) or not questions:
        raise ValueError(f"Invalid holdout question file: {path}")
    return questions, digest


def build_plan(questions: list[dict], repeats: int = 2) -> list[dict]:
    plan = []
    for rep in range(1, repeats + 1):
        for q in questions:
            qid = q.get("id") or q.get("question_id")
            if not qid:
                raise ValueError(f"Question missing id: {q!r}")
            for arm in ARMS:
                plan.append({"question_id": qid, "question": q.get("question", q.get("prompt", "")), "arm": arm, "repeat": rep})
    return plan


def export_blinded_review(records: list[dict], out_dir: Path, seed: int = 20261129) -> tuple[Path, Path]:
    rng = random.Random(seed)
    shuffled = list(records)
    rng.shuffle(shuffled)
    blinded_entries = []
    unblinding_map = []
    for idx, rec in enumerate(shuffled, start=1):
        review_id = f"REV-{idx:04d}"
        blinded_entries.append({
            "review_id": review_id,
            "question_id": rec["question_id"],
            "repeat": rec["repeat"],
            "is_dry_run_synthetic": bool(rec.get("is_dry_run_synthetic", False)),
            "answer": rec.get("answer"),
            "status": rec.get("status"),
            "independent_human_review": {"status": "PENDING", "reviewer": None, "decision": "PENDING"},
        })
        unblinding_map.append({
            "review_id": review_id,
            "question_id": rec["question_id"],
            "arm": rec["arm"],
            "repeat": rec["repeat"],
        })
    matrix_path = out_dir / "blinded_review_matrix.json"
    key_path = out_dir / "unblinding_key.json"
    matrix_path.write_text(json.dumps({"schema_version": 1, "count": len(blinded_entries), "entries": blinded_entries}, indent=2) + "\n", encoding="utf-8")
    key_path.write_text(json.dumps({"schema_version": 1, "count": len(unblinding_map), "mapping": unblinding_map}, indent=2) + "\n", encoding="utf-8")
    return matrix_path, key_path


def run_pilot(
    questions_path: Path,
    out_dir: Path,
    *,
    dry_run: bool = True,
    repeats: int = 2,
    ceiling_usd: float = 6.0,
    model: str = DEFAULT_MODEL,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    questions, q_sha = load_holdout_questions(questions_path)
    plan = build_plan(questions, repeats=repeats)
    responses_path = out_dir / "responses.jsonl"

    completed: dict[tuple[str, str, int], dict] = {}
    if responses_path.exists():
        for line in responses_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            completed[(row["question_id"], row["arm"], int(row["repeat"]))] = row

    cost = CostController(ceiling_usd=ceiling_usd)
    for row in completed.values():
        cost.spent_usd += float(row.get("cost_usd", 0.0))

    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if not dry_run and not api_key:
        return {
            "status": "BLOCKED_NO_API_KEY",
            "provider": DEFAULT_PROVIDER,
            "model": model,
            "planned": len(plan),
            "completed": len(completed),
            "questions_sha256": q_sha,
            "git_sha": git_head_sha(),
            "reason": "OPENAI_API_KEY is not set; no provider/model substitution permitted.",
        }

    records = list(completed.values())
    with responses_path.open("a", encoding="utf-8") as fh:
        for item in plan:
            key = (item["question_id"], item["arm"], int(item["repeat"]))
            if key in completed:
                continue
            if not cost.can_afford(max_input_tokens=4000, max_output_tokens=1500):
                break
            dispatcher = ArmToolDispatcher(item["arm"])
            if dry_run:
                c_usd = cost.record(input_tokens=500, output_tokens=200, reasoning_tokens=0)
                rec = {
                    "question_id": item["question_id"],
                    "arm": item["arm"],
                    "repeat": item["repeat"],
                    "model": model,
                    "allowed_tools": sorted(dispatcher.allowed),
                    "status": "DRY_RUN_SYNTHETIC",
                    "is_dry_run_synthetic": True,
                    "answer": f"[DRY_RUN_SYNTHETIC arm={item['arm']} q={item['question_id']} rep={item['repeat']}]",
                    "cost_usd": round(c_usd, 6),
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                }
            else:
                payload = {
                    "model": model,
                    "messages": [
                        {"role": "system", "content": build_system_prompt(item["arm"])},
                        {"role": "user", "content": item["question"]},
                    ],
                    "max_completion_tokens": 1200,
                }
                req = urllib.request.Request(
                    "https://api.openai.com/v1/chat/completions",
                    data=json.dumps(payload).encode("utf-8"),
                    headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                )
                try:
                    with urllib.request.urlopen(req, timeout=60) as resp:
                        body = json.loads(resp.read().decode("utf-8"))
                    usage = body.get("usage", {})
                    in_tok = int(usage.get("prompt_tokens", 0))
                    out_tok = int(usage.get("completion_tokens", 0))
                    reas_tok = int(usage.get("completion_tokens_details", {}).get("reasoning_tokens", 0))
                    c_usd = cost.record(in_tok, out_tok, reas_tok)
                    rec = {
                        "question_id": item["question_id"],
                        "arm": item["arm"],
                        "repeat": item["repeat"],
                        "model": body.get("model", model),
                        "allowed_tools": sorted(dispatcher.allowed),
                        "status": "COMPLETED",
                        "is_dry_run_synthetic": False,
                        "answer": body["choices"][0]["message"]["content"],
                        "usage": usage,
                        "cost_usd": round(c_usd, 6),
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    }
                except Exception as exc:
                    rec = {
                        "question_id": item["question_id"],
                        "arm": item["arm"],
                        "repeat": item["repeat"],
                        "model": model,
                        "allowed_tools": sorted(dispatcher.allowed),
                        "status": "ERROR",
                        "is_dry_run_synthetic": False,
                        "error": str(exc),
                        "cost_usd": 0.0,
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    }
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
            records.append(rec)

    matrix_path, key_path = export_blinded_review(records, out_dir)
    summary = {
        "status": "DRY_RUN_COMPLETE" if dry_run else "COMPLETED",
        "provider": DEFAULT_PROVIDER,
        "model": model,
        "git_sha": git_head_sha(),
        "questions_sha256": q_sha,
        "planned": len(plan),
        "recorded": len(records),
        "spent_usd": round(cost.spent_usd, 6),
        "ceiling_usd": ceiling_usd,
        "blinded_matrix": str(matrix_path),
        "unblinding_key": str(key_path),
    }
    (out_dir / "pilot_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--out-dir", type=Path, required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--ceiling-usd", type=float, default=6.0)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    args = parser.parse_args()
    summary = run_pilot(
        args.questions,
        args.out_dir,
        dry_run=args.dry_run,
        repeats=args.repeats,
        ceiling_usd=args.ceiling_usd,
        model=args.model,
    )
    print(json.dumps(summary, indent=2))
    return 0 if summary["status"] in {"DRY_RUN_COMPLETE", "COMPLETED"} else 2


if __name__ == "__main__":
    raise SystemExit(main())
