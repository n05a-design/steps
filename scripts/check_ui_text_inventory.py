#!/usr/bin/env python3
"""Inventory literal UI text in active application modules."""

from __future__ import annotations

import ast
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
APP_ROOT = ROOT / "app"
UI_WIDGETS = {"Label", "Button", "Radiobutton", "Checkbutton", "Menu", "OptionMenu", "create_button"}
INVENTORY_CALLS = {"title", "showinfo", "showerror", "askyesno", "askyesnocancel"}
MESSAGE_DIALOGS = {"showinfo", "showerror", "showwarning"}
# Raw exception text shown without a localized frame. Entries are pending sites in
# files frozen by other work packages; keep this list short and remove entries
# as soon as the owning package localizes them.
PENDING_RAW_EXCEPTION_SITES = {
    ("app/ui/main_window.py", "_on_language_change"),
    ("app/ui/main_window.py", "_on_new_from_example"),
}


def literal_string(node: ast.AST) -> str | None:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def is_raw_exception_text(node: ast.AST) -> bool:
    """Return True for ``str(name)`` alone or concatenated with literal text."""
    if isinstance(node, ast.Call):
        return (
            isinstance(node.func, ast.Name)
            and node.func.id == "str"
            and len(node.args) == 1
            and isinstance(node.args[0], ast.Name)
        )
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return is_raw_exception_text(node.left) or is_raw_exception_text(node.right)
    return False


def raw_exception_findings(path: Path, tree: ast.AST) -> list[str]:
    relative = path.relative_to(ROOT).as_posix()
    findings: list[str] = []
    for function in ast.walk(tree):
        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if (relative, function.name) in PENDING_RAW_EXCEPTION_SITES:
            continue
        for node in ast.walk(function):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            name = node.func.attr
            candidates: list[ast.AST] = []
            if name in MESSAGE_DIALOGS:
                candidates.extend(node.args[1:2])
                candidates.extend(k.value for k in node.keywords if k.arg == "message")
            elif name == "insert":
                candidates.extend(node.args[1:2])
            elif name in {"configure", "config"}:
                candidates.extend(k.value for k in node.keywords if k.arg == "text")
            if any(is_raw_exception_text(candidate) for candidate in candidates):
                findings.append(
                    f"{relative}:{node.lineno}: {name}: raw exception text without localized frame"
                )
    return findings


def check() -> int:
    findings: list[str] = []
    for path in sorted(APP_ROOT.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        findings.extend(sorted(set(raw_exception_findings(path, tree))))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func_name = None
            if isinstance(node.func, ast.Attribute):
                func_name = node.func.attr
            elif isinstance(node.func, ast.Name):
                func_name = node.func.id

            keywords = {
                keyword.arg: keyword.value
                for keyword in node.keywords
                if keyword.arg
            }
            candidate = None
            if func_name in UI_WIDGETS:
                candidate = keywords.get("text")
            elif func_name in INVENTORY_CALLS:
                candidate = node.args[0] if node.args else keywords.get("title")
            elif isinstance(node.func, ast.Attribute) and node.func.attr == "configure":
                candidate = keywords.get("text")

            if candidate is not None:
                value = literal_string(candidate)
                if value and value.strip():
                    findings.append(f"{path.relative_to(ROOT)}:{node.lineno}: {func_name}: {value}")

    if findings:
        print("HARD-CODED ACTIVE UI TEXT FOUND")
        for finding in findings:
            print(f"- {finding}")
        return 1
    print("UI TEXT INVENTORY PASS: no literal active widget/dialog text found")
    return 0


def main() -> int:
    if "--check" not in sys.argv:
        print("Usage: python -B scripts/check_ui_text_inventory.py --check")
        return 2
    return check()


if __name__ == "__main__":
    raise SystemExit(main())
