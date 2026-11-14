# -*- coding: utf-8 -*-
"""Render a few reference-image mappings through the atlas templates.

This is an execution check for ``编号对照`` A-level rows: each case names the
target template and supplies data with the same visual structure as the
reference image.  It does not invent production data.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ATLAS = HERE.parent / "atlas"
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def _catalog() -> dict[str, str]:
    data = json.loads((ATLAS / "catalog.json").read_text(encoding="utf-8-sig"))
    return {str(item["index"]): str(item["folder"])
            for item in data.get("components") or []}


def _load(index: str):
    folder = _catalog()[index]
    path = ATLAS / folder / "figure.py"
    spec = importlib.util.spec_from_file_location(f"mapping_{index}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if hasattr(module, "configure"):
        module.configure()
    return module


def _figsize(module, fallback):
    style = getattr(module, "STYLE", {}) or {}
    return tuple(style.get("figsize") or fallback)


def _render(index: str, mode: str, data: dict, out: Path) -> Path:
    module = _load(index)
    if mode == "figure":
        fig = plt.figure(figsize=_figsize(module, (7.2, 4.8)),
                         facecolor="white")
        module.draw(fig, data)
    else:
        fig = plt.figure(figsize=_figsize(module, (7.2, 4.4)),
                         facecolor="white")
        style = getattr(module, "STYLE", {}) or {}
        rect = style.get("axes_rect") or [0.12, 0.16, 0.82, 0.76]
        ax = fig.add_axes(rect)
        if mode == "args":
            module.draw(ax, **data)
        else:
            module.draw(ax, data)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=200, facecolor="white", bbox_inches="tight")
    plt.close(fig)
    return out


def _case_11():
    rng = np.random.default_rng(11)
    categories = ["A", "B", "C", "D", "E"]
    observations = []
    for _ in range(len(categories)):
        base = rng.normal(0.0, 1.0)
        observations.append((base + rng.normal(0.0, 0.25, 30)).tolist())
    return "panel", {
        "categories": categories,
        "observations": observations,
        "trajectories": True,
        "trajectory_color": "#94A3B8",
        "trajectory_alpha": 0.38,
        "trajectory_marker": "o",
        "trajectory_ms": 2.2,
        "show_points": False,
        "mean_color": "#1F2937",
        "mean_label": "30 场景均值",
        "error": "se",
        "ylabel": "相对变化 / %",
    }


def _case_19():
    rng = np.random.default_rng(19)
    x = rng.normal(0.0, 1.0, 180)
    y = 0.9 * x + rng.normal(0.0, 0.32, 180)
    groups = ["positive" if value >= 0 else "negative" for value in y]
    return "panel", {
        "x": x.tolist(), "y": y.tolist(), "groups": groups,
        "group_labels": {"positive": "positive", "negative": "negative"},
        "markers": {"positive": "^", "negative": "o"},
        "identity": True,
        "identity_color": "#94A3B8",
        "centroids": False,
        "legend_loc": "upper left",
        "xlabel": "x", "ylabel": "y",
    }


def _case_53():
    x = [0, 1, 2, 3, 4, 5]
    means = [271.1, 255.0, 238.0, 220.0, 200.0, 183.4]
    observations = [[mean - 12, mean, mean + 12] for mean in means]
    return "panel", {
        "categories": [str(value) for value in x],
        "observations": observations,
        "range_band": True,
        "band_color": "#60A5FA",
        "range_label": "最小–最大范围",
        "value_labels": True,
        "value_fmt": "{:.1f}",
        "value_offset": 14,
        "mean_label": "均值",
        "show_points": False,
        "legend": False,
        "ylabel": "指标",
    }


def _case_73():
    rng = np.random.default_rng(73)
    x = rng.normal(0.0, 1.0, 260)
    y = 0.9 * x + rng.normal(0.0, 0.45, 260)
    return "args", {
        "x": x.tolist(), "y": y.tolist(),
        "stats_text": ["p_t - phat_t = 9.71e-5 (N_t - Nbar_t)",
                       "ρ = 0.917", "R² = 0.84"],
        "stats_pos": (0.04, 0.96),
        "identity": False,
        "xlabel": "预测值", "ylabel": "真实值",
    }


def _case_75():
    return "panel", {
        "categories": ["低价", "中价", "高价"],
        "series": {"节省额": [2.94, 2.14, 1.26]},
        "bar_colors": ["#94A3B8", "#60A5FA", "#1D4ED8"],
        "value_labels": True,
        "value_texts": ["2.94 万\n(30%)", "2.14 万\n(22%)", "1.26 万\n(13%)"],
        "gradient": False,
        "legend": False,
        "ylabel": "节省额 / 万元",
    }


def _case_79():
    hours = list(range(24))
    soc = [max(20, min(90, 30 + 55 * abs(np.sin(i / 24.0 * np.pi))))
           for i in hours]
    charge = [max(0.0, 2600 * np.sin(i / 24.0 * np.pi)) for i in hours]
    discharge = [-max(0.0, 1900 * np.cos(i / 24.0 * np.pi)) for i in hours]
    return "args", {
        "x": hours,
        "bars": {"充电": charge, "放电": discharge},
        "lines": {"SOC": soc},
        "bar_axis": "right",
        "allow_negative": True,
        "line_step": True,
        "hlines": [{"y": 90, "label": "SOC 上限"},
                   {"y": 20, "label": "SOC 下限"}],
        "bar_colors": ["#16A34A", "#DC2626"],
        "line_colors": ["#D97706"],
        "ylabel_left": "SOC / %",
        "ylabel_right": "功率 / kW",
        "xlabel": "时刻 / h",
    }


def _case_97():
    return "panel", {
        "series": [{"label": "上界", "x": [0, 1, 2],
                    "y": [163, 149, 146]}],
        "categories": ["模类", "连续段", "联合"],
        "reference": {"y": 146, "label": "下界 146", "color": "#15803D"},
        "annotations": [{"x": 0, "y": 170, "text": "163"},
                        {"x": 1, "y": 156, "text": "149"},
                        {"x": 2, "y": 153, "text": "146"}],
        "xlabel": "", "ylabel": "上界",
        "legend": False,
    }


CASES = {
    11: ("D137", _case_11),
    19: ("D122", _case_19),
    53: ("D137", _case_53),
    73: ("D65", _case_73),
    75: ("D16", _case_75),
    79: ("D78", _case_79),
    97: ("D95", _case_97),
}


def render(number: int, out_dir: Path) -> Path:
    target, factory = CASES[number]
    mode, data = factory()
    return _render(target, mode, data, out_dir / f"{number:03d}_{target}.png")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--numbers", default="11,19,53,73,75,79,97")
    parser.add_argument("--out", default="C:/tmp/mapping_check")
    args = parser.parse_args(argv)
    numbers = [int(value) for value in args.numbers.split(",") if value.strip()]
    out_dir = Path(args.out)
    for number in numbers:
        path = render(number, out_dir)
        print(f"{number:>3} -> {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
