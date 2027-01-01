# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    default_colors = ["#FBAB64", "#558BB4", "#EE4947"]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            return pal[:3]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [matplotlib.colors.to_hex(cmap(t)) for t in (0.18, 0.52, 0.85)]
    return default_colors


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # 11 vertices arranged clockwise starting from 12 o'clock (90 deg)
    labels = [
        "指标A",
        "节点$\\mathsf{A_1}$",
        "通道$\\mathsf{B_2}$",
        "端口$\\mathsf{C_3}$",
        "模块$\\mathsf{V_2}$\n(模态2)",
        "节点$\\mathsf{D_3}$",
        "单元$\\mathsf{E_1}$",
        "通道$\\mathsf{B_1}$",
        "信号$\\mathsf{F_0}$",
        "节点$\\mathsf{G_2}$",
        "模块$\\mathsf{V_2}$\n(模态1)",
    ]

    # Data values (0 - 100 scale) for the three schemes in clockwise order
    series = [
        ("方案-5",  [19.0, 29.0, 22.0, 25.0, 72.0, 54.0, 55.0, 72.0, 82.0, 34.0, 48.0], 4.8, 1.0, 3),
        ("方案-46", [5.0,  31.0, 24.0, 30.0, 63.0, 67.0, 47.0, 77.0, 54.0, 61.0, 48.0], 4.8, 1.0, 4),
        ("方案-64", [17.0, 37.0, 28.0, 48.0, 51.0, 54.0, 57.0, 71.0, 63.0, 69.0, 37.0], 3.7, 1.0, 5),
    ]

    colors = _resolve_colors()
    grid_color = "#CFCFD1"
    label_color = "#111111"

    n_vars = len(labels)
    angles = np.pi / 2.0 - np.linspace(0.0, 2.0 * np.pi, n_vars, endpoint=False)
    cos_a = np.cos(angles)
    sin_a = np.sin(angles)

    fig_w, fig_h = 4.78, 4.91
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, fig_w)
    ax.set_ylim(0.0, fig_h)
    ax.set_aspect("equal")
    ax.axis("off")

    # White background anchor to lock exact canvas aspect ratio under bbox_inches="tight"
    ax.add_patch(Rectangle((0.0, 0.0), fig_w, fig_h, facecolor="#FFFFFF", edgecolor="none", zorder=0))

    cx, cy = 2.19, 2.60
    radius = 1.36

    # Concentric 11-gon grid rings
    ring_levels = [20, 40, 60, 80, 100]
    for lv in ring_levels:
        r = radius * (lv / 100.0)
        xs = np.append(cx + r * cos_a, cx + r * cos_a[0])
        ys = np.append(cy + r * sin_a, cy + r * sin_a[0])
        ax.plot(xs, ys, color=grid_color, linewidth=0.75, solid_joinstyle="miter", zorder=1)

    # Radial spokes
    for i in range(n_vars):
        ax.plot(
            [cx, cx + radius * cos_a[i]],
            [cy, cy + radius * sin_a[i]],
            color=grid_color,
            linewidth=0.75,
            zorder=1,
        )

    # Plot the three series polygons
    handles = []
    for (name, vals, lw, alpha, zord), col in zip(series, colors):
        arr = np.asarray(vals, dtype=float) / 100.0 * radius
        xs = np.append(cx + arr * cos_a, cx + arr[0] * cos_a[0])
        ys = np.append(cy + arr * sin_a, cy + arr[0] * sin_a[0])
        (ln,) = ax.plot(
            xs,
            ys,
            color=col,
            linewidth=lw,
            alpha=alpha,
            solid_joinstyle="round",
            solid_capstyle="round",
            label=name,
            zorder=zord,
        )
        handles.append(ln)

    # Radial tick labels (0, 20, 40, 60, 80, 100) along top vertical spoke
    tick_specs = [
        (0,   -0.06,  0.00, "right",  "center"),
        (20,  -0.02,  0.00, "center", "center"),
        (40,  -0.02,  0.00, "center", "center"),
        (60,  -0.02,  0.00, "center", "center"),
        (80,  -0.02,  0.00, "center", "center"),
        (100, -0.02,  0.04, "center", "bottom"),
    ]
    for lv, dx, dy, ha, va in tick_specs:
        ty = cy + radius * (lv / 100.0) + dy
        ax.text(
            cx + dx,
            ty,
            str(lv),
            fontsize=11.0,
            color=label_color,
            ha=ha,
            va=va,
            zorder=6,
        )

    # Vertex labels positioned cleanly around the outer 11-gon
    label_offsets = [
        (1.00, 0.00,  0.29, "center", "bottom"),  # 0: 指标A (top)
        (1.06, 0.04,  0.02, "left",   "bottom"),  # 1: 节点A1
        (1.05, 0.04,  0.00, "left",   "center"),  # 2: 通道B2
        (1.05, 0.04, -0.02, "left",   "center"),  # 3: 端口C3
        (1.04, 0.02, -0.04, "left",   "top"),     # 4: 模块V2 (模态2)
        (1.05, 0.00, -0.04, "center", "top"),     # 5: 节点D3
        (1.05, 0.00, -0.04, "center", "top"),     # 6: 单元E1
        (1.05,-0.04, -0.04, "right",  "top"),     # 7: 通道B1
        (1.05,-0.05,  0.00, "right",  "center"),  # 8: 信号F0
        (1.05,-0.05,  0.00, "right",  "center"),  # 9: 节点G2
        (1.06,-0.01,  0.02, "right",  "bottom"),  # 10: 模块V2 (模态1)
    ]
    for i, (scale, dx, dy, ha, va) in enumerate(label_offsets):
        lx = cx + radius * scale * cos_a[i] + dx
        ly = cy + radius * scale * sin_a[i] + dy
        ax.text(
            lx,
            ly,
            labels[i],
            fontsize=11.0,
            color=label_color,
            ha=ha,
            va=va,
            linespacing=1.12,
            zorder=6,
        )

    # Panel label "i" at top-left
    ax.text(
        0.41,
        4.41,
        "i",
        fontsize=20.0,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="center",
        zorder=7,
    )

    # Bottom horizontal legend with rounded short bars
    leg_y = 0.52
    leg_items = [
        (0.84, colors[0], "方案-5",  4.8),
        (2.02, colors[1], "方案-46", 4.8),
        (3.26, colors[2], "方案-64", 3.8),
    ]
    bar_len = 0.14
    for x0, col, text, lw in leg_items:
        ax.plot(
            [x0, x0 + bar_len],
            [leg_y, leg_y],
            color=col,
            linewidth=lw,
            solid_capstyle="round",
            zorder=7,
        )
        ax.text(
            x0 + bar_len + 0.08,
            leg_y,
            text,
            fontsize=11.5,
            color="#111111",
            ha="left",
            va="center",
            zorder=7,
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
