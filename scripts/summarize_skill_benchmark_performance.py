"""Summarize existing STEPS run evidence without copying prompts, answers or tool payloads."""

import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re
from statistics import mean


NA = "NOT_AVAILABLE"


def read_json_lines(path):
    with path.open(encoding="utf-8-sig") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def series(values):
    values = [value for value in values if type(value) in (int, float)]
    if not values:
        return NA
    return {"count": len(values), "min": min(values), "max": max(values), "mean": round(mean(values), 4)}


def summarize_run(evidence, host=None, runtime=None, timings=None, supplement=None):
    is_public = evidence.suffix.lower() == ".json"
    public = json.loads(evidence.read_text(encoding="utf-8-sig")) if is_public else {}
    if is_public and public.get("is_calibration_only") is not True:
        raise ValueError("JSON input must be a canonical public preflight report")
    rows = public["results"] if is_public else read_json_lines(evidence)
    rows = [row for row in rows if row.get("is_dry_run_synthetic") is not True]
    case_metrics = []
    for row in rows:
        usage = row.get("usage") or {}
        calls = row.get("tool_calls") or []
        case_metrics.append({
            "arm": row["arm"],
            "status": row["status"],
            "finish_reason": row.get("finish_reason", NA),
            "case_seconds": row["latency_ms"] / 1000,
            "prompt_tokens": usage.get("prompt_tokens", NA),
            "completion_tokens": usage.get("completion_tokens", NA),
            "reasoning_tokens_subset": usage.get("reasoning_tokens", NA),
            "tool_calls": len(calls),
            "tool_rounds": len({call["round"] for call in calls}),
            "tool_statuses": dict(Counter(call.get("status", NA) for call in calls)),
            "tool_duration_ms": sum(call["duration_ms"] for call in calls)
            if all("duration_ms" in call for call in calls) else NA,
            "has_technical_error": bool(row.get("error")),
        })
    by_arm = defaultdict(list)
    for row in case_metrics:
        by_arm[row["arm"]].append(row["case_seconds"])
    elapsed = public.get("elapsed_seconds")
    complete_latencies = [row["case_seconds"] for row in case_metrics if row["status"] == "COMPLETED"]
    completion = [row["completion_tokens"] for row in case_metrics]
    report = {
        "schema_version": 1,
        "scope": "public_calibration" if is_public else "journal_without_synthetic_rows",
        "record_count": len(case_metrics),
        "cases": case_metrics,
        "case_status_counts": dict(Counter(row["status"] for row in case_metrics)),
        "case_seconds_by_arm": {arm: series(seconds) for arm, seconds in sorted(by_arm.items())},
        "completed_case_seconds": series(complete_latencies),
        "effective_completion_tokens_per_second": round(sum(completion) / elapsed, 4)
        if elapsed and completion and NA not in completion else NA,
        "host_samples": NA,
        "runtime_requests_unjoined": NA,
        "prompt_processing_samples_ms_unjoined": NA,
        "projection_seconds": NA,
    }
    if host:
        with host.open(encoding="utf-8-sig", newline="") as fh:
            samples = list(csv.DictReader(fh))
        fields = {
            "free_ram_kib": "free_kib",
            "used_ram_kib": None,
            "backend_working_set_bytes": "backend_working_set_bytes",
            "dedicated_gpu_bytes": "dedicated_gpu_bytes",
            "shared_gpu_bytes": "shared_gpu_bytes",
        }
        report["host_samples"] = {
            label: series([int(row[column]) for row in samples if row.get(column)])
            if column else series([int(row["total_kib"]) - int(row["free_kib"]) for row in samples
                                   if row.get("total_kib") and row.get("free_kib")])
            for label, column in fields.items()
        }
    if runtime:
        data = [row["data"]["stats"] for row in read_json_lines(runtime)
                if row.get("data", {}).get("type") == "llm.prediction.output"]
        if any(not isinstance(item, dict) for item in data):
            raise ValueError("Runtime trace contains invalid prediction statistics")
        report["runtime_requests_unjoined"] = {
            "count": len(data),
            "stop_reasons": dict(Counter(item.get("stopReason", NA) for item in data)),
            "decode_tokens_per_second": series([item.get("tokensPerSecond") for item in data]),
            "ttft_seconds": series([item.get("timeToFirstTokenSec") for item in data]),
            "total_seconds": series([item.get("totalTimeSec") for item in data]),
            "prompt_tokens": series([item.get("promptTokensCount") for item in data]),
            "completion_tokens": series([item.get("predictedTokensCount") for item in data]),
            "context_tokens": series([item.get("totalTokensCount") for item in data]),
        }
    if timings:
        text = timings.read_text(encoding="utf-8-sig")
        report["prompt_processing_samples_ms_unjoined"] = series([
            float(value) for value in re.findall(r"prompt eval time\s*=\s*([\d.]+)\s*ms", text)
        ])
    if public.get("status") == "PREFLIGHT_PASS" and elapsed and len(complete_latencies) == 4:
        projection = {"direct_96_cases": round(elapsed * 96 / len(complete_latencies), 2)}
        if supplement and set(by_arm) == {"A", "C", "D"}:
            arm_b = json.loads(supplement.read_text(encoding="utf-8-sig"))["arm_b"]["stats"]["totalTimeSec"]
            projection["balanced_24_per_arm"] = round(24 * (sum(map(mean, by_arm.values())) + arm_b), 2)
        report["projection_seconds"] = projection
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path, help="Public preflight JSON or canonical responses.jsonl")
    parser.add_argument("--host-csv", type=Path)
    parser.add_argument("--runtime-ndjson", type=Path)
    parser.add_argument("--timings", type=Path)
    parser.add_argument("--supplement", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize_run(args.evidence, args.host_csv, args.runtime_ndjson,
                                   args.timings, args.supplement), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
