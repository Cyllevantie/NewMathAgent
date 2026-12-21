# -*- coding: utf-8 -*-
"""路径规划图：一条带方向的路径、站点标记与目标边界。"""
from __future__ import annotations

import os
import sys

import matplotlib as mpl

mpl.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import patches

from core.figures.plot_utils import get_palette

PALETTE = get_palette("auto")

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "Noto Sans CJK SC",
    "PingFang SC",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["font.size"] = 9.5
plt.rcParams["axes.labelsize"] = 10.0
plt.rcParams["xtick.labelsize"] = 9.0
plt.rcParams["ytick.labelsize"] = 9.0
plt.rcParams["legend.fontsize"] = 9.0

INK = "#1F2937"
MUTED = "#64748B"
GRID = "#E2E8F0"
SPINE = "#334155"


def _color(key: str, fallback: str) -> str:
    """Resolve a semantic colour key against the shared palette."""
    table = {
        "ink": INK,
        "muted": MUTED,
        "slate": "#475569",
        "blue": PALETTE[0],
        "red": PALETTE[3 % len(PALETTE)],
        "green": PALETTE[1 % len(PALETTE)],
        "orange": PALETTE[2 % len(PALETTE)],
    }
    if key in table:
        return table[key]
    return fallback


def demo_data() -> dict:
    route_x = [-7.6, -3.2, 1.4, 5.8, 3.0, -1.6, -5.2, -7.6]
    route_y = [1.2, 6.2, 5.4, 2.0, -2.8, -5.6, -3.0, 1.2]
    return {
        "xlim": [-11.0, 11.0],
        "ylim": [-10.0, 10.0],
        "xlabel": "x / km",
        "ylabel": "y / km",
        "regions": [
            {
                "kind": "circle",
                "center": [0.0, 0.0],
                "r": 9.2,
                "face": "none",
                "edge": "slate",
                "lw": 1.1,
                "ls": "--",
                "label": "目标边界",
            },
        ],
        "lines": [
            {
                "x": route_x,
                "y": route_y,
                "color": "blue",
                "lw": 1.8,
                "marker": "o",
                "ms": 3.6,
                "label": "实际路径",
                "arrow": True,
            },
        ],
        "points": [
            {
                "x": route_x[0],
                "y": route_y[0],
                "marker": "*",
                "color": "blue",
                "size": 120,
                "text": "起点",
                "dx": 0.3,
                "dy": 0.5,
                "text_color": "blue",
            },
            {
                "x": route_x[-2],
                "y": route_y[-2],
                "marker": "D",
                "color": "ink",
                "size": 34,
                "text": "终点",
                "dx": 0.3,
                "dy": -0.5,
            },
            {
                "x": 4.2,
                "y": -0.8,
                "marker": "x",
                "color": "red",
                "size": 42,
                "text": "失败点",
                "dx": 0.3,
                "dy": 0.3,
                "text_color": "red",
            },
        ],
        "texts": [
            {
                "x": -10.4,
                "y": 9.4,
                "text": "节点按访问顺序连接，箭头只标主方向",
                "ha": "left",
                "va": "bottom",
                "fontsize": 8.5,
                "color": "muted",
            },
        ],
    }


def draw_route(ax, spec: dict) -> None:
    # ---- regions -----------------------------------------------------------
    for region in spec.get("regions", []):
        kind = str(region.get("kind", "polygon")).lower()
        edge = _color(region.get("edge", "slate"), PALETTE[0])
        face_raw = str(region.get("face", "none")).strip().lower()
        face_is_none = face_raw in {"", "none"}
        face = "none" if face_is_none else _color(face_raw, PALETTE[0])
        lw = float(region.get("lw", 1.0))
        ls = region.get("ls", "-")
        label = region.get("label")

        patch = None
        if kind == "circle":
            center = region.get("center", (0.0, 0.0))
            patch = patches.Circle(
                (float(center[0]), float(center[1])),
                float(region["r"]),
                facecolor=face,
                edgecolor=edge,
                lw=lw,
                ls=ls,
                zorder=1,
            )
        if patch is None:
            continue
        ax.add_patch(patch)
        if label and face_is_none:
            ax.plot([], [], color=edge, ls=ls, lw=lw, label=str(label))
        if label:
            pos = region.get("label_pos") or region.get("center") or (0.0, 0.0)
            ax.text(
                float(pos[0]),
                float(pos[1]),
                str(label),
                ha=region.get("label_ha", "center"),
                va=region.get("label_va", "center"),
                fontsize=float(region.get("label_size", 9.0)),
                color=region.get("label_color", INK),
                zorder=6,
                bbox={
                    "facecolor": "white",
                    "edgecolor": "none",
                    "alpha": 0.55,
                    "pad": 0.8,
                },
            )

    # ---- lines -------------------------------------------------------------
    for line in spec.get("lines", []):
        xs = np.asarray(line.get("x", []), float)
        ys = np.asarray(line.get("y", []), float)
        if xs.size < 2 or xs.size != ys.size:
            continue
        color = _color(line.get("color", "blue"), PALETTE[0])
        lw = float(line.get("lw", 1.3))
        ls = line.get("ls", "-")
        label = line.get("label")
        ax.plot(
            xs,
            ys,
            color=color,
            lw=lw,
            ls=ls,
            alpha=float(line.get("alpha", 1.0)),
            marker=line.get("marker"),
            ms=float(line.get("ms", 4.0)),
            label=str(label) if label else None,
            zorder=3,
        )
        if line.get("arrow"):
            ax.annotate(
                "",
                xy=(xs[-1], ys[-1]),
                xytext=(xs[-2], ys[-2]),
                arrowprops={
                    "arrowstyle": "-|>",
                    "color": color,
                    "lw": lw,
                    "mutation_scale": 9,
                },
                zorder=4,
            )

    # ---- points ------------------------------------------------------------
    for point in spec.get("points", []):
        x = float(point["x"])
        y = float(point["y"])
        color = _color(point.get("color", "ink"), INK)
        size = float(point.get("size", 22.0))
        marker = point.get("marker", "o")
        unfilled = marker in {"x", "+", "1", "2", "3", "4"}
        scatter_kw = {
            "s": size,
            "marker": marker,
            "color": color,
            "zorder": 6,
        }
        if not unfilled:
            scatter_kw.update(edgecolor="white", linewidth=0.6)
        ax.scatter([x], [y], **scatter_kw)
        if point.get("text"):
            ax.text(
                x + float(point.get("dx", 0.0)),
                y + float(point.get("dy", 0.0)),
                str(point["text"]),
                ha=point.get("ha", "left"),
                va=point.get("va", "center"),
                fontsize=float(point.get("fontsize", 9.0)),
                color=_color(point.get("text_color", point.get("color", "ink")), INK),
                zorder=7,
            )

    # ---- texts -------------------------------------------------------------
    for text in spec.get("texts", []):
        ax.text(
            float(text["x"]),
            float(text["y"]),
            str(text.get("text", "")),
            ha=text.get("ha", "center"),
            va=text.get("va", "center"),
            fontsize=float(text.get("fontsize", 9.0)),
            color=_color(text.get("color", "ink"), INK),
            rotation=float(text.get("rotation", 0.0)),
            zorder=7,
        )

    # ---- frame -------------------------------------------------------------
    if spec.get("xlim") is not None:
        ax.set_xlim(*[float(v) for v in spec["xlim"]])
    if spec.get("ylim") is not None:
        ax.set_ylim(*[float(v) for v in spec["ylim"]])
    ax.set_aspect("equal", adjustable="box")

    ax.grid(True, which="major", color=GRID, linewidth=0.6, zorder=0)
    ax.set_axisbelow(True)

    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(SPINE)
        ax.spines[side].set_linewidth(0.8)

    if spec.get("xlabel"):
        ax.set_xlabel(str(spec["xlabel"]), color=INK)
    if spec.get("ylabel"):
        ax.set_ylabel(str(spec["ylabel"]), color=INK)

    handles, labels = ax.get_legend_handles_labels()
    if handles:
        ax.legend(
            handles,
            labels,
            loc="lower right",
            frameon=False,
            handlelength=1.8,
            columnspacing=1.2,
        )

    ax.margins(0.03)


def main() -> None:
    cid = "route_map"
    out_path = (
        os.environ.get("NMA_FIG_OUT_PNG")
        or os.environ.get("NMA_FIG_OUT_PDF")
        or (sys.argv[1] if len(sys.argv) > 1 else f"{cid}.png")
    )

    fig = plt.figure(figsize=(5.4, 4.8), facecolor="#FFFFFF")
    ax = fig.add_axes([0.10, 0.12, 0.84, 0.80])
    ax.set_facecolor("#FFFFFF")

    draw_route(ax, demo_data())

    fig.savefig(out_path, dpi=200, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
