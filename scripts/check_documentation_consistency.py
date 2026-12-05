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

# Absolute home-directory paths reveal local account names in this public
# repository. Placeholder accounts used by tests and examples stay allowed.
PRIVATE_PATH_RE = re.compile(
    r"(?:/Users/|/home/|\b[A-Za-z]:[\\/]{1,2}Users[\\/]{1,2})([A-Za-z0-9._-]+)"
)
PLACEHOLDER_ACCOUNTS = frozenset({
    "example", "runner", "test", "tester", "user", "username", "your_user", "name", "me",
})
PRIVATE_PATH_SUFFIXES = (".md", ".py", ".json", ".txt", ".csv", ".tsv", ".yml", ".yaml", ".toml")
# Dated originals and evidence keep their bytes (AGENTS.md: preservation-first).
# They are reported to the owner instead of being rewritten.
PRIVATE_PATH_PRESERVED = (
    "archive/",
    "source_archive/",
    "docs/project/Archiv/",
    "docs/project/Technische Auswertung/",
    "docs/audits/2026-11-19-reconciliation/",
    "docs/governance/glide/upstream/",
    "manifests/html_markdown_migration.csv",
    "research/STEPS_Bibliothek/",
)


def git(*args: str, root: Path = ROOT) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=root,
        check=True,
        capture_output=True,
        encoding="utf-8",
    ).stdout.strip()


def commit_exists(revision: str, root: Path = ROOT) -> bool:
    result = subprocess.run(
        ["git", "cat-file", "-e", f"{revision}^{{commit}}"],
        cwd=root,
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


def public_definitions(source: str) -> set[str]:
    return {
        node.name for node in ast.parse(source).body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        and not node.name.startswith("_")
    }


def new_public_definitions(root: Path, baseline: str) -> dict[str, set[str]]:
    """Compare productive modules with the registry's committed base."""
    changed = set(git("diff", "--name-only", "--no-renames", baseline, "--", "src/steps", root=root).splitlines())
    changed.update(git("ls-files", "--others", "--exclude-standard", "--", "src/steps", root=root).splitlines())
    baseline_paths = set(git("ls-tree", "-r", "--name-only", baseline, "src/steps", root=root).splitlines())
    additions = {}
    for relative in sorted(changed):
        path = root / relative
        if path.suffix != ".py" or not path.is_file():
            continue
        before = public_definitions(git("show", f"{baseline}:{relative}", root=root)) if relative in baseline_paths else set()
        after = public_definitions(path.read_text(encoding="utf-8"))
        if after - before:
            additions[relative] = after - before
    return additions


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
    symbols_by_path: dict[str, set[str]] = {}
    revisions: dict[str, bool] = {}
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
        symbols_by_path.setdefault(comp["implementation_path"], set()).update(comp["public_symbols"])
        for field in ("implementation_revision", "last_tested_revision"):
            revision = comp[field]
            if revision == "HEAD":
                continue
            if revision not in revisions:
                revisions[revision] = bool(SHA_RE.fullmatch(revision) and commit_exists(revision, root))
            if not revisions[revision]:
                findings.append(f"{cid}: invalid or unknown {field} {revision!r}")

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

    baseline = reg.get("base_main_sha", "")
    if not SHA_RE.fullmatch(baseline) or not commit_exists(baseline, root):
        findings.append(f"invalid or unknown registry base_main_sha {baseline!r}")
    else:
        for relative, added in new_public_definitions(root, baseline).items():
            for symbol in sorted(added - symbols_by_path.get(relative, set())):
                findings.append(f"unregistered new public definition {relative}:{symbol}")

    # Classify every parser flag. A Windows regression test checks actual forwarding.

    py_runner = runner_path or (root / "scripts/run_skill_benchmark_pilot.py")
    ps1_wrapper = ps1_path or (root / "scripts/local_ai_benchmark.ps1")
    parity_flags = reg.get("required_cli_flags_ps1_parity") or []
    if py_runner.is_file() and ps1_wrapper.is_file() and parity_flags:
        py_flags = ast_cli_flags(py_runner)
        exempted = reg.get("cli_flags_ps1_exemptions") or {}
        for flag in sorted(py_flags - set(parity_flags) - set(exempted)):
            findings.append(f"unclassified CLI flag {flag!r}")
        for flag, reason in exempted.items():
            if flag not in py_flags or flag in parity_flags or not isinstance(reason, str) or not reason.strip():
                findings.append(f"invalid CLI parity exemption {flag!r}")
        ps1_text = re.sub(r"<#[\s\S]*?#>|(?m:^[ \t]*#.*$)", "", ps1_wrapper.read_text(encoding="utf-8"))
        forwarded_tokens = set(re.findall(r"(?<![\w-])--[a-z][a-z0-9-]*(?![\w-])", ps1_text))
        for flag in parity_flags:
            if flag not in py_flags:
                findings.append(f"CLI parity flag {flag!r} missing in {py_runner.name}")
            if flag not in forwarded_tokens:
                findings.append(f"CLI parity flag {flag!r} missing in {ps1_wrapper.name}")

    return findings


def private_path_findings(paths, read_text) -> list[str]:
    """Return absolute local home paths outside the preserved historical areas."""
    findings: list[str] = []
    for relative in paths:
        if not relative.endswith(PRIVATE_PATH_SUFFIXES) or relative.startswith(PRIVATE_PATH_PRESERVED):
            continue
        try:
            text = read_text(relative)
        except (OSError, UnicodeDecodeError):
            continue
        for number, line in enumerate(text.splitlines(), 1):
            for match in PRIVATE_PATH_RE.finditer(line):
                if match.group(1).lower() not in PLACEHOLDER_ACCOUNTS:
                    findings.append(f"{relative}:{number}: absolute local user path; use a placeholder")
                    break
    return findings


def check_private_paths(root: Path = ROOT) -> list[str]:
    paths = git("ls-files", root=root).splitlines()
    return private_path_findings(paths, lambda relative: (root / relative).read_text(encoding="utf-8"))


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
    findings.extend(check_private_paths(ROOT))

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
    print("No absolute local user paths outside preserved historical areas: PASS")
    return 0


def main() -> int:
    if "--check" not in sys.argv:
        print("Usage: python -B scripts/check_documentation_consistency.py --check")
        return 2
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
