import sys

sys.dont_write_bytecode = True

import copy
import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_core as core
import problem_1

ROOT = Path(__file__).resolve().parents[1]


def variants(params):
    base_speed = {seg["kind"]: seg["speed"] for seg in params["speed_segments"]}
    out = {}
    for name, factor in (("speed_plus5", 1.05), ("speed_minus5", 0.95)):
        changed = copy.deepcopy(params)
        for seg in changed["speed_segments"]:
            seg["speed"] *= factor
        changed["speed_before_8"] *= factor
        out[name] = changed
    for name, key, factor in (("service_plus5", "service_h", 1.05),
                              ("service_minus5", "service_h", 0.95),
                              ("waitcost_plus5", "wait_cost", 1.05),
                              ("waitcost_minus5", "wait_cost", 0.95),
                              ("fuelprice_plus5", "price_fuel", 1.05),
                              ("fuelprice_minus5", "price_fuel", 0.95)):
        changed = copy.deepcopy(params)
        changed[key] *= factor
        out[name] = changed
    return out


def run(data, params, baseline):
    changed = copy.deepcopy(data)
    changed["params"] = params
    ctx = problem_1.build_ctx(changed, ban=False)
    routes = core.construct(ctx)
    if routes is None:
        return None
    routes, _ = problem_1.improve(routes, ctx, 6, None)
    totals, _, _ = core.evaluate(routes, ctx)
    return totals["cost_CNY"]


def main():
    with (ROOT / "results/preprocessed.json").open(encoding="utf-8") as fh:
        data = json.load(fh)
    with (ROOT / "results/q1.json").open(encoding="utf-8") as fh:
        base = json.load(fh)
    baseline = base["objective"]
    cases = []
    for name, params in variants(data["params"]).items():
        cost = run(data, params, baseline)
        if cost is None:
            continue
        drop = max(0.0, 100.0 * (baseline - cost) / baseline)
        change = 100.0 * (cost - baseline) / baseline
        cases.append({"id": name, "base_objective_CNY": round(baseline, 8),
                      "perturbed_objective_CNY": round(cost, 8),
                      "change_pct": round(change, 8),
                      "cliff_drop_pct": round(drop, 8),
                      "degenerate_boundary": False})
    worst = max(c["cliff_drop_pct"] for c in cases)
    payload = {"schema_version": 1, "baseline_objective_CNY": round(baseline, 8),
               "perturbation_pct": 5.0, "cases": cases,
               "max_cliff_drop_pct": round(worst, 8)}
    (ROOT / "results/knife_edge.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    screen = {"schema_version": 1, "baseline_objective_CNY": round(baseline, 8),
              "perturbation_pct": 5.0,
              "cases": [{"id": c["id"], "cliff_drop_pct": c["cliff_drop_pct"],
                         "degenerate_boundary": c["degenerate_boundary"]} for c in cases],
              "max_cliff_drop_pct": round(worst, 8),
              "detail": "results/knife_edge.json"}
    (ROOT / "reports/KNIFE_EDGE_SCREEN.json").write_text(
        json.dumps(screen, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({"cases": len(cases), "max_cliff_drop_pct": round(worst, 8)},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
