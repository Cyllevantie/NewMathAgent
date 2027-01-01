# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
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


def _build_colormaps():
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if env_cmap:
        div_cmap = plt.get_cmap(env_cmap)
        strip_colors = ["#EAF4E6", "#B2DEA6", "#71C073", "#3DA658", "#1E7E3E"]
        try:
            pal = get_palette("auto")
            if pal and len(pal) >= 1:
                c_hi = mcolors.to_rgb(pal[0])
                c_lo = tuple(0.92 + 0.08 * ch for ch in c_hi)
                strip_cmap = mcolors.LinearSegmentedColormap.from_list(
                    "strip_recolor", [c_lo, c_hi], N=256
                )
                strip_colors = [mcolors.to_hex(strip_cmap(v)) for v in (0.12, 0.34, 0.56, 0.78, 1.0)]
            else:
                strip_cmap = mcolors.LinearSegmentedColormap.from_list("strip_def", strip_colors, N=256)
        except Exception:
            strip_cmap = mcolors.LinearSegmentedColormap.from_list("strip_def", strip_colors, N=256)
        return div_cmap, strip_cmap, strip_colors

    if env_pal or env_custom:
        pal = get_palette("auto")
        c_neg = pal[0]
        c_pos = pal[1] if len(pal) > 1 else "#D62728"
        c_bar = pal[2] if len(pal) > 2 else c_neg
        neg_rgb = mcolors.to_rgb(c_neg)
        pos_rgb = mcolors.to_rgb(c_pos)
        neg_mid = tuple(0.55 * ch + 0.45 for ch in neg_rgb)
        pos_mid = tuple(0.55 * ch + 0.45 for ch in pos_rgb)
        div_cmap = mcolors.LinearSegmentedColormap.from_list(
            "div_recolor",
            [
                (0.00, c_neg),
                (0.25, neg_mid),
                (0.50, "#FFFFFF"),
                (0.75, pos_mid),
                (1.00, c_pos),
            ],
            N=256,
        )
        bar_rgb = mcolors.to_rgb(c_bar)
        strip_colors = [
            mcolors.to_hex(tuple(w + (1.0 - w) * ch for ch in bar_rgb))
            for w in (0.88, 0.66, 0.42, 0.20, 0.00)
        ]
        strip_cmap = mcolors.LinearSegmentedColormap.from_list("strip_recolor", strip_colors, N=256)
        return div_cmap, strip_cmap, strip_colors

    # Exact reference palette (diverging blue -> white -> coral-red; 5-step green strip)
    div_cmap = mcolors.LinearSegmentedColormap.from_list(
        "ref_div",
        [
            (0.00, "#1800FF"),
            (0.18, "#744EFF"),
            (0.32, "#B49BFF"),
            (0.45, "#EFEAFF"),
            (0.50, "#FFFFFF"),
            (0.55, "#FFE8E2"),
            (0.68, "#FFA48D"),
            (0.82, "#FF6040"),
            (1.00, "#FF1B00"),
        ],
        N=256,
    )
    strip_colors = ["#EAF4E6", "#B3DDA9", "#72C073", "#3FA559", "#1E7F3E"]
    strip_cmap = mcolors.LinearSegmentedColormap.from_list("ref_strip", strip_colors, N=256)
    return div_cmap, strip_cmap, strip_colors


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    div_cmap, strip_cmap, strip_colors = _build_colormaps()

    # 12 domain-desensitized unit categories (top to bottom)
    row_labels = [
        "模块 B",
        "路由 C",
        "缓冲单元",
        "阈值单元",
        "主干单元",
        "直通单元",
        "感知单元",
        "分支 $\\alpha$",
        "分支 $\\beta$",
        "分支 $\\gamma$",
        "协同节点",
        "稳态节点",
    ]
    time_ticks = ["1", "3", "5", "7", "10", "14"]
    panel_titles = ["持续态", "瞬态", "中止态"]

    # (log2_fc in [-8, 8], size_factor)  -- rows 0..11 top-to-bottom, cols 0..5 for [1,3,5,7,10,14]
    data_sustained = np.array([
        [[ 1.5, 0.44], [-1.8, 0.40], [ 2.6, 0.88], [ 1.8, 0.44], [ 3.6, 1.32], [ 3.6, 1.32]],  # 模块 B
        [[ 1.2, 0.22], [-2.8, 0.98], [ 1.8, 0.44], [ 2.2, 0.80], [ 3.0, 1.28], [ 2.4, 1.05]],  # 路由 C
        [[ 0.5, 0.12], [-2.1, 0.78], [ 1.8, 0.56], [ 1.0, 0.28], [ 2.4, 1.06], [ 1.6, 0.44]],  # 缓冲单元
        [[-1.6, 0.30], [ 0.2, 0.10], [ 0.5, 0.10], [ 0.5, 0.12], [ 3.0, 0.68], [ 0.6, 0.15]],  # 阈值单元
        [[-3.9, 1.28], [-4.1, 1.32], [-0.8, 0.22], [ 1.6, 0.45], [ 1.2, 0.26], [-1.0, 0.20]],  # 主干单元
        [[ 1.2, 0.22], [ 1.0, 0.20], [ 3.8, 1.28], [ 3.8, 1.28], [ 5.0, 1.32], [ 4.0, 1.28]],  # 直通单元
        [[ 0.5, 0.12], [ 0.8, 0.15], [ 3.6, 1.28], [ 4.0, 1.28], [ 4.6, 1.32], [ 1.8, 0.30]],  # 感知单元
        [[ 1.2, 0.25], [-0.6, 0.15], [ 2.0, 0.68], [ 2.6, 1.06], [ 3.8, 1.28], [ 1.2, 0.24]],  # 分支 α
        [[ 0.6, 0.12], [-1.9, 0.66], [ 0.8, 0.20], [ 1.6, 0.30], [ 2.8, 0.86], [ 1.2, 0.24]],  # 分支 β
        [[ 1.2, 0.20], [ 0.8, 0.15], [ 4.2, 1.28], [ 6.0, 1.32], [ 5.2, 1.32], [ 2.8, 0.54]],  # 分支 γ
        [[ 0.8, 0.15], [ 0.4, 0.12], [ 3.6, 1.22], [ 0.4, 0.12], [ 1.6, 0.40], [ 2.2, 0.66]],  # 协同节点
        [[ 0.6, 0.15], [-2.9, 0.72], [ 0.8, 0.18], [ 0.8, 0.18], [ 3.2, 1.30], [ 2.6, 0.82]],  # 稳态节点
    ], dtype=float)

    data_transient = np.array([
        [[ 2.8, 0.62], [ 1.4, 0.25], [ 1.0, 0.20], [ 1.2, 0.25], [ 3.0, 0.56], [ 0.8, 0.18]],
        [[ 6.2, 1.32], [ 2.8, 0.86], [ 2.6, 1.08], [ 3.2, 1.30], [ 4.6, 1.34], [ 2.8, 0.52]],
        [[ 2.4, 1.18], [ 0.8, 0.20], [ 1.0, 0.20], [ 2.4, 0.92], [ 2.2, 0.46], [-0.6, 0.15]],
        [[ 3.4, 1.02], [ 3.8, 1.20], [ 2.8, 0.56], [ 1.0, 0.18], [ 2.4, 0.48], [ 1.4, 0.22]],
        [[ 6.6, 1.34], [ 1.6, 0.36], [ 1.2, 0.30], [ 4.2, 1.32], [ 3.2, 0.86], [ 1.0, 0.22]],
        [[ 3.8, 1.24], [ 2.0, 0.56], [ 1.2, 0.25], [ 1.2, 0.25], [ 3.0, 1.06], [ 1.0, 0.22]],
        [[ 5.4, 1.32], [ 2.0, 0.36], [ 1.0, 0.20], [ 2.2, 0.46], [ 4.0, 1.32], [ 2.0, 0.30]],
        [[ 3.8, 1.24], [ 1.0, 0.20], [-0.6, 0.15], [ 0.8, 0.20], [ 2.6, 0.86], [ 1.0, 0.20]],
        [[ 1.6, 0.30], [ 0.5, 0.12], [ 0.5, 0.12], [ 0.6, 0.15], [ 2.0, 0.66], [ 0.8, 0.15]],
        [[ 4.0, 0.86], [ 1.6, 0.28], [ 1.2, 0.25], [ 1.6, 0.28], [ 2.2, 0.38], [ 0.8, 0.15]],
        [[ 2.4, 0.92], [ 0.5, 0.12], [ 0.4, 0.12], [ 0.5, 0.12], [ 2.4, 0.62], [-1.0, 0.18]],
        [[ 4.8, 1.26], [ 0.8, 0.18], [ 0.6, 0.15], [ 1.6, 0.25], [ 2.4, 0.56], [ 1.0, 0.18]],
    ], dtype=float)

    data_abortive = np.array([
        [[ 0.5, 0.12], [ 0.6, 0.15], [-1.0, 0.20], [-1.8, 0.38], [ 0.8, 0.15], [ 1.8, 0.32]],
        [[ 0.4, 0.10], [ 2.0, 1.00], [-0.5, 0.15], [ 0.5, 0.15], [ 1.8, 0.50], [ 0.5, 0.12]],
        [[ 0.8, 0.18], [ 0.5, 0.12], [-1.2, 0.46], [-1.5, 0.56], [ 0.5, 0.12], [-1.2, 0.32]],
        [[ 0.6, 0.12], [ 0.4, 0.12], [ 0.6, 0.15], [ 0.6, 0.15], [ 2.4, 0.66], [ 2.6, 0.72]],
        [[-2.9, 1.28], [-0.9, 0.20], [-2.9, 1.28], [-2.9, 1.30], [-2.4, 0.98], [-2.6, 1.28]],
        [[ 0.8, 0.15], [ 0.6, 0.15], [ 0.6, 0.15], [ 0.6, 0.15], [ 1.0, 0.20], [ 0.5, 0.12]],
        [[ 0.5, 0.12], [ 1.8, 0.40], [ 0.5, 0.12], [ 0.8, 0.18], [ 1.4, 0.25], [ 0.8, 0.18]],
        [[ 2.0, 0.72], [ 1.8, 0.70], [ 0.6, 0.15], [ 0.6, 0.15], [ 1.4, 0.30], [ 1.0, 0.20]],
        [[ 2.2, 1.18], [ 0.5, 0.12], [ 0.5, 0.12], [ 1.0, 0.22], [ 2.6, 1.20], [ 1.6, 0.48]],
        [[ 0.6, 0.12], [ 0.6, 0.12], [ 0.4, 0.12], [ 0.6, 0.12], [ 0.8, 0.15], [ 0.6, 0.12]],
        [[ 0.5, 0.12], [ 0.5, 0.12], [ 0.5, 0.12], [-1.0, 0.25], [ 0.6, 0.15], [ 0.8, 0.18]],
        [[ 0.4, 0.10], [-1.2, 0.30], [ 0.4, 0.12], [-0.6, 0.15], [ 0.5, 0.12], [ 0.8, 0.18]],
    ], dtype=float)

    panels_data = [data_sustained, data_transient, data_abortive]

    # Right-edge abundance strip levels in [0, 1] (top row 0 to bottom row 11)
    # 0.0: <0.01, 0.25: 0.1-0.01, 0.50: 1-0.1, 0.75: 10-1, 1.0: >10
    abundance_norm = np.array([
        0.26,  # 模块 B
        0.28,  # 路由 C
        0.56,  # 缓冲单元
        0.05,  # 阈值单元
        0.34,  # 主干单元
        0.34,  # 直通单元
        0.26,  # 感知单元
        0.24,  # 分支 α
        0.96,  # 分支 β
        0.26,  # 分支 γ
        0.24,  # 协同节点
        0.25,  # 稳态节点
    ])

    # Figure canvas matching reference aspect ratio (917 x 477, AR=1.922)
    fig = plt.figure(figsize=(9.17, 4.77), dpi=240, facecolor="#FFFFFF")

    # Invisible full-canvas border anchor to lock exact AR under bbox_inches="tight"
    fig.patches.append(
        Rectangle(
            (0.0, 0.0), 1.0, 1.0,
            transform=fig.transFigure,
            facecolor="none", edgecolor="#FFFFFF", linewidth=0.25,
            zorder=0, clip_on=False,
        )
    )

    # Panel label (top-left)
    fig.text(0.052, 0.895, "f", fontsize=22.0, fontweight="bold", color="#000000", ha="left", va="center")

    n_rows, n_cols = 12, 6
    y_bot, y_h = 0.205, 0.568
    panel_w = 0.145
    panel_gap = 0.015
    x_starts = [0.181, 0.181 + panel_w + panel_gap, 0.181 + 2 * (panel_w + panel_gap)]

    norm = mcolors.Normalize(vmin=-8.0, vmax=8.0)

    def _size_to_area(sf):
        # sf ~ 0.10 -> tiny dot (~2 pt2), sf ~ 1.32 -> ~320 pt2 (fills ~92% of cell width)
        return 184.0 * (sf ** 2)

    xs, ys = np.meshgrid(np.arange(n_cols), np.arange(n_rows))
    xs_f = xs.ravel()
    ys_f = (n_rows - 1 - ys).ravel()  # row 0 at top (y=11), row 11 at bottom (y=0)

    for idx, (x0, pdata, title) in enumerate(zip(x_starts, panels_data, panel_titles)):
        ax = fig.add_axes([x0, y_bot, panel_w, y_h])
        vals = pdata[:, :, 0].ravel()
        sizes = _size_to_area(pdata[:, :, 1].ravel())
        colors = div_cmap(norm(vals))

        # Slight faint outline only for near-white tiny bubbles so nothing vanishes accidentally
        ax.scatter(
            xs_f, ys_f,
            s=sizes,
            c=colors,
            edgecolors="none",
            linewidths=0.0,
            zorder=3,
            clip_on=False,
        )

        ax.set_xlim(-0.55, n_cols - 0.45)
        ax.set_ylim(-0.62, n_rows - 0.42)
        ax.set_xticks(np.arange(n_cols))
        ax.set_xticklabels(time_ticks, fontsize=11.8, color="#000000")
        ax.tick_params(axis="x", which="both", length=4.0, width=1.2, color="#000000", pad=3.0)

        if idx == 0:
            ax.set_yticks(np.arange(n_rows))
            ax.set_yticklabels(row_labels[::-1], fontsize=11.4, color="#000000")
            ax.tick_params(axis="y", which="both", length=4.0, width=1.2, color="#000000", pad=4.0)
            ax.spines["left"].set_visible(True)
            ax.spines["left"].set_linewidth(1.3)
            ax.spines["left"].set_color("#000000")
        else:
            ax.set_yticks([])
            ax.spines["left"].set_visible(False)

        ax.spines["bottom"].set_visible(True)
        ax.spines["bottom"].set_linewidth(1.3)
        ax.spines["bottom"].set_color("#000000")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.set_facecolor("#FFFFFF")

        ax.set_title(title, fontsize=13.2, color="#000000", pad=9.5, fontweight="normal")

    # Shared x-axis label centered under middle panel
    mid_cx = x_starts[1] + panel_w / 2.0
    fig.text(mid_cx, 0.098, "扰动后周期 (天)", fontsize=12.8, color="#000000", ha="center", va="center")

    # Right-edge abundance strip (aligned strictly with the 12 rows)
    strip_x = x_starts[2] + panel_w + 0.008
    strip_w = 0.019
    ax_strip = fig.add_axes([strip_x, y_bot, strip_w, y_h])
    ax_strip.set_xlim(0.0, 1.0)
    ax_strip.set_ylim(-0.62, n_rows - 0.42)
    ax_strip.axis("off")

    sq_h = 0.85
    for r in range(n_rows):
        y_center = n_rows - 1 - r
        c = strip_cmap(float(abundance_norm[r]))
        rect = Rectangle(
            (0.0, y_center - sq_h / 2.0),
            1.0, sq_h,
            facecolor=c,
            edgecolor="#FFFFFF",
            linewidth=0.8,
            zorder=2,
        )
        ax_strip.add_patch(rect)

    # ── Right Legend Area ────────────────────────────────────────────────────
    # 1) Diverging horizontal colorbar (top-right)
    cb_x, cb_y, cb_w, cb_h = 0.718, 0.654, 0.216, 0.052
    cax = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cax.imshow(grad, aspect="auto", cmap=div_cmap, extent=[-8, 8, 0, 1])
    cax.set_yticks([])
    cax.set_xticks([-8, -4, 0, 4, 8])
    cax.set_xticklabels(["1/256", "1/16", "0", "16", "256"], fontsize=11.6, color="#000000")
    cax.tick_params(axis="x", which="both", length=4.5, width=1.15, color="#000000", pad=3.5, direction="out")
    for sp in ("top", "right", "left", "bottom"):
        cax.spines[sp].set_visible(False)

    fig.text(cb_x + cb_w / 2.0, cb_y + cb_h + 0.046, "相对基线倍比变化", fontsize=12.6, color="#000000", ha="center", va="center")

    # 2) Unit abundance discrete swatch legend (bottom-right, left column)
    ax_leg = fig.add_axes([0.698, 0.195, 0.285, 0.345])
    ax_leg.set_xlim(0.0, 1.0)
    ax_leg.set_ylim(0.0, 1.0)
    ax_leg.axis("off")

    ax_leg.text(0.03, 0.88, "单元占比 (%)", fontsize=12.2, color="#000000", ha="left", va="center")

    ab_labels = [">10", "10–1", "1–0.1", "0.1–0.01", "<0.01"]
    ab_colors = strip_colors[::-1]  # darkest at top (>10) to lightest at bottom (<0.01)
    sw_w, sw_h = 0.084, 0.122
    y_top = 0.68
    y_step = 0.145
    for i, (lab, col) in enumerate(zip(ab_labels, ab_colors)):
        yy = y_top - i * y_step
        ax_leg.add_patch(
            Rectangle((0.03, yy - sw_h / 2.0), sw_w, sw_h, facecolor=col, edgecolor="none")
        )
        ax_leg.text(0.140, yy, lab, fontsize=11.5, color="#000000", ha="left", va="center")

    # 3) FDR (%) bubble size legend (bottom-right, right column)
    ax_leg.text(0.56, 0.88, "FDR (%)", fontsize=12.2, color="#000000", ha="left", va="center")

    fdr_items = [
        ("10", 26.0, 0.67),
        ("1", 88.0, 0.49),
        ("0.1", 235.0, 0.28),
    ]
    for lab, area, yy in fdr_items:
        ax_leg.scatter([0.61], [yy], s=area, c="#000000", edgecolors="none", zorder=3)
        ax_leg.text(0.700, yy, lab, fontsize=11.5, color="#000000", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
