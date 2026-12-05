"""Decide whether a pull request needs the continuous music validation job.

The job must reach a terminal state on every pull request so that it can be a
required check. Changes to musical source, the desktop application (key
selection, recommendations, MIDI wiring and storage live in ``app/``),
knowledge, schemas, tests, packaging metadata or the validation tooling run the
full PR profile; documentation-only and other non-executable changes report
``NOT_APPLICABLE``. Any failure to compute the diff fails closed (relevant).
"""

import argparse
import json
from pathlib import Path
import subprocess
import sys

RELEVANT_PREFIXES = (
    "src/",
    "app/",
    "knowledge/",
    "schemas/",
    "tests/",
)
RELEVANT_FILES = frozenset({
    ".github/workflows/python-tests.yml",
    "pyproject.toml",
    "STEPS.pyw",
    "scripts/audit_randomized_music.py",
    "scripts/music_audit_oracles.py",
    "scripts/music_audit_references.py",
    "scripts/check_music_audit_mutations.py",
    "scripts/music-audit-stateful-requirements.txt",
    "scripts/music_validation_scope.py",
})


def is_relevant(path):
    path = path.replace("\\", "/")
    if path.startswith("./"):
        path = path[2:]
    return path in RELEVANT_FILES or path.startswith(RELEVANT_PREFIXES)


def classify(paths):
    """Return the scope decision for a list of changed repository paths."""
    matched = sorted(path for path in paths if is_relevant(path))
    return {
        "status": "APPLICABLE" if matched else "NOT_APPLICABLE",
        "relevant": bool(matched),
        "changed_files": len(paths),
        "relevant_files": matched,
    }


def changed_paths(base, head):
    output = subprocess.check_output(
        ["git", "diff", "--name-only", f"{base}...{head}"],
        text=True, encoding="utf-8", timeout=60,
    )
    return [line for line in output.splitlines() if line.strip()]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--json-out", type=Path)
    args = parser.parse_args(argv)
    try:
        decision = classify(changed_paths(args.base, args.head))
    except (OSError, subprocess.SubprocessError) as error:
        decision = {"status": "APPLICABLE", "relevant": True, "changed_files": None,
                    "relevant_files": [], "reason": f"diff unavailable, failing closed: {error}"}
    if args.json_out:
        args.json_out.write_text(json.dumps(decision, indent=2) + "\n", encoding="utf-8")
    print(f"relevant={'true' if decision['relevant'] else 'false'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
