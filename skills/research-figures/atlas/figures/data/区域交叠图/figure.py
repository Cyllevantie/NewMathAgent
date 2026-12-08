# -*- coding: utf-8 -*-
"""区域交叠图：多个圆形/多边形区域半透明叠加，强调公共区域。"""
from __future__ import annotations

import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[3]
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from atlas_runtime import studio

DIRECTOR = SKILL.parent / "director"
if str(DIRECTOR) not in sys.path:
    sys.path.insert(0, str(DIRECTOR))
from geom_design import style_spec  # noqa: E402
from geometry_kernel import verified_convex_overlap  # noqa: E402

ctx = studio.context(SKILL)

INDEX = "D115"
NAME = "区域交叠图"
STYLE = {"figsize": (5.6, 4.6), "axes_rect": [0.10, 0.12, 0.84, 0.80]}


def configure() -> None:
    typo = studio._typo(ctx)
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": [typo["font"]] + list(typo.get("fallback") or []),
        "font.size": typo["body_pt"],
        "axes.labelsize": typo["axis_pt"],
        "xtick.labelsize": typo["tick_pt"],
        "ytick.labelsize": typo["tick_pt"],
        "legend.fontsize": typo["legend_pt"],
        "axes.unicode_minus": False,
        "svg.fonttype": "none",
        "pdf.fonttype": 42,
    })


def _layer_bound_regions(options: dict) -> bool:
    regions = options.get("regions") or []
    overlap = options.pop("overlap", None)
    if len(regions) != 2 or any(not isinstance(row, dict) or set(row) != {"xy"}
                               for row in regions):
        return False

    options["regions"] = [
        {**regions[0], "kind": "polygon", "face": "blue", "_role": "base",
         "label": ctx.L("region_a", "区域 A")},
        {**regions[1], "kind": "polygon", "face": "teal", "_role": "secondary",
         "label": ctx.L("region_b", "区域 B")},
    ]
    if not isinstance(overlap, dict):
        return False
    coord = str(overlap.get("coordinate_unit") or "").strip()
    if not coord:
        return False
    polygon = verified_convex_overlap(regions[0]["xy"], regions[1]["xy"], overlap.get("area"))
    if not polygon:
        return False
    area = float(np.asarray(overlap["area"]).item())
    options["regions"].append({
        "kind": "polygon", "xy": polygon, "face": "orange", "_role": "result",
        "label": f"{ctx.L('common_region', '公共区域')}\n{area:g} {coord}²", "zorder": 3,
    })
    options.setdefault("xlabel", f"x / {coord}")
    options.setdefault("ylabel", f"y / {coord}")
    return True


def draw(ax, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    verified = _layer_bound_regions(options)
    default_design = {"alpha": {"base": 0.16}}
    if verified:
        default_design.update({"axes": True, "grid": "xy", "legend": False})
    design_scene = options.pop("design_scene", {"label_layout": "auto", "design": default_design})
    studio.geom_panel(ax, style_spec(options, scene=design_scene), ctx)
    return ax


PANEL = {"axes": "ax", "projection": None, "role": "hero"}


def demo_data() -> dict:
    return {
        "xlim": [-4.6, 6.0],
        "ylim": [-4.0, 5.0],
        "xlabel": "x / m",
        "ylabel": "y / m",
        "grid": "xy",
        "regions": [
            {"id": "A", "kind": "circle", "center": [-1.2, 0.0], "r": 3.0,
             "face": "blue", "alpha": 0.22, "label": ctx.L("region_a", "区域 A"),
             "label_pos": [-3.1, 2.3]},
            {"id": "B", "kind": "circle", "center": [1.6, 0.0], "r": 3.0,
             "face": "teal", "alpha": 0.22, "label": ctx.L("region_b", "区域 B"),
             "label_pos": [3.4, 2.3]},
            {"id": "C", "kind": "circle", "center": [0.2, 2.2], "r": 2.6,
             "face": "orange", "alpha": 0.20, "label": ctx.L("region_c", "区域 C"),
             "label_pos": [0.2, 4.5]},
            {"id": "K", "kind": "intersection", "of": ["A", "B", "C"],
             "face": "red", "edge": "red", "alpha": 0.42,
             "label": ctx.L("common_region", "公共区域"),
             "label_size": 8.0},
        ],
        "points": [
            {"x": -1.2, "y": 0.0, "marker": "o", "color": "blue",
             "text": "O1", "dx": -0.55, "dy": -0.3, "ha": "right"},
            {"x": 1.6, "y": 0.0, "marker": "o", "color": "teal",
             "text": "O2", "dx": 0.35, "dy": -0.3},
            {"x": 0.2, "y": 2.2, "marker": "o", "color": "orange",
             "text": "O3", "dx": 0.35, "dy": 0.3},
        ],
        "texts": [
            {"x": 4.6, "y": 4.3, "text": "t ≤ R0\nρ ≤ 2R0\nc+ 与 c- 对称",
             "ha": "left", "va": "top", "bbox": True, "fontsize": 8.0},
        ],
    }


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    ax = fig.add_axes(STYLE["axes_rect"])
    draw(ax, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=300,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
