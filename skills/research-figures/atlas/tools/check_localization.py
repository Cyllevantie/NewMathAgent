#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Find hard-coded Chinese text in a template's ``draw`` body.

The atlas templates follow the paper language via ``ctx.L(...)``.  A CJK
literal passed straight to ``set_xlabel`` / ``annotate`` / a legend stays
Chinese even in an English paper.  ``demo_data`` strings are data, not chrome,
so only ``draw`` (and helpers it calls) is scanned.

Usage:
    python tools/check_localization.py
    python tools/check_localization.py --json
    python tools/check_localization.py --index D23
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CJK = re.compile(r"[㐀-鿿]")

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def _draw_nodes(tree: ast.Module):
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) \
                and node.name == "draw":
            yield node


def _translator_call(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    return (isinstance(node.func, ast.Attribute)
            and node.func.attr in {"L", "data_label", "data_labels"})


def _error_message(node, parents) -> bool:
    """Error strings are developer-facing; they may stay Chinese."""
    current = parents.get(id(node))
    while current is not None:
        if isinstance(current, ast.Raise):
            return True
        if isinstance(current, ast.Call):
            func = current.func
            name = func.id if isinstance(func, ast.Name) else (
                func.attr if isinstance(func, ast.Attribute) else "")
            if name.endswith("Error"):
                return True
        current = parents.get(id(current))
    return False


def _regex_literal(node, parents) -> bool:
    """Code literals (regex ranges, character comparisons) are not chrome."""
    current = parents.get(id(node))
    while current is not None:
        if isinstance(current, ast.Compare):
            return True
        if isinstance(current, ast.Call):
            func = current.func
            name = func.id if isinstance(func, ast.Name) else (
                func.attr if isinstance(func, ast.Attribute) else "")
            if name == "compile" and node in current.args:
                return True
        current = parents.get(id(current))
    return False


def _module_functions(tree: ast.Module) -> dict:
    return {node.name: node for node in tree.body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))}


def _reachable(draw, funcs: dict) -> list:
    seen = {draw.name}
    queue = [draw]
    while queue:
        node = queue.pop()
        for child in ast.walk(node):
            if isinstance(child, ast.Call) and isinstance(child.func, ast.Name):
                target = funcs.get(child.func.id)
                if target is not None and target.name not in seen:
                    seen.add(target.name)
                    queue.append(target)
    return [funcs[name] for name in seen]


def _style_keys(node) -> set[str]:
    keys = set()
    for child in ast.walk(node):
        if (isinstance(child, ast.Subscript)
                and isinstance(child.value, ast.Name)
                and child.value.id == "STYLE"
                and isinstance(child.slice, ast.Constant)
                and isinstance(child.slice.value, str)):
            keys.add(child.slice.value)
    return keys


def _scan(path: Path) -> list[dict]:
    try:
        tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
    except SyntaxError:
        return []
    funcs = _module_functions(tree)
    hits = []
    for draw in _draw_nodes(tree):
        reachable = _reachable(draw, funcs)
        style_keys = set()
        for function in reachable:
            style_keys |= _style_keys(function)
            doc = ast.get_docstring(function, clean=False)
            translated = set()
            parents = {}
            for parent in ast.walk(function):
                for child in ast.iter_child_nodes(parent):
                    parents[id(child)] = parent
            for node in ast.walk(function):
                if _translator_call(node):
                    for arg in node.args:
                        translated.add(id(arg))
            for node in ast.walk(function):
                if not isinstance(node, ast.Constant) \
                        or not isinstance(node.value, str):
                    continue
                if id(node) in translated or not CJK.search(node.value):
                    continue
                if doc and node.value == doc:
                    continue
                if _error_message(node, parents) or _regex_literal(node, parents):
                    continue
                hits.append({"line": int(getattr(node, "lineno", 0)),
                             "function": function.name,
                             "text": node.value})
        for node in tree.body:
            if not isinstance(node, ast.Assign):
                continue
            if not any(isinstance(t, ast.Name) and t.id == "STYLE"
                       for t in node.targets):
                continue
            if not isinstance(node.value, ast.Dict):
                continue
            for key, value in zip(node.value.keys, node.value.values):
                if not (isinstance(key, ast.Constant)
                        and isinstance(key.value, str)):
                    continue
                if key.value not in style_keys:
                    continue
                if not ("label" in key.value.lower()
                        or "title" in key.value.lower()):
                    continue
                if (isinstance(value, ast.Constant)
                        and isinstance(value.value, str)
                        and CJK.search(value.value)):
                    hits.append({"line": int(getattr(value, "lineno", 0)),
                                 "function": "STYLE",
                                 "text": value.value})
    return hits


def check(index: str | None = None) -> dict:
    findings = []
    for path in sorted((ROOT / "figures" / "data").glob("*/figure.py")):
        source = path.read_text(encoding="utf-8", errors="replace")
        match = re.search(r'^INDEX\s*=\s*"(D\d+)"', source, re.M)
        idx = match.group(1) if match else path.parent.name
        if index and idx != index:
            continue
        hits = _scan(path)
        if hits:
            findings.append({"index": idx, "folder": path.parent.name,
                             "hits": hits})
    return {"checker": "check_localization", "figures": len(findings),
            "hits": sum(len(f["hits"]) for f in findings),
            "findings": findings}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--index")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    result = check(args.index)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"{result['figures']} figure(s), {result['hits']} hard-coded CJK string(s)")
        for item in result["findings"]:
            for hit in item["hits"]:
                print(f"  {item['index']} {item['folder']}:{hit['line']}  {hit['text']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
