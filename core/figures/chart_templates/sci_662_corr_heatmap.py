# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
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


def _build_theme():
    """Return diverging colormap and two categorical colors, respecting theme env overrides."""
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        c_grp1 = cmap(0.18)
        c_grp2 = cmap(0.82)
        c_grp1_txt = c_grp1
        c_grp2_txt = "#5C6168"
        return cmap, c_grp1, c_grp2, c_grp1_txt, c_grp2_txt

    if pal_env or custom_env:
        pal = get_palette("auto")
        c_low = pal[0]
        c_high = pal[1] if len(pal) > 1 else "#D62728"
        cmap = LinearSegmentedColormap.from_list(
            "custom_div", [c_low, "#F7F7F7", c_high], N=256
        )
        return cmap, c_low, c_high, c_low, c_high

    # Exact reference diverging colormap sampled from Fig 2
    stops = [
        (0.00, "#84898D"),
        (0.12, "#AEB3B9"),
        (0.25, "#C7CAD1"),
        (0.37, "#E1E2E7"),
        (0.50, "#FCFCFE"),
        (0.63, "#EAD2D2"),
        (0.75, "#D9A99F"),
        (0.88, "#C2715E"),
        (1.00, "#AC4023"),
    ]
    cmap = LinearSegmentedColormap.from_list("ref_corr_div", stops, N=256)
    return cmap, "#005D96", "#95999D", "#2B368B", "#8E9296"


def _draw_heatmap(ax, data, xlabels, ylabels, cmap, norm, stars=None,
                  show_grid=True, grid_color="#8C8F94", grid_lw=0.7,
                  title="", title_pad=7, label_fs=9.5, star_fs=16.5, star_dy=-0.04,
                  title_fs=12.5):
    """Draw a clean square correlation matrix heatmap with optional internal gridlines and asterisks."""
    n_rows, n_cols = data.shape
    ax.imshow(data, cmap=cmap, norm=norm, aspect="equal", interpolation="nearest")
    ax.set_xlim(-0.5, n_cols - 0.5)
    ax.set_ylim(n_rows - 0.5, -0.5)

    if show_grid:
        for i in range(n_rows + 1):
            ax.axhline(i - 0.5, color=grid_color, lw=grid_lw, zorder=3)
        for j in range(n_cols + 1):
            ax.axvline(j - 0.5, color=grid_color, lw=grid_lw, zorder=3)
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color(grid_color)
            sp.set_linewidth(grid_lw)
    else:
        for sp in ax.spines.values():
            sp.set_visible(False)

    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(xlabels, rotation=90, ha="center", va="top", fontsize=label_fs,
                       color="#1A1A1A", linespacing=1.08)
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(ylabels, ha="right", va="center", fontsize=label_fs,
                       color="#1A1A1A", linespacing=1.08)
    ax.tick_params(axis="both", length=0, pad=4)

    if title:
        ax.set_title(title, fontsize=title_fs, pad=title_pad, color="#1A1A1A", fontweight="normal")

    if stars:
        for (r, c) in stars:
            ax.text(c, r - star_dy, "*", ha="center", va="center",
                    fontsize=star_fs, color="#1A1A1A", fontweight="normal", zorder=4)


def _beeswarm_offsets(values, dx=0.048, jitter_seed=7):
    """Deterministic centered horizontal swarm layout per discrete integer level."""
    rng = np.random.default_rng(jitter_seed)
    xs = np.zeros(len(values), dtype=float)
    ys = np.array(values, dtype=float)
    for lvl in sorted(np.unique(ys)):
        idx = np.where(ys == lvl)[0]
        k = len(idx)
        offsets = (np.arange(k) - (k - 1) / 2.0) * dx
        # keep subtle deterministic horizontal alignment
        xs[idx] = offsets + rng.uniform(-0.002, 0.002, size=k)
    return xs, ys


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, c_grp1, c_grp2, c_grp1_txt, c_grp2_txt = _build_theme()
    norm = Normalize(vmin=-1.0, vmax=1.0)

    # Exact reference aspect ratio: 2917 / 3576 = 0.8157
    fig = plt.figure(figsize=(8.16, 10.0), facecolor="#FFFFFF")

    # Invisible full-canvas border anchor so bbox_inches="tight" preserves exact aspect ratio
    fig.patches.append(
        Rectangle((0.0, 0.0), 1.0, 1.0, transform=fig.transFigure,
                  fill=False, edgecolor="#FFFFFF", linewidth=0.2, alpha=0.02, clip_on=False)
    )

    # ------------------------------------------------------------------
    # Panel A: Tall 2-column correlation heatmap (2x2 top + 4 x 12 groups)
    # ------------------------------------------------------------------
    col_x0 = 0.125
    cell_w = 0.0172
    grid_w = 2 * cell_w  # 0.0344
    cell_h = 0.0148
    grp_gap = 0.0072
    y_top = 0.970

    # Top 2x2 sub-block
    top2_data = np.array([
        [1.00, 0.00],
        [0.00, 1.00],
    ])
    ax_a_top = fig.add_axes([col_x0, y_top - 2 * cell_h, grid_w, 2 * cell_h])
    ax_a_top.imshow(top2_data, cmap=cmap, norm=norm, aspect="auto", interpolation="nearest")
    ax_a_top.set_xlim(-0.5, 1.5)
    ax_a_top.set_ylim(1.5, -0.5)
    for i in range(3):
        ax_a_top.axhline(i - 0.5, color="#8C8F94", lw=0.6)
    for j in range(3):
        ax_a_top.axvline(j - 0.5, color="#8C8F94", lw=0.6)
    ax_a_top.set_xticks([])
    ax_a_top.set_yticks([0, 1])
    ax_a_top.set_yticklabels(["扰动等级", "运行时长"], fontsize=7.6, color="#1A1A1A")
    ax_a_top.tick_params(axis="y", length=0, pad=3)
    for sp in ax_a_top.spines.values():
        sp.set_visible(False)

    sub_labels = [
        "总信号", "分项 G1", "分项 G2", "分项 G3", "分项 M",
        "分项 A1", "分项 A2", "耦合 C0", "耦合 C1", "耦合 C2",
        "耦合 C3", "耦合 C4",
    ]

    # Four 12x2 correlation blocks: (group_title, matrix, bold_rows, stars_list)
    groups_a = [
        (
            "模块 B",
            np.array([
                [-0.14,  0.14],
                [-0.04,  0.24],
                [-0.12,  0.18],
                [-0.02,  0.02],
                [-0.02, -0.06],
                [-0.02,  0.08],
                [-0.02,  0.02],
                [-0.04,  0.08],
                [-0.04,  0.08],
                [-0.12,  0.24],
                [-0.14,  0.22],
                [-0.10,  0.16],
            ]),
            {0, 2, 9, 10, 11},
            [(0, 0), (2, 0), (9, 0), (9, 1), (10, 0), (10, 1), (11, 0), (11, 1)],
        ),
        (
            "模块 C",
            np.array([
                [-0.14,  0.24],
                [-0.12,  0.28],
                [-0.16,  0.32],
                [ 0.02,  0.04],
                [-0.02,  0.16],
                [-0.04,  0.06],
                [ 0.02, -0.02],
                [ 0.02,  0.04],
                [-0.10,  0.24],
                [-0.08,  0.20],
                [-0.14,  0.28],
                [-0.12,  0.26],
            ]),
            {0, 1, 2, 8, 9, 10, 11},
            [(0, 0), (0, 1), (1, 0), (1, 1), (2, 0), (2, 1),
             (8, 0), (8, 1), (9, 1), (10, 0), (10, 1), (11, 0), (11, 1)],
        ),
        (
            "模块 D",
            np.array([
                [-0.02,  0.38],
                [-0.04,  0.34],
                [-0.04,  0.32],
                [-0.02, -0.14],
                [-0.04, -0.06],
                [-0.02, -0.04],
                [-0.04, -0.08],
                [ 0.02,  0.04],
                [-0.02,  0.40],
                [-0.02,  0.22],
                [-0.02,  0.42],
                [-0.02,  0.38],
            ]),
            set(),
            [(0, 1), (1, 1), (2, 1), (8, 1), (10, 1), (11, 1)],
        ),
        (
            "综合特征\nS组",
            np.array([
                [-0.12,  0.02],
                [-0.06, -0.02],
                [-0.04,  0.18],
                [-0.02, -0.06],
                [-0.04, -0.08],
                [-0.02, -0.04],
                [-0.04, -0.04],
                [-0.02,  0.04],
                [-0.14,  0.04],
                [-0.04, -0.06],
                [-0.12, -0.04],
                [-0.02,  0.02],
            ]),
            {0, 1, 8, 10},
            [(0, 0), (8, 0), (10, 0)],
        ),
    ]

    cur_top = y_top - 2 * cell_h - grp_gap
    for g_idx, (g_name, g_mat, bold_rows, g_stars) in enumerate(groups_a):
        gh = 12 * cell_h
        gy0 = cur_top - gh
        ax_g = fig.add_axes([col_x0, gy0, grid_w, gh])
        ax_g.imshow(g_mat, cmap=cmap, norm=norm, aspect="auto", interpolation="nearest")
        ax_g.set_xlim(-0.5, 1.5)
        ax_g.set_ylim(11.5, -0.5)
        for i in range(13):
            ax_g.axhline(i - 0.5, color="#8C8F94", lw=0.55)
        for j in range(3):
            ax_g.axvline(j - 0.5, color="#8C8F94", lw=0.55)
        for sp in ax_g.spines.values():
            sp.set_visible(False)

        ax_g.set_yticks(np.arange(12))
        ax_g.set_yticklabels(sub_labels, fontsize=7.4, color="#1A1A1A")
        for r_idx, tick_lbl in enumerate(ax_g.get_yticklabels()):
            if r_idx in bold_rows:
                tick_lbl.set_fontweight("bold")
        ax_g.tick_params(axis="y", length=0, pad=3)

        if g_idx == len(groups_a) - 1:
            ax_g.set_xticks([0, 1])
            ax_g.set_xticklabels(["扰动等级", "运行时长"], rotation=90, ha="center", va="top",
                                 fontsize=7.6, color="#1A1A1A")
            ax_g.tick_params(axis="x", length=0, pad=3)
        else:
            ax_g.set_xticks([])

        for (r, c) in g_stars:
            ax_g.text(c, r + 0.08, "*", ha="center", va="center", fontsize=8.8, color="#1A1A1A")

        # Vertical bracket line and rotated group title to the left of the row labels
        line_x = 0.056
        fig.add_artist(plt.Line2D([line_x, line_x], [gy0 + 0.002, cur_top - 0.002],
                                  transform=fig.transFigure, color="#1A1A1A", lw=1.0))
        grp_fs = 11.2 if "\n" in g_name else 12.6
        fig.text(0.027, gy0 + gh / 2.0, g_name, rotation=90, ha="center", va="center",
                 fontsize=grp_fs, color="#1A1A1A", linespacing=1.05)

        cur_top = gy0 - grp_gap

    # ------------------------------------------------------------------
    # Panel B: 协同评估 I (5x5 symmetric)
    # ------------------------------------------------------------------
    labels_bc = ["扰动\n等级", "运行时长", "模块 C", "模块 B", "综合特征\nS组"]
    mat_b = np.array([
        [ 1.00,  0.00, -0.14, -0.26, -0.18],
        [ 0.00,  1.00,  0.14,  0.18,  0.08],
        [-0.14,  0.14,  1.00,  0.16, -0.22],
        [-0.26,  0.18,  0.16,  1.00,  0.42],
        [-0.18,  0.08, -0.22,  0.42,  1.00],
    ])
    ax_b = fig.add_axes([0.357, 0.784, 0.228, 0.186])
    _draw_heatmap(ax_b, mat_b, labels_bc, labels_bc, cmap, norm,
                  stars=[(0, 3), (3, 0), (3, 4), (4, 3)],
                  show_grid=True, title="协同评估 I", title_pad=6,
                  label_fs=9.4, star_fs=17.5, star_dy=-0.06, title_fs=13.0)

    # ------------------------------------------------------------------
    # Panel C: 协同评估 II (5x5 symmetric)
    # ------------------------------------------------------------------
    mat_c = np.array([
        [ 1.00,  0.02, -0.02, -0.32, -0.08],
        [ 0.02,  1.00, -0.04,  0.28,  0.14],
        [-0.02, -0.04,  1.00,  0.24, -0.18],
        [-0.32,  0.28,  0.24,  1.00,  0.12],
        [-0.08,  0.14, -0.18,  0.12,  1.00],
    ])
    ax_c = fig.add_axes([0.626, 0.784, 0.228, 0.186])
    _draw_heatmap(ax_c, mat_c, labels_bc, [""] * 5, cmap, norm,
                  stars=None, show_grid=True, title="协同评估 II", title_pad=6,
                  label_fs=9.4, title_fs=13.0)

    # ------------------------------------------------------------------
    # Shared diverging colorbar (top right)
    # ------------------------------------------------------------------
    cax = fig.add_axes([0.906, 0.676, 0.025, 0.294])
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.outline.set_visible(False)
    cb.set_ticks([-1.0, -0.5, 0.0, 0.5, 1.0])
    cb.set_ticklabels(["-1", "-0.5", "0", "0.5", "1"])
    cb.ax.tick_params(length=0, labelsize=11.5, pad=6, colors="#1A1A1A")

    # ------------------------------------------------------------------
    # Panel D: 协同评估 III (4x4 symmetric)
    # ------------------------------------------------------------------
    labels_d = ["扰动\n等级", "运行时长", "模块 B", "综合特征\nS组"]
    mat_d = np.array([
        [ 1.00, -0.04, -0.08, -0.08],
        [-0.04,  1.00,  0.02,  0.18],
        [-0.08,  0.02,  1.00,  0.34],
        [-0.08,  0.18,  0.34,  1.00],
    ])
    ax_d = fig.add_axes([0.360, 0.412, 0.194, 0.158])
    _draw_heatmap(ax_d, mat_d, labels_d, labels_d, cmap, norm,
                  stars=[(2, 3), (3, 2)], show_grid=True, title="协同评估 III", title_pad=6,
                  label_fs=9.4, star_fs=17.5, star_dy=-0.06, title_fs=13.0)

    # ------------------------------------------------------------------
    # Panel E: 协同评估 IV (6x6 symmetric, no internal gridlines)
    # ------------------------------------------------------------------
    labels_e = ["扰动\n等级", "运行时长", "综合特征\nS组", "模块 B", "模块 C", "模块 D"]
    mat_e = np.array([
        [ 1.00,  0.00,  0.14,  0.12,  0.00,  0.00],
        [ 0.00,  1.00, -0.06, -0.02,  0.22,  0.44],
        [ 0.14, -0.06,  1.00,  0.04, -0.04,  0.00],
        [ 0.12, -0.02,  0.04,  1.00,  0.56,  0.16],
        [ 0.00,  0.22, -0.04,  0.56,  1.00,  0.44],
        [ 0.00,  0.44,  0.00,  0.16,  0.44,  1.00],
    ])
    ax_e = fig.add_axes([0.748, 0.368, 0.242, 0.198])
    _draw_heatmap(ax_e, mat_e, labels_e, labels_e, cmap, norm,
                  stars=[(1, 5), (5, 1), (3, 4), (4, 3), (4, 5), (5, 4)],
                  show_grid=False, title="协同评估 IV", title_pad=6,
                  label_fs=9.4, star_fs=14.0, star_dy=-0.06, title_fs=13.0)

    # ------------------------------------------------------------------
    # Panel F: Discrete beeswarm comparison (综合指数)
    # ------------------------------------------------------------------
    ax_f = fig.add_axes([0.323, 0.024, 0.184, 0.216])
    vals_g1 = np.array([2]*4 + [3]*11 + [4]*8 + [5]*6 + [6]*4, dtype=float)
    vals_g2 = np.array([2]*7 + [3]*9 + [4]*7 + [5]*9 + [6]*1, dtype=float)

    ox1, oy1 = _beeswarm_offsets(vals_g1, dx=0.068, jitter_seed=11)
    ox2, oy2 = _beeswarm_offsets(vals_g2, dx=0.068, jitter_seed=23)

    ax_f.scatter(0.0 + ox1, oy1, s=21, color=c_grp1, edgecolors="none", zorder=3)
    ax_f.scatter(1.0 + ox2, oy2, s=21, color=c_grp2, edgecolors="none", zorder=3)

    # Dashed median lines
    ax_f.hlines(4.0, -0.36, 0.36, colors="#1A1A1A", linestyles=(0, (3.2, 2.0)), linewidth=1.9, zorder=5)
    ax_f.hlines(3.5, 0.64, 1.36, colors="#1A1A1A", linestyles=(0, (3.2, 2.0)), linewidth=1.9, zorder=5)

    # Significance bracket and p-value
    ax_f.plot([0.0, 1.0], [7.0, 7.0], color="#1A1A1A", lw=1.1, zorder=4)
    ax_f.text(0.5, 7.22, "0.5355", ha="center", va="bottom", fontsize=7.8, color="#1A1A1A")

    ax_f.set_xlim(-0.66, 1.66)
    ax_f.set_ylim(0.0, 8.0)
    ax_f.set_yticks([0, 2, 4, 6, 8])
    ax_f.set_yticklabels(["0", "2", "4", "6", "8"], fontsize=9.8, color="#1A1A1A")
    ax_f.set_xticks([])
    ax_f.set_ylabel("综合指数", fontsize=11.5, color="#1A1A1A", labelpad=5)
    ax_f.tick_params(axis="y", length=4.5, width=1.15, colors="#1A1A1A", pad=3)
    ax_f.spines["top"].set_visible(False)
    ax_f.spines["right"].set_visible(False)
    ax_f.spines["left"].set_linewidth(1.2)
    ax_f.spines["bottom"].set_linewidth(1.2)
    ax_f.spines["left"].set_color("#1A1A1A")
    ax_f.spines["bottom"].set_color("#1A1A1A")

    # Right-side group legend text matching reference style
    fig.text(0.520, 0.228, "≤5 年", fontsize=12.2, fontweight="bold", color=c_grp1_txt, va="center")
    fig.text(0.520, 0.197, ">5 年", fontsize=12.2, fontweight="bold", color=c_grp2_txt, va="center")

    # ------------------------------------------------------------------
    # Panel letters A - F
    # ------------------------------------------------------------------
    letter_kw = dict(fontsize=13.5, fontweight="bold", color="#1A1A1A", va="top", ha="left")
    fig.text(0.012, 0.992, "A", **letter_kw)
    fig.text(0.224, 0.992, "B", **letter_kw)
    fig.text(0.598, 0.992, "C", **letter_kw)
    fig.text(0.224, 0.590, "D", **letter_kw)
    fig.text(0.598, 0.590, "E", **letter_kw)
    fig.text(0.224, 0.268, "F", **letter_kw)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
