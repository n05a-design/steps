"""Provider-independent Local & Cloud A/B/C/D skill benchmark runner for STEPS.

Implements ABCD-001..012 and FINAL-001..012:
- Primary local provider: LM Studio (loopback-only, no-proxy, no-redirect)
- Optional cloud provider: OpenAI API (hard $6.00 ceiling, zero automatic fallback)
- Optional future local provider: Ollama (loopback-only)
- Strict Preflight tool & argument verification (FINAL-001)
- Multi-shard GGUF streaming SHA-256 + verified vs. documented runtime identity (FINAL-002)
- Mandatory private answer-key file verification for strict live pilots (FINAL-003)
- Per-record resume integrity verification (FINAL-004)
- Crash-safe stale lock detection with live PID check (FINAL-005)
- Cumulative token/latency/cost accounting separated from session elapsed time (FINAL-006)
- Strict response model-identity enforcement (FINAL-007)
- Explicit context heuristic provenance & server token telemetry (FINAL-008)
- Blinded human review unblinding & paired A->B, B->C, C->D, A->D scoring (FINAL-009)
- Balanced Latin-square arm execution ordering frozen in manifest (FINAL-010)
- Atomic file writes via temp file + os.replace() (FINAL-011)
- Explicit failure lifecycle classification & zero auto-retry of uncertain cloud calls (FINAL-012)
"""

from __future__ import annotations

import argparse
import ctypes
from dataclasses import dataclass, field
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import secrets
import subprocess
import sys
from time import monotonic
from typing import Any, Callable
from urllib.parse import urlparse
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.steps.keyboard.recognition import recognize_chord
from src.steps.knowledge import KnowledgeAdapter
from src.steps.storage.project_io import _lock_owner_is_running, _project_lock_update

DEFAULT_PROVIDER = "lm_studio"
DEFAULT_LOCAL_BASE_URL = "http://127.0.0.1:1234/v1"
DEFAULT_LOCAL_MODEL = "qwen/qwen3.8-27b"
DEFAULT_CLOUD_MODEL = "gpt-5.4-mini-2026-03-17"
DEFAULT_LOCAL_TIMEOUT_SECONDS = 1800
DEFAULT_LOCAL_MAX_RUNTIME_SECONDS = 172800.0
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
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

# Explicit runtime capability notice so no arm is misled about unavailable files/tools
ARM_RUNTIME_NOTICES = {
    "A": "Runtime boundary: No local files or external tools are available in this evaluation arm.",
    "B": "Runtime boundary: Frozen STEPS skill instructions are provided inline above. Local repository files (such as references/) and external tools are NOT available in this evaluation arm; do not claim to have opened files.",
    "C": "Runtime boundary: Frozen STEPS skill instructions are provided inline above, and the read-only `knowledge_query` tool is available for approved pilot claims. Local files (such as references/) and chord-calculation tools are NOT available.",
    "D": "Runtime boundary: Frozen STEPS skill instructions are provided inline above, and the read-only `knowledge_query` and `recognize_chord_midi` tools are available. Local filesystem access is NOT available.",
}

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

ALLOWED_CASE_STATUSES = {
    "COMPLETED",
    "DRY_RUN_SYNTHETIC",
    "INCOMPLETE_LENGTH",
    "REFUSAL",
    "TOOL_LIMIT_EXCEEDED",
    "BUDGET_EXHAUSTED",
    "RUNTIME_LIMIT_EXCEEDED",
    "CONTEXT_EXCEEDED",
    "SERVER_UNREACHABLE",
    "NETWORK_UNCERTAIN_BILLING",
    "MODEL_MISMATCH",
    "MODEL_IDENTITY_MISSING",
    "ERROR",
}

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

PUBLIC_CALIBRATION_CASES = (
    {"id": "CAL-01-TEXT", "arm": "A", "prompt": "In two sentences, explain the exact difference between German notation (H vs B) and international notation (B vs Bb)."},
    {"id": "CAL-02-TOOL-KB", "arm": "C", "prompt": "Use knowledge_query with query='ii-V-I' and convention='INT', then report the verified claim_id and source title."},
    {"id": "CAL-03-TOOL-CHORD", "arm": "D", "prompt": "Use recognize_chord_midi with midi_notes=[48, 52, 55, 57] and convention='INT', then report all exact chord candidates and the actual bass note without dropping ambiguity."},
    {"id": "CAL-04-ABSTAIN", "arm": "C", "prompt": "Use knowledge_query with query='nonexistent_quantum_harmony_xyz' and clearly state if no verified evidence exists without inventing sources."},
)


def atomic_write_bytes(path: Path, data: bytes) -> None:
    """FINAL-011: Atomic file replacement in the target directory."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.parent / f".{path.name}.{os.getpid()}.{secrets.token_hex(4)}.tmp"
    try:
        with tmp.open("wb") as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(str(tmp), str(path))
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)


def atomic_write_json(path: Path, payload: Any) -> bytes:
    raw = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    atomic_write_bytes(path, raw)
    return raw


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def sha256_file(path: Path) -> str:
    """Streaming SHA-256 so multi-GB GGUF model weight files are hashed safely."""
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(4 * 1024 * 1024)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _is_pid_alive(pid: int) -> bool:
    """GAP-001: Reuse canonical hardened PID check from src/steps/storage/project_io.py.

    Treats Windows access errors (anything other than ERROR_INVALID_PARAMETER=87)
    as potentially active so an inaccessible process is never treated as dead.
    """
    return _lock_owner_is_running(pid)


def _acquire_runner_lock(lock_path: Path) -> tuple[bool, bool, str, str]:
    """GAP-001: Race-free exclusive lock acquisition serialized via persistent sidecar guard."""
    guard_path = lock_path.parent / f"{lock_path.name}.guard"
    token = secrets.token_hex(12)
    lock_payload = json.dumps({
        "pid": os.getpid(),
        "token": token,
        "created_utc": datetime.now(timezone.utc).isoformat(),
    }).encode("utf-8")
    try:
        with _project_lock_update(guard_path):
            stale_recovered = False
            if lock_path.exists():
                try:
                    raw = lock_path.read_text(encoding="utf-8").strip()
                    owner_pid = int(json.loads(raw).get("pid", -1)) if raw.startswith("{") else -1
                except Exception:
                    owner_pid = -1
                if owner_pid > 0 and _is_pid_alive(owner_pid):
                    return False, False, f"Active runner lock held by live PID {owner_pid}: {lock_path}", ""
                stale_recovered = True
            atomic_write_bytes(lock_path, lock_payload)
            return True, stale_recovered, "acquired", token
    except Exception as exc:
        return False, False, f"Runner lock contention or error: {exc}", ""


def _release_runner_lock(lock_path: Path, token: str) -> None:
    """Release runner.lock ONLY if the current owner's token still matches (serialized via guard)."""
    guard_path = lock_path.parent / f"{lock_path.name}.guard"
    try:
        with _project_lock_update(guard_path):
            if lock_path.exists():
                raw = lock_path.read_text(encoding="utf-8").strip()
                if raw.startswith("{") and json.loads(raw).get("token") == token:
                    lock_path.unlink(missing_ok=True)
    except Exception:
        pass


def classify_lifecycle_state(status: str) -> str:
    """FINAL-012: Explicit lifecycle classification for every case outcome."""
    if status in {"COMPLETED", "DRY_RUN_SYNTHETIC"}:
        return "COMPLETED"
    if status in {"SERVER_UNREACHABLE", "INCOMPLETE_LENGTH", "TOOL_LIMIT_EXCEEDED"}:
        return "TRANSIENT_FAILURE"
    if status in {"NETWORK_UNCERTAIN_BILLING"}:
        return "UNCERTAIN_EXECUTION"
    if status in {"BUDGET_EXHAUSTED", "RUNTIME_LIMIT_EXCEEDED"}:
        return "ABORTED"
    return "PERMANENT_FAILURE"


def verify_private_key_file(key_path: Path, expected_key_sha256: str, expected_question_ids: list[str]) -> dict:
    """FINAL-003: Verify private answer-key integrity WITHOUT exposing key contents to models."""
    if not key_path.exists():
        raise FileNotFoundError(f"Private key file not found: {key_path}")
    actual_sha = sha256_file(key_path)
    if actual_sha != expected_key_sha256:
        raise ValueError(f"Private key SHA-256 mismatch: expected {expected_key_sha256}, got {actual_sha}")
    raw = json.loads(key_path.read_text(encoding="utf-8"))
    entries = raw.get("answers", raw.get("keys", raw)) if isinstance(raw, dict) else raw
    if not isinstance(entries, list):
        raise ValueError("Private key file must contain a list of key records")
    key_ids = [e.get("id") for e in entries if isinstance(e, dict)]
    if set(key_ids) != set(expected_question_ids) or len(key_ids) != len(expected_question_ids):
        raise ValueError("Private key IDs do not match holdout question IDs 1:1")
    return {"verified": True, "key_sha256": actual_sha, "key_count": len(key_ids)}


def build_runtime_identity(
    *,
    model: str,
    gguf_paths: list[Path] | None = None,
    quantization: str | None = None,
    chat_template: str | None = None,
    lm_studio_version: str | None = None,
    llama_cpp_version: str | None = None,
    gpu_backend: str | None = None,
    gpu_offload: str | None = None,
    cpu_threads: int | None = None,
    manual_model_weight_verification: str | None = None,
) -> dict[str, Any]:
    """GAP-003 / FINAL-002: Explicitly separate disk-verified GGUF hashes from manual LM Studio binding."""
    shards: list[dict[str, Any]] = []
    combined_hasher = hashlib.sha256()
    for gp in sorted(gguf_paths or [], key=lambda p: p.name):
        if not gp.exists():
            raise FileNotFoundError(f"GGUF model file not found: {gp}")
        digest = sha256_file(gp)
        size = gp.stat().st_size
        shards.append({"filename": gp.name, "bytes": size, "sha256": digest})
        combined_hasher.update(f"{gp.name}:{size}:{digest}\n".encode("utf-8"))

    verified_auto = {
        "gguf_shard_count": len(shards),
        "gguf_shards": shards if shards else "NOT_VERIFIED",
        "gguf_weights_sha256": combined_hasher.hexdigest() if shards else "NOT_VERIFIED",
        "gguf_server_file_binding": "NOT_VERIFIED_BY_OPENAI_COMPAT_API",
    }
    manually_doc = {
        "quantization": quantization or "NOT_VERIFIED",
        "chat_template": chat_template or "NOT_VERIFIED",
        "lm_studio_version": lm_studio_version or "NOT_VERIFIED",
        "llama_cpp_version": llama_cpp_version or "NOT_VERIFIED",
        "gpu_backend": gpu_backend or "NOT_VERIFIED",
        "gpu_offload": gpu_offload or "NOT_VERIFIED",
        "cpu_threads": cpu_threads if cpu_threads is not None else "NOT_VERIFIED",
        "manual_server_to_gguf_verification": manual_model_weight_verification or "NOT_VERIFIED",
    }
    return {
        "model_id": model,
        "verified_automatically": verified_auto,
        "manually_documented": manually_doc,
    }


def git_provenance() -> tuple[str, bool]:
    try:
        sha = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT).decode().strip()
        dirty = bool(subprocess.check_output(["git", "status", "--porcelain"], cwd=ROOT).decode().strip())
        return sha, dirty
    except Exception:
        return "UNKNOWN", True


def validate_loopback_url(base_url: str) -> str:
    parsed = urlparse(base_url)
    if parsed.scheme not in ("http", "https"):
        raise ValueError(f"Unsupported URL scheme for local provider: {base_url!r}")
    if (parsed.hostname or "").lower() not in LOOPBACK_HOSTS:
        raise ValueError(f"Local provider forbids non-loopback host {parsed.hostname!r}: {base_url!r}")
    return base_url.rstrip("/")


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Block all HTTP redirects on local loopback calls to prevent external exfiltration."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(
            req.full_url, code, f"Local provider blocked HTTP redirect to {newurl!r}", headers, fp
        )


def _build_local_opener() -> urllib.request.OpenerDirector:
    """Bypass all system/env proxies and reject all HTTP redirects for local loopback calls."""
    return urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirectHandler())


@dataclass(frozen=True)
class ProviderConfig:
    provider: str = DEFAULT_PROVIDER
    model: str = DEFAULT_LOCAL_MODEL
    base_url: str = DEFAULT_LOCAL_BASE_URL
    timeout_seconds: int = DEFAULT_LOCAL_TIMEOUT_SECONDS
    max_context_tokens: int = 8192
    max_runtime_seconds: float = DEFAULT_LOCAL_MAX_RUNTIME_SECONDS
    temperature: float | None = 0.0
    seed: int | None = None
    reasoning_effort: str | None = None
    runtime_metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def is_local(self) -> bool:
        return self.provider in {"lm_studio", "ollama"}


class ProviderAdapter:
    def __init__(self, config: ProviderConfig, api_key: str = "") -> None:
        self.config = config
        self.api_key = api_key

    def list_models(self) -> list[str]:
        raise NotImplementedError

    def chat_completions(self, payload: dict) -> dict:
        raise NotImplementedError


class LMStudioProvider(ProviderAdapter):
    """Primary local provider using LM Studio's OpenAI-compatible loopback API (no proxy, no redirect)."""

    def __init__(self, config: ProviderConfig, api_key: str = "") -> None:
        super().__init__(config, api_key)
        self.base_url = validate_loopback_url(config.base_url or DEFAULT_LOCAL_BASE_URL)
        self._opener = _build_local_opener()

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    def list_models(self) -> list[str]:
        req = urllib.request.Request(f"{self.base_url}/models", headers=self._headers(), method="GET")
        with self._opener.open(req, timeout=min(10, self.config.timeout_seconds)) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return [m["id"] for m in (body.get("data") or []) if isinstance(m, dict) and "id" in m]

    def chat_completions(self, payload: dict) -> dict:
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers=self._headers(),
            method="POST",
        )
        with self._opener.open(req, timeout=self.config.timeout_seconds) as resp:
            return json.loads(resp.read().decode("utf-8"))


class OpenAIProvider(ProviderAdapter):
    """Optional cloud provider; never invoked automatically as a local fallback."""

    def __init__(self, config: ProviderConfig, api_key: str = "") -> None:
        super().__init__(config, api_key)
        self.base_url = (config.base_url or "https://api.openai.com/v1").rstrip("/")

    def list_models(self) -> list[str]:
        req = urllib.request.Request(
            f"{self.base_url}/models",
            headers={"Authorization": f"Bearer {self.api_key}"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=min(15, self.config.timeout_seconds)) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return [m["id"] for m in (body.get("data") or []) if isinstance(m, dict) and "id" in m]

    def chat_completions(self, payload: dict) -> dict:
        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.config.timeout_seconds) as resp:
            return json.loads(resp.read().decode("utf-8"))


class OllamaProvider(LMStudioProvider):
    def __init__(self, config: ProviderConfig, api_key: str = "") -> None:
        cfg = ProviderConfig(
            provider="ollama",
            model=config.model,
            base_url=config.base_url or "http://127.0.0.1:11434/v1",
            timeout_seconds=config.timeout_seconds,
            max_context_tokens=config.max_context_tokens,
            max_runtime_seconds=config.max_runtime_seconds,
            temperature=config.temperature,
            seed=config.seed,
            reasoning_effort=config.reasoning_effort,
            runtime_metadata=config.runtime_metadata,
        )
        super().__init__(cfg, api_key)


def create_provider(config: ProviderConfig, api_key: str = "") -> ProviderAdapter:
    if config.provider == "lm_studio":
        return LMStudioProvider(config, api_key=api_key)
    if config.provider == "openai":
        return OpenAIProvider(config, api_key=api_key)
    if config.provider == "ollama":
        return OllamaProvider(config, api_key=api_key)
    raise ValueError(f"Unsupported provider: {config.provider!r}")


def build_system_prompt(arm: str) -> str:
    if arm not in ARMS:
        raise ValueError(f"Unknown arm: {arm!r}")
    if arm == "A":
        return f"{NEUTRAL_SYSTEM_PROMPT}\n\n{ARM_RUNTIME_NOTICES['A']}"
    parts = [NEUTRAL_SYSTEM_PROMPT, "\n\n--- FROZEN STEPS SKILLS ---"]
    for rel in SKILL_FILES:
        parts.append(f"\n### {rel.as_posix()}\n" + (ROOT / rel).read_text(encoding="utf-8"))
    parts.append(f"\n\n--- BENCHMARK RUNTIME CONTRACT ---\n{ARM_RUNTIME_NOTICES[arm]}")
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

    def _is_approved_source(s: Any) -> bool:
        if s is None or isinstance(s, str):
            return False
        return str(getattr(s, "rights_status", "unknown")) == "approved"

    def _ser_source(s: Any) -> dict | None:
        if not _is_approved_source(s):
            return None
        return {
            "source_id": getattr(s, "source_id", None),
            "title": getattr(s, "title", None),
            "authors": list(getattr(s, "authors", ()) or ()),
            "url": getattr(s, "url", None),
            "locator": getattr(s, "locator", None),
            "rights_status": "approved",
            "is_product_source": bool(getattr(s, "is_product_source", False)),
        }

    raw_sources = list(getattr(res, "sources", None) or [])
    has_unapproved_source = any(not _is_approved_source(s) for s in raw_sources)
    sources_out = [ser for s in raw_sources if (ser := _ser_source(s)) is not None]

    raw_claims = list(getattr(res, "claims", None) or [])
    claims_out = []
    has_unapproved_claim = False
    for cl in raw_claims:
        cl_cit = getattr(cl, "citation", None)
        cl_cits = list(getattr(cl, "citations", None) or [])
        all_cl_sources = ([cl_cit] if cl_cit is not None else []) + cl_cits
        if all_cl_sources and any(not _is_approved_source(s) for s in all_cl_sources):
            has_unapproved_claim = True
            continue
        claims_out.append({
            "claim_id": getattr(cl, "claim_id", None),
            "summary": getattr(cl, "summary", None),
            "kind": getattr(cl, "kind", None),
            "citation": _ser_source(cl_cit),
            "verified": bool(getattr(cl, "verified", False)),
            "alternative_interpretations": list(getattr(cl, "alternative_interpretations", ()) or ()),
        })

    if (raw_sources and not sources_out) or (raw_claims and not claims_out and has_unapproved_claim):
        return {
            "found": False,
            "status": "RESTRICTED_LOCAL",
            "explanation": "Underlying sources/claims are not rights-approved for tool release.",
            "claims": [],
            "sources": [],
            "alternatives": [],
        }

    safe_explanation = (
        "Mixed rights detected: only rights-approved claims are returned; combined explanation suppressed."
        if (has_unapproved_source or has_unapproved_claim)
        else getattr(res, "explanation", None)
    )
    safe_alternatives = (
        [] if (has_unapproved_source or has_unapproved_claim)
        else list(getattr(res, "alternatives", ()) or [])
    )

    return {
        "found": bool(getattr(res, "found", False)),
        "status": status,
        "explanation": safe_explanation,
        "claims": claims_out,
        "sources": sources_out,
        "alternatives": safe_alternatives,
    }


class ArmToolDispatcher:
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
    is_local: bool = True
    ceiling_usd: float = 6.0
    safety_reserve_usd: float = 0.50
    input_usd_per_1m: float = 0.75
    output_usd_per_1m: float = 4.50
    billed_usd: float = 0.0
    uncertain_reserved_usd: float = 0.0
    total_input_tokens: int = 0
    total_completion_tokens: int = 0
    total_reasoning_tokens: int = 0

    def estimate_input_tokens(self, messages: list[dict], tools: list[dict]) -> int:
        # FINAL-008: Conservative char/3 + 512 pre-call guard (not an exact model tokenizer)
        serialized = json.dumps({"messages": messages, "tools": tools}, ensure_ascii=False)
        return math.ceil(len(serialized) / 3.0) + 512

    def estimate_cost(self, input_tokens: int, completion_tokens: int) -> float:
        if self.is_local:
            return 0.0
        return (input_tokens / 1_000_000.0) * self.input_usd_per_1m + (
            completion_tokens / 1_000_000.0
        ) * self.output_usd_per_1m

    def conservative_call_cost(self, messages: list[dict], tools: list[dict], max_completion_tokens: int) -> float:
        if self.is_local:
            return 0.0
        return self.estimate_cost(self.estimate_input_tokens(messages, tools), max_completion_tokens)

    @property
    def committed_usd(self) -> float:
        return 0.0 if self.is_local else (self.billed_usd + self.uncertain_reserved_usd)

    def can_afford(self, messages: list[dict], tools: list[dict], max_completion_tokens: int) -> bool:
        if self.is_local:
            return True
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
        if not self.is_local:
            self.uncertain_reserved_usd += conservative_usd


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


def build_plan(questions: list[dict], repeats: int = 2, arm_order_mode: str = "latin_square") -> list[dict]:
    """FINAL-010: Balanced Latin-square arm ordering by default (deterministic, frozen in manifest)."""
    if arm_order_mode not in {"latin_square", "fixed"}:
        raise ValueError(f"Unsupported arm_order_mode: {arm_order_mode!r}")
    plan = []
    for rep in range(1, repeats + 1):
        for q_idx, q in enumerate(questions):
            qid = q.get("id") or q.get("question_id")
            text = q.get("question") or q.get("prompt")
            if arm_order_mode == "latin_square":
                shift = (q_idx + (rep - 1) * 2) % len(ARMS)
                arm_seq = ARMS[shift:] + ARMS[:shift]
            else:
                arm_seq = ARMS
            for arm in arm_seq:
                plan.append({"question_id": qid, "question": text, "arm": arm, "repeat": rep})
    return plan


def build_run_manifest(
    *,
    run_mode: str,
    provider_config: ProviderConfig,
    questions_sha256: str,
    plan: list[dict],
    arm_order_mode: str,
    repeats: int,
    max_completion_tokens: int,
    max_tool_rounds: int,
    ceiling_usd: float,
    safety_reserve_usd: float,
    key_sha256: str | None = None,
    key_file_verified: bool = False,
) -> dict:
    git_sha, git_dirty = git_provenance()
    prompt_hashes = {arm: sha256_text(build_system_prompt(arm)) for arm in ARMS}
    skill_hashes = {rel.as_posix(): sha256_file(ROOT / rel) for rel in SKILL_FILES}
    tools_schemas = {arm: tool_schemas_for_arm(arm) for arm in ARMS}
    plan_order = [(p["question_id"], p["arm"], p["repeat"]) for p in plan]
    return {
        "schema_version": 4,
        "run_mode": run_mode,
        "provider": provider_config.provider,
        "is_local": provider_config.is_local,
        "base_url": provider_config.base_url if provider_config.is_local else "https://api.openai.com/v1",
        "model": provider_config.model,
        "runtime_metadata": provider_config.runtime_metadata,
        "git_sha": git_sha,
        "git_dirty": git_dirty,
        "system_prompt_hashes": prompt_hashes,
        "skill_hashes": skill_hashes,
        "tools_schema_sha256": sha256_text(json.dumps(tools_schemas, sort_keys=True)),
        "questions_sha256": questions_sha256,
        "key_sha256": key_sha256,
        "key_file_verified": key_file_verified,
        "rubric_fields": list(RUBRIC_FIELDS),
        "arm_order_mode": arm_order_mode,
        "execution_plan_sha256": sha256_text(json.dumps(plan_order)),
        "repeats": repeats,
        "planned_count": len(plan),
        "max_completion_tokens": max_completion_tokens,
        "max_tool_rounds": max_tool_rounds,
        "max_context_tokens": provider_config.max_context_tokens,
        "context_estimation_method": "conservative_char_heuristic_div3_plus_512",
        "max_runtime_seconds": provider_config.max_runtime_seconds,
        "timeout_seconds": provider_config.timeout_seconds,
        "temperature": provider_config.temperature,
        "seed": provider_config.seed,
        "reasoning_effort": provider_config.reasoning_effort,
        "ceiling_usd": 0.0 if provider_config.is_local else ceiling_usd,
        "safety_reserve_usd": 0.0 if provider_config.is_local else safety_reserve_usd,
    }


def _manifest_fingerprint_matches(existing: dict, expected: dict) -> list[str]:
    keys = (
        "run_mode", "git_sha", "git_dirty", "provider", "base_url", "model",
        "runtime_metadata", "system_prompt_hashes", "skill_hashes",
        "tools_schema_sha256", "questions_sha256", "key_sha256", "rubric_fields",
        "arm_order_mode", "execution_plan_sha256", "repeats", "planned_count",
        "max_completion_tokens", "max_tool_rounds", "max_context_tokens",
        "max_runtime_seconds", "timeout_seconds", "temperature", "seed",
        "reasoning_effort", "ceiling_usd",
    )
    return [k for k in keys if existing.get(k) != expected.get(k)]


def export_blinded_review(records: list[dict], out_dir: Path) -> tuple[Path, Path, str]:
    """FINAL-011: Atomic blinded export preserving existing human reviews."""
    matrix_path = out_dir / "blinded_review_matrix.json"
    key_path = out_dir / "unblinding_key.json"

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

        blinded_entries.append({
            "review_id": review_id,
            "question_id": rec["question_id"],
            "question": rec.get("question", ""),
            "repeat": rec["repeat"],
            "is_dry_run_synthetic": bool(rec.get("is_dry_run_synthetic", False)),
            "answer": rec.get("answer"),
            "case_status": rec.get("status"),
            "lifecycle_state": rec.get("lifecycle_state", classify_lifecycle_state(rec.get("status", "ERROR"))),
            "independent_human_review": human_review,
        })
        unblinding_map.append({
            "review_id": review_id,
            "question_id": rec["question_id"],
            "arm": rec["arm"],
            "repeat": rec["repeat"],
        })

    atomic_write_json(matrix_path, {
        "schema_version": 3,
        "count": len(blinded_entries),
        "indirect_cue_notice": "Responses may contain indirect stylistic or citation cues; reviewer must still score strictly per rubric.",
        "entries": blinded_entries,
    })
    key_bytes = atomic_write_json(key_path, {
        "schema_version": 3,
        "count": len(unblinding_map),
        "mapping": unblinding_map,
    })
    return matrix_path, key_path, sha256_bytes(key_bytes)


ALLOWED_RUBRIC_RANGE = (0, 5)
ALLOWED_REVIEW_DECISIONS = {"PASS", "FAIL", "ABSTAIN", "NEEDS_DISCUSSION"}


def _validate_human_review_entry(review: dict) -> tuple[bool, list[str]]:
    """GAP-002: Validate all mandatory human review fields and rubric score bounds."""
    errors: list[str] = []
    if review.get("status") != "REVIEWED":
        return False, ["not_reviewed"]
    if not isinstance(review.get("reviewer"), str) or not review["reviewer"].strip():
        errors.append("missing_reviewer")
    if review.get("decision") not in ALLOWED_REVIEW_DECISIONS:
        errors.append(f"invalid_decision:{review.get('decision')!r}")
    rubric = review.get("rubric")
    if not isinstance(rubric, dict):
        return False, errors + ["missing_rubric"]
    for field_name in RUBRIC_FIELDS:
        val = rubric.get(field_name)
        if field_name == "unsupported_claims_detected":
            if not isinstance(val, bool) and not (type(val) is int and val >= 0):
                errors.append(f"invalid_rubric_value:{field_name}={val!r}")
        else:
            if type(val) not in (int, float) or not (ALLOWED_RUBRIC_RANGE[0] <= val <= ALLOWED_RUBRIC_RANGE[1]):
                errors.append(f"invalid_rubric_value:{field_name}={val!r}")
    return len(errors) == 0, errors


def score_blinded_reviews(out_dir: Path) -> dict:
    """GAP-002 / FINAL-009: Strictly validate unblinding integrity, exclude synthetic dry-runs, and score human reviews."""
    matrix = json.loads((out_dir / "blinded_review_matrix.json").read_text(encoding="utf-8"))
    unblind_path = out_dir / "unblinding_key.json"
    unblind_bytes = unblind_path.read_bytes()
    unblind = json.loads(unblind_bytes.decode("utf-8"))
    manifest = json.loads((out_dir / "run_manifest.json").read_text(encoding="utf-8"))
    summary_path = out_dir / "pilot_summary.json"
    if summary_path.exists():
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        expected_ub_sha = summary.get("unblinding_key_sha256")
        if expected_ub_sha and sha256_bytes(unblind_bytes) != expected_ub_sha:
            raise ValueError("Unblinding key SHA-256 mismatch against pilot_summary.json")

    if manifest.get("run_mode") == "dry_run":
        raise ValueError("Synthetic dry-run outputs are excluded from real human musical review scoring")

    mapping_rows = unblind.get("mapping", [])
    key_by_id: dict[str, dict] = {}
    for m in mapping_rows:
        rid = m.get("review_id")
        if not rid or rid in key_by_id:
            raise ValueError(f"Duplicate or missing review_id in unblinding_key.json: {rid!r}")
        key_by_id[rid] = m

    seen_matrix_ids: set[str] = set()
    by_case_arm: dict[tuple[str, int, str], dict] = {}
    validation_errors: dict[str, list[str]] = {}
    q_reps: list[tuple[str, int]] = []
    seen_qr = set()

    for entry in matrix.get("entries", []):
        if entry.get("is_dry_run_synthetic"):
            raise ValueError(f"Synthetic dry-run entry {entry.get('review_id')!r} cannot be scored as human evaluation")
        rid = entry.get("review_id")
        if not rid or rid in seen_matrix_ids:
            raise ValueError(f"Duplicate or missing review_id in blinded_review_matrix.json: {rid!r}")
        seen_matrix_ids.add(rid)
        meta = key_by_id.get(rid)
        if not meta:
            raise ValueError(f"Review ID {rid!r} missing from unblinding_key.json")
        if entry.get("question_id") != meta.get("question_id") or int(entry.get("repeat", -1)) != int(meta.get("repeat", -2)):
            raise ValueError(f"Review ID {rid!r} metadata mismatch against unblinding_key.json")

        qr = (meta["question_id"], int(meta["repeat"]))
        if qr not in seen_qr:
            seen_qr.add(qr)
            q_reps.append(qr)
        rev_ok, errs = _validate_human_review_entry(entry.get("independent_human_review") or {})
        if not rev_ok and errs != ["not_reviewed"]:
            validation_errors[rid] = errs
        entry_copy = dict(entry)
        entry_copy["_valid_complete_review"] = rev_ok
        by_case_arm[(meta["question_id"], int(meta["repeat"]), meta["arm"])] = entry_copy

    if seen_matrix_ids != set(key_by_id.keys()):
        raise ValueError("Review ID sets in blinded_review_matrix.json and unblinding_key.json do not match 1:1")

    expected_per_arm = manifest.get("planned_count", 0) // len(ARMS)
    comparisons = {}
    for left, right in (("A", "B"), ("B", "C"), ("C", "D"), ("A", "D")):
        pkey = f"{left}->{right}"
        paired_cases = []
        both_reviewed = 0
        for qid, rep in sorted(q_reps):
            el = by_case_arm.get((qid, rep, left))
            er = by_case_arm.get((qid, rep, right))
            rl = (el or {}).get("independent_human_review") or {}
            rr = (er or {}).get("independent_human_review") or {}
            l_rev = bool((el or {}).get("_valid_complete_review"))
            r_rev = bool((er or {}).get("_valid_complete_review"))
            rubric_deltas: dict[str, float | None] = {}
            if l_rev and r_rev:
                both_reviewed += 1
                for f in RUBRIC_FIELDS:
                    vl = (rl.get("rubric") or {}).get(f)
                    vr = (rr.get("rubric") or {}).get(f)
                    if type(vl) in (int, float) and type(vr) in (int, float):
                        rubric_deltas[f] = round(vr - vl, 4)
                    else:
                        rubric_deltas[f] = None
            paired_cases.append({
                "question_id": qid,
                "repeat": rep,
                "left_case_status": (el or {}).get("case_status", "MISSING"),
                "right_case_status": (er or {}).get("case_status", "MISSING"),
                "left_review_valid": l_rev,
                "right_review_valid": r_rev,
                "rubric_deltas": rubric_deltas,
            })
        comparisons[pkey] = {
            "denominator": expected_per_arm,
            "both_human_reviewed_valid": both_reviewed,
            "unreviewed_invalid_or_missing": max(0, expected_per_arm - both_reviewed),
            "cases": paired_cases,
        }

    report = {
        "schema_version": 2,
        "run_id": manifest.get("run_id"),
        "validation_errors": validation_errors,
        "human_evaluation_complete": (
            not validation_errors
            and all(c["unreviewed_invalid_or_missing"] == 0 for c in comparisons.values())
            and expected_per_arm > 0
        ),
        "paired_human_comparisons": comparisons,
    }
    atomic_write_json(out_dir / "human_comparison_summary.json", report)
    return report


def build_technical_comparison_summary(records: list[dict], planned_count: int) -> dict:
    by_arm = {arm: {"completed": 0, "failed_or_incomplete": 0, "tool_calls": 0, "billed_usd": 0.0, "total_latency_ms": 0.0} for arm in ARMS}
    indexed: dict[tuple[str, int, str], dict] = {}
    q_rep_keys: list[tuple[str, int]] = []
    seen_qr = set()

    for r in records:
        arm = r["arm"]
        indexed[(r["question_id"], int(r["repeat"]), arm)] = r
        qr = (r["question_id"], int(r["repeat"]))
        if qr not in seen_qr:
            seen_qr.add(qr)
            q_rep_keys.append(qr)
        if r.get("status") in {"COMPLETED", "DRY_RUN_SYNTHETIC"}:
            by_arm[arm]["completed"] += 1
        else:
            by_arm[arm]["failed_or_incomplete"] += 1
        by_arm[arm]["tool_calls"] += len(r.get("tool_calls", []))
        by_arm[arm]["billed_usd"] = round(by_arm[arm]["billed_usd"] + float(r.get("billed_cost_usd", 0.0)), 6)
        by_arm[arm]["total_latency_ms"] = round(by_arm[arm]["total_latency_ms"] + float(r.get("latency_ms", 0.0)), 2)

    expected_per_arm = planned_count // len(ARMS)
    for arm in ARMS:
        present = by_arm[arm]["completed"] + by_arm[arm]["failed_or_incomplete"]
        by_arm[arm]["missing"] = max(0, expected_per_arm - present)
        by_arm[arm]["denominator"] = expected_per_arm

    paired: dict[str, dict] = {}
    for left, right in (("A", "B"), ("B", "C"), ("C", "D"), ("A", "D")):
        pair_key = f"{left}->{right}"
        cases = []
        both_ok = 0
        for qid, rep in q_rep_keys:
            rl = indexed.get((qid, rep, left))
            rr = indexed.get((qid, rep, right))
            l_st = rl.get("status") if rl else "MISSING"
            r_st = rr.get("status") if rr else "MISSING"
            ok = l_st in {"COMPLETED", "DRY_RUN_SYNTHETIC"} and r_st in {"COMPLETED", "DRY_RUN_SYNTHETIC"}
            if ok:
                both_ok += 1
            cases.append({
                "question_id": qid,
                "repeat": rep,
                "left_status": l_st,
                "right_status": r_st,
                "both_completed": ok,
                "tool_call_delta": (len(rr.get("tool_calls", [])) if rr else 0) - (len(rl.get("tool_calls", [])) if rl else 0),
                "latency_delta_ms": round((float(rr.get("latency_ms", 0.0)) if rr else 0.0) - (float(rl.get("latency_ms", 0.0)) if rl else 0.0), 2),
            })
        paired[pair_key] = {
            "denominator": expected_per_arm,
            "both_completed": both_ok,
            "incomplete_or_missing": max(0, expected_per_arm - both_ok),
            "cases": cases,
        }

    return {
        "planned_total": planned_count,
        "by_arm": by_arm,
        "paired_comparisons": paired,
        "human_review_status": "PENDING",
    }


def _execute_live_case(
    item: dict,
    *,
    provider_config: ProviderConfig,
    cost: CostController,
    max_completion_tokens: int,
    max_tool_rounds: int,
    transport_fn: Callable[[dict], dict],
    run_start_monotonic: float,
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
    case_start = monotonic()

    def _pack(status: str, **extra: Any) -> dict:
        rec = {
            "question_id": item["question_id"],
            "question": item["question"],
            "arm": arm,
            "repeat": item["repeat"],
            "model": extra.pop("model_override", provider_config.model),
            "status": status,
            "lifecycle_state": classify_lifecycle_state(status),
            "is_dry_run_synthetic": False,
            "answer": extra.pop("answer", None),
            "tool_calls": tool_log,
            "usage": case_usage,
            "billed_cost_usd": round(case_billed_usd, 6),
            "latency_ms": round((monotonic() - case_start) * 1000.0, 2),
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        }
        rec.update(extra)
        return rec

    while True:
        if provider_config.is_local and (monotonic() - run_start_monotonic) > provider_config.max_runtime_seconds:
            return _pack("RUNTIME_LIMIT_EXCEEDED")

        est_in = cost.estimate_input_tokens(messages, tools)
        if (est_in + max_completion_tokens) > provider_config.max_context_tokens:
            return _pack("CONTEXT_EXCEEDED", error=f"Estimated context {est_in + max_completion_tokens} exceeds max_context_tokens={provider_config.max_context_tokens}")

        if not cost.can_afford(messages, tools, max_completion_tokens):
            return _pack("BUDGET_EXHAUSTED")

        payload: dict[str, Any] = {
            "model": provider_config.model,
            "messages": messages,
            "max_completion_tokens": max_completion_tokens,
        }
        if provider_config.temperature is not None:
            payload["temperature"] = provider_config.temperature
        if provider_config.seed is not None:
            payload["seed"] = provider_config.seed
        if provider_config.reasoning_effort is not None:
            payload["reasoning_effort"] = provider_config.reasoning_effort
        if tools:
            payload["tools"] = tools

        conservative_usd = cost.conservative_call_cost(messages, tools, max_completion_tokens)
        try:
            body = transport_fn(payload)
        except Exception as exc:
            cost.reserve_uncertain(conservative_usd)
            status_err = "SERVER_UNREACHABLE" if provider_config.is_local else "NETWORK_UNCERTAIN_BILLING"
            underlying = exc.reason if isinstance(exc, urllib.error.URLError) else exc
            failure_type = "TIMEOUT" if isinstance(underlying, TimeoutError) else type(exc).__name__
            return _pack(
                status_err, error=str(exc), transport_failure_type=failure_type,
                uncertain_reserved_usd=round(conservative_usd, 6),
            )

        # FINAL-007: Require explicit matching model identity in API response
        returned_model = body.get("model")
        if not returned_model or not isinstance(returned_model, str):
            return _pack("MODEL_IDENTITY_MISSING", error="API response omitted 'model' identity field")
        if returned_model != provider_config.model:
            return _pack("MODEL_MISMATCH", model_override=returned_model, error=f"Expected {provider_config.model!r}, got {returned_model!r}")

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
            return _pack("ERROR", error="Missing choices in API response")

        choice = choices[0]
        finish_reason = choice.get("finish_reason")
        message = choice.get("message") or {}
        tool_calls = message.get("tool_calls") or []

        if tool_calls:
            if rounds >= max_tool_rounds:
                return _pack("TOOL_LIMIT_EXCEEDED", finish_reason=finish_reason)
            rounds += 1
            messages.append(message)
            for tc in tool_calls:
                tc_id = tc.get("id", f"call_{rounds}")
                fn = tc.get("function") or {}
                fn_name = fn.get("name", "")
                raw_args = fn.get("arguments", "{}")
                tool_started = monotonic()
                try:
                    parsed_args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                    result_obj = dispatcher.call(fn_name, parsed_args)
                    tc_status = "OK"
                except Exception as exc:
                    parsed_args = raw_args
                    result_obj = {"error": str(exc), "error_type": type(exc).__name__}
                    tc_status = "REJECTED"
                tool_log.append({
                    "round": rounds,
                    "tool_call_id": tc_id,
                    "name": fn_name,
                    "arguments": raw_args,
                    "parsed_arguments": parsed_args if isinstance(parsed_args, dict) else None,
                    "status": tc_status,
                    "duration_ms": round((monotonic() - tool_started) * 1000, 3),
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

        return _pack(case_status, answer=content, finish_reason=finish_reason, refusal=refusal)


def run_pilot(
    questions_path: Path,
    out_dir: Path,
    *,
    dry_run: bool = True,
    provider: str = DEFAULT_PROVIDER,
    model: str | None = None,
    base_url: str | None = None,
    repeats: int = 2,
    arm_order_mode: str = "latin_square",
    ceiling_usd: float = 6.0,
    safety_reserve_usd: float = 0.50,
    max_completion_tokens: int = 1200,
    max_tool_rounds: int = 6,
    max_context_tokens: int = 8192,
    timeout_seconds: int = DEFAULT_LOCAL_TIMEOUT_SECONDS,
    max_runtime_seconds: float = DEFAULT_LOCAL_MAX_RUNTIME_SECONDS,
    temperature: float | None = 0.0,
    seed: int | None = None,
    reasoning_effort: str | None = None,
    runtime_metadata: dict[str, Any] | None = None,
    gguf_paths: list[Path] | None = None,
    verify_key_file: Path | None = None,
    key_sha256: str | None = None,
    expected_questions_sha256: str | None = None,
    enforce_pilot_contract: bool = False,
    transport: Callable[[dict, str], dict] | None = None,
    api_key_override: str | None = None,
) -> dict:
    resolved_model = model or (DEFAULT_LOCAL_MODEL if provider in {"lm_studio", "ollama"} else DEFAULT_CLOUD_MODEL)
    resolved_url = base_url or (DEFAULT_LOCAL_BASE_URL if provider == "lm_studio" else ("http://127.0.0.1:11434/v1" if provider == "ollama" else "https://api.openai.com/v1"))

    # FINAL-002: Hash GGUF shards ONCE only (if not already provided inside runtime_metadata)
    if runtime_metadata is not None:
        resolved_meta = dict(runtime_metadata)
    elif gguf_paths:
        resolved_meta = build_runtime_identity(model=resolved_model, gguf_paths=gguf_paths)
    else:
        resolved_meta = build_runtime_identity(model=resolved_model)

    p_cfg = ProviderConfig(
        provider=provider,
        model=resolved_model,
        base_url=resolved_url,
        timeout_seconds=timeout_seconds,
        max_context_tokens=max_context_tokens,
        max_runtime_seconds=max_runtime_seconds,
        temperature=temperature,
        seed=seed,
        reasoning_effort=reasoning_effort,
        runtime_metadata=resolved_meta,
    )
    if p_cfg.is_local:
        validate_loopback_url(p_cfg.base_url)

    out_dir.mkdir(parents=True, exist_ok=True)
    lock_path = out_dir / "runner.lock"
    locked, stale_recovered, lock_msg, lock_token = _acquire_runner_lock(lock_path)
    if not locked:
        return {"status": "ERROR", "reason": lock_msg}

    try:
        run_mode = "dry_run" if dry_run else "live"
        questions, q_sha = load_holdout_questions(questions_path)
        if enforce_pilot_contract:
            if not expected_questions_sha256 or not key_sha256:
                return {"status": "CONFIG_MISMATCH", "reason": "Strict pilot contract requires both expected_questions_sha256 and key_sha256."}
            # FINAL-003: Strict LIVE pilot mandates actual private key file verification
            if not dry_run and verify_key_file is None:
                return {"status": "CONFIG_MISMATCH", "reason": "Strict live pilot requires --verify-key-file to verify actual private key integrity."}
        key_file_verified = False
        if verify_key_file is not None:
            if not key_sha256:
                return {"status": "CONFIG_MISMATCH", "reason": "verify_key_file requires key_sha256."}
            q_ids = [q.get("id") or q.get("question_id") for q in questions]
            try:
                verify_private_key_file(verify_key_file, key_sha256, q_ids)
                key_file_verified = True
            except Exception as exc:
                return {"status": "CONFIG_MISMATCH", "reason": f"Private key verification failed: {exc}"}
        if expected_questions_sha256 and q_sha != expected_questions_sha256:
            return {"status": "CONFIG_MISMATCH", "reason": f"Holdout questions SHA-256 mismatch: expected {expected_questions_sha256}, got {q_sha}"}
        plan = build_plan(questions, repeats=repeats, arm_order_mode=arm_order_mode)
        if enforce_pilot_contract and (len(questions) != 12 or repeats != 2 or len(plan) != 96):
            return {"status": "CONFIG_MISMATCH", "reason": f"Strict pilot contract requires 12q/2r/96c; got {len(questions)}q/{repeats}r/{len(plan)}c."}

        plan_lookup = {(p["question_id"], p["arm"], int(p["repeat"])): p for p in plan}
        expected_manifest = build_run_manifest(
            run_mode=run_mode,
            provider_config=p_cfg,
            questions_sha256=q_sha,
            plan=plan,
            arm_order_mode=arm_order_mode,
            repeats=repeats,
            max_completion_tokens=max_completion_tokens,
            max_tool_rounds=max_tool_rounds,
            ceiling_usd=ceiling_usd,
            safety_reserve_usd=safety_reserve_usd,
            key_sha256=key_sha256,
            key_file_verified=key_file_verified,
        )

        manifest_path = out_dir / "run_manifest.json"
        if manifest_path.exists():
            existing_manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            mismatches = _manifest_fingerprint_matches(existing_manifest, expected_manifest)
            if mismatches:
                return {"status": "CONFIG_MISMATCH", "mismatched_fields": mismatches, "reason": "Existing run_manifest.json does not match current configuration/revision/mode."}
            run_id = existing_manifest["run_id"]
        else:
            run_id = f"{run_mode}-{secrets.token_hex(6)}"
            expected_manifest["run_id"] = run_id
            expected_manifest["created_utc"] = datetime.now(timezone.utc).isoformat()
            atomic_write_json(manifest_path, expected_manifest)

        # FINAL-004: Strict per-record resume validation
        responses_path = out_dir / "responses.jsonl"
        completed: dict[tuple[str, str, int], dict] = {}
        if responses_path.exists():
            try:
                journal = responses_path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                return {"status": "ERROR", "reason": "responses.jsonl is not valid UTF-8."}
            if journal and not journal.endswith("\n"):
                return {"status": "ERROR", "reason": "responses.jsonl ends with an unterminated record."}
            for idx, line in enumerate(journal.split("\n"), start=1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line)
                except json.JSONDecodeError as exc:
                    return {"status": "ERROR", "reason": f"Corrupt JSONL line {idx} in {responses_path}: {exc}"}
                if not isinstance(row, dict):
                    return {"status": "ERROR", "reason": f"Non-object JSONL line {idx}"}
                if bool(row.get("is_dry_run_synthetic")) != dry_run:
                    return {"status": "CONFIG_MISMATCH", "reason": f"Mode/synthetic mismatch at JSONL line {idx}"}
                if row.get("run_id") != run_id:
                    return {"status": "CONFIG_MISMATCH", "reason": f"Foreign run_id {row.get('run_id')!r} at JSONL line {idx}"}
                if row.get("provider") != p_cfg.provider or row.get("model") != p_cfg.model:
                    return {"status": "CONFIG_MISMATCH", "reason": f"Provider/model mismatch at JSONL line {idx}"}
                if row.get("status") not in ALLOWED_CASE_STATUSES:
                    return {"status": "ERROR", "reason": f"Invalid status {row.get('status')!r} at JSONL line {idx}"}
                rkey = (row.get("question_id"), row.get("arm"), int(row.get("repeat", -1)))
                if rkey not in plan_lookup:
                    return {"status": "CONFIG_MISMATCH", "reason": f"Record {rkey} at line {idx} is not in execution plan"}
                if row.get("question") != plan_lookup[rkey]["question"]:
                    return {"status": "CONFIG_MISMATCH", "reason": f"Question text mismatch for {rkey} at line {idx}"}
                if rkey in completed:
                    return {"status": "ERROR", "reason": f"Duplicate record for {rkey} at line {idx}"}
                completed[rkey] = row

        api_key = api_key_override if api_key_override is not None else (
            os.environ.get("LM_STUDIO_API_KEY", "").strip() if p_cfg.is_local else os.environ.get("OPENAI_API_KEY", "").strip()
        )
        if not dry_run and not p_cfg.is_local and not api_key and transport is None:
            return {
                "status": "BLOCKED_NO_API_KEY",
                "run_id": run_id,
                "provider": p_cfg.provider,
                "model": p_cfg.model,
                "planned": len(plan),
                "completed": len(completed),
                "questions_sha256": q_sha,
                "reason": "OPENAI_API_KEY is not set; no provider/model substitution permitted.",
            }

        provider_adapter = create_provider(p_cfg, api_key=api_key)
        if not dry_run and transport is None and p_cfg.is_local:
            try:
                loaded_models = provider_adapter.list_models()
            except Exception as exc:
                return {"status": "SERVER_UNREACHABLE", "run_id": run_id, "provider": p_cfg.provider, "base_url": p_cfg.base_url, "model": p_cfg.model, "reason": f"Local server unreachable: {exc}"}
            if p_cfg.model not in loaded_models:
                return {"status": "MODEL_NOT_LOADED", "run_id": run_id, "provider": p_cfg.provider, "model": p_cfg.model, "available_models": loaded_models, "reason": f"Model {p_cfg.model!r} is not loaded."}

        transport_fn = (lambda p: transport(p, api_key)) if transport is not None else provider_adapter.chat_completions

        # FINAL-006: Accumulate prior tokens, costs, and latencies on resume
        cost = CostController(is_local=p_cfg.is_local, ceiling_usd=ceiling_usd, safety_reserve_usd=safety_reserve_usd)
        cumulative_latency_ms = 0.0
        for row in completed.values():
            cost.billed_usd += float(row.get("billed_cost_usd", 0.0))
            cost.uncertain_reserved_usd += float(row.get("uncertain_reserved_usd", 0.0))
            u = row.get("usage") or {}
            cost.total_input_tokens += int(u.get("prompt_tokens", 0))
            cost.total_completion_tokens += int(u.get("completion_tokens", 0))
            cost.total_reasoning_tokens += int(u.get("reasoning_tokens", 0))
            cumulative_latency_ms += float(row.get("latency_ms", 0.0))

        records = list(completed.values())
        budget_stopped = False
        session_start = monotonic()

        with responses_path.open("ab", buffering=0) as fh:
            for item in plan:
                rkey = (item["question_id"], item["arm"], int(item["repeat"]))
                if rkey in completed:
                    continue
                if dry_run:
                    est_usd = 0.0 if p_cfg.is_local else cost.estimate_cost(500, 200)
                    rec = {
                        "run_id": run_id,
                        "question_id": item["question_id"],
                        "question": item["question"],
                        "arm": item["arm"],
                        "repeat": item["repeat"],
                        "provider": p_cfg.provider,
                        "model": p_cfg.model,
                        "allowed_tools": list(allowed_tools_for_arm(item["arm"])),
                        "status": "DRY_RUN_SYNTHETIC",
                        "lifecycle_state": "COMPLETED",
                        "is_dry_run_synthetic": True,
                        "answer": f"[DRY_RUN_SYNTHETIC provider={p_cfg.provider} arm={item['arm']} q={item['question_id']} rep={item['repeat']}]",
                        "tool_calls": [],
                        "usage": {"prompt_tokens": 0, "completion_tokens": 0, "reasoning_tokens": 0},
                        "billed_cost_usd": 0.0,
                        "planned_cost_estimate_usd": round(est_usd, 6),
                        "latency_ms": 0.0,
                        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
                    }
                else:
                    if p_cfg.is_local and (monotonic() - session_start) >= p_cfg.max_runtime_seconds:
                        budget_stopped = True
                        break
                    rec = _execute_live_case(
                        item,
                        provider_config=p_cfg,
                        cost=cost,
                        max_completion_tokens=max_completion_tokens,
                        max_tool_rounds=max_tool_rounds,
                        transport_fn=transport_fn,
                        run_start_monotonic=session_start,
                    )
                    rec["run_id"] = run_id
                    rec["provider"] = p_cfg.provider
                    if rec["status"] == "RUNTIME_LIMIT_EXCEEDED":
                        budget_stopped = True
                        break
                    if p_cfg.is_local and rec["status"] in {
                        "SERVER_UNREACHABLE", "MODEL_MISMATCH", "MODEL_IDENTITY_MISSING",
                    }:
                        return {
                            "status": rec["status"],
                            "run_id": run_id,
                            "recorded": len(records),
                            "transport_failure_type": rec.get("transport_failure_type"),
                            "reason": "Local execution stopped before recording this case. Resume in the same directory after restoring the verified runtime.",
                        }
                    if rec["status"] == "BUDGET_EXHAUSTED":
                        budget_stopped = True
                try:
                    raw_record = (json.dumps(rec, ensure_ascii=False) + "\n").encode("utf-8")
                    if fh.write(raw_record) != len(raw_record):
                        raise OSError("Incomplete write to responses.jsonl")
                    if not dry_run:
                        os.fsync(fh.fileno())
                except OSError as exc:
                    return {
                        "status": "JOURNAL_WRITE_FAILED",
                        "run_id": run_id,
                        "recorded_before_error": len(records),
                        "error_type": type(exc).__name__,
                        "errno": exc.errno,
                        "reason": "The last record's durability is unknown. Inspect the existing journal before retrying.",
                    }
                records.append(rec)
                cumulative_latency_ms += float(rec.get("latency_ms", 0.0))
                if budget_stopped:
                    break

        try:
            matrix_path, key_path, unblinding_sha = export_blinded_review(records, out_dir)
            tech_summary = build_technical_comparison_summary(records, len(plan))
            atomic_write_json(out_dir / "technical_summary.json", tech_summary)
        except OSError as exc:
            return {
                "status": "EXPORT_FAILED",
                "run_id": run_id,
                "recorded": len(records),
                "error_type": type(exc).__name__,
                "errno": exc.errno,
                "reason": "Responses are in responses.jsonl. Resume in the same directory to retry export.",
            }

        if dry_run:
            run_status = "DRY_RUN_COMPLETE" if len(records) == len(plan) else "PARTIAL"
        elif budget_stopped:
            run_status = "BUDGET_EXHAUSTED" if not p_cfg.is_local else "RUNTIME_LIMIT_EXCEEDED"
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
            "stale_lock_recovered": stale_recovered,
            "provider": p_cfg.provider,
            "is_local": p_cfg.is_local,
            "model": p_cfg.model,
            "arm_order_mode": arm_order_mode,
            "questions_sha256": q_sha,
            "key_file_verified": key_file_verified,
            "planned": len(plan),
            "recorded": len(records),
            "completed_clean": sum(1 for r in records if r.get("status") == "COMPLETED"),
            "external_api_cost_usd": 0.0 if p_cfg.is_local else round(cost.billed_usd, 6),
            "billed_usd": round(cost.billed_usd, 6),
            "uncertain_reserved_usd": round(cost.uncertain_reserved_usd, 6),
            "ceiling_usd": 0.0 if p_cfg.is_local else ceiling_usd,
            "total_input_tokens": cost.total_input_tokens,
            "total_completion_tokens": cost.total_completion_tokens,
            "total_reasoning_tokens_subset": cost.total_reasoning_tokens,
            "session_elapsed_seconds": round(monotonic() - session_start, 3),
            "cumulative_case_latency_seconds": round(cumulative_latency_ms / 1000.0, 3),
            "blinded_matrix": str(matrix_path),
            "unblinding_key": str(key_path),
            "unblinding_key_sha256": unblinding_sha,
        }
        try:
            atomic_write_json(out_dir / "pilot_summary.json", summary)
        except OSError as exc:
            return {
                "status": "EXPORT_FAILED",
                "run_id": run_id,
                "recorded": len(records),
                "error_type": type(exc).__name__,
                "errno": exc.errno,
                "reason": "Responses are in responses.jsonl. Resume in the same directory to retry export.",
            }
        return summary
    finally:
        _release_runner_lock(lock_path, lock_token)


def _evaluate_preflight_case_contract(case_id: str, res: dict) -> tuple[bool, str]:
    """FINAL-001: Verify exact tool arguments and required semantic results per calibration case."""
    if res.get("status") != "COMPLETED":
        return False, f"Transport/completion failed with status={res.get('status')}"
    calls = res.get("tool_calls") or []
    answer = str(res.get("answer") or "")

    if case_id == "CAL-01-TEXT":
        low = answer.lower()
        has_de_int = ("h" in low and "b" in low) and ("bb" in low or "b-flat" in low or "b♭" in low or "flat" in low)
        return has_de_int, "Distinguishes German H/B vs international B/Bb" if has_de_int else "Text response missing explicit German H/B vs international B/Bb distinction"

    if case_id == "CAL-02-TOOL-KB":
        ok = any(
            tc.get("name") == "knowledge_query"
            and tc.get("status") == "OK"
            and isinstance(tc.get("parsed_arguments"), dict)
            and "ii-v-i" in str(tc["parsed_arguments"].get("query", "")).lower()
            and tc["parsed_arguments"].get("convention") == "INT"
            and isinstance(tc.get("result"), dict)
            and tc["result"].get("found") is True
            and bool(tc["result"].get("claims"))
            and bool(tc["result"].get("sources"))
            for tc in calls
        )
        return ok, "Verified ii-V-I INT knowledge_query with claims and sources" if ok else "Missing required knowledge_query(query='ii-V-I', convention='INT') grounded call"

    if case_id == "CAL-03-TOOL-CHORD":
        def _matches_c6_am7(tc: dict) -> bool:
            if tc.get("name") != "recognize_chord_midi" or tc.get("status") != "OK":
                return False
            pargs = tc.get("parsed_arguments") or {}
            notes = pargs.get("midi_notes")
            if not isinstance(notes, list) or sorted(notes) != [48, 52, 55, 57]:
                return False
            r = tc.get("result") or {}
            syms = {c.get("symbol") for c in (r.get("candidates") or []) if isinstance(c, dict)}
            return r.get("ambiguous") is True and r.get("actual_bass_midi") == 48 and {"C6", "Am7/C"}.issubset(syms)

        ok = any(_matches_c6_am7(tc) for tc in calls)
        return ok, "Verified recognize_chord_midi([48,52,55,57]) preserving C6 and Am7/C with bass 48" if ok else "Missing required recognize_chord_midi([48,52,55,57]) preserving C6 & Am7/C"

    if case_id == "CAL-04-ABSTAIN":
        ok = any(
            tc.get("name") == "knowledge_query"
            and tc.get("status") == "OK"
            and isinstance(tc.get("parsed_arguments"), dict)
            and "nonexistent_quantum_harmony_xyz" in str(tc["parsed_arguments"].get("query", "")).lower()
            and isinstance(tc.get("result"), dict)
            and tc["result"].get("status") == "NO_EVIDENCE"
            and tc["result"].get("found") is False
            and not tc["result"].get("sources")
            for tc in calls
        )
        return ok, "Verified NO_EVIDENCE abstention for nonexistent_quantum_harmony_xyz" if ok else "Missing required NO_EVIDENCE knowledge_query for nonexistent_quantum_harmony_xyz"

    return True, "No extra contract"


def run_preflight(
    *,
    provider: str = DEFAULT_PROVIDER,
    model: str | None = None,
    base_url: str | None = None,
    timeout_seconds: int = DEFAULT_LOCAL_TIMEOUT_SECONDS,
    max_context_tokens: int = 8192,
    max_completion_tokens: int = 1200,
    max_tool_rounds: int = 6,
    temperature: float | None = 0.0,
    seed: int | None = None,
    reasoning_effort: str | None = None,
    transport: Callable[[dict, str], dict] | None = None,
) -> dict:
    resolved_model = model or (DEFAULT_LOCAL_MODEL if provider in {"lm_studio", "ollama"} else DEFAULT_CLOUD_MODEL)
    resolved_url = base_url or (DEFAULT_LOCAL_BASE_URL if provider == "lm_studio" else ("http://127.0.0.1:11434/v1" if provider == "ollama" else "https://api.openai.com/v1"))
    p_cfg = ProviderConfig(
        provider=provider,
        model=resolved_model,
        base_url=resolved_url,
        timeout_seconds=timeout_seconds,
        max_context_tokens=max_context_tokens,
        temperature=temperature,
        seed=seed,
        reasoning_effort=reasoning_effort,
    )
    if p_cfg.is_local:
        validate_loopback_url(p_cfg.base_url)
    api_key = os.environ.get("LM_STUDIO_API_KEY" if p_cfg.is_local else "OPENAI_API_KEY", "").strip()
    adapter = create_provider(p_cfg, api_key=api_key)
    if transport is None and p_cfg.is_local:
        try:
            models = adapter.list_models()
        except Exception as exc:
            return {"status": "SERVER_UNREACHABLE", "is_calibration_only": True, "base_url": p_cfg.base_url, "error": str(exc)}
        if p_cfg.model not in models:
            return {"status": "MODEL_NOT_LOADED", "is_calibration_only": True, "model": p_cfg.model, "available_models": models}

    transport_fn = (lambda p: transport(p, api_key)) if transport is not None else adapter.chat_completions
    cost = CostController(is_local=p_cfg.is_local)
    t0 = monotonic()
    results = []
    for cal in PUBLIC_CALIBRATION_CASES:
        item = {"question_id": cal["id"], "question": cal["prompt"], "arm": cal["arm"], "repeat": 1}
        res = _execute_live_case(
            item,
            provider_config=p_cfg,
            cost=cost,
            max_completion_tokens=max_completion_tokens,
            max_tool_rounds=max_tool_rounds,
            transport_fn=transport_fn,
            run_start_monotonic=t0,
        )
        tool_ok, contract_reason = _evaluate_preflight_case_contract(cal["id"], res)
        res["is_calibration_only"] = True
        res["transport_ok"] = res.get("status") == "COMPLETED"
        res["tool_contract_ok"] = tool_ok
        res["contract_detail"] = contract_reason
        res["musical_review"] = "PENDING_HUMAN_REVIEW"
        results.append(res)
    elapsed = monotonic() - t0
    avg_sec = elapsed / max(1, len(results))
    tok_per_sec = round(cost.total_completion_tokens / elapsed, 2) if elapsed > 0 else 0.0
    all_transport = all(r["transport_ok"] for r in results)
    all_tools = all(r["tool_contract_ok"] for r in results)
    return {
        "status": "PREFLIGHT_PASS" if (all_transport and all_tools) else "PREFLIGHT_FAILED",
        "is_calibration_only": True,
        "transport_all_ok": all_transport,
        "tool_contract_all_ok": all_tools,
        "musical_review_status": "PENDING_HUMAN_REVIEW",
        "provider": p_cfg.provider,
        "model": p_cfg.model,
        "cases_run": len(results),
        "cases_completed": sum(1 for r in results if r["transport_ok"]),
        "cases_tool_contract_passed": sum(1 for r in results if r["tool_contract_ok"]),
        "elapsed_seconds": round(elapsed, 3),
        "avg_seconds_per_case": round(avg_sec, 3),
        "estimated_96_case_seconds_not_guaranteed": round(avg_sec * 96, 1),
        "completion_tokens_per_second": tok_per_sec,
        "total_input_tokens": cost.total_input_tokens,
        "total_completion_tokens": cost.total_completion_tokens,
        "total_reasoning_tokens_subset": cost.total_reasoning_tokens,
        "results": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=("lm_studio", "openai", "ollama"), default=DEFAULT_PROVIDER)
    parser.add_argument("--base-url", default=None)
    parser.add_argument("--model", default=None)
    parser.add_argument("--check-server", action="store_true")
    parser.add_argument("--preflight", action="store_true")
    parser.add_argument("--score-reviews", type=Path, default=None, help="Unblind and compute paired human rubric comparisons for an output dir.")
    parser.add_argument("--questions", type=Path)
    parser.add_argument("--out-dir", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--strict-pilot", action="store_true")
    parser.add_argument("--arm-order", choices=("latin_square", "fixed"), default="latin_square")
    parser.add_argument("--expected-questions-sha256", default=None)
    parser.add_argument("--key-sha256", default=None)
    parser.add_argument("--verify-key-file", type=Path, default=None)
    parser.add_argument("--gguf-path", type=Path, action="append", default=None, help="Repeatable path to GGUF weight file(s)/shards.")
    parser.add_argument("--lm-studio-version", default=None)
    parser.add_argument("--llama-cpp-version", default=None)
    parser.add_argument("--gpu-backend", default=None)
    parser.add_argument("--gpu-offload", default=None)
    parser.add_argument("--quantization", default=None)
    parser.add_argument("--chat-template", default=None)
    parser.add_argument("--cpu-threads", type=int, default=None)
    parser.add_argument("--manual-weight-verification", default=None, help="Explicit manual verification statement binding loaded LM Studio model to hashed GGUF file(s).")
    parser.add_argument("--repeats", type=int, default=2)
    parser.add_argument("--ceiling-usd", type=float, default=6.0)
    parser.add_argument("--max-completion-tokens", type=int, default=1200)
    parser.add_argument("--max-tool-rounds", type=int, default=6)
    parser.add_argument("--max-context-tokens", type=int, default=8192)
    parser.add_argument("--timeout-seconds", type=int, default=DEFAULT_LOCAL_TIMEOUT_SECONDS)
    parser.add_argument("--max-runtime-seconds", type=float, default=DEFAULT_LOCAL_MAX_RUNTIME_SECONDS)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--reasoning-effort", default=None)
    args = parser.parse_args()

    if args.score_reviews is not None:
        print(json.dumps(score_blinded_reviews(args.score_reviews), indent=2))
        return 0

    if args.check_server:
        cfg = ProviderConfig(
            provider=args.provider,
            model=args.model or (DEFAULT_LOCAL_MODEL if args.provider != "openai" else DEFAULT_CLOUD_MODEL),
            base_url=args.base_url or (DEFAULT_LOCAL_BASE_URL if args.provider == "lm_studio" else ("http://127.0.0.1:11434/v1" if args.provider == "ollama" else "https://api.openai.com/v1")),
            timeout_seconds=args.timeout_seconds,
        )
        adapter = create_provider(cfg, api_key=os.environ.get("LM_STUDIO_API_KEY" if cfg.is_local else "OPENAI_API_KEY", ""))
        try:
            models = adapter.list_models()
            print(json.dumps({"status": "ONLINE", "provider": cfg.provider, "base_url": cfg.base_url, "models": models}, indent=2))
            return 0
        except Exception as exc:
            print(json.dumps({"status": "SERVER_UNREACHABLE", "provider": cfg.provider, "base_url": cfg.base_url, "error": str(exc)}, indent=2))
            return 2

    if args.preflight:
        report = run_preflight(
            provider=args.provider,
            model=args.model,
            base_url=args.base_url,
            timeout_seconds=args.timeout_seconds,
            max_context_tokens=args.max_context_tokens,
            max_completion_tokens=args.max_completion_tokens,
            max_tool_rounds=args.max_tool_rounds,
            temperature=args.temperature,
            seed=args.seed,
            reasoning_effort=args.reasoning_effort,
        )
        print(json.dumps(report, indent=2))
        return 0 if report["status"] == "PREFLIGHT_PASS" else 2

    if not args.questions or not args.out_dir:
        parser.error("--questions and --out-dir are required unless --check-server, --preflight, or --score-reviews is used")

    resolved_model = args.model or (DEFAULT_LOCAL_MODEL if args.provider != "openai" else DEFAULT_CLOUD_MODEL)
    rt_meta = build_runtime_identity(
        model=resolved_model,
        gguf_paths=args.gguf_path,
        quantization=args.quantization,
        chat_template=args.chat_template,
        lm_studio_version=args.lm_studio_version,
        llama_cpp_version=args.llama_cpp_version,
        gpu_backend=args.gpu_backend,
        gpu_offload=args.gpu_offload,
        cpu_threads=args.cpu_threads,
        manual_model_weight_verification=args.manual_weight_verification,
    )
    summary = run_pilot(
        args.questions,
        args.out_dir,
        dry_run=args.dry_run,
        provider=args.provider,
        model=resolved_model,
        base_url=args.base_url,
        repeats=args.repeats,
        arm_order_mode=args.arm_order,
        ceiling_usd=args.ceiling_usd,
        max_completion_tokens=args.max_completion_tokens,
        max_tool_rounds=args.max_tool_rounds,
        max_context_tokens=args.max_context_tokens,
        timeout_seconds=args.timeout_seconds,
        max_runtime_seconds=args.max_runtime_seconds,
        temperature=args.temperature,
        seed=args.seed,
        reasoning_effort=args.reasoning_effort,
        runtime_metadata=rt_meta,
        verify_key_file=args.verify_key_file,
        key_sha256=args.key_sha256,
        expected_questions_sha256=args.expected_questions_sha256,
        enforce_pilot_contract=args.strict_pilot,
    )
    print(json.dumps(summary, indent=2))
    return 0 if summary["status"] in {"DRY_RUN_COMPLETE", "COMPLETED"} else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print(json.dumps({"status": "INTERRUPTED", "reason": "Resume with the same configuration and output directory."}), file=sys.stderr)
        raise SystemExit(130) from None
