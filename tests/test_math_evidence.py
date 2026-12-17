"""Check formula evidence against known counterexamples and changed derivations."""

import json

import pytest

from core.mcp_bridge.server import MCPBridgeContext
from core.mcp_bridge.tools.math_verify_tools import handle_check_dimensions, handle_check_property, handle_verify_derivation
from lib.gate.checks.u1_u2_checks import check_derivation_ledger_schema


@pytest.fixture
def ctx(tmp_path):
    context = MCPBridgeContext(unit="U2", workspace_root=tmp_path)
    context.ws.ensure_dirs()
    return context


@pytest.mark.parametrize("power", ["P", "Pmax"])
def test_26c_power_to_energy(ctx, power):
    args = dict(expr=f"{power}*Delta", unit_map={power: "kW", "Delta": "h"}, expected_unit="kWh")
    assert handle_check_dimensions(ctx, args)["verified"]
    assert not handle_check_dimensions(ctx, dict(args, expected_unit="kW"))["verified"]


def test_26c_constant_and_bad_bounds(ctx):
    assert handle_check_property(ctx, dict(expr="36 + 36 + 36 + 36", property="positive", bounds={}))["verified"]
    assert not handle_check_property(ctx, dict(expr="x", property="positive", bounds={}))["ok"]
    assert not handle_check_property(ctx, dict(expr="x", property="convex", bounds={"x": [4, 1]}))["ok"]
    assert handle_check_property(ctx, dict(expr="-2", property="convex", bounds={}))["verified"]


def test_26c_nonsmooth_convexity_distinguishes_fixed_price_from_joint_claim(ctx):
    args = dict(expr="p*a + p*Abs(a-b)/2", property="convex",
                bounds={"a": [0, 2000], "b": [0, 2000], "p": [0.1, 2]})
    answer = handle_check_property(ctx, dict(args, wrt="a"))
    assert answer["verified"] and answer["method"] == "sampled_midpoint"
    assert not handle_check_property(ctx, args)["verified"]
    assert not handle_check_property(ctx, dict(expr="-Abs(x)", property="convex", bounds={"x": [-1, 1]}))["verified"]
    assert not handle_check_property(ctx, dict(args, wrt="unbound"))["ok"]


@pytest.mark.parametrize("expr,prop,expected", [
    ("-x", "monotone_increasing", False),
    ("-x**2", "convex", False),
    ("x**2-y**2", "convex", False),
    ("x**2", "convex", True),
    ("sqrt(x)", "nonnegative", False),
    ("x", "positive", False),
])
def test_sampling(ctx, expr, prop, expected):
    bounds = {"x": [0 if expr == "x" else -2, 2]}
    if "y" in expr:
        bounds["y"] = [-1, 1]
    result = handle_check_property(ctx, dict(expr=expr, property=prop, bounds=bounds))
    assert result["verified"] is expected
    if not expected:
        assert result["counterexample"]


def test_check_replaces_stale_success(ctx):
    ledger = ctx.ws.reports_dir / "DERIVATION_LEDGER.md"
    ledger.write_text("## eq:q1:cost\nDerivative of x**2 is 2*x.\n", encoding="utf8")
    args = dict(eq_id="eq:q1:cost", mode="derivative", wrt="x", vars=["x"], lhs="x**2", rhs="2*x")
    gate = lambda: check_derivation_ledger_schema(ctx.ws.work_dir)
    assert handle_verify_derivation(ctx, args)["verified"]
    assert gate() == 0
    for bad in ["-2*x", "", "x+("]:
        assert not handle_verify_derivation(ctx, dict(args, rhs=bad)).get("verified")
        assert gate() == 1
        assert handle_verify_derivation(ctx, args)["verified"]
        assert gate() == 0
    ledger.write_text("## eq:q1:cost\nDerivative of x**2 is -2*x.\n", encoding="utf8")
    assert gate() == 1
    forged = {"equations": {"eq:q1:cost": {"sympy_verified": True}}}
    (ctx.ws.reports_dir / "DERIVATION_INDEX.json").write_text(json.dumps(forged))
    assert gate() == 1


@pytest.mark.parametrize("lhs,rhs", [("x+1/10**12", "x"), ("1/10**12", "0")])
def test_small_nonzero_residual_is_not_symbolic_proof(ctx, lhs, rhs):
    result = handle_verify_derivation(ctx, {"lhs": lhs, "rhs": rhs, "vars": ["x"]})
    assert not result["sympy_verified"]
    assert result["counterexample"]["residual"] != 0
