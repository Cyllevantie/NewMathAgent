import sys

sys.dont_write_bytecode = True

import json
import math
from pathlib import Path

import pandas as pd


def clock_hour(value):
    parts = str(value).strip().split(":")
    return int(parts[0]) + int(parts[1]) / 60.0


def median_or(value, fallback):
    return float(value) if pd.notna(value) else float(fallback)


def build(data_dir, out_path):
    data = Path(data_dir)
    orders = pd.read_excel(data / "订单信息.xlsx")
    coords = pd.read_excel(data / "客户坐标信息.xlsx")
    windows = pd.read_excel(data / "时间窗.xlsx")
    dist_df = pd.read_excel(data / "距离矩阵.xlsx")

    global_w = float(orders["重量"].median())
    global_v = float(orders["体积"].median())
    work = orders.copy()
    group_w = work.groupby("目标客户编号")["重量"]
    group_v = work.groupby("目标客户编号")["体积"]
    fill_w = group_w.transform("median")
    fill_v = group_v.transform("median")
    work["fw"] = [median_or(w, global_w if pd.isna(m) else m)
                  for w, m in zip(work["重量"], fill_w)]
    work["fv"] = [median_or(v, global_v if pd.isna(m) else m)
                  for v, m in zip(work["体积"], fill_v)]
    demand = work.groupby("目标客户编号").agg(
        w=("fw", "sum"), v=("fv", "sum"), count=("fw", "size"))

    coord_map = {}
    for _, row in coords.iterrows():
        idx = int(row["ID"])
        coord_map[idx] = (float(row["X (km)"]), float(row["Y (km)"]))
    window_map = {}
    for _, row in windows.iterrows():
        idx = int(row["客户编号"])
        window_map[idx] = (clock_hour(row["开始时间"]), clock_hour(row["结束时间"]))

    matrix = [[float(dist_df.iloc[i, j + 1]) for j in range(99)] for i in range(99)]

    customers = {}
    for idx in range(1, 99):
        x, y = coord_map[idx]
        a, b = window_map[idx]
        row = demand.loc[idx] if idx in demand.index else None
        w = float(row["w"]) if row is not None else 0.0
        v = float(row["v"]) if row is not None else 0.0
        customers[str(idx)] = {
            "id": idx, "x": x, "y": y, "a": a, "b": b,
            "w": round(w, 8), "v": round(v, 8),
            "zone": 1 if math.hypot(x, y) <= 10.0 + 1e-12 else 0,
            "has_order": 1 if row is not None else 0,
        }

    imputed_w = float(work.loc[work["重量"].isna(), "fw"].sum())
    imputed_v = float(work.loc[work["体积"].isna(), "fv"].sum())
    total_w = sum(item["w"] for item in customers.values())
    total_v = sum(item["v"] for item in customers.values())

    params = {
        "service_h": 1.0 / 3.0,
        "wait_cost": 20.0,
        "tardy_cost": 50.0,
        "startup_cost": 400.0,
        "price_fuel": 7.61,
        "price_electric": 1.64,
        "price_carbon": 0.65,
        "carbon_fuel": 2.547,
        "carbon_electric": 0.501,
        "alpha_fuel": 0.40,
        "alpha_electric": 0.35,
        "radius": 10.0,
        "ban_start": 8.0,
        "ban_end": 16.0,
        "m_tw": 28.0,
        "m_ban": 24.0,
        "departure": 8.0,
        "horizon": 21.0,
        "seed": 20261218,
        "fleet": [
            {"type": 0, "name": "fuel_3000", "fuel": 1, "q": 3000.0, "pi": 13.5, "n": 60},
            {"type": 1, "name": "fuel_1500", "fuel": 1, "q": 1500.0, "pi": 10.8, "n": 50},
            {"type": 2, "name": "fuel_1250", "fuel": 1, "q": 1250.0, "pi": 6.5, "n": 50},
            {"type": 3, "name": "elec_3000", "fuel": 0, "q": 3000.0, "pi": 15.0, "n": 10},
            {"type": 4, "name": "elec_1250", "fuel": 0, "q": 1250.0, "pi": 8.5, "n": 15},
        ],
        "speed_segments": [
            {"start": 8.0, "end": 9.0, "speed": 9.8, "kind": "congested"},
            {"start": 9.0, "end": 10.0, "speed": 55.3, "kind": "smooth"},
            {"start": 10.0, "end": 11.5, "speed": 35.4, "kind": "normal"},
            {"start": 11.5, "end": 13.0, "speed": 9.8, "kind": "congested"},
            {"start": 13.0, "end": 15.0, "speed": 55.3, "kind": "smooth"},
            {"start": 15.0, "end": 17.0, "speed": 35.4, "kind": "normal"},
            {"start": 17.0, "end": 24.0, "speed": 35.4, "kind": "normal"},
        ],
        "speed_before_8": 9.8,
    }

    result = {
        "schema_version": 1,
        "source_dir": str(data),
        "customers": customers,
        "depot": {"id": 0, "x": coord_map[0][0], "y": coord_map[0][1]},
        "distance": matrix,
        "params": params,
        "imputation": {
            "global_median_weight_kg": global_w,
            "global_median_volume_m3": global_v,
            "missing_weight_orders": int(orders["重量"].isna().sum()),
            "missing_volume_orders": int(orders["体积"].isna().sum()),
            "imputed_weight_kg": round(imputed_w, 8),
            "imputed_volume_m3": round(imputed_v, 8),
            "total_weight_kg": round(total_w, 8),
            "total_volume_m3": round(total_v, 8),
            "imputed_weight_share": imputed_w / total_w if total_w else 0.0,
            "imputed_volume_share": imputed_v / total_v if total_v else 0.0,
        },
        "zone_customers": sorted(i for i, c in customers.items() if c["zone"]),
        "customers_with_orders": sorted(int(i) for i, c in customers.items() if c["has_order"]),
    }

    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2, allow_nan=False)
    print(json.dumps({
        "total_weight_kg": result["imputation"]["total_weight_kg"],
        "total_volume_m3": result["imputation"]["total_volume_m3"],
        "zone_customers": len(result["zone_customers"]),
        "customers_with_orders": len(result["customers_with_orders"]),
        "distance_shape": [len(matrix), len(matrix[0])],
    }, ensure_ascii=False))


if __name__ == "__main__":
    build(sys.argv[1], sys.argv[2])
