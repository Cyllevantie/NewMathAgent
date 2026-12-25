# -*- coding: utf-8 -*-
"""1:1 replication of Nature volcano scatter plot with continuous colormap (d00280)."""

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Polygon
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        return plt.get_cmap(cmap_name)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return LinearSegmentedColormap.from_list("nma_custom_seq", pal[:6], N=256)
    return plt.get_cmap("inferno")


def _generate_volcano_data(seed=280):
    rng = np.random.default_rng(seed)

    # Dense near-zero base funnel (tight classic volcano V-shape)
    n_base = 1050
    xb = rng.normal(0.0, 0.165, n_base)
    # Stronger V-slope so points pinch cleanly at (0, 0) and flare tightly upward
    yb = rng.exponential(0.55, n_base) * (0.28 + 3.6 * np.abs(xb))
    yb = np.clip(yb, 0.0, 5.2)
    # Trim outliers outside the tight bottom base
    kb = (np.abs(xb) < 0.72) & (yb < 1.2 + 9.5 * np.abs(xb))
    xb, yb = xb[kb], yb[kb]

    # Broad very-low-significance horizontal floor scatter (tightly capped near y=0..1.3)
    n_floor_l = 85
    xfl = -(0.18 + rng.gamma(1.7, 0.20, n_floor_l))
    yfl = rng.uniform(0.06, 1.05, n_floor_l) * np.exp(-0.55 * np.maximum(np.abs(xfl) - 0.35, 0))
    kfl = xfl > -1.42
    xfl, yfl = xfl[kfl], yfl[kfl]

    n_floor_r = 110
    xfr = 0.18 + rng.gamma(1.9, 0.23, n_floor_r)
    yfr = rng.uniform(0.06, 1.25, n_floor_r) * np.exp(-0.55 * np.maximum(xfr - 0.45, 0))
    kfr = xfr < 1.93
    xfr, yfr = xfr[kfr], yfr[kfr]

    # Left rising plume (slender column climbing to y ~ 8.1 around x ~ -0.46)
    n_left = 460
    tl = rng.beta(1.25, 2.35, n_left)
    yl = 0.55 + 7.45 * tl + rng.normal(0, 0.28, n_left)
    yl = np.clip(yl, 0.15, 8.1)
    xl = -(0.13 + 0.044 * yl) + rng.normal(0, 0.055 + 0.011 * yl, n_left)
    kl = (xl < -0.05 - 0.022 * yl) & (xl > -0.78)
    xl, yl = xl[kl], yl[kl]

    # Hand-placed sparse left-wing points matching reference
    xl_ext = np.array([-1.09, -0.94, -0.97, -0.89, -1.03, -0.95, -1.16, -0.99, -0.83,
                       -0.78, -0.72, -0.68, -0.63, -0.60, -1.05, -0.86, -1.38, -1.27, -1.15])
    yl_ext = np.array([2.72, 4.95, 5.15, 4.92, 1.98, 6.28, 1.72, 4.18, 4.78,
                       3.52, 5.30, 5.88, 4.25, 5.45, 1.48, 3.88, 0.28, 0.92, 0.55])

    # Right main rising plume (tall slender asymmetric column climbing to y ~ 19.5 at x ~ 0.8-1.35)
    n_right_low = 620
    tr1 = rng.beta(1.15, 1.85, n_right_low)
    yr1 = 0.45 + 8.6 * tr1 + rng.normal(0, 0.28, n_right_low)
    yr1 = np.clip(yr1, 0.15, 9.4)
    xr1 = (0.14 + 0.055 * yr1) + rng.normal(0, 0.08 + 0.016 * yr1, n_right_low)
    kr1 = (xr1 > 0.06 + 0.022 * yr1) & (xr1 < 0.72 + 0.062 * yr1)
    xr1, yr1 = xr1[kr1], yr1[kr1]

    n_right_mid = 230
    tr2 = rng.uniform(0.0, 1.0, n_right_mid)
    yr2 = 5.8 + 11.1 * (tr2 ** 0.88) + rng.normal(0, 0.28, n_right_mid)
    xr2 = (0.42 + 0.036 * yr2) + rng.normal(0, 0.14 + 0.008 * yr2, n_right_mid)
    keep_r2 = (xr2 > 0.26 + 0.025 * yr2) & (xr2 < 1.38)
    xr2, yr2 = xr2[keep_r2], yr2[keep_r2]

    # Extra scatter in lower-right tail matching reference sparsity
    xr_tail = np.array([
        1.12, 1.24, 1.30, 1.34, 1.40, 1.48, 1.56, 1.62, 1.72, 1.76,
        1.78, 1.82, 1.92, 2.63, 1.05, 1.18, 1.29, 1.36, 1.42, 1.51,
        1.16, 1.22, 1.38, 1.44, 1.10, 1.02, 0.98, 1.14, 1.27, 1.33,
        1.19, 1.45, 1.58, 1.75, 1.90, 1.06, 1.28, 1.49, 1.68, 1.86,
        1.15, 1.21, 1.34, 1.42, 1.53, 1.25, 1.39, 1.47, 1.38, 1.28,
    ])
    yr_tail = np.array([
        3.95, 5.20, 4.10, 1.08, 0.65, 2.15, 0.85, 1.15, 0.42, 0.82,
        0.55, 0.35, 0.25, 1.12, 2.75, 3.35, 0.48, 0.72, 5.65, 1.02,
        1.65, 1.35, 4.95, 5.30, 0.85, 1.18, 0.92, 0.55, 0.62, 1.42,
        5.82, 1.25, 1.10, 0.95, 1.28, 4.88, 2.25, 0.92, 4.30, 3.72,
        3.10, 2.45, 1.88, 1.55, 1.20, 6.15, 5.95, 3.45, 14.35, 12.15,
    ])

    # Specific highlighted/labeled background dots inside the upper-right cluster
    x_cluster = np.array([
        0.88, 0.99, 1.06, 1.19, 1.29, 1.30, 1.44, 1.47, 1.58, 1.60, 1.92,
        1.04, 1.13, 1.23, 1.37, 1.10, 1.16, 1.00, 0.91, 0.83, 0.79, 0.95,
    ])
    y_cluster = np.array([
        17.1, 19.4, 19.3, 18.9, 18.2, 18.6, 19.9, 16.7, 17.4, 17.4, 17.8,
        17.5, 17.6, 16.3, 14.3, 16.6, 15.8, 16.9, 16.3, 16.2, 15.9, 15.2,
    ])

    # Specific named anchor points (exact positions matching reference)
    anchors = {
        "top_extreme": (4.53, 27.80),   # SERPINA1
        "a3": (1.72, 22.35),            # SERPINA3
        "l1": (1.51, 22.25),            # LMAN1
        "a5": (2.11, 22.85),            # SERPINA5
        "c1": (2.15, 21.55),            # SERPINC1
        "m2": (1.49, 14.60),            # MCFD2
        "c8": (1.75, 12.15),            # C8G
        "l3": (2.63, 13.00),            # LGALS3BP
        "e7": (1.44, 9.80),             # EGFL7
        "t10": (2.70, 8.15),            # TNFSF10
        "p4": (2.02, 6.20),             # PTP4A1
        "b9": (2.50, 4.65),             # ABCC9
        "c0": (1.65, 4.30),             # CRP
        "l2": (2.06, 3.80),             # LECT2
        "s0": (2.04, 1.55),             # SELENOM
        "a2": (-0.50, 8.05),            # AASS
        "x1": (-0.52, 7.88),            # AOX1
        "d1": (-0.39, 7.55),            # MTHFD1
        "t0": (-1.31, 7.75),            # OAT
        "f1": (-1.40, 3.60),            # FAM151A
        "k3": (-1.62, 1.52),            # KRT34
    }

    # Combine all bulk points
    xs = np.concatenate([xb, xfl, xfr, xl, xl_ext, xr1, xr2, xr_tail, x_cluster])
    ys = np.concatenate([yb, yfl, yfr, yl, yl_ext, yr1, yr2, yr_tail, y_cluster])

    # Keep within visual plot bounds
    mask = (xs >= -1.78) & (xs <= 4.70) & (ys >= 0.0) & (ys <= 20.5)
    xs, ys = xs[mask], ys[mask]

    # Add anchors (except top_extreme which gets a crisp dark edge)
    ax_pts = np.array([v for k, v in anchors.items() if k != "top_extreme"])
    xs = np.concatenate([xs, ax_pts[:, 0]])
    ys = np.concatenate([ys, ax_pts[:, 1]])

    return xs, ys, anchors


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap = _resolve_cmap()
    norm = Normalize(vmin=0.0, vmax=28.0)

    xs, ys, anchors = _generate_volcano_data(seed=280)

    # Sort ascending by y so brighter high-significance points paint on top cleanly
    order = np.argsort(ys)
    xs, ys = xs[order], ys[order]

    fig, ax = plt.subplots(figsize=(6.35, 6.05), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.165, right=0.965, bottom=0.135, top=0.935)
    ax.set_facecolor("#FFFFFF")

    # Significance threshold dashed line at -log10(0.05) ~= 1.30
    ax.axhline(1.301, color="#1A1A1A", linestyle=(0, (3.2, 4.2)), linewidth=1.0, zorder=1)

    # Main scatter cloud
    ax.scatter(
        xs, ys,
        c=ys, cmap=cmap, norm=norm,
        s=19, marker="o", edgecolors="none", alpha=0.98, zorder=2,
        rasterized=False,
    )

    # Extreme top-right point with subtle dark outline so light yellow stays sharp
    tx, ty = anchors["top_extreme"]
    ax.scatter(
        [tx], [ty],
        c=[ty], cmap=cmap, norm=norm,
        s=26, marker="o", edgecolors="#222222", linewidths=0.85, zorder=4,
    )

    # Dashed notched polygon box enclosing the upper-right feature group
    poly_pts = np.array([
        [0.75, 20.68],
        [4.63, 20.68],
        [4.63, 15.10],
        [1.56, 15.10],
        [1.24, 16.95],
        [0.75, 16.95],
    ])
    poly = Polygon(
        poly_pts, closed=True, fill=False,
        edgecolor="#1A1A1A", linestyle=(0, (3.6, 3.0)), linewidth=0.95, zorder=3,
    )
    ax.add_patch(poly)

    # Labels inside dashed polygon box (5 staggered rows, generous clearance from edges)
    box_rows = [
        (19.98, [("模块C2", 2.02), ("单元F2", 2.86), ("通道E1", 3.74)]),
        (18.92, [("节点T5", 2.02), ("特征A4", 3.16)]),
        (17.86, [("信号G1", 2.02), ("通道R1", 2.88), ("特征A6", 3.74)]),
        (16.80, [("特征A7", 2.02), ("参数M1", 3.16)]),
        (15.74, [("参数M2", 2.02), ("指标B1", 2.86), ("通道H1", 3.74)]),
    ]
    for ry, items in box_rows:
        for txt, rx in items:
            ax.text(
                rx, ry, txt,
                fontsize=8.7, color="#111111", ha="left", va="center", zorder=5,
            )

    # Leader-free and short-leader annotations (exact visual layout matching reference)
    text_kw = dict(fontsize=9.2, color="#111111", zorder=5)
    line_kw = dict(color="#111111", linewidth=0.85, zorder=4)

    # Top extreme
    ax.text(tx - 0.14, ty, "主特征A1", ha="right", va="center", **text_kw)

    # Above dashed box
    ax.text(anchors["l1"][0] - 0.12, anchors["l1"][1] + 0.18, "节点L1", ha="right", va="center", **text_kw)
    ax.plot([anchors["a3"][0], anchors["a3"][0]], [anchors["a3"][1] + 0.18, 23.62], **line_kw)
    ax.text(anchors["a3"][0] - 0.12, 24.18, "特征A3", ha="center", va="center", **text_kw)
    ax.text(anchors["a5"][0] + 0.12, anchors["a5"][1] + 0.08, "特征A5", ha="left", va="center", **text_kw)
    ax.text(anchors["c1"][0] + 0.12, anchors["c1"][1] + 0.02, "特征C1", ha="left", va="center", **text_kw)

    # Right side below box
    ax.text(anchors["m2"][0] + 0.13, anchors["m2"][1] - 0.18, "模块M2", ha="left", va="center", **text_kw)
    ax.text(anchors["c8"][0] + 0.12, anchors["c8"][1] - 0.02, "通道C8", ha="left", va="center", **text_kw)
    ax.text(anchors["l3"][0] + 0.12, anchors["l3"][1] - 0.02, "指标L3", ha="left", va="center", **text_kw)
    ax.text(anchors["e7"][0] + 0.13, anchors["e7"][1] - 0.02, "特征E7", ha="left", va="center", **text_kw)
    ax.text(anchors["t10"][0] + 0.11, anchors["t10"][1] - 0.02, "信号T10", ha="left", va="center", **text_kw)
    ax.text(anchors["p4"][0] + 0.11, anchors["p4"][1] + 0.36, "节点P4", ha="left", va="center", **text_kw)
    ax.text(anchors["b9"][0] + 0.10, anchors["b9"][1] + 0.48, "单元B9", ha="left", va="center", **text_kw)

    ax.plot([anchors["c0"][0] + 0.05, 1.82], [anchors["c0"][1] + 0.08, 4.92], **line_kw)
    ax.text(1.85, 5.05, "指标C0", ha="left", va="center", **text_kw)
    ax.text(anchors["l2"][0] + 0.11, anchors["l2"][1] - 0.04, "通道L2", ha="left", va="center", **text_kw)

    ax.plot([anchors["s0"][0] + 0.04, 2.16], [anchors["s0"][1] + 0.10, 2.02], **line_kw)
    ax.text(2.19, 2.12, "参数S0", ha="left", va="center", **text_kw)

    # Left side annotations
    ax.text(anchors["t0"][0] - 0.11, anchors["t0"][1] + 0.40, "节点T0", ha="right", va="center", **text_kw)

    ax.plot([anchors["a2"][0], anchors["a2"][0]], [anchors["a2"][1] + 0.18, 9.75], **line_kw)
    ax.text(anchors["a2"][0] - 0.04, 10.35, "指标A2", ha="center", va="center", **text_kw)

    ax.plot([anchors["x1"][0] - 0.05, -0.71], [anchors["x1"][1] + 0.12, 8.75], **line_kw)
    ax.text(-0.74, 9.15, "单元X1", ha="right", va="center", **text_kw)

    ax.plot([anchors["d1"][0] + 0.04, -0.22], [anchors["d1"][1] + 0.16, 8.70], **line_kw)
    ax.text(-0.19, 9.15, "通道D1", ha="left", va="center", **text_kw)

    ax.text(anchors["f1"][0] + 0.02, anchors["f1"][1] + 0.72, "序列F1", ha="center", va="center", **text_kw)
    ax.text(anchors["k3"][0] + 0.06, anchors["k3"][1] + 0.90, "状态K3", ha="center", va="center", **text_kw)

    # Inset vertical colorbar in top-left corner inside plot
    cax = ax.inset_axes([0.132, 0.748, 0.036, 0.172])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.outline.set_visible(False)
    cb.set_ticks([5, 15, 25])
    cb.set_ticklabels(["5", "15", "25"])
    cb.ax.tick_params(axis="y", length=0, width=0, pad=4.0, labelsize=10.5)
    # Matching white inner tick notches on both left and right edges of colorbar (ggplot2 style)
    for tv in (5, 15, 25):
        cax.plot([0.0, 0.24], [tv, tv], color="#FFFFFF", linewidth=1.0, transform=cax.get_yaxis_transform(), clip_on=False)
        cax.plot([0.76, 1.0], [tv, tv], color="#FFFFFF", linewidth=1.0, transform=cax.get_yaxis_transform(), clip_on=False)

    # Two-line rotated colorbar label on the left of the inset bar
    ax.text(
        -1.36, 23.6,
        r"$-\log_{10}$(校正后" + "\n" + r"$P$ 值)",
        fontsize=10.5, color="#111111", rotation=90,
        ha="center", va="center", linespacing=1.18, zorder=5,
    )

    # Axis limits, ticks, labels, and Nature L-spines
    ax.set_xlim(-1.92, 4.82)
    ax.set_ylim(-1.15, 29.2)
    ax.set_xticks([-1, 0, 1, 2, 3, 4])
    ax.set_yticks([0, 10, 20])
    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.95, labelsize=11.5, pad=4.5, colors="#111111")

    ax.set_xlabel(r"$\log_2$(变化倍数)", fontsize=12.5, color="#111111", labelpad=7)
    ax.set_ylabel(r"$-\log_{10}$(校正后 $P$ 值)", fontsize=12.5, color="#111111", labelpad=7)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    # Panel label 'c' in top-left corner outside axis
    fig.text(0.055, 0.925, "c", fontsize=17.5, fontweight="bold", color="#000000", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
