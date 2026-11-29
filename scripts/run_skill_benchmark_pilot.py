"""Controlled A/B/C/D empirical skill benchmark runner for STEPS.

Implements ABCD-001 through ABCD-012:
- Real OpenAI Chat Completions function-calling loop (injectible transport for tests)
- Strict arm isolation: A (neutral), B (+STEPS skills), C (+KnowledgeAdapter), D (+STEPS music tools)
- Accurate ChordCandidate / ChordDefinition and KnowledgeSource / KnowledgeClaim serialization
- Strict separation of dry-run vs. live experiments (manifests, run_ids, zero synthetic bleed-through)
- Accurate OpenAI cost accounting (completion_tokens already includes reasoning_tokens; no double-billing)
- Dynamic pre-call conservative cost guard + uncertain-billing reserve under a hard $6.00 ceiling
- Truthful run/case statuses (COMPLETED only when 100% of planned cases succeed cleanly)
- Immutable run manifest with fingerprint verification, lock file, and corrupt-JSONL detection
- Cryptographically random blinding (secrets.SystemRandom) preserving existing human reviews
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import subprocess
import sys
from typing import Any, Callable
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

RUBRIC_FIELDS = (
    "musical_correctness",
    "completeness",
    "notation_int_de",
    "register_and_harmony",
    "voice_leading",
    "style_context",
    "source_validity",
    "didactic_clarity",
    "ambiguity_handling",
    "appropriate_uncertainty",
    "unsupported_claims_detected",
)

KNOWLEDGE_QUERY_SCHEMA = {
    "type": "function",
    "function": {
        "name": "knowledge_query",
        "description": "Query approved read-only STEPS music theory pilot claims with verified source locators.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Exact claim ID, progression ID, chord sequence, or supported keyword."},
                "convention": {"type": "string", "enum": ["INT", "DE"], "description": "Optional notation convention (INT or DE)."},
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    },
}

RECOGNIZE_CHORD_SCHEMA = {
    "type": "function",
    "function": {
        "name": "recognize_chord_midi",
        "description": "Analyze a set of MIDI note numbers using the productive STEPS chord recognition engine, preserving all exact ambiguous candidates.",
        "parameters": {
            "type": "object",
            "properties": {
                "midi_notes": {
                    "type": "array",
                    "items": {"type": "integer", "minimum": 0, "maximum": 127},
                    "minItems": 1,
                    "description": "MIDI note numbers (0-127).",
                },
                "convention": {"type": "string", "enum": ["INT", "DE"], "default": "INT"},
            },
            "required": ["midi_notes"],
            "additionalProperties": False,
        },
    },
}


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def git_provenance() -> tuple[str, bool]:
    try:
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT).decode().strip())
        return sha, dirty
    except Exception:
        return "UNKNOWN", True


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


def tool_schemas_for_arm(arm: str) -> list[dict]:
    allowed = allowed_tools_for_arm(arm)
    schemas = []
    if "knowledge_query" in allowed:
        schemas.append(KNOWLEDGE_QUERY_SCHEMA)
    if "recognize_chord_midi" in allowed:
        schemas.append(RECOGNIZE_CHORD_SCHEMA)
    return schemas


def _render_note_spelling(note: Any, convention: str) -> str | None:
    if note is None:
        return None
    if hasattr(note, "format"):
        try:
            return str(note.format(convention=convention))
        except TypeError:
            pass
    if hasattr(note, "name"):
        name_attr = getattr(note, "name")
        return str(name_attr(convention)) if callable(name_attr) else str(name_attr)
    if hasattr(note, "step") and hasattr(note, "alteration"):
        step = str(note.step)
        alt = int(note.alteration)
        if convention == "DE" and step == "B":
            if alt == 0:
                return "H"
            if alt == -1:
                return "B"
        acc = "#" * alt if alt > 0 else "b" * (-alt)
        return f"{step}{acc}"
    return str(note)


def serialize_recognition_result(rec: Any, convention: str = "INT") -> dict:
    """ABCD-002: Complete, JSON-serializable serialization of RecognitionResult and ChordCandidate."""
    notes = list(getattr(rec, "notes", ()))
    actual_bass_midi = min(notes) if notes else None
    candidates_out = []
    for cand in getattr(rec, "candidates", ()):
        chord = cand.chord
        symbol_str = cand.symbol(convention=convention) if callable(cand.symbol) else str(cand.symbol)
        candidates_out.append({
            "symbol": symbol_str,
            "root": _render_note_spelling(getattr(chord, "root", None), convention),
            "quality": str(getattr(chord, "quality", "")),
            "declared_bass": _render_note_spelling(getattr(chord, "bass", None), convention),
            "actual_bass_midi": actual_bass_midi,
            "bass_role": cand.bass_role.value if hasattr(cand.bass_role, "value") else str(cand.bass_role),
            "figured_bass": getattr(cand, "figured_bass", None),
            "kind": cand.kind.value if hasattr(cand.kind, "value") else str(cand.kind),
            "missing_roles": [r.value if hasattr(r, "value") else str(r) for r in getattr(cand, "missing_roles", ())],
            "reasons": [r.value if hasattr(r, "value") else str(r) for r in getattr(cand, "reasons", ())],
            "spelling_basis": getattr(cand, "spelling_basis", None),
            "convention": convention,
        })
    status_val = rec.status.value if hasattr(rec.status, "value") else str(rec.status)
    return {
        "status": status_val,
        "convention": convention,
        "notes_midi": notes,
        "pitch_classes": list(getattr(rec, "pitch_classes", ())),
        "actual_bass_midi": actual_bass_midi,
        "ambiguous": len(candidates_out) > 1,
        "ambiguity_note": (
            "Multiple valid chord candidates exist; no unverified prioritization is asserted as universal truth."
            if len(candidates_out) > 1
            else None
        ),
        "candidates": candidates_out,
    }


def serialize_knowledge_result(res: Any) -> dict:
    """ABCD-003: Complete, rights-enforced serialization of QueryResult, KnowledgeClaim, and KnowledgeSource."""
    status = str(getattr(res, "status", "GROUNDED" if getattr(res, "found", False) else "NO_EVIDENCE"))
    if status == "RESTRICTED_LOCAL":
        return {
            "found": False,
            "status": "RESTRICTED_LOCAL",
            "explanation": "Content is restricted and cannot be released via tool calls.",
            "claims": [],
            "sources": [],
            "alternatives": [],
        }

    def _ser_source(s: Any) -> dict | None:
        if s is None:
            return None
        if isinstance(s, str):
            return {"source_id": s}
        rights = str(getattr(s, "rights_status", "unknown"))
        if rights != "approved":
            return None
        return {
            "source_id": getattr(s, "source_id", None),
            "title": getattr(s, "title", None),
            "authors": list(getattr(s, "authors", ()) or ()),
            "url": getattr(s, "url", None),
            "locator": getattr(s, "locator", None),
            "rights_status": rights,
            "is_product_source": bool(getattr(s, "is_product_source", False)),
        }

    raw_sources = getattr(res, "sources", None) or []
    sources_out = [ser for s in raw_sources if (ser := _ser_source(s)) is not None]

    raw_claims = getattr(res, "claims", None) or []
    claims_out = []
    for cl in raw_claims:
        cit = _ser_source(getattr(cl, "citation", None))
        claims_out.append({
            "claim_id": getattr(cl, "claim_id", None),
            "summary": getattr(cl, "summary", None),
            "kind": getattr(cl, "kind", None),
            "citation": cit,
            "verified": bool(getattr(cl, "verified", False)),
            "alternative_interpretations": list(getattr(cl, "alternative_interpretations", ()) or ()),
        })

    # Never expose grounded claims if all underlying sources failed rights approval
    if raw_sources and not sources_out:
        return {
            "found": False,
            "status": "RESTRICTED_LOCAL",
            "explanation": "Underlying sources are not rights-approved for tool release.",
            "claims": [],
            "sources": [],
            "alternatives": [],
        }

    return {
        "found": bool(getattr(res, "found", False)),
        "status": status,
        "explanation": getattr(res, "explanation", None),
        "claims": claims_out,
        "sources": sources_out,
        "alternatives": list(getattr(res, "alternatives", ()) or ()),
    }


class ArmToolDispatcher:
    """Strictly isolated read-only tool dispatcher for Arms C and D."""

    def __init__(self, arm: str) -> None:
        self.arm = arm
        self.allowed = set(allowed_tools_for_arm(arm))
        self._adapter = KnowledgeAdapter() if "knowledge_query" in self.allowed else None

    def call(self, tool_name: str, arguments: Any) -> dict:
        if tool_name not in self.allowed:
            raise PermissionError(f"Tool {tool_name!r} is forbidden in arm {self.arm!r}")
        if not isinstance(arguments, dict):
            raise ValueError(f"Tool arguments must be a JSON object, got {type(arguments).__name__}")

        if tool_name == "knowledge_query":
            if "query" not in arguments or not isinstance(arguments["query"], str) or not arguments["query"].strip():
                raise ValueError("knowledge_query requires a non-empty string 'query'")
            convention = arguments.get("convention")
            if convention is not None and convention not in ("INT", "DE"):
                raise ValueError(f"Invalid convention: {convention!r}")
            res = self._adapter.query(arguments["query"], convention=convention)
            return serialize_knowledge_result(res)

        if tool_name == "recognize_chord_midi":
            raw_notes = arguments.get("midi_notes")
            if not isinstance(raw_notes, list) or not raw_notes:
                raise ValueError("recognize_chord_midi requires a non-empty list of integers 'midi_notes'")
            notes = []
            for n in raw_notes:
                if type(n) is not int or not (0 <= n <= 127):
                    raise ValueError(f"Invalid MIDI note value: {n!r}")
                notes.append(n)
            convention = arguments.get("convention", "INT")
            if convention not in ("INT", "DE"):
                raise ValueError(f"Invalid convention: {convention!r}")
            rec = recognize_chord(notes)
            return serialize_recognition_result(rec, convention=convention)

        raise PermissionError(f"Unsupported tool: {tool_name!r}")


@dataclass
class CostController:
    """ABCD-005 & ABCD-006: Accurate OpenAI cost accounting (completion_tokens includes reasoning_tokens)."""
    ceiling_usd: float = 6.0
    safety_reserve_usd: float = 0.50
    input_usd_per_1m: float = 0.75
    output_usd_per_1m: float = 4.50
    billed_usd: float = 0.0
    uncertain_reserved_usd: float = 0.0
    total_input_tokens: int = 0
    total_completion_tokens: int = 0
    total_reasoning_tokens: int = 0  # Subset of completion_tokens; tracked for analysis only, NEVER double-billed!

    def estimate_cost(self, input_tokens: int, completion_tokens: int) -> float:
        return (input_tokens / 1_000_000.0) * self.input_usd_per_1m + (
            completion_tokens / 1_000_000.0
        ) * self.output_usd_per_1m

    def conservative_call_cost(self, messages: list[dict], tools: list[dict], max_completion_tokens: int) -> float:
        serialized = json.dumps({"messages": messages, "tools": tools}, ensure_ascii=False)
        est_input_tokens = math.ceil(len(serialized) / 3.0) + 512
        return self.estimate_cost(est_input_tokens, max_completion_tokens)

    @property
    def committed_usd(self) -> float:
        return self.billed_usd + self.uncertain_reserved_usd

    def can_afford(self, messages: list[dict], tools: list[dict], max_completion_tokens: int) -> bool:
        projected = self.committed_usd + self.conservative_call_cost(messages, tools, max_completion_tokens)
        return projected <= (self.ceiling_usd - self.safety_reserve_usd)

    def record_billed(self, prompt_tokens: int, completion_tokens: int, reasoning_tokens: int = 0) -> float:
        cost = self.estimate_cost(prompt_tokens, completion_tokens)
        self.billed_usd += cost
        self.total_input_tokens += prompt_tokens
        self.total_completion_tokens += completion_tokens
        self.total_reasoning_tokens += reasoning_tokens
        return cost

    def reserve_uncertain(self, conservative_usd: float) -> None:
        self.uncertain_reserved_usd += conservative_usd


def default_openai_transport(payload: dict, api_key: str) -> dict:
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.loads(resp.read().decode("utf-8"))


def load_holdout_questions(path: Path) -> tuple[list[dict], str]:
    raw = path.read_bytes()
    digest = sha256_bytes(raw)
    data = json.loads(raw.decode("utf-8"))
    questions = data.get("questions", data) if isinstance(data, dict) else data
    if not isinstance(questions, list) or not questions:
        raise ValueError(f"Invalid holdout question file: {path}")
    seen = set()
    for q in questions:
        qid = q.get("id") or q.get("question_id")
        text = q.get("question") or q.get("prompt")
        if not qid or not isinstance(qid, str) or qid in seen:
            raise ValueError(f"Duplicate or missing question id: {qid!r}")
        if not text or not isinstance(text, str) or not text.strip():
            raise ValueError(f"Missing question text for {qid!r}")
        seen.add(qid)
    return questions, digest


def build_plan(questions: list[dict], repeats: int = 2) -> list[dict]:
    plan = []
    for rep in range(1, repeats + 1):
        for q in questions:
            qid = q.get("id") or q.get("question_id")
            text = q.get("question") or q.get("prompt")
            for arm in ARMS:
                plan.append({"question_id": qid, "question": text, "arm": arm, "repeat": rep})
    return plan


def build_run_manifest(
    *,
    run_mode: str,
    model: str,
    questions_sha256: str,
    planned_count: int,
    repeats: int,
    max_completion_tokens: int,
    max_tool_rounds: int,
    ceiling_usd: float,
    safety_reserve_usd: float,
    key_sha256: str | None = None,
) -> dict:
    git_sha, git_dirty = git_provenance()
    prompt_hashes = {arm: sha256_text(build_system_prompt(arm)) for arm in ARMS}
    skill_hashes = {rel.as_posix(): sha256_file(ROOT / rel) for rel in SKILL_FILES}
    tools_schemas = {arm: tool_schemas_for_arm(arm) for arm in ARMS}
    return {
        "schema_version": 2,
        "run_mode": run_mode,
        "provider": DEFAULT_PROVIDER,
        "model": model,
        "git_sha": git_sha,
        "git_dirty": git_dirty,
        "system_prompt_hashes": prompt_hashes,
        "skill_hashes": skill_hashes,
        "tools_schema_sha256": sha256_text(json.dumps(tools_schemas, sort_keys=True)),
        "questions_sha256": questions_sha256,
        "key_sha256": key_sha256,
        "rubric_fields": list(RUBRIC_FIELDS),
        "repeats": repeats,
        "planned_count": planned_count,
        "max_completion_tokens": max_completion_tokens,
        "max_tool_rounds": max_tool_rounds,
        "ceiling_usd": ceiling_usd,
        "safety_reserve_usd": safety_reserve_usd,
    }


def _manifest_fingerprint_matches(existing: dict, expected: dict) -> list[str]:
    keys = (
        "run_mode", "provider", "model", "system_prompt_hashes", "skill_hashes",
        "tools_schema_sha256", "questions_sha256", "repeats", "planned_count",
        "max_completion_tokens", "max_tool_rounds", "ceiling_usd",
    )
    return [k for k in keys if existing.get(k) != expected.get(k)]


def export_blinded_review(records: list[dict], out_dir: Path) -> tuple[Path, Path, str]:
    """ABCD-009 & ABCD-011: Cryptographically random blinding preserving existing human reviews."""
    matrix_path = out_dir / "blinded_review_matrix.json"
    key_path = out_dir / "unblinding_key.json"

    # Preserve existing human reviews & existing review_ids if re-exporting on resume
    existing_by_key: dict[tuple[str, str, int], dict] = {}
    existing_review_by_id: dict[str, dict] = {}
    if matrix_path.exists() and key_path.exists():
        old_matrix = json.loads(matrix_path.read_text(encoding="utf-8"))
        old_key = json.loads(key_path.read_text(encoding="utf-8"))
        for entry in old_matrix.get("entries", []):
            existing_review_by_id[entry["review_id"]] = entry.get("independent_human_review", {})
        for row in old_key.get("mapping", []):
            existing_by_key[(row["question_id"], row["arm"], int(row["repeat"]))] = row

    rng = secrets.SystemRandom()
    shuffled = list(records)
    rng.shuffle(shuffled)

    blinded_entries = []
    unblinding_map = []
    for rec in shuffled:
        rkey = (rec["question_id"], rec["arm"], int(rec["repeat"]))
        if rkey in existing_by_key:
            review_id = existing_by_key[rkey]["review_id"]
            human_review = existing_review_by_id.get(review_id) or {
                "status": "PENDING",
                "reviewer": None,
                "rubric": {f: None for f in RUBRIC_FIELDS},
                "decision": "PENDING",
            }
        else:
            review_id = f"REV-{secrets.token_hex(6).upper()}"
            human_review = {
                "status": "PENDING",
                "reviewer": None,
                "rubric": {f: None for f in RUBRIC_FIELDS},
                "decision": "PENDING",
            }

        # Strictly exclude arm, model, system_prompt, and tool-call metadata from blinded file
        blinded_entries.append({
            "review_id": review_id,
            "question_id": rec["question_id"],
            "question": rec.get("question", ""),
            "repeat": rec["repeat"],
            "is_dry_run_synthetic": bool(rec.get("is_dry_run_synthetic", False)),
            "answer": rec.get("answer"),
            "case_status": rec.get("status"),
            "independent_human_review": human_review,
        })
        unblinding_map.append({
            "review_id": review_id,
            "question_id": rec["question_id"],
            "arm": rec["arm"],
            "repeat": rec["repeat"],
        })

    matrix_bytes = (json.dumps({
        "schema_version": 2,
        "count": len(blinded_entries),
        "indirect_cue_notice": "Responses may contain indirect stylistic or citation cues; reviewer must still score strictly per rubric.",
        "entries": blinded_entries,
    }, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    key_bytes = (json.dumps({
        "schema_version": 2,
        "count": len(unblinding_map),
        "mapping": unblinding_map,
    }, indent=2, ensure_ascii=False) + "\n").encode("utf-8")

    matrix_path.write_bytes(matrix_bytes)
    key_path.write_bytes(key_bytes)
    return matrix_path, key_path, sha256_bytes(key_bytes)


def build_technical_comparison_summary(records: list[dict], planned_count: int) -> dict:
    """ABCD-011: Paired denominators keeping missing/failed/incomplete cases visible."""
    by_arm = {arm: {"completed": 0, "failed_or_incomplete": 0, "tool_calls": 0, "billed_usd": 0.0} for arm in ARMS}
    for r in records:
        arm = r["arm"]
        if r.get("status") in {"COMPLETED", "DRY_RUN_SYNTHETIC"}:
            by_arm[arm]["completed"] += 1
        else:
            by_arm[arm]["failed_or_incomplete"] += 1
        by_arm[arm]["tool_calls"] += len(r.get("tool_calls", []))
        by_arm[arm]["billed_usd"] = round(by_arm[arm]["billed_usd"] + float(r.get("billed_cost_usd", 0.0)), 6)
    expected_per_arm = planned_count // len(ARMS)
    for arm in ARMS:
        present = by_arm[arm]["completed"] + by_arm[arm]["failed_or_incomplete"]
        by_arm[arm]["missing"] = max(0, expected_per_arm - present)
        by_arm[arm]["denominator"] = expected_per_arm
    return {
        "planned_total": planned_count,
        "by_arm": by_arm,
        "paired_comparisons": ["A->B", "B->C", "C->D", "A->D"],
        "human_review_status": "PENDING",
    }


def _execute_live_case(
    item: dict,
    *,
    model: str,
    api_key: str,
    cost: CostController,
    max_completion_tokens: int,
    max_tool_rounds: int,
    transport: Callable[[dict, str], dict],
) -> dict:
    arm = item["arm"]
    dispatcher = ArmToolDispatcher(arm)
    tools = tool_schemas_for_arm(arm)
    messages: list[dict] = [
        {"role": "system", "content": build_system_prompt(arm)},
        {"role": "user", "content": item["question"]},
    ]
    tool_log: list[dict] = []
    case_billed_usd = 0.0
    case_usage = {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0}
    rounds = 0

    while True:
        if not cost.can_afford(messages, tools, max_completion_tokens):
            return {
                "question_id": item["question_id"],
                "question": item["question"],
                "arm": arm,
                "repeat": item["repeat"],
                "model": model,
                "status": "BUDGET_EXHAUSTED",
                "is_dry_run_synthetic": False,
                "answer": None,
                "tool_calls": tool_log,
                "usage": case_usage,
                "billed_cost_usd": round(case_billed_usd, 6),
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            }

        payload: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "max_completion_tokens": max_completion_tokens,
        }
        if tools:
            payload["tools"] = tools

        conservative_usd = cost.conservative_call_cost(messages, tools, max_completion_tokens)
        try:
            body = transport(payload, api_key)
        except Exception as exc:
            cost.reserve_uncertain(conservative_usd)
            return {
                "question_id": item["question_id"],
                "question": item["question"],
                "arm": arm,
                "repeat": item["repeat"],
                "model": model,
                "status": "NETWORK_UNCERTAIN_BILLING",
                "is_dry_run_synthetic": False,
                "answer": None,
                "error": str(exc),
                "uncertain_reserved_usd": round(conservative_usd, 6),
                "tool_calls": tool_log,
                "usage": case_usage,
                "billed_cost_usd": round(case_billed_usd, 6),
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            }

        usage = body.get("usage") or {}
        in_tok = int(usage.get("prompt_tokens", 0))
        comp_tok = int(usage.get("completion_tokens", 0))
        reas_tok = int((usage.get("completion_tokens_details") or {}).get("reasoning_tokens", 0))
        call_usd = cost.record_billed(in_tok, comp_tok, reas_tok)
        case_billed_usd += call_usd
        case_usage["prompt_tokens"] += in_tok
        case_usage["completion_tokens"] += comp_tok
        case_usage["reasoning_tokens"] += reas_tok

        choices = body.get("choices") or []
        if not choices or not isinstance(choices[0], dict):
            return {
                "question_id": item["question_id"],
                "question": item["question"],
                "arm": arm,
                "repeat": item["repeat"],
                "model": body.get("model", model),
                "status": "ERROR",
                "is_dry_run_synthetic": False,
                "answer": None,
                "error": "Missing choices in API response",
                "tool_calls": tool_log,
                "usage": case_usage,
                "billed_cost_usd": round(case_billed_usd, 6),
                "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            }

        choice = choices[0]
        finish_reason = choice.get("finish_reason")
        message = choice.get("message") or {}
        tool_calls = message.get("tool_calls") or []

        if tool_calls:
            if rounds >= max_tool_rounds:
                return {
                    "question_id": item["question_id"],
                    "question": item["question"],
                    "arm": arm,
                    "repeat": item["repeat"],
                    "model": body.get("model", model),
                    "status": "TOOL_LIMIT_EXCEEDED",
                    "finish_reason": finish_reason,
                    "is_dry_run_synthetic": False,
                    "answer": None,
                    "tool_calls": tool_log,
                    "usage": case_usage,
                    "billed_cost_usd": round(case_billed_usd, 6),
                    "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                }
            rounds += 1
            messages.append(message)
            for tc in tool_calls:
                tc_id = tc.get("id", f"call_{rounds}")
                fn = tc.get("function") or {}
                fn_name = fn.get("name", "")
                raw_args = fn.get("arguments", "{}")
                try:
                    parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                    result_obj = dispatcher.call(fn_name, parsed_args)
                    tc_status = "OK"
                except Exception as exc:
                    result_obj = {"error": str(exc), "error_type": type(exc).__name__}
                    tc_status = "REJECTED"
                tool_log.append({
                    "round": rounds,
                    "tool_call_id": tc_id,
                    "name": fn_name,
                    "arguments": raw_args,
                    "status": tc_status,
                    "result": result_obj,
                })
                messages.append({
                    "role": "tool",
                    "tool_call_id": tc_id,
                    "content": json.dumps(result_obj, ensure_ascii=False),
                })
            continue

        refusal = message.get("refusal")
        content = message.get("content")
        if refusal:
            case_status = "REFUSAL"
        elif finish_reason == "length":
            case_status = "INCOMPLETE_LENGTH"
        elif finish_reason == "stop" and isinstance(content, str) and content.strip():
            case_status = "COMPLETED"
        else:
            case_status = "ERROR"

        return {
            "question_id": item["question_id"],
            "question": item["question"],
            "arm": arm,
            "repeat": item["repeat"],
            "model": body.get("model", model),
            "status": case_status,
            "finish_reason": finish_reason,
            "refusal": refusal,
            "is_dry_run_synthetic": False,
            "answer": content,
            "tool_calls": tool_log,
            "usage": case_usage,
            "billed_cost_usd": round(case_billed_usd, 6),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        }


def run_pilot(
    questions_path: Path,
    out_dir: Path,
    *,
    dry_run: bool = True,
    repeats: int = 2,
    ceiling_usd: float = 6.0,
    safety_reserve_usd: float = 0.50,
    max_completion_tokens: int = 1200,
    max_tool_rounds: int = 6,
    model: str = DEFAULT_MODEL,
    key_sha256: str | None = None,
    transport: Callable[[dict, str], dict] | None = None,
    api_key_override: str | None = None,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    lock_path = out_dir / "runner.lock"
    try:
        fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, f"pid={os.getpid()}\n".encode("utf-8"))
        os.close(fd)
    except FileExistsError:
        return {"status": "ERROR", "reason": f"Concurrent runner lock exists: {lock_path}"}

    try:
        run_mode = "dry_run" if dry_run else "live"
        questions, q_sha = load_holdout_questions(questions_path)
        plan = build_plan(questions, repeats=repeats)
        expected_manifest = build_run_manifest(
            run_mode=run_mode,
            model=model,
            questions_sha256=q_sha,
            planned_count=len(plan),
            repeats=repeats,
            max_completion_tokens=max_completion_tokens,
            max_tool_rounds=max_tool_rounds,
            ceiling_usd=ceiling_usd,
            safety_reserve_usd=safety_reserve_usd,
            key_sha256=key_sha256,
        )

        manifest_path = out_dir / "run_manifest.json"
        if manifest_path.exists():
            existing_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            mismatches = _manifest_fingerprint_matches(existing_manifest, expected_manifest)
            if mismatches:
                return {
                    "status": "CONFIG_MISMATCH",
                    "mismatched_fields": mismatches,
                    "reason": "Existing run_manifest.json does not match current configuration/mode.",
                }
            run_id = existing_manifest["run_id"]
        else:
            run_id = f"{run_mode}-{secrets.token_hex(6)}"
            expected_manifest["run_id"] = run_id
            expected_manifest["created_utc"] = datetime.now(timezone.utc).isoformat()
            manifest_path.write_text(json.dumps(expected_manifest, indent=2) + "\n", encoding="utf-8")

        responses_path = out_dir / "responses.jsonl"
        completed: dict[tuple[str, str, int], dict] = {}
        if responses_path.exists():
            for idx, line in enumerate(responses_path.read_text(encoding="utf-8").splitlines(), start=1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    return {
                        "status": "ERROR",
                        "reason": f"Corrupt JSONL line {idx} in {responses_path}: {exc}",
                    }
                if not dry_run and row.get("is_dry_run_synthetic"):
                    return {
                        "status": "CONFIG_MISMATCH",
                        "reason": f"Synthetic dry-run record found in live output directory at line {idx}.",
                    }
                rkey = (row["question_id"], row["arm"], int(row["repeat"]))
                if rkey in completed:
                    return {
                        "status": "ERROR",
                        "reason": f"Duplicate record for {rkey} at line {idx}.",
                    }
                completed[rkey] = row

        api_key = api_key_override if api_key_override is not None else os.environ.get("OPENAI_API_KEY", "").strip()
        if not dry_run and not api_key and transport is None:
            return {
                "status": "BLOCKED_NO_API_KEY",
                "run_id": run_id,
                "provider": DEFAULT_PROVIDER,
                "model": model,
                "planned": len(plan),
                "completed": len(completed),
                "questions_sha256": q_sha,
                "reason": "OPENAI_API_KEY is not set; no provider/model substitution permitted.",
            }

        cost = CostController(ceiling_usd=ceiling_usd, safety_reserve_usd=safety_reserve_usd)
        for row in completed.values():
            cost.billed_usd += float(row.get("billed_cost_usd", 0.0))
            cost.uncertain_reserved_usd += float(row.get("uncertain_reserved_usd", 0.0))

        active_transport = transport or default_openai_transport
        records = list(completed.values())
        budget_stopped = False

        with responses_path.open("a", encoding="utf-8") as fh:
            for item in plan:
                rkey = (item["question_id"], item["arm"], int(item["repeat"]))
                if rkey in completed:
                    continue
                if dry_run:
                    est_usd = cost.estimate_cost(500, 200)
                    rec = {
                        "run_id": run_id,
                        "question_id": item["question_id"],
                        "question": item["question"],
                        "arm": item["arm"],
                        "repeat": item["repeat"],
                        "model": model,
                        "allowed_tools": list(allowed_tools_for_arm(item["arm"])),
                        "status": "DRY_RUN_SYNTHETIC",
                        "is_dry_run_synthetic": True,
                        "answer": f"[DRY_RUN_SYNTHETIC arm={item['arm']} q={item['question_id']} rep={item['repeat']}]",
                        "tool_calls": [],
                        "billed_cost_usd": 0.0,
                        "planned_cost_estimate_usd": round(est_usd, 6),
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    }
                else:
                    rec = _execute_live_case(
                        item,
                        model=model,
                        api_key=api_key,
                        cost=cost,
                        max_completion_tokens=max_completion_tokens,
                        max_tool_rounds=max_tool_rounds,
                        transport=active_transport,
                    )
                    rec["run_id"] = run_id
                    if rec["status"] == "BUDGET_EXHAUSTED":
                        budget_stopped = True
                        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                        fh.flush()
                        records.append(rec)
                        break

                fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
                fh.flush()
                records.append(rec)

        matrix_path, key_path, unblinding_sha = export_blinded_review(records, out_dir)
        tech_summary = build_technical_comparison_summary(records, len(plan))
        (out_dir / "technical_summary.json").write_text(json.dumps(tech_summary, indent=2) + "\n", encoding="utf-8")

        if dry_run:
            run_status = "DRY_RUN_COMPLETE" if len(records) == len(plan) else "PARTIAL"
        elif budget_stopped:
            run_status = "BUDGET_EXHAUSTED"
        elif len(records) == len(plan) and all(r.get("status") == "COMPLETED" for r in records):
            run_status = "COMPLETED"
        elif any(r.get("status") == "COMPLETED" for r in records):
            run_status = "PARTIAL"
        else:
            run_status = "ERROR"

        summary = {
            "status": run_status,
            "run_id": run_id,
            "run_mode": run_mode,
            "provider": DEFAULT_PROVIDER,
            "model": model,
            "questions_sha256": q_sha,
            "planned": len(plan),
            "recorded": len(records),
            "completed_clean": sum(1 for r in records if r.get("status") == "COMPLETED"),
            "billed_usd": round(cost.billed_usd, 6),
            "uncertain_reserved_usd": round(cost.uncertain_reserved_usd, 6),
            "ceiling_usd": ceiling_usd,
            "total_input_tokens": cost.total_input_tokens,
            "total_completion_tokens": cost.total_completion_tokens,
            "total_reasoning_tokens_subset": cost.total_reasoning_tokens,
            "blinded_matrix": str(matrix_path),
            "unblinding_key": str(key_path),
            "unblinding_key_sha256": unblinding_sha,
        }
        (out_dir / "pilot_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        return summary
    finally:
        if lock_path.exists():
            lock_path.unlink(missing_ok=True)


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
