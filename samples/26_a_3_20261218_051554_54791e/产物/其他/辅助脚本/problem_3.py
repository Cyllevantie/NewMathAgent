import sys

sys.dont_write_bytecode = True

import copy
import itertools
import json
import math
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared_core as core
import problem_1


def integral_distance(start, duration, params):
    now = start
    left = duration
    total = 0.0
    guard = 0
    while left > 1e-10 and guard < 400 and now < 24.0:
        guard += 1
        end, _ = core.segment_bounds(now, params)
        speed = core.speed_at(now, params)
        span = min(left, end - now)
        total += speed * span
        now += span
        left -= span
    return total


def remaining_time_for_distance(start, distance, params):
    if distance <= 1e-10:
        return 0.0
    low, high = 0.0, max(24.0 - start, 0.0)
    for _ in range(90):
        mid = 0.5 * (low + high)
        if integral_distance(start, mid, params) < distance:
            low = mid
        else:
            high = mid
    return 0.5 * (low + high)


def replay_from(customers, start_node, start_time, veh, ctx, first_leg=None):
    params = ctx["params"]
    dist = ctx["dist"]
    windows = ctx["windows"]
    now = start_time
    prev = start_node
    fuel = 0.0
    elec = 0.0
    wait_sum = 0.0
    tardy_sum = 0.0
    rho, kappa = core.load_factor(veh["deliver"], veh)
    horizon_v = 0
    ban_v = 0
    arrivals = []
    for index, cust in enumerate(customers):
        if index == 0 and first_leg is not None:
            tau = remaining_time_for_distance(now, first_leg, params)
            segs = []
            cursor = now
            left = tau
            guard = 0
            while left > 1e-10 and guard < 400 and cursor < 24.0:
                guard += 1
                end, kind = core.segment_bounds(cursor, params)
                speed = core.speed_at(cursor, params)
                span = min(left, end - cursor)
                segs.append({"kind": kind, "length_km": speed * span, "speed": speed})
                cursor += span
                left -= span
        else:
            leg = dist[prev][cust]
            tau, segs = core.travel_and_segments(leg, now, params)
        arrival = now + tau
        a, b = windows[cust]
        wait = max(0.0, a - arrival)
        tardy = max(0.0, arrival - b)
        depart = arrival + wait + params["service_h"]
        f, e = core.arc_energy(segs, kappa, veh["fuel"])
        fuel += f
        elec += e
        wait_sum += wait
        tardy_sum += tardy
        if arrival > params["horizon"] + 1e-9:
            horizon_v += 1
        if ctx.get("ban") and veh["fuel"] and cust in ctx["zone_set"]:
            if depart > params["ban_start"] + 1e-9 and arrival < params["ban_end"] - 1e-9:
                ban_v += 1
        arrivals.append({"customer": cust, "arrival_h": round(arrival, 8),
                         "wait_h": round(wait, 8), "tardy_h": round(tardy, 8),
                         "departure_h": round(depart, 8)})
        now = depart
        prev = cust
    leg = dist[prev][0]
    tau, segs = core.travel_and_segments(leg, now, params)
    f, e = core.arc_energy(segs, kappa, veh["fuel"])
    fuel += f
    elec += e
    fuel_final = fuel if veh["fuel"] else 0.0
    elec_final = elec if not veh["fuel"] else 0.0
    carbon = params["carbon_fuel"] * fuel_final + params["carbon_electric"] * elec_final
    fuel_cost = (params["price_fuel"] + params["price_carbon"] * params["carbon_fuel"]) * fuel_final
    elec_cost = (params["price_electric"] + params["price_carbon"] * params["carbon_electric"]) * elec_final
    tw_cost = params["wait_cost"] * wait_sum + params["tardy_cost"] * tardy_sum
    return {
        "cost_CNY": params["startup_cost"] + fuel_cost + elec_cost + tw_cost,
        "fuel_cost_CNY": fuel_cost, "electric_cost_CNY": elec_cost,
        "tw_cost_CNY": tw_cost, "carbon_kg": carbon,
        "wait_h": wait_sum, "tardy_h": tardy_sum,
        "horizon_violations": horizon_v, "ban_violations": ban_v,
        "arrivals": arrivals, "depot_arrival_h": now + tau,
    }


def pick_case(base, ctx):
    theta = ctx["params"]["event_time"]
    best = None
    for route in base["routes"]:
        stops = route["metrics"]["arrivals"]
        if len(stops) < 4:
            continue
        for index, stop in enumerate(stops):
            if index == 0:
                continue
            if theta <= stop["arrival_h"] <= theta + 3.0:
                cand = (abs(stop["arrival_h"] - theta), route["vehicle_type"],
                        route["customers"], stop["customer"])
                if best is None or cand < best:
                    best = cand
    if best is None:
        raise ValueError("no route available for event replay")
    return best[1], list(best[2]), best[3]


def split_route(route, ctx):
    theta = ctx["params"]["event_time"]
    served = []
    pending = []
    transit = None
    stops = route["metrics"]["arrivals"]
    for cust, stop in zip(route["customers"], stops):
        if stop["departure_h"] <= theta:
            served.append(cust)
        else:
            pending.append(cust)
    if pending:
        origin = served[-1] if served else 0
        dep_time = (stops[len(served) - 1]["departure_h"] if served
                    else ctx["params"]["departure"])
        transit = {"origin": origin, "destination": pending[0],
                   "dep_time": dep_time,
                   "remaining_km": ctx["dist"][origin][pending[0]]}
    return served, pending, transit


def replay_cost_of_prefix(route, served, ctx):
    if not served:
        return 0.0
    veh = dict(ctx["fleet"][route["vehicle_type"]])
    veh["deliver"] = {c: list(route["deliveries"][str(c)]) for c in served}
    res = replay_from(served, 0, ctx["params"]["departure"], veh, ctx)
    return res["cost_CNY"]


def apply_event(kind, target, route, ctx, data):
    demand = dict(ctx["demand"])
    windows = {key: list(value) for key, value in ctx["windows"].items()}
    dist = copy.deepcopy(ctx["dist"])
    removed = []
    if kind == "cancel":
        demand[target] = [0.0, 0.0]
        removed.append(target)
    elif kind == "new_order":
        demand[target] = [demand[target][0] * 1.10, demand[target][1] * 1.10]
    elif kind == "window_change":
        windows[target] = [windows[target][0] + 0.5, windows[target][1] + 0.5]
    elif kind == "address_change":
        node = data["customers"][str(target)]
        old_x, old_y = node["x"], node["y"]
        new_x, new_y = old_x + 3.0, old_y + 2.0
        for j in range(len(dist)):
            if j == target:
                continue
            if j == 0:
                other = data["depot"]
            else:
                other = data["customers"][str(j)]
            dist[target][j] = math.hypot(new_x - other["x"], new_y - other["y"])
            dist[j][target] = dist[target][j]
    sub = dict(ctx)
    sub["demand"] = demand
    sub["windows"] = windows
    sub["dist"] = dist
    return sub, removed


def best_sequence(pending, start_node, start_time, first_leg, veh, sub):
    if len(pending) <= 1:
        return list(pending), replay_from(pending, start_node, start_time, veh, sub, first_leg)
    limit = pending if len(pending) <= 6 else None
    best = None
    best_res = None
    if limit is not None:
        for perm in itertools.permutations(pending):
            res = replay_from(list(perm), start_node, start_time, veh, sub, first_leg)
            if res["horizon_violations"] or res["ban_violations"]:
                continue
            if best is None or res["cost_CNY"] < best_res["cost_CNY"]:
                best = list(perm)
                best_res = res
    else:
        order = sorted(pending, key=lambda c: sub["windows"][c][0])
        best = order
        best_res = replay_from(order, start_node, start_time, veh, sub, first_leg)
    if best is None:
        order = sorted(pending, key=lambda c: sub["windows"][c][0])
        best = order
        best_res = replay_from(order, start_node, start_time, veh, sub, first_leg)
    return best, best_res


def solve(data, base_path, out_path, checkpoint_path, run_id):
    with open(base_path, encoding="utf-8") as fh:
        base = json.load(fh)
    ctx = problem_1.build_ctx(data, ban=False)
    ctx["params"]["event_time"] = 10.5
    vtype, customers, target = pick_case(base, ctx)
    route = next(r for r in base["routes"]
                 if r["vehicle_type"] == vtype and r["customers"] == customers)
    served, pending, transit = split_route(route, ctx)
    params = ctx["params"]
    if transit is None:
        start_node = served[-1] if served else 0
        start_time = params["event_time"]
        first_leg = None
    else:
        elapsed = params["event_time"] - transit["dep_time"]
        driven = integral_distance(transit["dep_time"], elapsed, params)
        remaining = max(transit["remaining_km"] - driven, 0.0)
        start_node = transit["origin"]
        start_time = params["event_time"]
        first_leg = remaining
    tau_remaining = remaining_time_for_distance(start_time, first_leg or 0.0, params)
    veh = dict(ctx["fleet"][vtype])
    veh["deliver"] = {c: list(route["deliveries"][str(c)]) for c in route["customers"]}
    original_cost = route["metrics"]["cost_CNY"]
    incurred = replay_cost_of_prefix(route, served, ctx)
    reports = []
    for kind in ("cancel", "new_order", "address_change", "window_change"):
        sub, removed = apply_event(kind, target, route, ctx, data)
        remain = [c for c in pending if c not in removed]
        new_deliver = {}
        for cust in remain:
            amount = list(route["deliveries"][str(cust)])
            if kind == "new_order" and cust == target:
                amount = [amount[0] * 1.10, amount[1] * 1.10]
            new_deliver[cust] = amount
        veh2 = dict(veh)
        veh2["deliver"] = new_deliver
        seq, res = best_sequence(remain, start_node, start_time, first_leg, veh2, sub)
        adjust_cost = incurred + res["cost_CNY"] - sub["params"]["startup_cost"]
        saving = original_cost - adjust_cost
        reports.append({
            "event": kind,
            "target_customer": target,
            "theta_e_h": params["event_time"],
            "served_prefix": served,
            "pending_customers": pending,
            "in_transit_origin": transit["origin"] if transit else None,
            "in_transit_remaining_km": round(first_leg, 8) if first_leg is not None else 0.0,
            "in_transit_remaining_h": round(tau_remaining, 8),
            "new_sequence": seq,
            "removed_customers": removed,
            "original_route_cost_CNY": round(original_cost, 8),
            "incurred_cost_CNY": round(incurred, 8),
            "replan_route_cost_CNY": round(res["cost_CNY"], 8),
            "total_cost_after_event_CNY": round(adjust_cost, 8),
            "saving_vs_no_adjust_CNY": round(saving, 8),
            "carbon_kg": round(res["carbon_kg"], 8),
            "wait_h": round(res["wait_h"], 8),
            "tardy_h": round(res["tardy_h"], 8),
            "horizon_violations": res["horizon_violations"],
            "ban_violations": res["ban_violations"],
            "service_completion_rate": round(len(seq) / len(pending), 8) if pending else 1.0,
        })
        with open(checkpoint_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"event": kind, "completed": len(reports),
                                 "saving_CNY": round(saving, 8)}) + "\n")
    result = {
        "schema_version": 1,
        "problem_id": "Q3",
        "run_id": run_id,
        "solver": "event_rolling_replan_exact_resequence",
        "seed": params["seed"],
        "base_problem": "Q1",
        "event_time_h": params["event_time"],
        "case_vehicle_type": vtype,
        "case_customers": customers,
        "case_target_customer": target,
        "case_served_prefix": served,
        "case_pending_customers": pending,
        "events": reports,
        "total_saving_CNY": round(sum(r["saving_vs_no_adjust_CNY"] for r in reports), 8),
        "avg_service_completion_rate": round(
            sum(r["service_completion_rate"] for r in reports) / len(reports), 8),
    }
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2, allow_nan=False)
    return result


def main():
    data_path, base_path, out_path, checkpoint_path, run_id = sys.argv[1:6]
    with open(data_path, encoding="utf-8") as fh:
        data = json.load(fh)
    result = solve(data, base_path, out_path, checkpoint_path, run_id)
    print(json.dumps({
        "event_time_h": result["event_time_h"],
        "case_target_customer": result["case_target_customer"],
        "total_saving_CNY": result["total_saving_CNY"],
        "avg_completion": result["avg_service_completion_rate"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
