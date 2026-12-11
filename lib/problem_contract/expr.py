# -*- coding: utf-8 -*-
"""A deliberately small expression evaluator for declared physical constraints.

The contract is project-local data, but ``eval`` on arbitrary text is still the
wrong default: a malformed constraint should produce a readable finding, not
execute whatever happens to be in the file.  Only arithmetic, comparisons,
booleans, indexing and a fixed function whitelist are accepted.
"""
from __future__ import annotations

import ast
import math
import operator


class ExpressionError(ValueError):
    """The declaration is not a supported expression."""


_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg, ast.Not: operator.not_}
_COMPARE = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
    ast.In: lambda a, b: a in b,
    ast.NotIn: lambda a, b: a not in b,
    ast.Is: operator.is_,
    ast.IsNot: operator.is_not,
}
_FUNCTIONS = {
    "abs": abs,
    "all": all,
    "any": any,
    "len": len,
    "max": max,
    "min": min,
    "round": round,
    "sum": sum,
    "isfinite": math.isfinite,
    "sqrt": math.sqrt,
    "exp": math.exp,
    "log": math.log,
}


def evaluate(expression: str, variables: dict):
    if not isinstance(expression, str) or not expression.strip():
        raise ExpressionError("expression is empty")
    try:
        tree = ast.parse(expression, mode="eval")
    except SyntaxError as exc:
        raise ExpressionError(f"cannot parse expression: {exc}") from exc
    return _eval(tree.body, variables)


def _eval(node, env):
    if isinstance(node, ast.Constant):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in env:
            return env[node.id]
        if node.id in {"True", "False", "None"}:
            return {"True": True, "False": False, "None": None}[node.id]
        raise ExpressionError(f"unknown variable: {node.id}")
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_eval(node.operand, env))
    if isinstance(node, ast.BinOp) and type(node.op) in _BINARY:
        return _BINARY[type(node.op)](_eval(node.left, env), _eval(node.right, env))
    if isinstance(node, ast.BoolOp):
        values = [_eval(value, env) for value in node.values]
        if any(isinstance(value, (list, tuple)) for value in values):
            raise ExpressionError("boolean operators need scalars; use all()/any()")
        if isinstance(node.op, ast.And):
            return all(bool(value) for value in values)
        return any(bool(value) for value in values)
    if isinstance(node, ast.Compare):
        left = _eval(node.left, env)
        for op, comparator in zip(node.ops, node.comparators):
            right = _eval(comparator, env)
            if type(op) not in _COMPARE:
                raise ExpressionError("unsupported comparison")
            try:
                passed = _COMPARE[type(op)](left, right)
            except TypeError as exc:
                raise ExpressionError(
                    "comparison needs scalars; wrap element-wise checks in all()/any()"
                ) from exc
            if not passed:
                return False
            left = right
        return True
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
            raise ExpressionError("function is not allowed")
        if node.keywords:
            raise ExpressionError("keyword arguments are not allowed")
        args = [_eval(arg, env) for arg in node.args]
        try:
            return _FUNCTIONS[node.func.id](*args)
        except Exception as exc:  # noqa: BLE001 - declaration errors must be readable
            raise ExpressionError(f"{node.func.id}() failed: {exc}") from exc
    if isinstance(node, (ast.List, ast.Tuple)):
        return [_eval(item, env) for item in node.elts]
    if isinstance(node, ast.Subscript):
        value = _eval(node.value, env)
        index = _eval(node.slice, env)
        try:
            return value[index]
        except Exception as exc:  # noqa: BLE001
            raise ExpressionError(f"subscript failed: {exc}") from exc
    if isinstance(node, ast.IfExp):
        return _eval(node.body if _eval(node.test, env) else node.orelse, env)
    raise ExpressionError(f"unsupported syntax: {type(node).__name__}")
