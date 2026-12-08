# -*- coding: utf-8 -*-
"""图论计数图：几个小图并排，实心点表示覆盖选择，下方写分组计数与求和。"""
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

ctx = studio.context(SKILL)

INDEX = "D145"
NAME = "图论计数图"
STYLE = {"figsize": (7.2, 3.6), "left": 0.03, "right": 0.03,
         "top": 0.94, "bottom": 0.30, "gap": 0.05, "summary_y": 0.05}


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


def _keys(nodes):
    keys = []
    for index, node in enumerate(nodes):
        keys.append(node.get("id", index))
    return keys


def _endpoints(edge, pos):
    if isinstance(edge, dict):
        a = edge.get("from", edge.get("a"))
        b = edge.get("to", edge.get("b"))
    else:
        a, b = edge[0], edge[1]
    if a not in pos or b not in pos:
        raise ValueError(f"边引用了不存在的节点：{a!r}-{b!r}")
    return pos[a], pos[b]


def _draw_graph(ax, group, options, accent, muted):
    nodes = group.get("nodes") or []
    if not nodes:
        raise ValueError("每个分组至少需要一个节点")
    keys = _keys(nodes)
    pos = {}
    for key, node in zip(keys, nodes):
        pos[key] = (float(node["x"]), float(node["y"]))
    edge_color = studio._geom_color(ctx, options.get("edge_color"), muted)
    for edge in group.get("edges") or []:
        (x0, y0), (x1, y1) = _endpoints(edge, pos)
        ax.plot([x0, x1], [y0, y1], color=edge_color,
                lw=float(options.get("edge_lw", 1.1)), zorder=1,
                solid_capstyle="round")
    xs = [point[0] for point in pos.values()]
    ys = [point[1] for point in pos.values()]
    span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
    pad = 0.16 * span
    ax.set_xlim(min(xs) - pad, max(xs) + pad)
    ax.set_ylim(min(ys) - pad, max(ys) + pad)
    ax.set_aspect("equal")
    ax.axis("off")
    node_color = studio._geom_color(ctx, options.get("node_color"), accent)
    size = float(options.get("node_size", 110))
    for key, node in zip(keys, nodes):
        x, y = pos[key]
        filled = bool(node.get("filled", node.get("state") == "filled"))
        ax.scatter([x], [y], s=size,
                   facecolor=node_color if filled else "white",
                   edgecolor=node_color, linewidth=1.1, zorder=3)
        if node.get("label"):
            ax.annotate(str(node["label"]), xy=(x, y), xytext=(0, -9),
                        textcoords="offset points", ha="center", va="top",
                        fontsize=mpl.rcParams["font.size"] * 0.78,
                        color=studio._semantic(ctx, "ink"), zorder=4)


def draw(fig, data, **kwargs):
    options = dict(data or {})
    options.update(kwargs)
    groups = options.get("groups") or []
    if not groups:
        raise ValueError("图论计数图需要 groups 列表")
    count = len(groups)
    width = (1 - STYLE["left"] - STYLE["right"]
             - STYLE["gap"] * (count - 1)) / count
    accent = studio._series(ctx)[0]
    muted = studio._semantic(ctx, "muted")
    for index, group in enumerate(groups):
        left = STYLE["left"] + index * (width + STYLE["gap"])
        ax = fig.add_axes([left, STYLE["bottom"], width,
                           STYLE["top"] - STYLE["bottom"]])
        _draw_graph(ax, group, options, accent, muted)
        if group.get("caption"):
            fig.text(left + width / 2.0, STYLE["bottom"] - 0.03,
                     str(group["caption"]), ha="center", va="top",
                     linespacing=1.35,
                     fontsize=float(options.get(
                         "caption_size", mpl.rcParams["font.size"] * 0.82)),
                     color=studio._semantic(ctx, "ink"))
    summary = options.get("summary")
    if summary:
        fig.text(0.5, STYLE["summary_y"], str(summary), ha="center",
                 va="bottom", fontsize=mpl.rcParams["font.size"] * 0.9,
                 color=studio._semantic(ctx, "ink"))
    return fig


def demo_data():
    triangle = {"nodes": [{"x": 0.0, "y": 0.0, "filled": True},
                          {"x": 1.0, "y": 0.0, "filled": True},
                          {"x": 0.5, "y": 0.866, "filled": False}],
                "edges": [[0, 1], [1, 2], [2, 0]],
                "caption": "三角形：至少处理 2 台\n15 组，共至少 30 台"}
    edge = {"nodes": [{"x": 0.0, "y": 0.0, "filled": True},
                      {"x": 1.0, "y": 0.0, "filled": False}],
            "edges": [[0, 1]],
            "caption": "一条边：至少处理 1 台\n41 组，共至少 41 台"}
    nodes = []
    for index, angle in enumerate((90, 162, 234, 306, 18)):
        radians = np.deg2rad(angle)
        nodes.append({"x": float(np.cos(radians)), "y": float(np.sin(radians)),
                      "filled": index < 3})
    five = {"nodes": nodes,
            "edges": [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0]],
            "caption": "五环：至少处理 3 台\n1 组，共至少 3 台"}
    return {
        "groups": [triangle, edge, five],
        "summary": "不同组没有共用装备，所以可以相加：30 + 41 + 3 = 74",
    }


def main() -> None:
    configure()
    fig = plt.figure(figsize=STYLE["figsize"], facecolor="white")
    draw(fig, demo_data())
    fig.savefig(Path(__file__).with_name("example.png"), dpi=300,
                facecolor="white", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
