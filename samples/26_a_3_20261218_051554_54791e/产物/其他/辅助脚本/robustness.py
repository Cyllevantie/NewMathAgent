import sys

sys.dont_write_bytecode = True

import copy
import json
import random
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_core as core
import problem_1

ROOT = Path(__file__).resolve().parents[1]
SPEED_STD = {"smooth": 0.1, "normal": 5.2, "congested": 4.7}


def load(relative):
    with (ROOT / relative).open(encoding="utf-8") as fh:
        return json.load(fh)


def solve_with(params, data):
    changed = copy.deepcopy(data)
    changed["params"] = params
    ctx = problem_1.build_ctx(changed, ban=False)
    routes = core.construct(ctx)
    if routes is None:
        return None
    routes, _ = problem_1.improve(routes, ctx, 8, None)
    totals, _, _ = core.evaluate(routes, ctx)
    return totals["cost_CNY"], totals["carbon_kg"], len(routes)


def speed_variants(params):
    plus = copy.deepcopy(params)
    minus = copy.deepcopy(params)
    for target, factor in ((plus, 1.20), (minus, 0.80)):
        for seg in target["speed_segments"]:
            if seg["start"] >= 17.0:
                seg["speed"] *= factor
    return plus, minus


def sampled_params(params, seed):
    rng = random.Random(seed)
    changed = copy.deepcopy(params)
    for seg in changed["speed_segments"]:
        sigma = SPEED_STD[seg["kind"]]
        seg["speed"] = max(1.0, rng.gauss(seg["speed"], sigma))
    changed["speed_before_8"] = max(1.0, rng.gauss(changed["speed_before_8"],
                                                   SPEED_STD["congested"]))
    return changed


def main():
    data = load("results/preprocessed.json")
    q1 = load("results/q1.json")
    q2 = load("results/q2.json")
    q3 = load("results/q3.json")
    knife = load("results/knife_edge.json")
    base_cost = q1["objective"]
    base_carbon = q1["carbon_kg"]
    details = []
    for name, params in zip(("post17_speed_plus20", "post17_speed_minus20"),
                            speed_variants(data["params"])):
        result = solve_with(params, data)
        if result is None:
            continue
        cost, carbon, vehicles = result
        details.append({"id": name, "cost_CNY": round(cost, 8),
                        "carbon_kg": round(carbon, 8), "vehicles": vehicles,
                        "cost_change_pct": round(100.0 * (cost - base_cost) / base_cost, 8),
                        "carbon_change_pct": round(100.0 * (carbon - base_carbon) / base_carbon, 8)})
    sampled = []
    for seed in (11, 22, 33):
        result = solve_with(sampled_params(data["params"], seed), data)
        if result is None:
            continue
        cost, carbon, vehicles = result
        sampled.append({"seed": seed, "cost_CNY": round(cost, 8),
                        "carbon_kg": round(carbon, 8), "vehicles": vehicles})
    costs = [row["cost_CNY"] for row in sampled]
    payload = {
        "schema_version": 1,
        "baseline": {"cost_CNY": base_cost, "carbon_kg": base_carbon,
                     "construction_cost_CNY": q1["initial_objective"],
                     "local_search_gain_pct": round(
                         100.0 * (q1["initial_objective"] - base_cost) / q1["initial_objective"], 8)},
        "post17_speed_sensitivity": details,
        "stochastic_speed_samples": sampled,
        "stochastic_cost_range_CNY": [min(costs), max(costs)] if costs else [],
        "q2_policy": q2["impact"],
        "q3_event_savings": [{"event": e["event"],
                              "saving_CNY": e["saving_vs_no_adjust_CNY"],
                              "completion": e["service_completion_rate"]}
                             for e in q3["events"]],
        "knife_edge": {"max_cliff_drop_pct": knife["max_cliff_drop_pct"],
                       "perturbation_pct": knife["perturbation_pct"],
                       "cases": len(knife["cases"])},
        "imputation": data["imputation"],
        "zone_customers": len(data["zone_customers"]),
    }
    (ROOT / "results/robustness.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    print(json.dumps({"speed_cases": len(details), "samples": len(sampled),
                      "cost_range": payload["stochastic_cost_range_CNY"]},
                     ensure_ascii=False))


if __name__ == "__main__":
    main()
