import sys

sys.dont_write_bytecode = True

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load(relative):
    with (ROOT / relative).open(encoding="utf-8") as fh:
        return json.load(fh)


def row(identifier, passed, evidence):
    return {"id": identifier, "passed": bool(passed), "evidence": str(evidence)}


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def balance_ok(path):
    data = load(path)
    block = data["demand_balance"]
    ok = (not block["weight_residuals"] and not block["volume_residuals"]
          and abs(block["total_delivered_w_kg"] - block["total_demand_w_kg"]) < 1e-5
          and abs(block["total_delivered_v_m3"] - block["total_demand_v_m3"]) < 1e-5)
    return ok, data


def check_all():
    checks = []
    ok1, q1 = balance_ok("results/q1.json")
    checks.append(row("demand_balance_q1", ok1,
                      "q1 weight/volume residuals: {}, {}".format(
                          len(q1["demand_balance"]["weight_residuals"]),
                          len(q1["demand_balance"]["volume_residuals"]))))
    ok2, q2 = balance_ok("results/q2.json")
    checks.append(row("demand_balance_q2", ok2,
                      "q2 weight/volume residuals: {}, {}".format(
                          len(q2["demand_balance"]["weight_residuals"]),
                          len(q2["demand_balance"]["volume_residuals"]))))

    for name, data in (("q1", q1), ("q2", q2)):
        feasible = (data["horizon_violations"] == 0 and data["ban_violations"] == 0)
        checks.append(row("feasibility_" + name, feasible,
                          "{} horizon={} ban={}".format(name, data["horizon_violations"],
                                                        data["ban_violations"])))
        distance = sum(r["metrics"]["distance_km"] for r in data["routes"])
        consistent = abs(distance - data["distance_km"]) < 1e-4
        checks.append(row("distance_consistency_" + name, consistent,
                          "route sum={:.8f} reported={:.8f}".format(distance, data["distance_km"])))

    nested = q2["objective"] >= q1["objective"] - 1e-6
    checks.append(row("q2_nesting_cost", nested,
                      "q1={:.8f} q2={:.8f}".format(q1["objective"], q2["objective"])))

    q3 = load("results/q3.json")
    events_ok = all(e["horizon_violations"] == 0 and e["ban_violations"] == 0
                    for e in q3["events"])
    checks.append(row("q3_event_feasibility", events_ok,
                      "events={}".format(len(q3["events"]))))
    transit_ok = all(finite(e["in_transit_remaining_h"])
                     and e["in_transit_remaining_h"] >= 0.0
                     and finite(e["in_transit_remaining_km"])
                     and e["in_transit_remaining_km"] >= 0.0
                     for e in q3["events"])
    checks.append(row("q3_in_transit_nonneg", transit_ok,
                      "remaining_h={}".format(
                          [e["in_transit_remaining_h"] for e in q3["events"]])))

    pre = load("results/preprocessed.json")
    customers = pre["customers"]
    total_w = sum(c["w"] for c in customers.values())
    total_v = sum(c["v"] for c in customers.values())
    internal = (abs(total_w - pre["imputation"]["total_weight_kg"]) < 1e-5
                and abs(total_v - pre["imputation"]["total_volume_m3"]) < 1e-5
                and len(pre["zone_customers"]) == 15
                and len(pre["distance"]) == 99)
    checks.append(row("preprocessed_internal_consistency", internal,
                      "weight={:.5f} volume={:.5f} zone={}".format(
                          total_w, total_v, len(pre["zone_customers"]))))
    return checks


if __name__ == "__main__":
    print(json.dumps({"checks": check_all()}, ensure_ascii=False))
