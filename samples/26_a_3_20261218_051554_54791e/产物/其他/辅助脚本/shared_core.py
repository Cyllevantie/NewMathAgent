import math


def speed_at(t, params):
    if t < 8.0:
        return params["speed_before_8"]
    for seg in params["speed_segments"]:
        if seg["start"] <= t < seg["end"]:
            return seg["speed"]
    return params["speed_segments"][-1]["speed"]


def segment_bounds(t, params):
    if t < 8.0:
        return 8.0, "congested"
    for seg in params["speed_segments"]:
        if seg["start"] <= t < seg["end"]:
            return seg["end"], seg["kind"]
    return 24.0, "normal"


def travel_and_segments(dist_km, start, params):
    remaining = dist_km
    now = start
    segments = []
    tau = 0.0
    guard = 0
    while remaining > 1e-10 and guard < 200 and now < 24.0:
        guard += 1
        v = speed_at(now, params)
        end, kind = segment_bounds(now, params)
        cap = (end - now) * v
        if cap >= remaining - 1e-12:
            segments.append({"kind": kind, "length_km": remaining, "speed": v})
            tau += remaining / v
            remaining = 0.0
            break
        segments.append({"kind": kind, "length_km": cap, "speed": v})
        tau += end - now
        remaining -= cap
        now = end
    return tau, segments


def fpk(v):
    return 0.0025 * v * v - 0.2554 * v + 31.75


def epk(v):
    return 0.0014 * v * v - 0.12 * v + 36.19


def arc_energy(segments, kappa, is_fuel):
    fuel = 0.0
    elec = 0.0
    for seg in segments:
        v = seg["speed"]
        length = seg["length_km"]
        if is_fuel:
            fuel += fpk(v) * length / 100.0
        else:
            elec += epk(v) * length / 100.0
    return kappa * fuel, kappa * elec


def load_factor(deliver, veh):
    qsum = sum(item[0] for item in deliver.values())
    gsum = sum(item[1] for item in deliver.values())
    rho = max(qsum / veh["q"], gsum / veh["pi"])
    return min(1.0, max(0.0, rho)), 1.0 + veh["alpha"] * min(1.0, max(0.0, rho))


def replay(route, veh, ctx):
    params = ctx["params"]
    dist = ctx["dist"]
    windows = ctx["windows"]
    now = params["departure"]
    prev = 0
    fuel_used = 0.0
    elec_used = 0.0
    wait_sum = 0.0
    tardy_sum = 0.0
    arrivals = []
    ban_violations = 0
    horizon_violations = 0
    rho, kappa = load_factor(veh["deliver"], veh)
    for c in route:
        leg = dist[prev][c]
        tau, segs = travel_and_segments(leg, now, params)
        arrival = now + tau
        a, b = windows[c]
        wait = max(0.0, a - arrival)
        tardy = max(0.0, arrival - b)
        depart = arrival + wait + params["service_h"]
        f, e = arc_energy(segs, kappa, veh["fuel"])
        fuel_used += f
        elec_used += e
        wait_sum += wait
        tardy_sum += tardy
        arrivals.append({
            "customer": c,
            "arrival_h": round(arrival, 8),
            "wait_h": round(wait, 8),
            "tardy_h": round(tardy, 8),
            "service_start_h": round(arrival + wait, 8),
            "departure_h": round(depart, 8),
            "distance_km": round(leg, 8),
        })
        if arrival > params["horizon"] + 1e-9:
            horizon_violations += 1
        if ctx.get("ban") and veh["fuel"] and c in ctx["zone_set"]:
            if depart > params["ban_start"] + 1e-9 and arrival < params["ban_end"] - 1e-9:
                ban_violations += 1
        now = depart
        prev = c
    leg = dist[prev][0]
    tau, segs = travel_and_segments(leg, now, params)
    f, e = arc_energy(segs, kappa, veh["fuel"])
    fuel_used += f
    elec_used += e
    fuel_final = fuel_used if veh["fuel"] else 0.0
    elec_final = elec_used if not veh["fuel"] else 0.0
    carbon = params["carbon_fuel"] * fuel_final + params["carbon_electric"] * elec_final
    fuel_cost = (params["price_fuel"] + params["price_carbon"] * params["carbon_fuel"]) * fuel_final
    elec_cost = (params["price_electric"] + params["price_carbon"] * params["carbon_electric"]) * elec_final
    tw_cost = params["wait_cost"] * wait_sum + params["tardy_cost"] * tardy_sum
    total = params["startup_cost"] + fuel_cost + elec_cost + tw_cost
    return {
        "arrivals": arrivals,
        "fuel_L": fuel_final,
        "electric_kWh": elec_final,
        "carbon_kg": carbon,
        "wait_h": wait_sum,
        "tardy_h": tardy_sum,
        "startup_CNY": params["startup_cost"],
        "fuel_cost_CNY": fuel_cost,
        "electric_cost_CNY": elec_cost,
        "carbon_cost_CNY": params["price_carbon"] * carbon,
        "tw_cost_CNY": tw_cost,
        "cost_CNY": total,
        "rho": rho,
        "kappa": kappa,
        "ban_violations": ban_violations,
        "horizon_violations": horizon_violations,
        "depot_arrival_h": now + tau,
        "distance_km": sum(item["distance_km"] for item in arrivals) + leg,
    }


def remaining_capacity(route, fleet):
    used_w = sum(item[0] for item in route["deliver"].values())
    used_v = sum(item[1] for item in route["deliver"].values())
    return fleet[route["type"]]["q"] - used_w, fleet[route["type"]]["pi"] - used_v


def route_result(route, ctx):
    veh = dict(ctx["fleet"][route["type"]])
    veh["deliver"] = route["deliver"]
    return replay(route["customers"], veh, ctx)


def insert_candidate(route, customer, amount, ctx):
    present = customer in route["customers"]
    old = list(route["deliver"].get(customer, [0.0, 0.0]))
    positions = ([route["customers"].index(customer)] if present
                 else range(len(route["customers"]) + 1))
    best = None
    best_cost = float("inf")
    for pos in positions:
        trial = {"type": route["type"], "customers": list(route["customers"]),
                 "deliver": {c: list(v) for c, v in route["deliver"].items()}}
        if not present:
            trial["customers"].insert(pos, customer)
        trial["deliver"][customer] = [old[0] + amount[0], old[1] + amount[1]]
        res = route_result(trial, ctx)
        if res["horizon_violations"] or res["ban_violations"]:
            continue
        if res["cost_CNY"] < best_cost:
            best_cost = res["cost_CNY"]
            best = trial
    return best, best_cost


def pick_new_type(customer, counts, ctx):
    fleet = ctx["fleet"]
    ban = ctx.get("ban", False)
    zone = ctx["zone_set"]
    if ban:
        order = [3, 4] if customer in zone else [0, 1, 2, 3, 4]
    else:
        order = [3, 4, 0, 1, 2]
    for cand in order:
        if counts[cand] <= 0:
            continue
        if ban and fleet[cand]["fuel"] and customer in zone:
            continue
        return cand
    return None


def construct(ctx):
    fleet = ctx["fleet"]
    demand = ctx["demand"]
    windows = ctx["windows"]
    counts = [f["n"] for f in fleet]
    routes = []
    order = sorted(demand, key=lambda c: (windows[c][0],
                    -max(demand[c][0] / 3000.0, demand[c][1] / 15.0), c))
    for c in order:
        w, v = demand[c]
        while w > 1e-6 or v > 1e-6:
            best_index = -1
            best_trial = None
            best_delta = float("inf")
            for idx, route in enumerate(routes):
                rem_w, rem_v = remaining_capacity(route, fleet)
                dw = min(w, rem_w)
                dv = min(v, rem_v)
                if dw <= 1e-9 and dv <= 1e-9:
                    continue
                candidate, cost = insert_candidate(route, c, [dw, dv], ctx)
                if candidate is None:
                    continue
                base = route_result(route, ctx)["cost_CNY"]
                delta = cost - base
                if delta < best_delta - 1e-9:
                    best_delta = delta
                    best_trial = candidate
                    best_index = idx
            new_type = pick_new_type(c, counts, ctx)
            new_trial = None
            new_cost = float("inf")
            if new_type is not None:
                q = fleet[new_type]["q"]
                pi = fleet[new_type]["pi"]
                cand = {"type": new_type, "customers": [c],
                        "deliver": {c: [min(w, q), min(v, pi)]}}
                res = route_result(cand, ctx)
                if res["horizon_violations"] == 0 and res["ban_violations"] == 0:
                    new_trial = cand
                    new_cost = res["cost_CNY"]
            if new_trial is not None and (best_index < 0 or new_cost < best_delta - 1e-9):
                counts[new_type] -= 1
                routes.append(new_trial)
                dw, dv = new_trial["deliver"][c]
            elif best_index >= 0:
                old = dict(routes[best_index]["deliver"]).get(c, [0.0, 0.0])
                dw = best_trial["deliver"][c][0] - old[0]
                dv = best_trial["deliver"][c][1] - old[1]
                routes[best_index] = best_trial
            else:
                return None
            w -= dw
            v -= dv
    return [route for route in routes if route["customers"]]


def evaluate(routes, ctx):
    fleet = ctx["fleet"]
    totals = {
        "startup_CNY": 0.0, "fuel_L": 0.0, "electric_kWh": 0.0,
        "carbon_kg": 0.0, "wait_h": 0.0, "tardy_h": 0.0,
        "fuel_cost_CNY": 0.0, "electric_cost_CNY": 0.0,
        "carbon_cost_CNY": 0.0, "tw_cost_CNY": 0.0, "cost_CNY": 0.0,
        "distance_km": 0.0, "ban_violations": 0, "horizon_violations": 0,
    }
    type_count = {str(i): 0 for i in range(len(fleet))}
    details = []
    for route in routes:
        if not route["customers"]:
            continue
        veh = dict(fleet[route["type"]])
        veh["deliver"] = route["deliver"]
        res = replay(route["customers"], veh, ctx)
        type_count[str(route["type"])] += 1
        for key in totals:
            if key in res:
                totals[key] += res[key]
        details.append({
            "vehicle_type": route["type"],
            "vehicle_name": fleet[route["type"]]["name"],
            "customers": list(route["customers"]),
            "deliveries": {str(c): list(item) for c, item in route["deliver"].items()},
            "metrics": res,
        })
    totals["cost_CNY"] = round(totals["cost_CNY"], 8)
    totals["carbon_kg"] = round(totals["carbon_kg"], 8)
    return totals, type_count, details


def combine_cost(totals, params):
    return (totals["startup_CNY"]
            + totals["fuel_cost_CNY"] + totals["electric_cost_CNY"]
            + totals["tw_cost_CNY"])
