# -*- coding: utf-8 -*-
"""1:1 replication of d08908 (Cell-style asymmetric volcano plot with key node annotations).
Chinese-localized and domain-desensitized standalone pure-code matplotlib script.
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei",
    "SimHei",
    "PingFang SC",
    "Noto Sans CJK SC",
    "WenQuanYi Micro Hei",
    "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def resolve_colors():
    """Return colors matching reference by default, or strong recolor when env vars are set."""
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(env_pal or env_custom or env_cmap)

    if not recolor:
        return {
            "recolor": False,
            "hi": "#237CB8",
            "hi_text": "#237CB8",
            "bg_edge": "#9C9EA2",
            "bg_core": "#A5A7AB",
            "line": "#1D1D1D",
            "text": "#181818",
            "spine": "#1D1D1D",
        }

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        hi = cmap(0.15)
        bg_edge = cmap(0.62)
        bg_core = cmap(0.75)
        line = cmap(0.32)
        return {
            "recolor": True,
            "hi": hi,
            "hi_text": hi,
            "bg_edge": bg_edge,
            "bg_core": bg_core,
            "line": line,
            "text": "#181818",
            "spine": "#1D1D1D",
        }

    pal = get_palette("auto")
    if len(pal) < 3:
        pal = list(pal) + ["#E64B35", "#4DBBD5", "#00A087"]
    return {
        "recolor": True,
        "hi": pal[0],
        "hi_text": pal[0],
        "bg_edge": pal[1],
        "bg_core": pal[2],
        "line": pal[0],
        "text": "#181818",
        "spine": "#1D1D1D",
    }


def generate_volcano_data(rng):
    """Synthesize asymmetric volcano cloud matching reference density and silhouette."""
    xs = []
    ys = []

    # 1. Very dense central mound near x in [-1.2, 0.7], y in [0.0, 1.8]
    n_core = 1950
    y_core = rng.gamma(shape=1.25, scale=0.42, size=n_core)
    y_core = np.clip(y_core, 0.0, 2.3)
    x_center = -0.02 - 0.30 * y_core
    x_spread = 0.25 + 0.16 * np.exp(-0.75 * y_core)
    x_core = rng.normal(x_center, x_spread)
    right_mask = x_core > 0.22
    x_core[right_mask] = 0.22 + (x_core[right_mask] - 0.22) * 1.15
    y_core[right_mask] = y_core[right_mask] * np.exp(-0.92 * (x_core[right_mask] - 0.22))
    xs.append(x_core)
    ys.append(y_core)

    # 2. Slender skewed left-leaning plume tapering gracefully up to y ~ 3.6
    n_plume = 580
    y_plume = rng.gamma(shape=2.1, scale=0.56, size=n_plume)
    y_plume = np.clip(y_plume, 0.2, 3.65)
    taper = np.maximum(0.14, 0.40 - 0.075 * y_plume)
    x_plume = rng.normal(-0.34 - 0.21 * y_plume, taper)
    x_plume = np.where((y_plume > 2.2) & (x_plume > -0.10), -0.10 - rng.uniform(0.05, 0.65, n_plume), x_plume)
    xs.append(x_plume)
    ys.append(y_plume)

    # 3. Sparse upper spire matching the exact slender Cell peak
    n_spire = 32
    y_spire = rng.uniform(2.55, 3.92, size=n_spire)
    x_spire = rng.normal(-0.95 - 0.14 * (y_spire - 2.55), 0.28, size=n_spire)
    edge_x = np.array([
        -1.54, -1.85, -2.08, -1.88, -1.72, -1.35, -1.18, -0.85,
        -0.50, -0.22, -0.16, -1.28, -1.62, -1.42, -0.98, -0.62,
    ])
    edge_y = np.array([
        4.35, 3.88, 3.35, 3.60, 3.05, 3.92, 3.74, 3.65,
        3.22, 3.45, 3.51, 4.02, 3.42, 3.18, 3.82, 3.35,
    ])
    xs.extend([x_spire, edge_x])
    ys.extend([y_spire, edge_y])

    # 4. Flat bottom tail extending rightward to x ~ 4.8 (characteristic clamped p-values)
    n_right = 240
    x_right = 0.25 + rng.gamma(shape=1.4, scale=0.82, size=n_right)
    x_right = np.clip(x_right, 0.2, 4.95)
    y_right = rng.exponential(scale=0.11, size=n_right) * np.exp(-0.35 * np.maximum(x_right - 0.8, 0.0))
    # Add a few slightly elevated right scatter points
    r_extra_x = np.array([1.25, 1.55, 1.85, 2.15, 2.38, 2.58, 2.95, 3.22, 3.50, 3.82, 4.25, 4.55, 5.10])
    r_extra_y = np.array([0.55, 0.42, 0.36, 0.28, 0.18, 0.56, 0.31, 0.22, 0.19, 0.24, 0.11, 0.03, 0.01])
    xs.extend([x_right, r_extra_x])
    ys.extend([y_right, r_extra_y])

    # 5. Sparse lower-left curved wing (respecting empty lower-left triangle)
    n_left = 155
    x_left = rng.uniform(-3.85, -1.25, size=n_left)
    floor_y = np.maximum(0.05, 0.26 * (-x_left - 0.65))
    y_left = floor_y + rng.gamma(shape=1.6, scale=0.45, size=n_left) * np.exp(-0.22 * np.maximum(-x_left - 1.5, 0.0))
    y_left = np.clip(y_left, floor_y, 2.85)
    l_extra_x = np.array([
        -5.12, -4.48, -3.94, -3.65, -3.46, -3.35, -3.44, -2.92, -2.84,
        -2.76, -2.71, -2.55, -2.42, -2.35, -2.18, -3.72, -3.28, -3.12,
    ])
    l_extra_y = np.array([
        2.12, 1.32, 0.87, 1.24, 1.76, 1.75, 2.22, 2.55, 2.48,
        2.06, 1.98, 1.72, 1.66, 1.88, 1.48, 1.76, 1.02, 0.82,
    ])
    xs.extend([x_left, l_extra_x])
    ys.extend([y_left, l_extra_y])

    # 6. Flat dense strip hugging y=0 between x=-1.4 and x=3.6
    n_floor = 260
    x_floor = np.concatenate([
        rng.normal(-0.1, 0.62, size=170),
        rng.uniform(0.3, 3.8, size=90),
    ])
    y_floor = np.abs(rng.normal(0.0, 0.015, size=n_floor))
    xs.extend([x_floor])
    ys.extend([y_floor])

    x_all = np.concatenate(xs)
    y_all = np.concatenate(ys)

    # Filter strictly within plot box and remove points inside the empty bottom-left wedge
    mask = (x_all >= -5.9) & (x_all <= 5.9) & (y_all >= 0.0) & (y_all <= 7.8)
    lower_bound = np.where(x_all < -1.5, 0.25 * (-x_all - 0.8), 0.0)
    mask &= y_all >= lower_bound
    return x_all[mask], y_all[mask]


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "d08908.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = resolve_colors()
    rng = np.random.default_rng(20260890)
    x_bg, y_bg = generate_volcano_data(rng)

    # Reference figure aspect ratio: 976 x 934 (AR = 1.045)
    fig = plt.figure(figsize=(5.78, 5.18), facecolor="#FFFFFF")
    ax = fig.add_axes([0.195, 0.175, 0.595, 0.655])
    ax.set_facecolor("#FFFFFF")

    # Background hollow open circles (uniform stroke so core density builds organically)
    ax.scatter(
        x_bg,
        y_bg,
        s=18,
        marker="o",
        facecolors="none",
        edgecolors=colors["bg_edge"],
        linewidths=0.88,
        alpha=0.80,
        zorder=2,
        rasterized=False,
    )

    # Threshold dotted lines
    y_thr = -np.log10(0.05)  # ~1.301
    x_thr = -1.5
    dot_style = (0, (0.9, 1.95))
    ax.plot(
        [x_thr, x_thr],
        [0.0, 8.05],
        color=colors["line"],
        linewidth=2.0,
        linestyle=dot_style,
        solid_capstyle="round",
        zorder=3,
    )
    ax.plot(
        [-6.0, 6.0],
        [y_thr, y_thr],
        color=colors["line"],
        linewidth=2.0,
        linestyle=dot_style,
        solid_capstyle="round",
        zorder=3,
    )

    # Highlighted significant nodes (exact reference coordinates)
    key_nodes = [
        ("节点A1", -3.62, 6.60, -1.75, 7.26, "center", "center"),
        ("指标B4", -3.36, 6.60, -3.02, 6.57, "left", "center"),
        ("模块C2", -3.12, 5.75, -2.68, 5.72, "left", "center"),
        ("通道S1", -1.79, 4.06, -2.28, 4.30, "right", "center"),
        ("信号D1", -1.67, 4.04, -0.92, 4.30, "left", "center"),
    ]
    hi_x = [n[1] for n in key_nodes]
    hi_y = [n[2] for n in key_nodes]
    ax.scatter(
        hi_x,
        hi_y,
        s=26,
        marker="o",
        facecolors=colors["hi"],
        edgecolors=colors["hi"],
        linewidths=0.4,
        zorder=5,
    )

    for label, _, _, tx, ty, ha, va in key_nodes:
        ax.text(
            tx,
            ty,
            label,
            color=colors["hi_text"],
            fontsize=17.0,
            fontweight="medium",
            ha=ha,
            va=va,
            zorder=6,
            bbox=dict(facecolor="#FFFFFF", edgecolor="none", pad=0.25, alpha=0.55),
        )

    # Threshold annotations
    ax.text(
        x_thr,
        8.52,
        "变化倍数 < -1.5",
        color=colors["text"],
        fontsize=14.0,
        ha="center",
        va="bottom",
        clip_on=False,
        zorder=6,
    )
    ax.text(
        6.28,
        y_thr,
        "p < 0.05",
        color=colors["text"],
        fontsize=14.2,
        ha="left",
        va="center",
        clip_on=False,
        zorder=6,
    )

    # Panel label
    fig.text(
        0.042,
        0.902,
        "E",
        color=colors["text"],
        fontsize=24.0,
        fontweight="bold",
        ha="left",
        va="center",
    )

    # Axis limits, ticks, spines
    ax.set_xlim(-6.0, 6.0)
    ax.set_ylim(0.0, 8.0)
    ax.set_xticks([-6, -4, -2, 0, 2, 4, 6])
    ax.set_yticks([0, 2, 4, 6, 8])
    ax.set_xticklabels(["-6", "-4", "-2", "0", "2", "4", "6"], fontsize=14.5, color=colors["text"])
    ax.set_yticklabels(["0", "2", "4", "6", "8"], fontsize=14.5, color=colors["text"])

    ax.set_xlabel(r"$\log_2$(实验/基准 变化倍数)", fontsize=15.5, color=colors["text"], labelpad=8)
    ax.set_ylabel(r"$-\log_{10}$(P值)", fontsize=16.5, color=colors["text"], labelpad=10)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(2.0)
    ax.spines["left"].set_color(colors["spine"])
    ax.spines["bottom"].set_linewidth(2.0)
    ax.spines["bottom"].set_color(colors["spine"])
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=8.0,
        width=2.0,
        pad=6,
        color=colors["spine"],
        top=False,
        right=False,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
