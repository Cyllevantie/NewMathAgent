"""Deterministic mechanical checks for U3 (computation, constraints, checkpoints, knife-edge)."""

from __future__ import annotations

import argparse
import ast
from decimal import Decimal, InvalidOperation
import json
import math
import re
from pathlib import Path
from typing import Any

_CHECKPOINT_TOKENS = (
    "checkpoint",
    "compute_checkpoint",
    "save_state",
    "save_checkpoint",
    "pickle.dump",
    "json.dump",
    "np.savez",
    "torch.save",
)
_HEAVY_SOLVER_HINTS = (
    "differential_evolution",
    "dual_annealing",
    "basinhopping",
    "minimize",
    "milp",
    "linprog",
    "solve_ivp",
    "NSGA2",
    "optuna",
    "pulp",
    "gurobipy",
    "cvxpy",
)


def _read_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def _emit(check: str, status: str, issues: list[str], advisories: list[str] | None = None, **extra: Any) -> int:
    payload = {
        "check": check,
        "status": status,
        "issues": issues,
        "advisories": advisories or [],
        **extra,
    }
    print(json.dumps(payload, ensure_ascii=False, indent=2))
    if status in ("PASS", "ADVISORY", "NOT_APPLICABLE"):
        return 0
    if status in ("NEEDS_INPUT", "UNVERIFIED"):
        return 2
    return 1


_DEGENERATE_METRIC_PREFIXES = (
    "unsupported_",
    "unidentifiable_",
    "not_identifiable",
    "missing_",
    "unverified_",
)
_Q_RESULT_FILE_RE = re.compile(
    r"^(?:q|problem_?|task_?|sub_?|question_?)\d+(?:[_-].*)?\.json$",
    re.IGNORECASE,
)
_EXCLUDED_RESULT_FILENAMES = frozenset({
    "data_freeze.json",
    "metrics_registry.json",
    "manifest.json",
    "registry.json",
    "metric-spec.json",
    "validation.json",
    "validation-spec.json",
})
_EXCLUDED_RESULT_SUFFIX_RE = re.compile(
    r"(?:[_-](?:audit|validation|receipts?|diagnostics?|spec))\.json$",
    re.IGNORECASE,
)
_EMPTY_RESULT_STATUSES = frozenset({"not_identifiable", "unidentifiable", "skipped", "empty"})


def _is_degenerate_zero_value(raw_v: Any) -> bool:
    """Return True when a metric value is missing, empty, non-finite, False, or numerically zero."""
    if raw_v is None or raw_v is False:
        return True
    if isinstance(raw_v, bool):
        return False
    if isinstance(raw_v, (int, float)):
        return not math.isfinite(raw_v) or raw_v == 0
    if isinstance(raw_v, str):
        text = raw_v.strip().lower()
        if text in ("", "none", "null", "nan", "n/a", "na", "false"):
            return True
        try:
            dec = Decimal(text)
            return not dec.is_finite() or dec == 0
        except InvalidOperation:
            try:
                fv = float(text)
                return not math.isfinite(fv) or fv == 0.0
            except ValueError:
                return False
    return False


def _is_question_result_file(path: Path) -> bool:
    name_low = path.name.lower()
    if name_low in _EXCLUDED_RESULT_FILENAMES or _EXCLUDED_RESULT_SUFFIX_RE.search(name_low):
        return False
    return bool(_Q_RESULT_FILE_RE.fullmatch(path.name))


def _check_all_empty_question_results(root: Path) -> str | None:
    """Flag when every per-question results/*.json abdicates computation with not_identifiable/null."""
    res_dir = root / "results"
    if not res_dir.is_dir():
        return None
    q_files = sorted(p for p in res_dir.iterdir() if p.is_file() and _is_question_result_file(p))
    if not q_files:
        return None
    parsed_docs: list[tuple[str, dict[str, Any]]] = []
    for qf in q_files:
        doc = _read_json(qf)
        if isinstance(doc, dict):
            parsed_docs.append((qf.name, doc))
    if not parsed_docs:
        return None
    if all(
        str(doc.get("status") or "").strip().lower() in _EMPTY_RESULT_STATUSES and doc.get("objective") is None
        for _, doc in parsed_docs
    ):
        names = ", ".join(name for name, _ in parsed_docs[:4])
        return (
            f"全部 {len(parsed_docs)} 份子问题结果 ({names}) 均为 not_identifiable / objective=null，"
            "缺少可复现的量化求解输出；对于无附表开放题，请基于物理/文献先验构建显式标注 synthetic/benchmark "
            "的仿真与参数扫描实验并登记真实数值指标，严禁交白卷"
        )
    return None


def check_claim_code_check(root: Path) -> int:
    """Verify every numeric metric in results/registry.json traces to an existing source script or artifact."""
    reg_path = root / "results" / "registry.json"
    if not reg_path.is_file():
        return _emit("claim_code_check", "NEEDS_INPUT", ["缺少 results/registry.json"])
    reg = _read_json(reg_path)
    if not isinstance(reg, dict):
        return _emit("claim_code_check", "FAIL", ["results/registry.json 不是合法 JSON 对象"])

    if isinstance(reg.get("results"), dict):
        items = reg["results"]
    elif isinstance(reg.get("metrics"), dict):
        items = reg["metrics"]
    else:
        items = reg
    issues: list[str] = []
    checked = 0
    substantive_count = 0
    for key, val in items.items():
        if key in ("schema_version", "updated_at", "meta", "results", "metrics"):
            continue
        if not isinstance(val, dict):
            continue
        checked += 1
        key_low = str(key).strip().lower()
        if "value" in val:
            raw_v = val.get("value")
            is_degen_meta = key_low.startswith(_DEGENERATE_METRIC_PREFIXES) and _is_degenerate_zero_value(raw_v)
            if raw_v is not None and not is_degen_meta:
                substantive_count += 1
        else:
            substantive_count += 1
        src = str(val.get("source") or val.get("src") or val.get("script") or "").strip()
        if not src:
            issues.append(f"结果 `{key}` 缺少 source/script 溯源字段")
            continue
        src_clean = src.split("#", 1)[0].split(":", 1)[0].strip()
        if src_clean.startswith("work/"):
            src_clean = src_clean[len("work/") :]
        path = (root / src_clean).resolve()
        if not src_clean or not path.is_relative_to(root.resolve()) or not path.is_file():
            issues.append(f"结果 `{key}` 指向的溯源文件不存在: {src_clean}")

    if checked == 0:
        return _emit("claim_code_check", "NEEDS_INPUT", ["results/registry.json 未包含任何可核对结果条目"])
    if substantive_count == 0:
        issues.append(
            "results/registry.json 仅包含空值或退化元计数指标，缺乏可复现的实质量化数值结果"
            "（无附表开放题请跑显式标注 synthetic/benchmark 的仿真与参数扫描实验）"
        )
    empty_q_issue = _check_all_empty_question_results(root)
    if empty_q_issue:
        issues.append(empty_q_issue)
    return _emit("claim_code_check", "PASS" if not issues else "FAIL", issues, checked=checked)


def check_constraint_audit(root: Path) -> int:
    """Verify solver constraint residuals stay within declared tolerances."""
    audit_path = root / "reports" / "CONSTRAINT_AUDIT.json"
    if not audit_path.is_file():
        return _emit("constraint_audit", "NEEDS_INPUT", ["缺 reports/CONSTRAINT_AUDIT.json"])
    data = _read_json(audit_path)
    if not isinstance(data, dict):
        return _emit("constraint_audit", "FAIL", ["reports/CONSTRAINT_AUDIT.json 不是合法 JSON 对象"])

    constraints = data.get("constraints")
    if not isinstance(constraints, list) or not constraints:
        return _emit("constraint_audit", "FAIL", ["CONSTRAINT_AUDIT.json 缺少非空 constraints 列表"])

    issues: list[str] = []
    for idx, row in enumerate(constraints, 1):
        if not isinstance(row, dict):
            issues.append(f"constraints[{idx}] 必须是对象")
            continue
        name = str(row.get("name") or row.get("id") or f"#{idx}")
        if row.get("satisfied") is False:
            issues.append(f"约束 `{name}` 未满足: residual={row.get('residual')} tol={row.get('tolerance')}")
            continue
        res = row.get("residual")
        tol = row.get("tolerance")
        if not all(type(x) in (int, float) and math.isfinite(x) for x in (res, tol)) or tol < 0:
            issues.append(f"约束 `{name}` 必须提供有限 residual 与非负 tolerance")
        elif abs(res) > tol:
            issues.append(f"约束 `{name}` 残差越界: |{res}| > {tol}")

    return _emit("constraint_audit", "PASS" if not issues else "FAIL", issues)


def check_checkpoint_enforcer(root: Path) -> int:
    """Enforce checkpoint persistence for long-running (>300s) solver executions."""
    receipts = _read_json(root / "reports" / "COMPUTE_RECEIPTS.json")
    issues: list[str] = []
    advisories: list[str] = []

    if isinstance(receipts, dict):
        runs = receipts.get("runs") if isinstance(receipts.get("runs"), list) else []
        for run in runs:
            if not isinstance(run, dict):
                continue
            elapsed = float(run.get("elapsed_s") or 0.0)
            script = str(run.get("script") or "")
            if elapsed > 300.0 and not run.get("checkpoint_path"):
                issues.append(f"脚本 `{script}` 耗时 {elapsed:.0f}s (>300s) 但未落盘 checkpoint_path")

    code_dir = root / "code"
    if code_dir.is_dir():
        for py_path in sorted(code_dir.rglob("*.py")):
            text = py_path.read_text(encoding="utf-8-sig", errors="replace")
            try:
                ast.parse(text)
            except SyntaxError as exc:
                issues.append(f"{py_path.relative_to(root).as_posix()} 存在语法错误: {exc}")
                continue
            uses_heavy = any(tok in text for tok in _HEAVY_SOLVER_HINTS)
            has_ckpt = any(tok in text for tok in _CHECKPOINT_TOKENS)
            if uses_heavy and not has_ckpt:
                advisories.append(
                    f"{py_path.relative_to(root).as_posix()} 调用重型求解器但未检测到显式断点保存逻辑"
                )

    if issues:
        return _emit("checkpoint_enforcer", "FAIL", issues, advisories)
    if advisories:
        return _emit("checkpoint_enforcer", "ADVISORY", [], advisories)
    return _emit("checkpoint_enforcer", "PASS", [])


def check_knife_edge_screen(root: Path) -> int:
    """Screen primary solutions for knife-edge drops, threshold flips, scale mismatches, and degenerate bounds."""
    screen_path = root / "reports" / "KNIFE_EDGE_SCREEN.json"
    if not screen_path.is_file():
        return _emit("knife_edge_screen", "NEEDS_INPUT", ["缺 reports/KNIFE_EDGE_SCREEN.json"])

    data = _read_json(screen_path)
    if not isinstance(data, dict):
        return _emit("knife_edge_screen", "FAIL", ["reports/KNIFE_EDGE_SCREEN.json 不是合法 JSON 对象"])

    issues: list[str] = []
    advisories: list[str] = []
    cases = data.get("cases") if isinstance(data.get("cases"), list) else []
    if not cases:
        issues.append("KNIFE_EDGE_SCREEN.json 缺少非空 cases 列表")

    param_signs: dict[str, set[int]] = {}
    claimed_sym_params: set[str] = set()

    for idx, case in enumerate(cases, 1):
        if not isinstance(case, dict):
            issues.append(f"cases[{idx}] 必须是对象")
            continue
        cid = str(case.get("id") or f"case_{idx}")
        if case.get("degenerate_boundary") is True:
            issues.append(f"刀刃解快筛 `{cid}` 检出边界退化极端解")
        drop_pct = case.get("cliff_drop_pct")
        if type(drop_pct) not in (int, float) or not math.isfinite(drop_pct) or drop_pct < 0:
            issues.append(f"刀刃解快筛 `{cid}` 必须提供有限非负 cliff_drop_pct")
        else:
            if float(drop_pct) > 50.0:
                issues.append(f"刀刃解快筛 `{cid}` 小扰动目标骤降 {drop_pct:.1f}% (>50%)")
            elif float(drop_pct) > 25.0:
                advisories.append(f"刀刃解快筛 `{cid}` 小扰动敏感度偏高 ({drop_pct:.1f}%)")

        pert_pct = case.get("perturbation_pct")
        scale_factor = case.get("scale_factor")
        if scale_factor is not None:
            if type(scale_factor) not in (int, float) or not math.isfinite(scale_factor) or float(scale_factor) <= 0:
                issues.append(f"刀刃解快筛 `{cid}` 的 scale_factor 必须是有限正数")
            elif type(pert_pct) in (int, float) and math.isfinite(pert_pct):
                expected = 1.0 + float(pert_pct) / 100.0
                if abs(float(scale_factor) - expected) > 1e-4:
                    issues.append(
                        f"刀刃解快筛 `{cid}` 扰动乘子不一致: 声明 {float(pert_pct):+g}% 应对应 "
                        f"{expected:.6g}，实际 scale_factor={float(scale_factor):.6g}"
                    )

        param_name = str(case.get("parameter") or case.get("target") or "").strip()
        if param_name and type(pert_pct) in (int, float) and math.isfinite(pert_pct) and float(pert_pct) != 0.0:
            param_signs.setdefault(param_name, set()).add(1 if float(pert_pct) > 0 else -1)
        if case.get("claimed_symmetric") is True or case.get("bidirectional") is True:
            claimed_sym_params.add(param_name or cid)

        base_dec = case.get("baseline_decision")
        pert_dec = case.get("perturbed_decision")
        inferred_flip = (
            base_dec is not None
            and pert_dec is not None
            and str(base_dec).strip() != ""
            and str(pert_dec).strip() != ""
            and str(base_dec).strip() != str(pert_dec).strip()
        )
        flipped = (
            case.get("decision_flipped") is True
            or case.get("threshold_crossed") is True
            or inferred_flip
        )
        if flipped:
            scope_note = str(case.get("scope_note") or case.get("boundary_note") or "").strip()
            detail = (
                f" ({base_dec} -> {pert_dec})" if inferred_flip else ""
            )
            if not scope_note:
                issues.append(
                    f"刀刃解快筛 `{cid}` 发生跨阈值定性判定翻转{detail}，但缺少 scope_note/boundary_note 限缩结论适用边界"
                )
            else:
                advisories.append(
                    f"刀刃解快筛 `{cid}` 发生跨阈值定性判定翻转{detail}，已记录适用边界: {scope_note[:120]}"
                )

    for pname in sorted(claimed_sym_params):
        signs = param_signs.get(pname, set())
        if not ({1, -1} <= signs):
            issues.append(
                f"刀刃解快筛参数 `{pname}` 声明双向对称扰动，但未同时覆盖正向与负向实测 (signs={sorted(signs)})"
            )

    for field_name, label in (("mutation_checks", "验证器错误注入自检"), ("invariance_checks", "平移/置换不变性自检")):
        rows = data.get(field_name)
        if rows is not None:
            if not isinstance(rows, list) or not rows:
                issues.append(f"KNIFE_EDGE_SCREEN.json 的 {field_name} 必须是非空列表")
            else:
                for idx, row in enumerate(rows, 1):
                    if not isinstance(row, dict):
                        issues.append(f"{field_name}[{idx}] 必须是对象")
                        continue
                    rid = str(row.get("id") or f"{field_name}_{idx}")
                    if row.get("passed") is False or row.get("detected") is False:
                        issues.append(f"{label} `{rid}` 未通过: {str(row.get('evidence') or '')[:160]}")

    if issues:
        return _emit("knife_edge_screen", "FAIL", issues, advisories)
    if advisories:
        return _emit("knife_edge_screen", "ADVISORY", [], advisories)
    return _emit("knife_edge_screen", "PASS", [])


_HANDLERS = {
    "claim_code_check": check_claim_code_check,
    "constraint_audit": check_constraint_audit,
    "checkpoint_enforcer": check_checkpoint_enforcer,
    "knife_edge_screen": check_knife_edge_screen,
}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="U3 deterministic gate checks")
    ap.add_argument("--root", type=Path, default=Path.cwd())
    ap.add_argument("--check", required=True, choices=sorted(_HANDLERS))
    args = ap.parse_args(argv)
    return _HANDLERS[args.check](args.root.resolve())


if __name__ == "__main__":
    raise SystemExit(main())
