import sys

sys.dont_write_bytecode = True

import json
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import problem_1


def solve(data, q1_path, out_path, checkpoint_path, run_id):
    problem_1.solve(data, True, out_path, Path(checkpoint_path), run_id)
    with open(out_path, encoding="utf-8") as fh:
        result = json.load(fh)
    with open(q1_path, encoding="utf-8") as fh:
        base = json.load(fh)
    c1 = base["objective"]
    c2 = result["objective"]
    counts = result["vehicle_type_counts"]
    base_counts = base["vehicle_type_counts"]
    keys = sorted(set(counts) | set(base_counts))
    result["impact"] = {
        "q1_objective_CNY": c1,
        "q2_objective_CNY": c2,
        "delta_cost_CNY": round(c2 - c1, 8),
        "delta_cost_pct": round(100.0 * (c2 - c1) / c1, 8) if c1 else 0.0,
        "q1_carbon_kg": base["carbon_kg"],
        "q2_carbon_kg": result["carbon_kg"],
        "delta_carbon_kg": round(result["carbon_kg"] - base["carbon_kg"], 8),
        "q1_vehicles": base["vehicles_used"],
        "q2_vehicles": result["vehicles_used"],
        "delta_vehicles": result["vehicles_used"] - base["vehicles_used"],
        "vehicle_type_change": {key: counts.get(key, 0) - base_counts.get(key, 0)
                                for key in keys},
    }
    result["problem_id"] = "Q2"
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2, allow_nan=False)
    return result


def main():
    data_path, q1_path, out_path, checkpoint_path, run_id = sys.argv[1:6]
    with open(data_path, encoding="utf-8") as fh:
        data = json.load(fh)
    result = solve(data, q1_path, out_path, checkpoint_path, run_id)
    print(json.dumps({
        "objective": result["objective"],
        "delta_cost_CNY": result["impact"]["delta_cost_CNY"],
        "delta_carbon_kg": result["impact"]["delta_carbon_kg"],
        "vehicles_used": result["vehicles_used"],
        "ban_violations": result["ban_violations"],
    }, ensure_ascii=False))


if __name__ == "__main__":
    main()
