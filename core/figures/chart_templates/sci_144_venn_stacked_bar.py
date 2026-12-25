from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 4:
            pal.append(pal[len(pal) % max(1, len(pal))])
        return pal[0], pal[1], pal[2], "#CBC9CB"
    # 1:1 exact original Nat Cell Biol palette
    return "#A63CA6", "#29B1B1", "#E17C3B", "#CBC9CB"


def main():
    c_a, c_b, c_c, c_other = _resolve_colors()

    labels_left = ["5", "6", "7", "8", "9", "10", "12", "13"]
    vals_left = np.array([
        [0.010, 0.020, 0.015, 0.955],
        [0.090, 0.050, 0.070, 0.790],
        [0.195, 0.175, 0.185, 0.445],
        [0.335, 0.135, 0.090, 0.440],
        [0.250, 0.155, 0.160, 0.435],
        [0.285, 0.180, 0.140, 0.395],
        [0.440, 0.240, 0.150, 0.170],
        [0.480, 0.290, 0.135, 0.095],
    ], dtype=float)

    labels_mid = ["29", "42", "50"]
    vals_mid = np.array([
        [0.850, 0.020, 0.030, 0.100],
        [0.750, 0.050, 0.095, 0.105],
        [0.770, 0.070, 0.110, 0.050],
    ], dtype=float)

    fig = plt.figure(figsize=(9.61, 4.02), facecolor="#FFFFFF")
    series_colors = [c_a, c_b, c_c, c_other]
    bw = 0.89

    # ------------------------------------------------------------------
    # 1. Left main stacked bar chart (8 stages)
    # ------------------------------------------------------------------
    ax_l = fig.add_axes([0.092, 0.185, 0.405, 0.650])
    x_l = np.arange(len(labels_left))
    bottom = np.zeros(len(labels_left))
    for k in range(4):
        ax_l.bar(x_l, vals_left[:, k], width=bw, bottom=bottom, color=series_colors[k],
                 edgecolor="none", zorder=2)
        bottom += vals_left[:, k]

    ax_l.set_xlim(-0.62, len(labels_left) - 0.36)
    ax_l.set_ylim(0.0, 1.0)
    ax_l.set_xticks(x_l)
    ax_l.set_xticklabels(labels_left, fontsize=12.4, color="#141414")
    ax_l.set_yticks([0.2, 0.4, 0.6, 0.8, 1.0])
    ax_l.set_yticklabels(["0.2", "0.4", "0.6", "0.8", "1.0"], fontsize=12.4, color="#141414")
    ax_l.tick_params(axis="x", length=4.2, width=1.15, pad=5.5, color="#141414")
    ax_l.tick_params(axis="y", length=4.8, width=1.15, pad=5.5, color="#141414")
    for side in ("top", "right"):
        ax_l.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax_l.spines[side].set_linewidth(1.2)
        ax_l.spines[side].set_color("#141414")
    ax_l.set_ylabel("样本占比", fontsize=14.0, color="#141414", labelpad=9.5)
    ax_l.set_title("早期阶段各状态占比", fontsize=14.2, color="#141414", pad=12.5)
    ax_l.text(-0.56, -0.056, "T", transform=ax_l.get_xaxis_transform(),
              fontsize=12.4, color="#141414", ha="right", va="top")

    # ------------------------------------------------------------------
    # 2. Middle stacked bar chart (3 steady-state stages)
    # ------------------------------------------------------------------
    ax_m = fig.add_axes([0.514, 0.185, 0.152, 0.650])
    x_m = np.arange(len(labels_mid))
    bottom_m = np.zeros(len(labels_mid))
    for k in range(4):
        ax_m.bar(x_m, vals_mid[:, k], width=bw, bottom=bottom_m, color=series_colors[k],
                 edgecolor="none", zorder=2)
        bottom_m += vals_mid[:, k]

    ax_m.set_xlim(-0.62, len(labels_mid) - 0.36)
    ax_m.set_ylim(0.0, 1.0)
    ax_m.set_xticks(x_m)
    ax_m.set_xticklabels(labels_mid, fontsize=12.4, color="#141414")
    ax_m.set_yticks([])
    ax_m.tick_params(axis="x", length=4.2, width=1.15, pad=5.5, color="#141414")
    for side in ("top", "right"):
        ax_m.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax_m.spines[side].set_linewidth(1.2)
        ax_m.spines[side].set_color("#141414")
    ax_m.set_title("稳态阶段", fontsize=14.2, color="#141414", pad=12.5)
    ax_m.text(-0.56, -0.056, "S", transform=ax_m.get_xaxis_transform(),
              fontsize=12.4, color="#141414", ha="right", va="top")

    # ------------------------------------------------------------------
    # 3. Top-right vertical legend with crisp square swatches
    # ------------------------------------------------------------------
    ax_leg = fig.add_axes([0.692, 0.560, 0.285, 0.350])
    ax_leg.set_xlim(0, 1)
    ax_leg.set_ylim(0, 1)
    ax_leg.axis("off")

    # Compensate figure aspect so swatch renders as a true geometric square
    sw_w = 0.088
    sw_h = sw_w * (9.61 * 0.285) / (4.02 * 0.350)  # true square
    leg_items = [
        (c_other, "其他类别"),
        (c_c, "外围态 C"),
        (c_b, "过渡态 B"),
        (c_a, "核心态 A"),
    ]
    for i, (col, txt) in enumerate(leg_items):
        yy = 0.85 - i * 0.23
        ax_leg.add_patch(mpatches.Rectangle((0.02, yy - sw_h / 2), sw_w, sw_h,
                                            facecolor=col, edgecolor="none"))
        ax_leg.text(0.145, yy, txt, fontsize=12.6, color="#141414", ha="left", va="center")

    # ------------------------------------------------------------------
    # 4. Bottom-right mini embedding scatter cloud (A, B, C)
    # ------------------------------------------------------------------
    ax_sc = fig.add_axes([0.690, 0.068, 0.142, 0.335])
    rng = np.random.default_rng(14401)

    # Dense bean cloud A (magenta-purple)
    n_a = 1350
    t_a = rng.uniform(0, 2 * np.pi, n_a)
    r_a = np.sqrt(rng.uniform(0, 1, n_a))
    xa = 0.68 + 0.19 * r_a * np.cos(t_a) + 0.035 * np.sin(r_a * np.sin(t_a) * 3.0)
    ya = 0.33 + 0.26 * r_a * np.sin(t_a)
    xt = rng.normal(0.79, 0.032, 160)
    yt = rng.uniform(0.50, 0.68, 160)

    # Teal crescent cloud B
    xb = rng.normal(0.84, 0.022, 240)
    yb = rng.uniform(0.64, 0.85, 240)
    xb2 = rng.normal(0.32, 0.026, 55)
    yb2 = rng.normal(0.73, 0.028, 55)

    # Orange tilted oval cloud C
    n_c = 340
    ang = rng.uniform(0, 2 * np.pi, n_c)
    rc = np.sqrt(rng.uniform(0, 1, n_c))
    xc0 = 0.115 * rc * np.cos(ang)
    yc0 = 0.058 * rc * np.sin(ang)
    rot = 0.32
    xc = 0.22 + xc0 * np.cos(rot) - yc0 * np.sin(rot)
    yc = 0.62 + xc0 * np.sin(rot) + yc0 * np.cos(rot)

    xg = np.concatenate([rng.normal(0.45, 0.03, 45), rng.normal(0.60, 0.025, 40)])
    yg = np.concatenate([rng.normal(0.56, 0.03, 45), rng.normal(0.48, 0.028, 40)])

    ax_sc.scatter(xg, yg, s=3.4, color="#BDBDBD", edgecolors="none", alpha=0.88, zorder=1)
    ax_sc.scatter(np.concatenate([xa, xt]), np.concatenate([ya, yt]), s=3.8, color=c_a,
                  edgecolors="none", alpha=0.95, zorder=2)
    ax_sc.scatter(np.concatenate([xb, xb2]), np.concatenate([yb, yb2]), s=3.8, color=c_b,
                  edgecolors="none", alpha=0.96, zorder=3)
    ax_sc.scatter(xc, yc, s=3.8, color=c_c, edgecolors="none", alpha=0.96, zorder=4)

    ax_sc.text(0.685, 0.31, "A", fontsize=11.0, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=6)
    ax_sc.text(0.94, 0.72, "B", fontsize=10.2, color="#141414", ha="left", va="center", zorder=6)
    ax_sc.text(0.19, 0.43, "C", fontsize=10.2, color="#141414", ha="center", va="center", zorder=6)

    ax_sc.set_xlim(0.0, 1.09)
    ax_sc.set_ylim(0.02, 0.92)
    ax_sc.axis("off")

    fig.text(0.752, 0.468, "每类 50 项\n高权重特征集", fontsize=11.2, color="#141414",
             ha="center", va="center", linespacing=1.22)

    arr = mpatches.FancyArrowPatch(
        (0.822, 0.462), (0.858, 0.462),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=5.8,head_width=3.8",
        linewidth=2.2, color="#111111", zorder=10,
    )
    fig.patches.append(arr)

    # ------------------------------------------------------------------
    # 5. Bottom-right horizontal filtered count bar chart (34/34/29 of 50)
    # ------------------------------------------------------------------
    ax_h = fig.add_axes([0.868, 0.145, 0.095, 0.195])
    counts = [29, 34, 34]
    h_cols = [c_a, c_b, c_c]
    y_h = np.arange(3)
    ax_h.barh(y_h, [50, 50, 50], height=0.80, color="#DAD8DA", edgecolor="none", zorder=1)
    ax_h.barh(y_h, counts, height=0.80, color=h_cols, edgecolor="none", zorder=2)

    for i, cnt in enumerate(counts):
        ax_h.text(cnt + 1.8, i, str(cnt), fontsize=9.6, color="#141414", ha="left", va="center", zorder=5)

    ax_h.set_xlim(0, 52)
    ax_h.set_ylim(-0.55, 2.55)
    ax_h.set_xticks([25, 50])
    ax_h.set_xticklabels(["25", "50"], fontsize=10.8, color="#141414")
    ax_h.set_yticks([0, 1, 2])
    ax_h.set_yticklabels(["", "", ""])
    ax_h.tick_params(axis="x", length=3.6, width=1.0, pad=3.4, color="#141414")
    ax_h.tick_params(axis="y", length=3.4, width=1.0, color="#141414")
    for side in ("top", "right"):
        ax_h.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax_h.spines[side].set_linewidth(1.05)
        ax_h.spines[side].set_color("#141414")

    fig.text(0.916, 0.468, "筛选后特征\n保留数量对比", fontsize=11.2, color="#141414",
             ha="center", va="center", linespacing=1.22)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "d00144.png")
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.30, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
