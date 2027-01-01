"""Shared AST hardcoded-array scanner for Python figure scripts (used by both U4 checker and gate)."""

from __future__ import annotations

import ast
from pathlib import Path
from typing import Any

DATA_LOAD_HINTS = (
    "DATA_FREEZE",
    "registry.json",
    "results/",
    "read_csv",
    "read_excel",
    "read_parquet",
    "read_json",
    "json.load",
    "np.load",
    "np.loadtxt",
    "np.genfromtxt",
    "csv.reader",
    "csv.DictReader",
)

ALLOWED_LITERAL_VAR_HINTS = (
    "color",
    "palette",
    "tick",
    "grid",
    "bound",
    "xlim",
    "ylim",
    "figsize",
    "angle",
    "seed",
    "level",
    "bin",
    "pad",
    "margin",
    "ratio",
    "dash",
    "style",
)

ALLOWED_LITERAL_CALLS = frozenset({
    "set_xticks",
    "set_yticks",
    "xticks",
    "yticks",
    "set_xlim",
    "set_ylim",
    "xlim",
    "ylim",
    "set_rgrids",
    "set_thetagrids",
    "subplots_adjust",
    "set_dashes",
    "set_figsize",
})

ALLOWED_LITERAL_KWARGS = frozenset({
    "ticks",
    "bins",
    "levels",
    "xlim",
    "ylim",
    "figsize",
    "colors",
    "dashes",
    "width_ratios",
    "height_ratios",
    "bbox_to_anchor",
    "gridspec_kw",
    "bounds",
    "angles",
})


def _is_numeric_literal(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return True
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        return _is_numeric_literal(node.operand)
    return False


def _name_allowed_for_literals(name: str) -> bool:
    low = name.lower()
    return any(hint in low for hint in ALLOWED_LITERAL_VAR_HINTS)


def scan_hardcoded_numeric_arrays(
    src_path: Path,
    *,
    require_data_load: bool = False,
) -> list[dict[str, Any]]:
    """AST-scan a Python figure script for large hardcoded numeric arrays (Assign/AnnAssign/Call/Dict)."""
    if not src_path.is_file() or src_path.suffix.lower() != ".py":
        return []
    try:
        text = src_path.read_text(encoding="utf-8-sig", errors="replace")
        tree = ast.parse(text, filename=str(src_path))
    except (OSError, SyntaxError) as exc:
        return [{"code": "script_syntax_error", "severity": "blocker", "description": f"{src_path.name} 解析失败: {exc}"}]

    issues: list[dict[str, Any]] = []
    if require_data_load and not any(tok in text for tok in DATA_LOAD_HINTS):
        issues.append(
            {
                "code": "missing_data_load",
                "severity": "major",
                "description": f"{src_path.name} 未检测到从 results/ 或 DATA_FREEZE.json 读取计算数据",
            }
        )

    def _visit(node: ast.AST, *, allow_literals: bool = False, var_hint: str = "") -> None:
        if isinstance(node, ast.Assign):
            names = [t.id for t in node.targets if isinstance(t, ast.Name)]
            allowed = allow_literals or any(_name_allowed_for_literals(n) for n in names)
            _visit(node.value, allow_literals=allowed, var_hint=names[0] if names else var_hint)
            return
        if isinstance(node, ast.AnnAssign):
            name = node.target.id if isinstance(node.target, ast.Name) else ""
            allowed = allow_literals or (bool(name) and _name_allowed_for_literals(name))
            if node.value is not None:
                _visit(node.value, allow_literals=allowed, var_hint=name or var_hint)
            return
        if isinstance(node, ast.Call):
            call_name = (
                node.func.attr
                if isinstance(node.func, ast.Attribute)
                else node.func.id if isinstance(node.func, ast.Name) else ""
            )
            _visit(node.func, allow_literals=allow_literals, var_hint=var_hint)
            args_allowed = allow_literals or call_name in ALLOWED_LITERAL_CALLS
            for arg in node.args:
                _visit(arg, allow_literals=args_allowed, var_hint=call_name or var_hint)
            for kw in node.keywords:
                kw_allowed = allow_literals or (
                    bool(kw.arg) and (kw.arg in ALLOWED_LITERAL_KWARGS or _name_allowed_for_literals(kw.arg))
                )
                _visit(kw.value, allow_literals=kw_allowed, var_hint=kw.arg or var_hint)
            return
        if isinstance(node, ast.Dict):
            for k_node, v_node in zip(node.keys, node.values):
                key_str = k_node.value if isinstance(k_node, ast.Constant) and isinstance(k_node.value, str) else ""
                key_allowed = bool(key_str) and _name_allowed_for_literals(key_str)
                if k_node is not None:
                    _visit(k_node, allow_literals=allow_literals, var_hint=var_hint)
                _visit(v_node, allow_literals=allow_literals or key_allowed, var_hint=key_str or var_hint)
            return
        if isinstance(node, (ast.List, ast.Tuple)):
            if not allow_literals and len(node.elts) >= 6 and all(_is_numeric_literal(e) for e in node.elts):
                lineno = getattr(node, "lineno", 0)
                label = var_hint or "list"
                issues.append(
                    {
                        "code": "hardcoded_numeric_array",
                        "severity": "major",
                        "description": (
                            f"{src_path.name}:{lineno} 变量 '{label}' 存在硬编码数值数组 (len={len(node.elts)}); "
                            "请改为从 work/results/*.json 或 DATA_FREEZE.json 读取计算数据。"
                        ),
                    }
                )
                return
        for child in ast.iter_child_nodes(node):
            _visit(child, allow_literals=allow_literals, var_hint=var_hint)

    _visit(tree)
    return issues
