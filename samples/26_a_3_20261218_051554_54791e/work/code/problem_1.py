import sys

sys.dont_write_bytecode = True

import json
import math
import random
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_core as core


def build_fleet(params):
    fleet = []
    for spec in params["fleet"]:
        row = dict(spec)
        row["alpha"] = params["alpha_fuel"] if spec["fuel"] else params["alpha_electric"]
        fleet.append(row)
    return fleet


def build_ctx(data, ban=False, demand=None, windows=None, dist=None):
    params = data["params"]
    fleet = build_fleet(params)
    if demand is None:
        demand = {int(c): [v["w"], v["v"]] for c, v in data["customers"].items()
                  if v["has_order"] and (v["w"] > 1e-9 or v["v"] > 1e-9)}
    if windows is None:
        windows = {int(c): [v["a"], v["b"]] for c, v in data["customers"].items()}
    if dist is None:
        dist = data["distance"]
    return {
        "params": params, "fleet": fleet, "demand": demand,
        "windows": windows, "dist": dist,
        "zone_set": {int(c) for c in data["zone_customers"]},
        "ban": ban,
    }


def route_cost(route, ctx):
    if not route["customers"]:
        return 0.0
    return core.route_result(route, ctx)["cost_CNY"]


def route_is_feasible(route, ctx):
    if not route["customers"]:
        return True
    res = core.route_result(route, ctx)
    return res["horizon_violations"] == 0 and res["ban_violations"] == 0


def insert_best(route, customer, amount, ctx):
    return core.insert_candidate(route, customer, amount, ctx)


def improve(routes, ctx, max_iter, checkpoint_path):
    fleet = ctx["fleet"]
    ban = ctx.get("ban", False)
    zone = ctx["zone_set"]
    iterations = 0
    for _ in range(max_iter):
        iterations += 1
        best_gain = 1e-9
        best = None
        costs = [route_cost(r, ctx) for r in routes]
        for i, source in enumerate(routes):
            for cust in list(source["customers"]):
                amount = source["deliver"][cust]
                reduced = {"type": source["type"], "customers": [c for c in source["customers"] if c != cust],
                           "deliver": {c: list(v) for c, v in source["deliver"].items() if c != cust}}
                if not route_is_feasible(reduced, ctx):
                    continue
                cost_reduced = route_cost(reduced, ctx)
                for j, target in enumerate(routes):
                    if i == j:
                        continue
                    rem_w, rem_v = core.remaining_capacity(target, fleet)
                    if amount[0] > rem_w + 1e-9 or amount[1] > rem_v + 1e-9:
                        continue
                    if ban and fleet[target["type"]]["fuel"] and cust in zone:
                        continue
                    inserted, cost_insert = insert_best(target, cust, amount, ctx)
                    if inserted is None:
                        continue
                    delta = (costs[i] + costs[j]) - (cost_reduced + cost_insert)
                    if delta > best_gain:
                        best_gain = delta
                        best = (i, j, cust, reduced, inserted)
        if best is None:
            break
        i, j, cust, reduced, inserted = best
        routes[i] = reduced
        routes[j] = inserted
        routes = [r for r in routes if r["customers"]]
        if checkpoint_path:
            with open(checkpoint_path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps({"iter": iterations, "moves": 1, "gain_CNY": best_gain}) + "\n")
    return routes, iterations


def demand_balance(routes, ctx):
    delivered = {}
    for route in routes:
        for cust, amount in route["deliver"].items():
            if cust not in delivered:
                delivered[cust] = [0.0, 0.0]
            delivered[cust][0] += amount[0]
            delivered[cust][1] += amount[1]
    issues_w = []
    issues_v = []
    for cust, amount in ctx["demand"].items():
        got = delivered.get(cust, [0.0, 0.0])
        if abs(got[0] - amount[0]) > 1e-6:
            issues_w.append([cust, got[0] - amount[0]])
        if abs(got[1] - amount[1]) > 1e-6:
            issues_v.append([cust, got[1] - amount[1]])
    return {"weight_residuals": issues_w, "volume_residuals": issues_v,
            "total_demand_w_kg": sum(v[0] for v in ctx["demand"].values()),
            "total_demand_v_m3": sum(v[1] for v in ctx["demand"].values()),
            "total_delivered_w_kg": round(sum(v[0] for v in delivered.values()), 8),
            "total_delivered_v_m3": round(sum(v[1] for v in delivered.values()), 8)}


def solve(data, ban, out_path, checkpoint_path, run_id, max_iter=60):
    started = time.time()
    ctx = build_ctx(data, ban=ban)
    routes = core.construct(ctx)
    if routes is None:
        raise ValueError("no feasible construction")
    initial_cost = core.evaluate(routes, ctx)[0]["cost_CNY"]
    rng = random.Random(data["params"]["seed"])
    checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
    checkpoint_path.write_text("", encoding="utf-8")
    routes, iters = improve(routes, ctx, max_iter, checkpoint_path)
    totals, type_count, details = core.evaluate(routes, ctx)
    balance = demand_balance(routes, ctx)
    elapsed = time.time() - started
    result = {
        "schema_version": 1,
        "problem_id": "Q2" if ban else "Q1",
        "run_id": run_id,
        "solver": "greedy_fill_relocate_localsearch",
        "seed": data["params"]["seed"],
        "ban_enabled": bool(ban),
        "objective": round(totals["cost_CNY"], 8),
        "cost_breakdown": {key: round(value, 8) for key, value in totals.items() if key.endswith("_CNY")},
        "carbon_kg": totals["carbon_kg"],
        "fuel_L": round(totals["fuel_L"], 8),
        "electric_kWh": round(totals["electric_kWh"], 8),
        "wait_h": round(totals["wait_h"], 8),
        "tardy_h": round(totals["tardy_h"], 8),
        "distance_km": round(totals["distance_km"], 8),
        "vehicles_used": len(routes),
        "vehicle_type_counts": type_count,
        "ban_violations": totals["ban_violations"],
        "horizon_violations": totals["horizon_violations"],
        "demand_balance": balance,
        "routes": details,
        "initial_objective": round(initial_cost, 8),
        "local_search_iterations": iters,
        "elapsed_s": round(elapsed, 4),
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2, allow_nan=False)
    return result


def main():
    data_path, out_path, checkpoint_path, run_id = sys.argv[1:5]
    ban = len(sys.argv) > 5 and sys.argv[5] == "ban"
    with open(data_path, encoding="utf-8") as fh:
        data = json.load(fh)
    result = solve(data, ban, out_path, Path(checkpoint_path), run_id)
    print(json.dumps({
        "objective": result["objective"],
        "vehicles_used": result["vehicles_used"],
        "carbon_kg": result["carbon_kg"],
        "ban_violations": result["ban_violations"],
        "horizon_violations": result["horizon_violations"],
        "elapsed_s": result["elapsed_s"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
