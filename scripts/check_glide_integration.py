"""Verify the STEPS host contract and the pinned Glide framework bytes."""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path, PurePosixPath
import sys
import tomllib

from rehearse_glide_adoption import is_link, source_files

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = "eddaa0e179a44cc7a4a4c9de958ce32b5ff046cd3e24e4027addba2f897273aa"
PRODUCT_IDS = ["glide", "steps", "chess-and-chains"]
QA_MODULE = "tools/glide_layout_qa.py"
PACKAGE_MANIFESTS = {"glide_shell": "SHELL_MANIFEST.json", "glide_bento": "BENTO_MANIFEST.json"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checked_file(root, name):
    relative = PurePosixPath(name)
    require(not relative.is_absolute() and ".." not in relative.parts and "\\" not in name
            and ":" not in name, f"invalid contract path: {name}")
    path = root
    for part in relative.parts:
        path /= part
        require(path.exists() and not is_link(path), f"missing or redirected: {name}")
    require(path.is_file(), f"expected file: {name}")
    return path


def json_file(root, name):
    return json.loads(checked_file(root, name).read_bytes())


def check_framework(root, pin):
    snapshot = json_file(root, pin["path"])
    require(snapshot["snapshot_id"] == pin["snapshot"] == SNAPSHOT, "wrong framework snapshot")
    require(snapshot["source_byte_contract"] == "git-blobs"
            and snapshot["source_has_local_changes"] is False, "dirty framework provenance")

    for source, integration in (
        ("source_commit", "source_commit"), ("shell_version", "shell"),
        ("bento_version", "bento"), ("shell_compat_since", "shell_compat_since"),
        ("bento_shell_min_version", "bento_shell_min"), ("glide_system_version", "glide_system"),
    ):
        require(snapshot[source] == pin[integration], f"checkpoint version mismatch: {source}")

    digest = hashlib.sha256(f"{snapshot['source_commit']}\n{snapshot['local_changes_sha256']}\n".encode())
    expected = {package: {} for package in PACKAGE_MANIFESTS}
    for entry in snapshot["files"]:
        path, checksum = entry["path"], entry["sha256"]
        digest.update(f"{path}\t{checksum}\n".encode())
        if path == QA_MODULE:
            require(hashlib.sha256(checked_file(root, QA_MODULE).read_bytes()).hexdigest() == checksum,
                    f"checkpoint bytes differ: {QA_MODULE}")
        prefix, package, *parts = PurePosixPath(path).parts
        if prefix == "src" and package in expected and parts:
            name = "/".join(parts)
            if name == PACKAGE_MANIFESTS[package]:
                continue
            target = checked_file(root, f"{package}/{name}")
            require(hashlib.sha256(target.read_bytes()).hexdigest() == checksum,
                    f"checkpoint bytes differ: {package}/{name}")
            expected[package][name] = checksum
    require(digest.hexdigest() == SNAPSHOT, "checkpoint inventory digest mismatch")
    require(QA_MODULE in {entry["path"] for entry in snapshot["files"]}, "checkpoint carries no layout QA module")

    for package, manifest_name in PACKAGE_MANIFESTS.items():
        name = f"{package}/{manifest_name}"
        require(name == pin[f"{package.removeprefix('glide_')}_manifest"], f"wrong manifest path: {name}")
        manifest_bytes = checked_file(root, name).read_bytes()
        require(hashlib.sha256(manifest_bytes).hexdigest()
                == pin["adopted_manifest_sha256"][package.removeprefix("glide_")],
                f"adopted manifest bytes differ: {name}")
        manifest = json.loads(manifest_bytes)
        require(manifest["paket"] == package and manifest["quell_commit"] == pin["source_commit"]
                and manifest["lizenz"] == "MPL-2.0", f"manifest provenance: {name}")
        require(manifest["dateien"] == expected[package], f"manifest asset inventory mismatch: {name}")
        version_key = f"{package.removeprefix('glide_')}_version"
        require(manifest[version_key] == pin[package.removeprefix("glide_")], f"manifest version mismatch: {name}")
        directory = root / package
        files = {
            path.relative_to(directory).as_posix()
            for path in directory.rglob("*")
            if path.is_file() and "__pycache__" not in path.relative_to(directory).parts
        }
        require(files == {*expected[package], manifest_name}, f"unexpected package members: {package}")

    shell = json_file(root, pin["shell_manifest"])
    bento = json_file(root, pin["bento_manifest"])
    require(shell["framework_snapshot"] == SNAPSHOT and shell["glide_system_version"] == pin["glide_system"]
            and shell["quelle_unveraendert"] is True, "Shell provenance mismatch")
    require(bento["shell_min_version"] == pin["bento_shell_min"], "Bento minimum Shell version mismatch")
    catalog = json_file(root, "glide_shell/ECOSYSTEM_CATALOG.json")
    require(catalog["catalog_version"] == pin["catalog"], "catalog version mismatch")
    require([product["id"] for product in catalog["products"]] == PRODUCT_IDS, "catalog product order mismatch")
    for product in catalog["products"]:
        for extension in ("svg", "png"):
            checked_file(root, f"glide_shell/brand_assets/{product['id']}.{extension}")
        require(all(product["description"].get(lang) for lang in ("de", "en")),
                f"incomplete catalog copy: {product['id']}")


def check_contract(root, contract):
    require(contract["schema_version"] == 1 and contract["project_id"] == "steps"
            and contract["canonical_repository"] == "https://github.com/n05a-design/glide-to-do",
            "wrong integration contract")
    require(contract["approved_exceptions"] == [], "unapproved exception")
    for name in contract["design_contracts"]:
        checked_file(root, name)
    require({"design-richtlinien", "glide-aufbau", "glide-shell", "glide-bento"} == set(contract["skills"]),
            "required Glide skills missing from contract")
    required_docs = {
        "glide_shell/DESIGN_RICHTLINIEN.md", "glide_bento/BENTO_DESIGN_CONTRACT.md",
        "docs/governance/glide/upstream/DESIGN_RICHTLINIEN.md",
    }
    require(required_docs <= set(contract["design_contracts"]), "required design contracts missing")
    for skill in contract["skills"]:
        agent = checked_file(root, f".agents/skills/{skill}/SKILL.md")
        claude = checked_file(root, f".claude/skills/{skill}/SKILL.md")
        require(agent.read_bytes() == claude.read_bytes(), f"skill mirrors differ: {skill}")
    standards = contract["standards"]
    provenance = json_file(root, standards["provenance"])
    require(provenance["commit"] == standards["commit"], "standards source revision mismatch")
    checked_file(root, standards["inventory"])
    checked_file(root, contract["feedback_contract"])
    checked_file(root, contract["update_contract"])
    require({"desktop", "navigation", "home", "catalog", "gallery", "settings"} <= set(contract["productive_sites"]),
            "productive site missing from contract")
    for name, site in contract["productive_sites"].items():
        tree = ast.parse(checked_file(root, site["file"]).read_bytes())
        called = {
            node.func.id for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
        }
        called.update(
            node.func.value.id for node in ast.walk(tree)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
        )
        for symbol in site["names"]:
            require(symbol in called, f"productive binding missing: {name}/{symbol}")


def check_python(root):
    sys.path.insert(0, str(root))
    try:
        from glide_shell.conformance import check_project, imports

        modules = list(source_files(root))
        findings = check_project(root, host_modules=modules)
        require(not findings, "\n".join(map(str, findings)))
        for module in modules:
            if module.is_relative_to(root / "src/steps"):
                for line, name in imports(module):
                    require(name.split(".", 1)[0] not in {"app", "tkinter", "glide_shell", "glide_bento"},
                            f"music layer violates dependency contract: {module}:{line} {name}")
    finally:
        sys.path.remove(str(root))

    package_version = tomllib.loads(checked_file(root, "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    app_version = checked_file(root, "VERSION").read_text(encoding="utf-8").strip()
    require(package_version == app_version.removesuffix("-dev") + ".dev0", "contradictory package version")
    for name, symbol, expected in (
        ("src/steps/__init__.py", "__version__", package_version),
        ("src/steps/storage/project_io.py", "CURRENT_APP_VERSION", app_version),
    ):
        body = ast.parse(checked_file(root, name).read_bytes()).body
        values = []
        for node in body:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
            if any(isinstance(target, ast.Name) and target.id == symbol for target in targets):
                values.append(ast.literal_eval(node.value))
        require(values == [expected], f"contradictory {symbol} in {name}")


def check(root=ROOT):
    contract = json_file(root, "GLIDE_INTEGRATION_MANIFEST.json")
    check_framework(root, contract["checkpoint"])
    check_contract(root, contract)
    check_python(root)


def main():
    try:
        check()
    except (OSError, ValueError, SyntaxError, KeyError, TypeError) as error:
        print(f"Glide integration FAIL: {error}", file=sys.stderr)
        return 1
    print("Glide integration PASS: snapshot bytes, packages, catalog, skills, adapters, layers, versions")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
