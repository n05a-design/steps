#!/usr/bin/env python3
"""Check documentation status axes, AST code-to-docs traceability, and CLI parity."""

from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRY_PATH = Path("docs/engineering/COMPONENT_TRACEABILITY_REGISTRY.json")
STATUS_DOCUMENTS = (
    Path("docs/IMPLEMENTATION.md"),
    Path("docs/product/V1.0.0_PRODUCT_CONTRACT.md"),
    Path("docs/project/PROJECT_OVERVIEW.md"),
    Path("docs/roadmap/ROADMAP_AND_RESOURCE_PLAN.md"),
)
SHA_RE = re.compile(r"\b[0-9a-f]{40}\b")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def commit_exists(revision: str) -> bool:
    result = subprocess.run(
        ["git", "cat-file", "-e", f"{revision}^{{commit}}"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    return result.returncode == 0


def snapshot_revisions(text: str) -> set[str]:
    marker = re.compile(
        r"(?:immutable snapshot|repository baseline|main at|main-referenz|main-Referenz|main-stand|Aktuelle `main`-Referenz)",
        re.IGNORECASE,
    )
    revisions: set[str] = set()
    for line in text.splitlines():
        if marker.search(line):
            revisions.update(SHA_RE.findall(line))
    return revisions


def version_axes(root: Path = ROOT) -> dict[str, str]:
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    pyproject = (root / "pyproject.toml").read_text(encoding="utf-8")
    init_file = (root / "src/steps/__init__.py").read_text(encoding="utf-8")

    pyproject_match = re.search(r'version\s*=\s*"([^"]+)"', pyproject)
    init_match = re.search(r'__version__\s*=\s*"([^"]+)"', init_file)
    return {
        "VERSION": version,
        "pyproject": pyproject_match.group(1) if pyproject_match else "",
        "src.steps": init_match.group(1) if init_match else "",
    }


def ast_defined_symbols(py_path: Path) -> set[str]:
    """Extract top-level defined functions, classes, and assignments via AST without importing."""
    tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
    symbols: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            symbols.add(node.name)
        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    symbols.add(target.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            symbols.add(node.target.id)
    return symbols


def ast_cli_flags(py_path: Path) -> set[str]:
    """Extract --flag arguments registered via parser.add_argument(...) using pure AST."""
    tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
    flags: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument":
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and arg.value.startswith("--"):
                    flags.add(arg.value)
    return flags


def check_traceability_registry(
    root: Path = ROOT,
    registry_path: Path | None = None,
    *,
    ps1_path: Path | None = None,
    runner_path: Path | None = None,
) -> list[str]:
    """Pure AST & filesystem code-to-documentation consistency check."""
    findings: list[str] = []
    reg_file = registry_path or (root / REGISTRY_PATH)
    if not reg_file.is_file():
        return [f"missing traceability registry: {reg_file}"]

    try:
        reg = json.loads(reg_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        return [f"invalid JSON in traceability registry {reg_file}: {exc}"]

    allowed = reg.get("allowed_statuses") or {}
    components = reg.get("components")
    if not isinstance(components, list) or not components:
        return ["traceability registry has no components"]

    required_fields = (
        "id", "category", "package_root", "implementation_path", "public_symbols",
        "purpose", "owner_role", "dependencies", "io_contract", "error_states",
        "canonical_docs", "tests", "implementation_revision", "last_tested_revision",
        "verified_date", "technical_status", "empirical_status",
        "domain_release_status", "known_limits",
    )

    seen_ids: set[str] = set()
    covered_packages: set[str] = set()
    for comp in components:
        cid = comp.get("id", "<missing>")
        if not isinstance(cid, str) or not cid or cid in seen_ids:
            findings.append(f"duplicate or invalid component id: {cid!r}")
            continue
        seen_ids.add(cid)
        missing_fields = [f for f in required_fields if f not in comp]
        if missing_fields:
            findings.append(f"{cid}: missing required fields {missing_fields}")
            continue
        covered_packages.add(comp["package_root"])

        for status_key in ("technical_status", "empirical_status", "domain_release_status"):
            valid_vals = set(allowed.get(status_key) or [])
            if valid_vals and comp[status_key] not in valid_vals:
                findings.append(f"{cid}: invalid {status_key}={comp[status_key]!r}")

        impl_file = root / comp["implementation_path"]
        if not impl_file.is_file():
            findings.append(f"{cid}: missing implementation_path {comp['implementation_path']}")
        elif impl_file.suffix == ".py" and comp["public_symbols"]:
            defined = ast_defined_symbols(impl_file)
            for sym in comp["public_symbols"]:
                if sym not in defined:
                    findings.append(f"{cid}: referenced public symbol {sym!r} not found in {comp['implementation_path']}")

        if not comp["canonical_docs"]:
            findings.append(f"{cid}: no canonical_docs listed")
        for doc_rel in comp["canonical_docs"]:
            if not (root / doc_rel).is_file():
                findings.append(f"{cid}: missing canonical_doc {doc_rel}")

        for test_rel in comp["tests"]:
            if not (root / test_rel).is_file():
                findings.append(f"{cid}: missing test file {test_rel}")

    # Check that every productive subpackage under src/steps/ is registered
    steps_dir = root / "src/steps"
    if steps_dir.is_dir():
        for sub in sorted(steps_dir.iterdir()):
            if sub.is_dir() and not sub.name.startswith("_") and (sub / "__init__.py").is_file():
                pkg_rel = f"src/steps/{sub.name}"
                if pkg_rel not in covered_packages:
                    findings.append(f"unregistered productive package: {pkg_rel}")

    # Check CLI flag parity between Python benchmark runner and PowerShell wrapper
    py_runner = runner_path or (root / "scripts/run_skill_benchmark_pilot.py")
    ps1_wrapper = ps1_path or (root / "scripts/local_ai_benchmark.ps1")
    parity_flags = reg.get("required_cli_flags_ps1_parity") or []
    if py_runner.is_file() and ps1_wrapper.is_file() and parity_flags:
        py_flags = ast_cli_flags(py_runner)
        ps1_text = ps1_wrapper.read_text(encoding="utf-8")
        for flag in parity_flags:
            if flag not in py_flags:
                findings.append(f"CLI parity flag {flag!r} missing in {py_runner.name}")
            if flag not in ps1_text:
                findings.append(f"CLI parity flag {flag!r} missing in {ps1_wrapper.name}")

    return findings


def check() -> int:
    head = git("rev-parse", "HEAD")
    findings: list[str] = []

    seen: dict[str, list[str]] = {}
    for relative in STATUS_DOCUMENTS:
        path = ROOT / relative
        if not path.is_file():
            findings.append(f"missing active status document: {relative}")
            continue
        text = path.read_text(encoding="utf-8")
        for sha in sorted(snapshot_revisions(text)):
            seen.setdefault(sha, []).append(str(relative))
            if not commit_exists(sha):
                findings.append(f"{relative}: unknown commit snapshot {sha}")

    axes = version_axes()
    if axes["pyproject"] and axes["pyproject"] != axes["src.steps"]:
        findings.append(
            f"package version mismatch: pyproject={axes['pyproject']} src.steps={axes['src.steps']}"
        )
    version_base = re.sub(r"(?:-|_).*$", "", axes["VERSION"])
    pyproject_base = re.sub(r"[^0-9.].*$", "", axes["pyproject"]).rstrip(".")
    if axes["VERSION"] and axes["pyproject"] and pyproject_base != version_base:
        findings.append(
            f"development/version-axis mismatch: VERSION={axes['VERSION']} pyproject={axes['pyproject']}"
        )

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    readme_de = (ROOT / "README.de.md").read_text(encoding="utf-8")
    if "No complete English/German UI localization" in readme:
        findings.append("README.md contradicts the implemented i18n catalogs")
    if "keine vollständige englisch/deutsche" in readme_de.lower():
        findings.append("README.de.md contradicts the implemented i18n catalogs")

    findings.extend(check_traceability_registry(ROOT))

    if findings:
        print("DOCUMENTATION CONSISTENCY FAIL")
        for finding in findings:
            print(f"- {finding}")
        return 1

    print(f"DOCUMENTATION CONSISTENCY PASS at HEAD {head}")
    print(
        "Version axes:"
        f" VERSION={axes['VERSION']}"
        f" pyproject={axes['pyproject']}"
        f" src.steps={axes['src.steps']}"
    )
    print(
        "Immutable snapshot commits:"
        f" {len(seen)} references across {len(STATUS_DOCUMENTS)} active status documents"
    )
    print("Traceability registry & AST/CLI parity: PASS")
    return 0


def main() -> int:
    if "--check" not in sys.argv:
        print("Usage: python -B scripts/check_documentation_consistency.py --check")
        return 2
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
