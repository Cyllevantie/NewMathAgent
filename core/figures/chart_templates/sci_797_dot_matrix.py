# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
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


def _resolve_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_env or custom_env:
        pal = get_palette("auto")
        if pal and len(pal) >= 2:
            return mcolors.LinearSegmentedColormap.from_list("nma_recolor", pal)
    return plt.get_cmap("viridis")


def _size_from_logp(val):
    """Linear-in-area mapping from -log10(P) to marker area (pt^2)."""
    return 7.0 + 400.0 * max(0.0, float(val))


def main():
    # Reference aspect ratio: 682 x 985 (AR = 0.6924)
    fig_w, fig_h = 5.6, 8.088
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Invisible overlay axes spanning full figure to lock aspect ratio under tight bbox
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.set_xticks([])
    ax_bg.set_yticks([])
    # Nearly white corner anchors so bbox_inches="tight" preserves exact figure canvas AR
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], linestyle="none", marker=".",
               markersize=0.5, color="#FEFEFE", zorder=0)

    # Desensitized labels (12 subsystems x 5 core factors)
    row_labels = [
        "模块 A", "模块 B", "模块 C", "模块 D", "模块 E", "模块 F",
        "模块 G", "模块 H", "模块 I", "模块 J", "模块 K", "模块 L",
    ]
    col_labels = ["因子 1", "因子 2", "因子 3", "因子 4", "因子 5"]

    # Data matrix: (score in [-2, 3], -log10(P) >= 0) or None if missing
    # Rows ordered top-to-bottom matching reference image
    data = [
        # 模块 A (row 0, top)
        [(1.48, 0.68), (1.28, 0.56), (1.76, 1.25), None,          (2.05, 1.85)],
        # 模块 B
        [(1.50, 0.68), (-0.65, 0.52), (1.62, 1.15), None,         (0.42, 0.02)],
        # 模块 C
        [(-1.76, 2.05), (-1.05, 0.90), (-0.50, 0.36), None,       (0.18, 0.04)],
        # 模块 D
        [(1.55, 0.72), (1.18, 0.48), (0.70, 0.02), (-0.85, 0.64), (1.35, 0.68)],
        # 模块 E
        [(0.02, 0.08), (-0.15, 0.14), (-1.00, 1.05), (2.66, 2.95), (-0.75, 0.56)],
        # 模块 F
        [(2.34, 2.15), (0.70, 0.24), (0.60, 0.08), (-0.35, 0.18), (1.40, 0.78)],
        # 模块 G
        [(0.92, 0.30), (-0.60, 0.54), (2.00, 1.82), None,         (0.50, 0.01)],
        # 模块 H
        [(0.86, 0.30), (-0.35, 0.22), (2.30, 2.10), None,         (1.45, 0.75)],
        # 模块 I
        [(1.50, 0.70), (1.85, 1.55), (-1.65, 1.95), None,         (-0.95, 0.84)],
        # 模块 J
        [(1.45, 0.70), (1.35, 0.70), (1.15, 0.44), None,          (1.50, 0.78)],
        # 模块 K
        [(2.25, 2.05), (0.85, 0.22), (2.98, 3.15), None,          (2.35, 2.15)],
        # 模块 L (row 11, bottom)
        [None,         (0.95, 0.28), (-0.75, 0.68), None,         (0.50, 0.01)],
    ]

    cmap = _resolve_cmap()
    vmin, vmax = -2.0, 3.0
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax)

    # Main bubble matrix axes with exact square cells
    # width = 0.365 of figure -> height matches 12/5.2 units with equal aspect
    n_rows = len(row_labels)
    n_cols = len(col_labels)
    xlim = (-0.60, 4.60)
    ylim = (-0.60, 11.60)
    x_span = xlim[1] - xlim[0]  # 5.2
    y_span = ylim[1] - ylim[0]  # 12.2

    ax_left = 0.242
    ax_bottom = 0.146
    ax_w = 0.376
    ax_h = ax_w * (fig_w / fig_h) * (y_span / x_span)

    ax = fig.add_axes([ax_left, ax_bottom, ax_w, ax_h], facecolor="none")
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)
    ax.set_aspect("equal", adjustable="box")

    xs, ys, sizes, colors = [], [], [], []
    for r_idx, row in enumerate(data):
        y_val = (n_rows - 1) - r_idx
        for c_idx, cell in enumerate(row):
            if cell is None:
                continue
            score, logp = cell
            xs.append(c_idx)
            ys.append(y_val)
            sizes.append(_size_from_logp(logp))
            colors.append(cmap(norm(np.clip(score, vmin, vmax))))

    ax.scatter(xs, ys, s=sizes, c=colors, edgecolors="none", zorder=3, clip_on=False)

    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(row_labels[::-1], fontsize=12.8, color="#111111")
    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(col_labels, rotation=90, ha="center", va="top", fontsize=12.8, color="#111111")

    ax.tick_params(axis="y", length=5.2, width=0.90, color="#111111", pad=5.5, direction="out")
    ax.tick_params(axis="x", length=5.2, width=0.90, color="#111111", pad=6.5, direction="out")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.90)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_linewidth(0.90)
    ax.spines["bottom"].set_color("#111111")

    # Panel label (top-left)
    ax_bg.text(0.095, 0.942, "b", fontsize=23, fontweight="bold", color="#000000",
               ha="left", va="center")

    # Matrix title (two lines, centered above matrix axes)
    title_x = ax_left + ax_w * 0.50 + 0.015
    title_y = ax_bottom + ax_h + 0.028
    ax_bg.text(title_x, title_y, "阶段关联核心因子\n响应传导综合评分",
               fontsize=14.2, color="#111111", ha="center", va="bottom", linespacing=1.28)

    # ---- Colorbar legend (upper right) ----
    cb_x = 0.688
    cb_y = 0.495
    cb_w = 0.072
    cb_h = 0.168

    ax_bg.text(cb_x - 0.002, cb_y + cb_h + 0.018, "因子活性\n综合评分",
               fontsize=12.8, color="#111111", ha="left", va="bottom", linespacing=1.22)

    grad = np.linspace(0.0, 1.0, 256).reshape(256, 1)
    ax_cb = fig.add_axes([cb_x, cb_y, cb_w, cb_h], frameon=False)
    ax_cb.imshow(grad, aspect="auto", origin="lower", cmap=cmap, extent=[0, 1, vmin, vmax])
    ax_cb.set_xticks([])
    ax_cb.set_yticks([])

    # Subtle white inward tick marks on both left & right edges (ggplot2 style)
    tick_vals = [-1, 0, 1, 2]
    for tv in tick_vals:
        ax_cb.plot([0.0, 0.18], [tv, tv], color="#FFFFFF", linewidth=0.80, solid_capstyle="butt")
        ax_cb.plot([0.82, 1.0], [tv, tv], color="#FFFFFF", linewidth=0.80, solid_capstyle="butt")

    # Numeric labels for colorbar
    for tv in [-2, -1, 0, 1, 2, 3]:
        frac = (tv - vmin) / (vmax - vmin)
        ty = cb_y + frac * cb_h
        lbl = f"−{abs(tv)}" if tv < 0 else f"{tv}"
        ax_bg.text(cb_x + cb_w + 0.014, ty, lbl, fontsize=11.8, color="#111111",
                   ha="left", va="center")

    # Direction arrows & vertical annotations beside colorbar
    arr_x = 0.875
    txt_x = 0.920
    # Upper arrow (pointing up)
    ax_bg.annotate(
        "",
        xy=(arr_x, cb_y + cb_h - 0.002),
        xytext=(arr_x, cb_y + cb_h * 0.545),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.10, mutation_scale=11.0),
    )
    ax_bg.text(txt_x, cb_y + cb_h * 0.77, "后期升高", fontsize=11.8, color="#111111",
               rotation=90, ha="center", va="center")

    # Lower arrow (pointing down)
    ax_bg.annotate(
        "",
        xy=(arr_x, cb_y - 0.010),
        xytext=(arr_x, cb_y + cb_h * 0.445),
        arrowprops=dict(arrowstyle="-|>", color="#111111", lw=1.10, mutation_scale=11.0),
    )
    ax_bg.text(txt_x, cb_y + cb_h * 0.21, "前期升高", fontsize=11.8, color="#111111",
               rotation=90, ha="center", va="center")

    # ---- Size legend (lower right) ----
    size_title_x = 0.674
    size_title_y = 0.415
    ax_bg.text(size_title_x, size_title_y, r"$-\log_{10}(P)$",
               fontsize=13.5, color="#111111", ha="left", va="center")

    leg_vals = [0, 1, 2, 3]
    leg_ys = [0.368, 0.324, 0.264, 0.192]
    leg_cx = 0.715
    leg_lbl_x = 0.790

    for lv, ly in zip(leg_vals, leg_ys):
        s_val = _size_from_logp(lv)
        if lv == 0:
            ax_bg.scatter([leg_cx], [ly], s=s_val, facecolors="#262626",
                          edgecolors="#262626", linewidths=0.8, zorder=4)
        else:
            ax_bg.scatter([leg_cx], [ly], s=s_val, facecolors="none",
                          edgecolors="#333333", linewidths=1.20, zorder=4)
        ax_bg.text(leg_lbl_x, ly, f"{lv}", fontsize=12.2, color="#111111",
                   ha="left", va="center")

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
