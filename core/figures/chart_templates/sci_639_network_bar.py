# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, Patch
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
    """Return palette colors while preserving exact reference colors by default."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    default_ctrl = "#808080"
    default_trt = "#00AEEF"
    default_arrow_ctrl = "#86888A"
    default_arrow_trt = "#19B3EF"

    default_node_colors = {
        "核簇1": "#000080",
        "核簇2": "#6B8E23",
        "浅簇1": "#6495ED",
        "外簇1": "#FFA500",
        "支簇1": "#F22424",
        "调簇3": "#527F7B",
        "调簇2": "#B84040",
        "调簇1": "#DA52C6",
        "环簇1": "#F8E1AC",
        "备簇1": "#F4906E",
        "层簇1": "#F4B6C6",
        "巡簇1": "#80324E",
        "基簇4": "#7D748B",
        "基簇3": "#6850C8",
        "基簇2": "#008B45",
        "基簇1": "#A8D2E3",
    }

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = ["#3B4CC0", "#B40426", "#2A9D8F", "#E9C46A", "#F4A261", "#E76F51"]
        keys = list(default_node_colors.keys())
        node_colors = {k: pal[(i + 2) % len(pal)] for i, k in enumerate(keys)}
        return pal[0], pal[1], pal[0], pal[1], node_colors

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        keys = list(default_node_colors.keys())
        vals = np.linspace(0.08, 0.92, len(keys))
        node_colors = {k: matplotlib.colors.to_hex(cmap(v)) for k, v in zip(keys, vals)}
        c0 = matplotlib.colors.to_hex(cmap(0.20))
        c1 = matplotlib.colors.to_hex(cmap(0.80))
        return c0, c1, c0, c1, node_colors

    return default_ctrl, default_trt, default_arrow_ctrl, default_arrow_trt, default_node_colors


def _draw_bar_panel(ax, val_ctrl, val_trt, ylim_top, c_ctrl, c_trt):
    x = np.array([0.0, 1.0])
    vals = [val_ctrl, val_trt]
    colors = [c_ctrl, c_trt]
    labels = ["对照", "干预"]

    bars = ax.bar(x, vals, width=0.62, color=colors, edgecolor="none", zorder=3)
    for bar, v in zip(bars, vals):
        ax.text(
            bar.get_x() + bar.get_width() * 0.5,
            v + ylim_top * 0.016,
            f"{v:.2f}",
            ha="center",
            va="bottom",
            fontsize=16.5,
            color="#111111",
        )

    ax.set_xlim(-0.56, 1.56)
    ax.set_ylim(0.0, ylim_top)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=15.5, color="#111111")
    ax.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
    ax.set_yticklabels(["0.0", "0.5", "1.0", "1.5", "2.0"], fontsize=12.5, color="#111111")
    ax.set_ylabel("交互强度", fontsize=15.5, color="#111111", labelpad=6)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(2.3)
    ax.spines["bottom"].set_linewidth(2.3)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    ax.tick_params(axis="x", length=0, pad=8)
    ax.tick_params(axis="y", direction="out", length=4.5, width=1.6, color="#111111", pad=5)


def _label_alignment(angle_deg):
    rad = np.deg2rad(angle_deg)
    cx = np.cos(rad)
    sy = np.sin(rad)

    if cx > 0.28:
        ha = "left"
    elif cx < -0.28:
        ha = "right"
    else:
        ha = "center"

    if sy > 0.55:
        va = "bottom"
    elif sy < -0.55:
        va = "top"
    else:
        va = "center"
    return ha, va


def _draw_network_panel(
    ax,
    nodes,
    edges,
    node_colors,
    c_ctrl,
    c_trt,
    c_arrow_ctrl,
    c_arrow_trt,
    dot_size=240,
    radius=0.78,
    xlim=(-1.42, 1.42),
    ylim=(-1.16, 1.24),
    label_fontsize=11.5,
    legend_y=0.52,
    legend_x=1.00,
    shrink=11.5,
):
    ax.set_aspect("equal", adjustable="box")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.axis("off")

    ax.set_title("差异交互强度", fontsize=16.5, color="#111111", pad=6)

    pos = {}
    for name, deg, r_off, dx, dy in nodes:
        rad = np.deg2rad(deg)
        pos[name] = (radius * np.cos(rad), radius * np.sin(rad), deg, r_off, dx, dy)

    # Draw directed curved arrows (behind node circles)
    for src, dst, kind, tail_w, head_w, head_l, curve, alpha in edges:
        x0, y0 = pos[src][0], pos[src][1]
        x1, y1 = pos[dst][0], pos[dst][1]
        color = c_arrow_trt if kind == "trt" else c_arrow_ctrl
        arrow = FancyArrowPatch(
            (x0, y0),
            (x1, y1),
            connectionstyle=f"arc3,rad={curve}",
            arrowstyle=f"simple,tail_width={tail_w},head_width={head_w},head_length={head_l}",
            shrinkA=shrink,
            shrinkB=shrink,
            facecolor=color,
            edgecolor=color,
            linewidth=0.35,
            alpha=alpha,
            zorder=3,
        )
        ax.add_patch(arrow)

    # Draw nodes
    xs = [pos[name][0] for name, *_ in nodes]
    ys = [pos[name][1] for name, *_ in nodes]
    cs = [node_colors[name] for name, *_ in nodes]
    ax.scatter(xs, ys, s=dot_size, c=cs, edgecolors="none", zorder=5)

    # Draw labels cleanly around circle
    for name, deg, r_off, dx, dy in nodes:
        rad = np.deg2rad(deg)
        lx = (radius + r_off) * np.cos(rad) + dx
        ly = (radius + r_off) * np.sin(rad) + dy
        ha, va = _label_alignment(deg)
        ax.text(
            lx,
            ly,
            name,
            fontsize=label_fontsize,
            color="#111111",
            ha=ha,
            va=va,
            zorder=6,
        )

    # Compact legend matching reference right margin
    handles = [
        Patch(facecolor=c_ctrl, edgecolor="none", label="对照"),
        Patch(facecolor=c_trt, edgecolor="none", label="干预"),
    ]
    ax.legend(
        handles=handles,
        loc="center left",
        bbox_to_anchor=(legend_x, legend_y),
        frameon=False,
        fontsize=14.5,
        handlelength=1.15,
        handleheight=1.15,
        handletextpad=0.35,
        labelspacing=0.38,
        borderaxespad=0.0,
    )


def build_figure(out_png: Path):
    c_ctrl, c_trt, c_arrow_ctrl, c_arrow_trt, node_colors = _resolve_colors()

    fig = plt.figure(figsize=(8.0, 7.976), facecolor="#FFFFFF")

    # Invisible full-canvas anchor to lock aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xlim(0.0, 1.0)
    ax_anchor.set_ylim(0.0, 1.0)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".", markersize=0.6, color="#FEFEFE")

    # Panel labels
    fig.text(0.026, 0.960, "I", fontsize=24, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.026, 0.470, "K", fontsize=24, fontweight="bold", ha="left", va="top", color="#111111")

    # Row 1: Panel I
    ax_bar1 = fig.add_axes([0.125, 0.556, 0.275, 0.376])
    _draw_bar_panel(ax_bar1, 1.49, 1.95, 2.16, c_ctrl, c_trt)

    nodes_i = [
        ("核簇1", 86.0, 0.15, 0.00, 0.02),
        ("核簇2", 45.0, 0.15, 0.01, 0.01),
        ("浅簇1", 10.0, 0.15, 0.02, 0.00),
        ("调簇3", -26.0, 0.15, 0.02, -0.01),
        ("调簇2", -72.0, 0.16, 0.02, -0.02),
        ("调簇1", -112.0, 0.16, -0.02, -0.02),
        ("基簇4", -148.0, 0.15, -0.02, -0.01),
        ("基簇3", 178.0, 0.15, -0.02, 0.00),
        ("基簇2", 143.0, 0.15, -0.01, 0.00),
        ("基簇1", 114.0, 0.15, -0.02, 0.02),
    ]
    # (src, dst, kind, tail_w, head_w, head_l, curve, alpha)
    edges_i = [
        ("调簇1", "核簇1", "trt", 7.8, 21.0, 20.0, -0.17, 0.58),
        ("调簇1", "核簇2", "trt", 6.8, 19.0, 18.5, -0.16, 0.56),
        ("调簇2", "核簇1", "trt", 6.4, 18.5, 18.0, -0.12, 0.58),
        ("调簇2", "核簇2", "trt", 5.2, 16.0, 16.0, -0.07, 0.54),
        ("核簇1", "核簇2", "trt", 5.6, 17.0, 16.5, 0.11, 0.58),
    ]
    ax_net1 = fig.add_axes([0.405, 0.540, 0.455, 0.396])
    _draw_network_panel(
        ax_net1,
        nodes_i,
        edges_i,
        node_colors,
        c_ctrl,
        c_trt,
        c_arrow_ctrl,
        c_arrow_trt,
        dot_size=345,
        radius=0.79,
        xlim=(-1.36, 1.36),
        ylim=(-1.12, 1.18),
        label_fontsize=13.0,
        legend_y=0.52,
        legend_x=0.96,
        shrink=13.5,
    )

    # Row 2: Panel K
    ax_bar2 = fig.add_axes([0.125, 0.068, 0.275, 0.378])
    _draw_bar_panel(ax_bar2, 1.73, 2.19, 2.38, c_ctrl, c_trt)

    step = 360.0 / 16.0
    base_deg = 97.0
    k_names = [
        "核簇1", "核簇2", "浅簇1", "外簇1",
        "支簇1", "调簇3", "调簇2", "调簇1",
        "环簇1", "备簇1", "层簇1", "巡簇1",
        "基簇4", "基簇3", "基簇2", "基簇1",
    ]
    k_offsets = {
        "核簇1": (0.15, 0.00, 0.03),
        "核簇2": (0.15, 0.02, 0.03),
        "浅簇1": (0.15, 0.02, 0.01),
        "外簇1": (0.15, 0.02, 0.00),
        "支簇1": (0.15, 0.02, 0.00),
        "调簇3": (0.15, 0.02, -0.01),
        "调簇2": (0.16, 0.02, -0.02),
        "调簇1": (0.16, 0.03, -0.02),
        "环簇1": (0.17, 0.00, -0.04),
        "备簇1": (0.16, -0.03, -0.02),
        "层簇1": (0.16, -0.02, -0.01),
        "巡簇1": (0.15, -0.02, 0.00),
        "基簇4": (0.15, -0.02, 0.00),
        "基簇3": (0.15, -0.02, 0.00),
        "基簇2": (0.15, -0.01, 0.02),
        "基簇1": (0.16, -0.02, 0.03),
    }
    nodes_k = []
    for i, nm in enumerate(k_names):
        deg = base_deg - i * step
        r_off, dx, dy = k_offsets[nm]
        nodes_k.append((nm, deg, r_off, dx, dy))

    edges_k = [
        # Blue (intervention-enhanced) interactions
        ("备簇1", "核簇1", "trt", 7.2, 19.5, 18.5, -0.17, 0.56),
        ("核簇1", "备簇1", "trt", 5.2, 16.0, 15.5, 0.19, 0.50),
        ("调簇1", "核簇1", "trt", 7.6, 20.5, 19.5, -0.11, 0.58),
        ("核簇1", "调簇1", "trt", 5.8, 17.5, 17.0, 0.14, 0.54),
        ("调簇2", "核簇1", "trt", 6.8, 19.0, 18.2, -0.15, 0.56),
        ("核簇1", "调簇2", "trt", 5.4, 16.5, 16.0, 0.17, 0.52),
        ("核簇1", "核簇2", "trt", 3.8, 12.5, 12.5, 0.15, 0.54),
        ("调簇2", "调簇1", "trt", 3.8, 12.0, 12.0, 0.18, 0.50),
        ("调簇1", "调簇2", "trt", 3.2, 11.0, 11.0, 0.18, 0.48),
        # Grey (control-higher) interactions
        ("调簇1", "浅簇1", "ctrl", 4.4, 14.2, 14.2, 0.11, 0.72),
        ("调簇2", "浅簇1", "ctrl", 4.0, 13.5, 13.5, 0.10, 0.70),
        ("浅簇1", "调簇2", "ctrl", 3.2, 11.2, 11.5, -0.05, 0.64),
        ("调簇2", "基簇3", "ctrl", 4.4, 14.2, 14.2, 0.08, 0.72),
        ("基簇1", "基簇2", "ctrl", 4.2, 13.2, 13.0, 0.22, 0.72),
        ("基簇2", "基簇1", "ctrl", 3.0, 10.5, 10.5, 0.22, 0.64),
    ]
    ax_net2 = fig.add_axes([0.405, 0.050, 0.455, 0.406])
    _draw_network_panel(
        ax_net2,
        nodes_k,
        edges_k,
        node_colors,
        c_ctrl,
        c_trt,
        c_arrow_ctrl,
        c_arrow_trt,
        dot_size=305,
        radius=0.79,
        xlim=(-1.42, 1.42),
        ylim=(-1.16, 1.22),
        label_fontsize=11.6,
        legend_y=0.50,
        legend_x=0.96,
        shrink=12.5,
    )

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_png)


if __name__ == "__main__":
    main()
