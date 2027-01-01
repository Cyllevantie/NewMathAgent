"""Zero-LLM-cost SymPy equivalence, dimensional algebra, and 500-point property verification tools."""

from __future__ import annotations

import ast
import json
import re
from functools import wraps
from pathlib import Path
from typing import Any

import numpy as np
import sympy as sp
from sympy.parsing.sympy_parser import (
    convert_xor,
    implicit_multiplication_application,
    parse_expr,
    standard_transformations,
    stringify_expr,
)

from core.contracts.schemas import utc_now_iso
from core.mcp_bridge.protocol import ToolSpec
from core.mcp_bridge.server import MCPBridgeContext
from lib.utils.atomic_write import atomic_write_json
from lib.validators.derivation_evidence import derivation_hashes

_TRANSFORMS = standard_transformations + (implicit_multiplication_application, convert_xor)

_SAFE_MATH_FUNCTIONS: dict[str, Any] = {
    "exp": sp.exp,
    "log": sp.log,
    "ln": sp.log,
    "sqrt": sp.sqrt,
    "cbrt": sp.cbrt,
    "sin": sp.sin,
    "cos": sp.cos,
    "tan": sp.tan,
    "cot": sp.cot,
    "sec": sp.sec,
    "csc": sp.csc,
    "asin": sp.asin,
    "acos": sp.acos,
    "atan": sp.atan,
    "sinh": sp.sinh,
    "cosh": sp.cosh,
    "tanh": sp.tanh,
    "asinh": sp.asinh,
    "acosh": sp.acosh,
    "atanh": sp.atanh,
    "abs": sp.Abs,
    "Abs": sp.Abs,
    "sign": sp.sign,
    "floor": sp.floor,
    "ceiling": sp.ceiling,
    "Max": sp.Max,
    "Min": sp.Min,
    "max": sp.Max,
    "min": sp.Min,
    "factorial": sp.factorial,
}

_SAFE_MATH_CONSTANTS: dict[str, Any] = {
    "pi": sp.pi,
    "e": sp.E,
    "E": sp.E,
    "I": sp.I,
    "oo": sp.oo,
}

_SAFE_SYMPY_CONSTRUCTORS: dict[str, Any] = {
    "Integer": sp.Integer,
    "Float": sp.Float,
    "Rational": sp.Rational,
    "Symbol": sp.Symbol,
    "Add": sp.Add,
    "Mul": sp.Mul,
    "Pow": sp.Pow,
    "Mod": sp.Mod,
}

_MATH_GLOBAL_DICT: dict[str, Any] = {
    "__builtins__": {},
    **_SAFE_SYMPY_CONSTRUCTORS,
    **_SAFE_MATH_CONSTANTS,
    **_SAFE_MATH_FUNCTIONS,
}

_UNIT_GLOBAL_DICT: dict[str, Any] = {
    "__builtins__": {},
    "Integer": sp.Integer,
    "Float": sp.Float,
    "Rational": sp.Rational,
    "Symbol": sp.Symbol,
    "Add": sp.Add,
    "Mul": sp.Mul,
    "Pow": sp.Pow,
}

_FORBIDDEN_RAW_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"__"), "禁止包含双下划线标识符 (__)"),
    (re.compile(r"\.\s*[A-Za-z_]"), "禁止属性访问 (.)"),
    (re.compile(r"\blambda\b"), "禁止 lambda 表达式"),
    (re.compile(r"\b(?:import|eval|exec|open|compile|getattr|setattr|delattr|globals|locals|vars|dir|type|input|breakpoint|memoryview|super)\b"), "禁止调用受限 Python 内置/关键字"),
    (re.compile(r"[\[\]\{\};:@=]"), "禁止下标、集合/字典、赋值或语句分隔符"),
    (re.compile(r"['\"`]"), "禁止字符串字面量"),
)

_ALLOWED_BINOPS = (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod)
_ALLOWED_UNARYOPS = (ast.UAdd, ast.USub)
_ALLOWED_UNIT_BINOPS = (ast.Mult, ast.Div, ast.Pow)
_ALLOWED_UNIT_CALLS = frozenset({"Integer", "Float", "Rational", "Symbol", "Mul", "Pow"})
_ALLOWED_MATH_CALLS = frozenset(_SAFE_SYMPY_CONSTRUCTORS) | frozenset(_SAFE_MATH_FUNCTIONS)


def _validate_raw_expr(raw: str, *, kind: str) -> str:
    text = str(raw)
    if len(text) > 8192:
        raise ValueError(f"{kind}长度超出安全上限 (8192 字符)。")
    for pattern, reason in _FORBIDDEN_RAW_PATTERNS:
        if pattern.search(text):
            raise ValueError(f"不安全的{kind}（{reason}）：{text[:120]!r}")
    return text


def _validate_transformed_ast(
    code: str,
    *,
    allowed_calls: frozenset[str],
    allowed_binops: tuple[type[ast.operator], ...],
    allow_symbol_call: bool = True,
) -> None:
    try:
        tree = ast.parse(code, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"表达式语法错误：{exc}") from exc

    for node in ast.walk(tree):
        if isinstance(node, ast.Expression):
            continue
        if isinstance(node, ast.Constant):
            if isinstance(node.value, bool):
                raise ValueError("表达式不允许布尔字面量。")
            if not isinstance(node.value, (int, float, complex, str)):
                raise ValueError(f"表达式不允许字面量类型：{type(node.value).__name__}")
            continue
        if isinstance(node, ast.Name):
            if "__" in node.id:
                raise ValueError(f"表达式禁止包含双下划线标识符：{node.id!r}")
            continue
        if isinstance(node, ast.Load):
            continue
        if isinstance(node, ast.BinOp):
            if not isinstance(node.op, allowed_binops):
                raise ValueError(f"表达式不支持的二元运算符：{type(node.op).__name__}")
            continue
        if isinstance(node, ast.UnaryOp):
            if not isinstance(node.op, _ALLOWED_UNARYOPS):
                raise ValueError(f"表达式不支持的一元运算符：{type(node.op).__name__}")
            continue
        if isinstance(node, (*allowed_binops, *_ALLOWED_UNARYOPS)):
            continue
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name):
                raise ValueError("表达式禁止动态或属性函数调用。")
            fname = node.func.id
            if fname not in allowed_calls or (fname == "Symbol" and not allow_symbol_call):
                raise ValueError(f"表达式调用了未授权函数：{fname!r}")
            if node.keywords:
                raise ValueError(f"表达式函数调用不支持关键字参数：{fname!r}")
            if fname in ("Integer", "Float", "Rational", "Symbol"):
                for arg in node.args:
                    if not (isinstance(arg, ast.Constant) and isinstance(arg.value, (int, float, str))):
                        raise ValueError(f"受限构造器 {fname} 仅接受字面量参数。")
                    if isinstance(arg.value, str) and "__" in arg.value:
                        raise ValueError(f"表达式禁止包含双下划线标识符：{arg.value!r}")
            else:
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        raise ValueError(f"函数 {fname!r} 不接受字符串字面量参数。")
            continue
        raise ValueError(f"表达式包含受限语法节点：{type(node).__name__}")

# Base SI + currency exponents: (L, M, T, I, Theta, N, Currency)
_BASE_UNITS: dict[str, tuple[int, ...]] = {
    "1": (0, 0, 0, 0, 0, 0, 0),
    "dimensionless": (0, 0, 0, 0, 0, 0, 0),
    "rad": (0, 0, 0, 0, 0, 0, 0),
    "pct": (0, 0, 0, 0, 0, 0, 0),
    "m": (1, 0, 0, 0, 0, 0, 0),
    "mm": (1, 0, 0, 0, 0, 0, 0),
    "cm": (1, 0, 0, 0, 0, 0, 0),
    "km": (1, 0, 0, 0, 0, 0, 0),
    # Dimension vectors check compatibility only. A litre has volume dimension L^3.
    "l": (3, 0, 0, 0, 0, 0, 0),
    "liter": (3, 0, 0, 0, 0, 0, 0),
    "litre": (3, 0, 0, 0, 0, 0, 0),
    "ml": (3, 0, 0, 0, 0, 0, 0),
    "kg": (0, 1, 0, 0, 0, 0, 0),
    "g": (0, 1, 0, 0, 0, 0, 0),
    "t": (0, 1, 0, 0, 0, 0, 0),
    "s": (0, 0, 1, 0, 0, 0, 0),
    "sec": (0, 0, 1, 0, 0, 0, 0),
    "min": (0, 0, 1, 0, 0, 0, 0),
    "h": (0, 0, 1, 0, 0, 0, 0),
    "hr": (0, 0, 1, 0, 0, 0, 0),
    "d": (0, 0, 1, 0, 0, 0, 0),
    "day": (0, 0, 1, 0, 0, 0, 0),
    "days": (0, 0, 1, 0, 0, 0, 0),
    "yr": (0, 0, 1, 0, 0, 0, 0),
    "year": (0, 0, 1, 0, 0, 0, 0),
    "years": (0, 0, 1, 0, 0, 0, 0),
    "a": (0, 0, 0, 1, 0, 0, 0),
    "k": (0, 0, 0, 0, 1, 0, 0),
    "mol": (0, 0, 0, 0, 0, 1, 0),
    "usd": (0, 0, 0, 0, 0, 0, 1),
    "cny": (0, 0, 0, 0, 0, 0, 1),
    "rmb": (0, 0, 0, 0, 0, 0, 1),
    "n": (1, 1, -2, 0, 0, 0, 0),
    "pa": (-1, 1, -2, 0, 0, 0, 0),
    "j": (2, 1, -2, 0, 0, 0, 0),
    "w": (2, 1, -3, 0, 0, 0, 0),
    "kw": (2, 1, -3, 0, 0, 0, 0),
    "mw": (2, 1, -3, 0, 0, 0, 0),
    "wh": (2, 1, -2, 0, 0, 0, 0),
    "kwh": (2, 1, -2, 0, 0, 0, 0),
    "mwh": (2, 1, -2, 0, 0, 0, 0),
    "hz": (0, 0, -1, 0, 0, 0, 0),
}
_ZERO_DIM = (0, 0, 0, 0, 0, 0, 0)


def _derivation_index_path(ctx: MCPBridgeContext) -> Path:
    return ctx.ws.reports_dir / "DERIVATION_INDEX.json"


def _stamp_derivation_index(ctx: MCPBridgeContext, eq_id: str, check_name: str, details: dict[str, Any]) -> None:
    if not eq_id.strip():
        return
    idx_path = _derivation_index_path(ctx)
    data: dict[str, Any] = {"schema_version": 1, "equations": {}}
    if idx_path.is_file():
        try:
            loaded = json.loads(idx_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("equations"), dict):
                data = loaded
        except (OSError, ValueError):
            pass
    digest = derivation_hashes(idx_path.with_name("DERIVATION_LEDGER.md")).get(eq_id)
    entry = data["equations"].get(eq_id, {})
    if not isinstance(entry, dict) or entry.get("ledger_sha256") != digest or not isinstance(entry.get("checks"), dict):
        entry = {"eq_id": eq_id, "checks": {}, "ledger_sha256": digest}
    data["equations"][eq_id] = entry
    checks = entry["checks"]
    checks[check_name] = {**details, "timestamp": utc_now_iso()}
    passed = all(v.get("verified") is True for v in checks.values())
    entry["sympy_verified"] = passed and "verify_derivation" in checks
    entry["dimensions_verified"] = passed and "check_dimensions" in checks
    entry["updated_at"] = utc_now_iso()
    atomic_write_json(idx_path, data)


def _record_check(handler):
    """Replace the previous result on every attempt, including invalid input."""
    @wraps(handler)
    def run(ctx, args):
        eq_id = str(args.get("eq_id") or "").strip()
        name = handler.__name__.removeprefix("handle_")
        if name == "check_property":
            prop = str(args.get("property") or "nonnegative").strip().lower()
            name += ":" + prop
            wrt = str(args.get("wrt") or "").strip()
            if prop.startswith("monotone_") and not wrt and isinstance(args.get("bounds"), dict):
                wrt = min(args["bounds"], default="")
            if wrt and (prop == "convex" or prop.startswith("monotone_")):
                # Keep the joint result, and every coordinate, independently auditable.
                name += ":wrt=" + wrt
        try:
            result = handler(ctx, args)
        except Exception as exc:
            result = {"ok": False, "error": str(exc), "verified": False}
        # U3 rechecks its implementation against a protected U2 ledger. Even
        # refreshing a timestamp here would cause the upstream guard to reject it.
        if eq_id and ctx.unit.upper() == "U2":
            _stamp_derivation_index(ctx, eq_id, name, {"inputs": args, "verified": False, **result})
        return result
    return run


def _build_local_dict(var_names: list[str], positive: bool = False) -> dict[str, Any]:
    local: dict[str, Any] = {
        "pi": sp.pi,
        "e": sp.E,
        "E": sp.E,
        "exp": sp.exp,
        "log": sp.log,
        "ln": sp.log,
        "sqrt": sp.sqrt,
        "sin": sp.sin,
        "cos": sp.cos,
        "tan": sp.tan,
        "abs": sp.Abs,
        "Abs": sp.Abs,
    }
    for name in var_names:
        cleaned = str(name).strip()
        if cleaned:
            local[cleaned] = sp.Symbol(cleaned, positive=True) if positive else sp.Symbol(cleaned, real=True)
    return local


def _identifier_problem(var_names: list[str]) -> str:
    """Reject LaTeX-style variable names (f_{h+1}) before SymPy throws a bare SyntaxError."""
    bad = [str(v) for v in var_names if str(v) and not str(v).isidentifier()]
    if not bad:
        return ""
    example = re.sub(r"[^A-Za-z0-9_]", "_", bad[0]) or "x_1"
    return (
        f"变量名必须是合法的 Python 标识符，检测到：{bad[:4]}。"
        f"请改用 ASCII 标识符（例如 {example}），不要使用 LaTeX 下标（f_{{h+1}}）或花括号。"
    )


def _parse_math(expr_str: str, var_names: list[str], *, positive: bool = False, evaluate: bool = True) -> sp.Expr:
    cleaned = _validate_raw_expr(expr_str, kind="数学表达式")
    local = _build_local_dict(var_names, positive=positive)
    try:
        transformed = stringify_expr(cleaned, local, _MATH_GLOBAL_DICT, _TRANSFORMS)
    except Exception as exc:
        raise ValueError(
            f"表达式语法错误：{cleaned[:120]!r} —— {exc}。"
            "请使用 Python 语法：乘法写 *、幂写 **、下标写 ASCII 标识符（f_h1，不是 f_{h+1}）。"
        ) from exc
    _validate_transformed_ast(
        transformed,
        allowed_calls=_ALLOWED_MATH_CALLS,
        allowed_binops=_ALLOWED_BINOPS,
        allow_symbol_call=True,
    )
    try:
        expr = parse_expr(
            cleaned,
            local_dict=local,
            global_dict=_MATH_GLOBAL_DICT,
            transformations=_TRANSFORMS,
            evaluate=evaluate,
        )
    except (SyntaxError, TypeError, NameError) as exc:
        raise ValueError(
            f"表达式语法错误：{cleaned[:120]!r} —— {exc}。"
            "请使用 Python 语法：乘法写 *、幂写 **、下标写 ASCII 标识符（f_h1，不是 f_{h+1}）。"
        ) from exc
    if not isinstance(expr, sp.Basic):
        raise ValueError(f"表达式未解析为合法 SymPy 数学对象：{cleaned[:120]!r}")
    return expr


@_record_check
def handle_verify_derivation(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Prove identities by simplification and use numerical substitution to locate counterexamples."""
    eq_id = str(args.get("eq_id") or "").strip()
    lhs_raw = str(args.get("lhs") or "").strip()
    rhs_raw = str(args.get("rhs") or "").strip()
    var_names = [str(v).strip() for v in (args.get("vars") or []) if str(v).strip()]
    mode = str(args.get("mode") or "equivalence").strip().lower()
    wrt = str(args.get("wrt") or "").strip()
    positive = bool(args.get("positive_vars", False))

    if not lhs_raw or not rhs_raw:
        return {"ok": False, "error": "Both lhs and rhs are required."}
    if (problem := _identifier_problem(var_names)):
        return {"ok": False, "error": problem}

    lhs = _parse_math(lhs_raw, var_names, positive=positive)
    rhs = _parse_math(rhs_raw, var_names, positive=positive)
    if mode == "derivative":
        if wrt not in var_names:
            return {"ok": False, "error": "wrt must be declared in vars when mode='derivative'."}
        wrt_sym = _build_local_dict(var_names + [wrt], positive=positive)[wrt]
        target_lhs = sp.diff(lhs, wrt_sym)
    elif mode == "equivalence":
        target_lhs = lhs
    else:
        return {"ok": False, "error": "Unsupported verification mode."}

    diff_expr = sp.simplify(sp.expand(target_lhs - rhs))
    verified = diff_expr == 0
    counterexample: dict[str, Any] | None = None

    free_syms = sorted(diff_expr.free_symbols, key=lambda s: s.name)
    if not verified and free_syms:
        rng = np.random.default_rng(42)
        fn = sp.lambdify(free_syms, diff_expr, modules="numpy")
        max_abs = 0.0
        worst_pt: dict[str, float] | None = None
        for _ in range(32):
            vals = [float(rng.uniform(0.5 if positive else -3.5, 3.5)) for _ in free_syms]
            try:
                out = complex(fn(*vals))
            except Exception:
                continue
            if np.isfinite(out.real) and np.isfinite(out.imag):
                mag = abs(out)
                if mag > max_abs:
                    max_abs = mag
                    worst_pt = {s.name: round(v, 6) for s, v in zip(free_syms, vals)}
                    worst_pt["residual"] = float(out.real) if not out.imag else float(mag)
        counterexample = worst_pt
    elif not verified:
        try:
            num = complex(diff_expr.evalf())
            if np.isfinite(num) and abs(num) > 0:
                counterexample = {"residual": float(num.real) if not num.imag else float(abs(num))}
        except Exception:
            pass

    return {
        "ok": True,
        "eq_id": eq_id,
        "verified": verified,
        "sympy_verified": verified,
        "simplified_diff": str(diff_expr),
        "counterexample": counterexample,
    }


def _add_dim(a: tuple[int, ...], b: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(x + y for x, y in zip(a, b))


def _scale_dim(a: tuple[int, ...], k: int) -> tuple[int, ...]:
    return tuple(x * k for x in a)


def _parse_unit_dim(unit_str: str) -> tuple[int, ...]:
    raw = str(unit_str or "1").strip().lower()
    if raw in _BASE_UNITS:
        return _BASE_UNITS[raw]
    cleaned = _validate_raw_expr(raw, kind="单位表达式")
    # Parse compound units such as "kg*m/s^2" via SymPy expression over unit symbols.
    local = {k: sp.Symbol(f"__u_{k}") for k in _BASE_UNITS if k != "1"}
    unit_code = cleaned.replace("^", "**")
    try:
        transformed = stringify_expr(unit_code, local, _UNIT_GLOBAL_DICT, standard_transformations)
    except Exception as exc:
        raise ValueError(f"无法解析单位 {unit_str!r}：{exc}") from exc
    _validate_transformed_ast(
        transformed,
        allowed_calls=_ALLOWED_UNIT_CALLS,
        allowed_binops=_ALLOWED_UNIT_BINOPS,
        allow_symbol_call=True,
    )
    try:
        expr = parse_expr(
            unit_code,
            local_dict=local,
            global_dict=_UNIT_GLOBAL_DICT,
            transformations=standard_transformations,
        )
    except (SyntaxError, TypeError, NameError) as exc:
        raise ValueError(f"无法解析单位 {unit_str!r}：{exc}") from exc
    if not isinstance(expr, sp.Basic):
        raise ValueError(f"无法解析单位 {unit_str!r}")
    unknown = sorted(
        sym.name.removeprefix("__u_") for sym in expr.free_symbols if sym not in local.values()
    )
    if unknown:
        raise ValueError(
            f"未知单位符号 {unknown}（'{unit_str}'）；可用别名如 s/sec/min/h/hr/d/day/yr、m/mm/cm/km、"
            "kg/g、N/Pa/J/W/kW/kWh、Hz、mol、USD/CNY/RMB，请改用已知单位或写成已知单位的乘除幂组合"
        )
    dim_map = {sym: _BASE_UNITS[k] for k, sym in local.items()}
    return _expr_dim(expr, dim_map)


def _expr_dim(expr: sp.Expr, sym_dims: dict[sp.Symbol, tuple[int, ...]]) -> tuple[int, ...]:
    if expr.is_Number:
        return _ZERO_DIM
    if isinstance(expr, sp.Symbol):
        if expr not in sym_dims:
            raise ValueError(f"Missing unit for symbol '{expr.name}'")
        return sym_dims[expr]
    if isinstance(expr, sp.Add):
        term_dims = [_expr_dim(arg, sym_dims) for arg in expr.args]
        first = term_dims[0]
        for idx, td in enumerate(term_dims[1:], start=1):
            if td != first:
                raise ValueError(
                    f"Dimensional mismatch in sum: term '{expr.args[0]}' has {first}, "
                    f"but term '{expr.args[idx]}' has {td}"
                )
        return first
    if isinstance(expr, sp.Mul):
        acc = _ZERO_DIM
        for arg in expr.args:
            acc = _add_dim(acc, _expr_dim(arg, sym_dims))
        return acc
    if isinstance(expr, sp.Pow):
        base, exp = expr.args
        base_dim = _expr_dim(base, sym_dims)
        exp_dim = _expr_dim(exp, sym_dims)
        if exp_dim != _ZERO_DIM:
            raise ValueError(f"Exponent '{exp}' must be dimensionless, got {exp_dim}")
        if base_dim == _ZERO_DIM:
            return _ZERO_DIM
        if exp.is_Integer:
            return _scale_dim(base_dim, int(exp))
        if exp.is_Rational:
            num, den = int(exp.p), int(exp.q)
            if all((d * num) % den == 0 for d in base_dim):
                return tuple((d * num) // den for d in base_dim)
            raise ValueError(f"Fractional power {exp} yields non-integer dimension on {base_dim}")
        raise ValueError(f"Symbolic exponent '{exp}' applied to dimensional base '{base}'")
    if expr.func in (sp.exp, sp.log, sp.sin, sp.cos, sp.tan):
        arg_dim = _expr_dim(expr.args[0], sym_dims)
        if arg_dim != _ZERO_DIM:
            raise ValueError(f"Transcendental '{expr.func.__name__}' requires dimensionless input, got {arg_dim}")
        return _ZERO_DIM
    if expr.func is sp.Abs:
        return _expr_dim(expr.args[0], sym_dims)
    raise ValueError(f"Unsupported expression node for dimensional check: {type(expr).__name__}")


@_record_check
def handle_check_dimensions(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Check dimensional consistency of an expression and optional expected output unit."""
    eq_id = str(args.get("eq_id") or "").strip()
    expr_raw = str(args.get("expr") or "").strip()
    unit_map = args.get("unit_map") or {}
    expected_unit = str(args.get("expected_unit") or "").strip()
    if not expr_raw or not isinstance(unit_map, dict):
        return {"ok": False, "error": "expr and unit_map dict are required."}
    if (problem := _identifier_problem(list(unit_map.keys()))):
        return {"ok": False, "error": problem}

    local = _build_local_dict(list(unit_map.keys()))
    expr = _parse_math(expr_raw, list(unit_map.keys()), evaluate=False)
    try:
        sym_dims = {local[k]: _parse_unit_dim(str(v)) for k, v in unit_map.items()}
    except ValueError as exc:
        return {"ok": True, "eq_id": eq_id, "verified": False, "error": f"unit_map 中有无法解析的单位：{exc}", "stage": "unit_map"}

    try:
        actual_dim = _expr_dim(expr, sym_dims)
    except ValueError as exc:
        msg = str(exc)
        if msg.startswith("Missing unit for symbol"):
            sym_name = msg.split("'")[1] if "'" in msg else msg
            msg = (
                f"表达式符号 '{sym_name}' 未在 unit_map 中给出单位（unit_map 仅含 {sorted(unit_map)}）；"
                "请为表达式中的每个符号补齐单位"
            )
        return {"ok": True, "eq_id": eq_id, "verified": False, "error": msg, "stage": "unit_map"}

    verified = True
    mismatch = ""
    if expected_unit:
        try:
            expected_dim = _parse_unit_dim(expected_unit)
        except ValueError as exc:
            return {"ok": True, "eq_id": eq_id, "verified": False,
                    "error": f"expected_unit 无法解析：{exc}", "stage": "expected_unit"}
        if actual_dim != expected_dim:
            verified = False
            mismatch = f"Expression dimension {actual_dim} does not match expected '{expected_unit}' {expected_dim}"

    return {
        "ok": True,
        "eq_id": eq_id,
        "verified": verified,
        "dimension_vector": list(actual_dim),
        "error": mismatch,
    }


@_record_check
def handle_check_property(ctx: MCPBridgeContext, args: dict[str, Any]) -> dict[str, Any]:
    """Sample 500 points inside bounds to verify sign, monotonicity, or convexity and return counterexamples."""
    eq_id = str(args.get("eq_id") or "").strip()
    expr_raw = str(args.get("expr") or "").strip()
    prop = str(args.get("property") or "nonnegative").strip().lower()
    bounds = args.get("bounds", {})
    samples = max(50, min(int(args.get("samples") or 500), 5000))

    if not expr_raw or not isinstance(bounds, dict):
        return {"ok": False, "error": "expr and bounds dict {var: [low, high]} are required."}
    if (problem := _identifier_problem(sorted(bounds.keys()))):
        return {"ok": False, "error": problem}

    var_names = sorted(bounds.keys())
    expr = _parse_math(expr_raw, var_names, evaluate=False)
    local = _build_local_dict(var_names)
    syms = [local[v] for v in var_names]
    unknown = expr.free_symbols.difference(syms)
    if unknown:
        # Implicit multiplication can split an undeclared EPK into several SymPy
        # symbols. Report names as written so the next call can supply the bounds.
        names = set(re.findall(r"\b[A-Za-z_]\w*\b", expr_raw)) - local.keys()
        missing = sorted(names or {str(sym) for sym in unknown})
        return {"ok": False, "verified": False, "missing_bounds": missing,
                "error": "All variables need bounds. Supply [low, high] for: " + ", ".join(missing)}
    limits = np.asarray([bounds[v] for v in var_names], dtype=float)
    if syms and (limits.shape != (len(syms), 2) or not np.isfinite(limits).all()
                 or np.any(limits[:, 0] > limits[:, 1])):
        return {"ok": False, "error": "Bounds must be finite, ordered pairs."}

    target_expr = expr
    wrt = str(args.get("wrt") or "")
    if wrt and wrt not in bounds:
        return {"ok": False, "error": "wrt must refer to a bounded variable."}
    convex_vars = [local[wrt]] if wrt else syms
    # A kink has a distributional second derivative. Test midpoint inequalities
    # on the function values instead of trying to evaluate DiracDelta numerically.
    use_midpoints = prop == "convex" and expr.has(sp.Abs)
    if prop in ("monotone_increasing", "monotone_decreasing"):
        if not var_names:
            return {"ok": False, "error": "wrt must refer to a bounded variable."}
        target_expr = sp.diff(expr, local[wrt or var_names[0]])
    elif prop == "convex" and not use_midpoints and len(convex_vars) == 1:
        target_expr = sp.diff(expr, convex_vars[0], 2)

    if target_expr.free_symbols == set() and target_expr.is_number:
        exact = sp.simplify(target_expr)
        approx = exact.evalf(50)
        if prop == "positive":
            ok_const = bool(approx > 0)
        elif prop == "nonnegative":
            ok_const = bool(approx >= 0)
        elif prop == "nonpositive":
            ok_const = bool(approx <= 0)
        elif prop == "monotone_increasing":
            ok_const = bool(approx > 0)
        elif prop == "monotone_decreasing":
            ok_const = bool(approx < 0)
        elif prop == "convex":
            ok_const = bool(approx >= 0) if expr.free_symbols else bool(approx.is_real and approx.is_finite)
        else:
            return {"ok": False, "error": f"Unsupported property: {prop!r}"}
        return {
            "ok": True,
            "eq_id": eq_id,
            "property": prop,
            "samples": samples,
            "verified": ok_const,
            "counterexample": None if ok_const else {"evaluated": str(approx)},
        }

    rng = np.random.default_rng(2026)
    grid = rng.uniform(*limits.T, size=(samples, len(syms)))
    grid[:2] = limits.T
    grid[2] = limits.mean(axis=1)

    def evaluate(formula, points=grid):
        fn = sp.lambdify(syms, formula, modules="numpy")
        with np.errstate(all="ignore"):
            values = np.asarray(fn(*points.T), dtype=complex)
        values = np.broadcast_to(values, (samples,))
        return np.where(values.imag == 0, values.real, np.nan)

    def point(index, points=grid):
        return {v: round(float(points[index, i]), 6) for i, v in enumerate(var_names)}

    counterexample = None
    values = evaluate(expr)
    invalid = np.flatnonzero(~np.isfinite(values))
    if invalid.size:
        counterexample = {**point(invalid[0]), "error": "Outside real domain"}
    elif use_midpoints:
        other = rng.uniform(*limits.T, size=grid.shape)
        other[:2] = limits.T[::-1]
        if wrt:
            fixed = [i for i, v in enumerate(var_names) if v != wrt]
            other[:, fixed] = grid[:, fixed]
        # A vertical shift must not change convexity. Strip additive offsets before
        # conversion to floats and scale roundoff by local differences.
        _, varying = expr.as_independent(*convex_vars, as_Add=True)
        left = evaluate(varying)
        right = evaluate(varying, other)
        mid = evaluate(varying, (grid + other) / 2)
        gap = (mid - left) / 2 + (mid - right) / 2
        scale = np.maximum(np.abs(mid - left), np.abs(mid - right))
        rounding = 16 * np.finfo(float).eps * np.maximum.reduce([np.abs(left), np.abs(mid), np.abs(right)])
        bad = np.flatnonzero(~np.isfinite(gap) | (gap > 1e-10 * scale + rounding))
        if bad.size:
            i = int(bad[0])
            counterexample = {"left": point(i), "right": point(i, other),
                              "error": "Midpoint inequality failed or outside real domain"}
    elif prop == "convex" and len(convex_vars) > 1:
        hess_fn = sp.lambdify(syms, sp.hessian(expr, syms), modules="numpy")
        for i, row in enumerate(grid):
            with np.errstate(all="ignore"):
                mat = np.asarray(hess_fn(*row), dtype=complex)
            if not np.isfinite(mat).all() or np.any(mat.imag):
                counterexample = {**point(i), "error": "Undefined Hessian"}
                break
            min_eig = float(np.min(np.linalg.eigvalsh(mat.real)))
            if min_eig < -1e-7:
                counterexample = {**point(i), "min_hessian_eigenvalue": round(min_eig, 8)}
                break
    else:
        vals = evaluate(target_expr)
        tol = 1e-8
        if prop in ("nonnegative", "monotone_increasing", "convex"):
            bad = np.where(vals < -tol)[0]
        elif prop == "positive":
            bad = np.where(vals <= tol)[0]
        elif prop in ("nonpositive", "monotone_decreasing"):
            bad = np.where(vals > tol)[0]
        else:
            return {"ok": False, "error": f"Unsupported property: {prop!r}"}
        invalid = np.flatnonzero(~np.isfinite(vals))
        if invalid.size:
            counterexample = {**point(invalid[0]), "error": "Undefined derivative"}
        elif bad.size > 0:
            idx = int(bad[0])
            counterexample = point(idx)
            raw_val = float(vals[idx])
            counterexample["evaluated"] = f"{raw_val:.12g}" if abs(raw_val) < 1e-4 else round(raw_val, 8)

    verified = counterexample is None
    return {
        "ok": True,
        "eq_id": eq_id,
        "property": prop,
        "samples": samples,
        **({"method": "sampled_midpoint", "wrt": wrt or "joint"} if use_midpoints else {}),
        "verified": verified,
        "counterexample": counterexample,
    }


def get_tool_specs() -> list[ToolSpec]:
    """Return MCP ToolSpecs for verify_derivation, check_dimensions, and check_property."""
    return [
        ToolSpec(
            name="mcp_verify_derivation",
            description="Verify symbolic equation equivalence or differentiation via SymPy. Only U2 records verification in DERIVATION_INDEX.",
            input_schema={
                "type": "object",
                "properties": {
                    "eq_id": {"type": "string"},
                    "lhs": {"type": "string"},
                    "rhs": {"type": "string"},
                    "vars": {"type": "array", "items": {"type": "string"}},
                    "mode": {"type": "string", "enum": ["equivalence", "derivative"], "default": "equivalence"},
                    "wrt": {"type": "string"},
                    "positive_vars": {"type": "boolean", "default": False},
                },
                "required": ["lhs", "rhs"],
            },
            handler=handle_verify_derivation,
            is_write=True,
            lock_key_fn=lambda _a: "derivation_index",
        ),
        ToolSpec(
            name="mcp_check_dimensions",
            description="Check dimensional consistency of a formula given a variable unit map.",
            input_schema={
                "type": "object",
                "properties": {
                    "eq_id": {"type": "string"},
                    "expr": {"type": "string"},
                    "unit_map": {"type": "object"},
                    "expected_unit": {"type": "string"},
                },
                "required": ["expr", "unit_map"],
            },
            handler=handle_check_dimensions,
            is_write=True,
            lock_key_fn=lambda _a: "derivation_index",
        ),
        ToolSpec(
            name="mcp_check_property",
            description="Sample sign, monotonicity or convexity. For convexity, wrt holds other variables fixed. "
                        "Omit wrt for joint convexity. Use bounds={} only for constants.",
            input_schema={
                "type": "object",
                "properties": {
                    "eq_id": {"type": "string"},
                    "expr": {"type": "string"},
                    "property": {
                        "type": "string",
                        "enum": ["nonnegative", "positive", "nonpositive", "monotone_increasing", "monotone_decreasing", "convex"],
                    },
                    "bounds": {"type": "object"},
                    "wrt": {"type": "string"},
                    "samples": {"type": "integer", "default": 500},
                },
                "required": ["expr", "property", "bounds"],
            },
            handler=handle_check_property,
            is_write=True,
            lock_key_fn=lambda _a: "derivation_index",
        ),
    ]
