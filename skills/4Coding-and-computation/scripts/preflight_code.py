#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Stage 4 unified mechanical preflight checker.

Aggregates bytecode_guard, implementation_contract, innovation,
mechanism_decisions, problem_contract, result_contract, spec_claims,
claim_data_sufficiency, claim_quality, and comment_style checks.
"""
from __future__ import annotations

import argparse
import ast
import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[3]
ENTRY_FILES = ("run_all.py", "innovation.py", "figures_data.py", "validate_results.py")

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass


def _is_bytecode_guard(stmt: ast.stmt) -> bool:
    """Return True when ``stmt`` assigns ``sys.dont_write_bytecode = True``."""
    if not isinstance(stmt, ast.Assign):
        return False
    val = stmt.value
    if not (isinstance(val, ast.Constant) and val.value is True):
        return False
    for target in stmt.targets:
        if (isinstance(target, ast.Attribute)
                and isinstance(target.value, ast.Name)
                and target.value.id == "sys"
                and target.attr == "dont_write_bytecode"):
            return True
    return False


def _local_import_names(stmt: ast.stmt, local_mods: set[str]) -> list[str]:
    """Return local sibling module names imported by ``stmt``."""
    hits: list[str] = []
    if isinstance(stmt, ast.Import):
        for alias in stmt.names:
            top = alias.name.split(".", 1)[0]
            if top in local_mods:
                hits.append(alias.name)
    elif isinstance(stmt, ast.ImportFrom) and stmt.module:
        top = stmt.module.split(".", 1)[0]
        if top in local_mods:
            hits.append(stmt.module)
    return hits


def _iter_top_statements(body: list[ast.stmt]):
    """Yield top-level statements in execution order, descending into ``try`` blocks."""
    for stmt in body:
        yield stmt
        if isinstance(stmt, ast.Try):
            yield from _iter_top_statements(stmt.body)
            for handler in stmt.handlers:
                yield from _iter_top_statements(handler.body)
            yield from _iter_top_statements(stmt.orelse)
            yield from _iter_top_statements(stmt.finalbody)


def check_bytecode_guard(root: Path) -> dict:
    """Verify entry scripts disable Python bytecode before importing local code modules."""
    code_dir = root / "code"
    if not code_dir.is_dir():
        return {"name": "bytecode_guard", "status": "SKIP", "returncode": 0,
                "reason": "缺 code/ 目录", "issues": [], "command": ""}

    targets = [code_dir / name for name in ENTRY_FILES if (code_dir / name).is_file()]
    if not targets:
        return {"name": "bytecode_guard", "status": "SKIP", "returncode": 0,
                "reason": "无入口脚本（run_all.py/innovation.py/figures_data.py/validate_results.py）",
                "issues": [], "command": ""}

    local_mods = {"studio", "core"}
    local_mods.update(p.stem for p in code_dir.glob("*.py"))
    local_mods.update(p.name for p in code_dir.iterdir()
                      if p.is_dir() and (p / "__init__.py").is_file())

    issues: list[str] = []
    for path in targets:
        rel = path.relative_to(root).as_posix()
        try:
            tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=rel)
        except (OSError, SyntaxError, ValueError) as exc:
            issues.append(f"{rel}: 无法解析源码：{exc}")
            continue

        guard_line: int | None = None
        first_local_import: tuple[int, str] | None = None
        for stmt in _iter_top_statements(tree.body):
            if guard_line is None and _is_bytecode_guard(stmt):
                guard_line = stmt.lineno
            if first_local_import is None:
                local_hits = _local_import_names(stmt, local_mods)
                if local_hits:
                    first_local_import = (stmt.lineno, local_hits[0])

        if guard_line is None:
            issues.append(f"{rel}: 缺少 `sys.dont_write_bytecode = True`（需写在导入本地模块之前）")
        elif first_local_import is not None and guard_line > first_local_import[0]:
            issues.append(
                f"{rel}: `sys.dont_write_bytecode = True`（第 {guard_line} 行）"
                f"晚于本地导入 `{first_local_import[1]}`（第 {first_local_import[0]} 行）"
            )

    return {
        "name": "bytecode_guard",
        "status": "PASS" if not issues else "FAIL",
        "returncode": 0 if not issues else 1,
        "issues": issues,
        "command": "builtin:bytecode_guard",
    }


def _run_subprocess(name: str, cmd: list[str], *, cwd: Path, skip_reason: str | None = None) -> dict:
    """Execute one Stage 4 checker command and normalize its result record."""
    if skip_reason is not None:
        return {"name": name, "status": "SKIP", "returncode": 0,
                "reason": skip_reason, "output": [], "command": " ".join(cmd)}

    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    prev_pp = env.get("PYTHONPATH", "")
    env["PYTHONPATH"] = str(PROJECT) if not prev_pp else f"{PROJECT}{os.pathsep}{prev_pp}"

    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    raw_lines = [line.rstrip() for line in (proc.stdout + "\n" + proc.stderr).splitlines() if line.strip()]
    return {
        "name": name,
        "status": "PASS" if proc.returncode == 0 else "FAIL",
        "returncode": proc.returncode,
        "output": raw_lines[:30],
        "command": " ".join(cmd),
    }


def run_preflight(root: Path, files: list[str] | None = None) -> dict:
    """Run all applicable Stage 4 mechanical checks on ``root``."""
    root = Path(root).resolve()
    py = sys.executable

    has_impl = any((root / rel).is_file() for rel in (
        "config/implementation_contract.json",
        "reports/IMPLEMENTATION_CONTRACT.json",
        "reports/IMPLEMENTATION_EVIDENCE.json",
    ))
    has_inno = any((root / rel).is_file() for rel in (
        "config/innovation.json",
        "reports/INNOVATION_LEDGER.json",
    ))
    has_mech = any((root / rel).is_file() for rel in (
        "reports/METHODS.json",
        "reports/IMPLEMENTATION_NOTES.json",
    ))
    has_prob = (root / "reports/PROBLEM_CONTRACT.json").is_file()
    has_result_registry = (root / "results/registry.json").is_file()
    has_manifest = (root / "figures/DATA_MANIFEST.json").is_file()
    has_claims = (root / "reports/CLAIMS.json").is_file()
    has_code = (root / "code").is_dir()

    comment_cmd = [
        py, str(PROJECT / "skills/4Coding-and-computation/scripts/check_comment_style.py"),
        "--root", str(root), "--strict",
    ]
    if files:
        comment_cmd.extend(["--files", *files])

    checks = [
        check_bytecode_guard(root),
        _run_subprocess(
            "implementation_contract",
            [py, str(PROJECT / "lib/web/check_implementation_contract.py"),
             "--root", str(root), "--stage", "code"],
            cwd=PROJECT,
            skip_reason=None if has_impl else "未启用实现保真契约",
        ),
        _run_subprocess(
            "innovation",
            [py, str(PROJECT / "lib/web/check_innovation.py"),
             "--root", str(root), "--stage", "code"],
            cwd=PROJECT,
            skip_reason=None if has_inno else "未启用创新台账",
        ),
        _run_subprocess(
            "mechanism_decisions",
            [py, str(PROJECT / "skills/7Route-diagram/scripts/check_mechanism_decisions.py"),
             "--root", str(root), "--stage", "code"],
            cwd=PROJECT,
            skip_reason=None if has_mech else "无 METHODS.json / IMPLEMENTATION_NOTES.json",
        ),
        _run_subprocess(
            "problem_contract",
            [py, "-m", "lib.problem_contract", "--root", str(root), "--stage", "code"],
            cwd=PROJECT,
            skip_reason=None if has_prob else "无 PROBLEM_CONTRACT.json",
        ),
        _run_subprocess(
            "result_contract",
            [py, "-m", "lib.result_contract", "--root", str(root), "audit"],
            cwd=PROJECT,
            skip_reason=None if has_result_registry else "无 results/registry.json",
        ),
        _run_subprocess(
            "spec_claims",
            [py, str(PROJECT / "skills/research-figures/data-figures/scripts/check_spec_claims.py"),
             "--root", str(root), "--stage", "code"],
            cwd=PROJECT,
            skip_reason=None if has_manifest else "无 figures/DATA_MANIFEST.json",
        ),
        _run_subprocess(
            "claim_data_sufficiency",
            [py, str(PROJECT / "lib/web/check_claim_data_sufficiency.py"),
             "--root", str(root)],
            cwd=PROJECT,
            skip_reason=None if (has_manifest or has_claims) else "无 CLAIMS.json / DATA_MANIFEST.json",
        ),
        _run_subprocess(
            "claim_quality",
            [py, str(PROJECT / "skills/research-figures/director/check_claim_quality.py"),
             "--claims", str(root / "reports/CLAIMS.json")],
            cwd=PROJECT,
            skip_reason=None if has_claims else "无 reports/CLAIMS.json",
        ),
        _run_subprocess(
            "comment_style",
            comment_cmd,
            cwd=PROJECT,
            skip_reason=None if has_code else "无 code/ 目录",
        ),
    ]

    summary = {
        "pass": sum(1 for c in checks if c["status"] == "PASS"),
        "fail": sum(1 for c in checks if c["status"] == "FAIL"),
        "skip": sum(1 for c in checks if c["status"] == "SKIP"),
    }
    return {
        "schema_version": 1,
        "root": str(root),
        "status": "PASS" if summary["fail"] == 0 else "FAIL",
        "summary": summary,
        "checks": checks,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="工作区根目录")
    ap.add_argument("--json", action="store_true", help="输出结构化 JSON")
    ap.add_argument("--files", nargs="*", default=None,
                    help="仅检查指定文件列表（透传给 check_comment_style.py）")
    args = ap.parse_args(argv)

    result = run_preflight(args.root, args.files or None)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        s = result["summary"]
        print(f"Stage 4 preflight {result['status']}: pass={s['pass']} fail={s['fail']} skip={s['skip']} ({result['root']})")
        for item in result["checks"]:
            tag = f"[{item['status']}]"
            if item["status"] == "SKIP":
                print(f"  {tag} {item['name']}: {item.get('reason', '')}")
            elif item["status"] == "PASS":
                print(f"  {tag} {item['name']}")
            else:
                print(f"  {tag} {item['name']} (rc={item['returncode']}): {item['command']}")
                for line in item.get("issues") or item.get("output") or []:
                    print(f"      {line}")
    return 0 if result["summary"]["fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
