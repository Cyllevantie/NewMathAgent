# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap, to_rgb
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


def _hex_blend(c_light, c_mid, c_dark, name="custom"):
    return LinearSegmentedColormap.from_list(name, [c_light, c_mid, c_dark], N=256)


def _lighten(color, amount=0.82):
    r, g, b = to_rgb(color)
    return (r + (1.0 - r) * amount, g + (1.0 - g) * amount, b + (1.0 - b) * amount)


def _darken(color, amount=0.30):
    r, g, b = to_rgb(color)
    return (r * (1.0 - amount), g * (1.0 - amount), b * (1.0 - amount))


def _resolve_theme():
    """Return colors and colormaps honoring NMA_FIG_PALETTE / CUSTOM_COLORS / CMAP."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal.extend(pal)
        grp_colors = [pal[0], pal[1], pal[2], pal[3]]
        tp_color = pal[1]
        fp_color = pal[0]
        venn_l_outer = _lighten(pal[0], 0.55)
        venn_l_inner = _darken(pal[0], 0.10)
        venn_r_outer = _lighten(pal[3], 0.55)
        venn_r_inner = _darken(pal[3], 0.10)
        if cmap_env:
            base_cmap = plt.get_cmap(cmap_env)
            cmap_tp = base_cmap
            cmap_fp = base_cmap
            cmap_c = base_cmap
            cmap_d = base_cmap
        else:
            cmap_tp = _hex_blend("#F4F6F9", _lighten(pal[1], 0.35), _darken(pal[1], 0.32), "tp_re")
            cmap_fp = _hex_blend("#F8F4F4", _lighten(pal[0], 0.38), _darken(pal[0], 0.32), "fp_re")
            cmap_c = _hex_blend("#F7F9FC", _lighten(pal[2], 0.35), _darken(pal[2], 0.25), "c_re")
            cmap_d = _hex_blend("#F3EFEA", _lighten(pal[3], 0.35), _darken(pal[3], 0.32), "d_re")
    else:
        grp_colors = ["#C00000", "#1E449A", "#0D7D2D", "#80501A"]
        tp_color = "#2B487E"
        fp_color = "#8C3024"
        venn_l_outer = "#DF9F96"
        venn_l_inner = "#C85A52"
        venn_r_outer = "#B898BF"
        venn_r_inner = "#9C4681"
        if cmap_env:
            base_cmap = plt.get_cmap(cmap_env)
            cmap_tp = base_cmap
            cmap_fp = base_cmap
            cmap_c = base_cmap
            cmap_d = base_cmap
        else:
            cmap_tp = LinearSegmentedColormap.from_list(
                "tp_orig",
                ["#F7F7F8", "#CDCCCF", "#A4ABBF", "#6D7B9D", "#3B4A73", "#111A44"],
                N=256,
            )
            cmap_fp = LinearSegmentedColormap.from_list(
                "fp_orig",
                ["#FFFFFF", "#F4EFEF", "#D5B8B3", "#B5817A", "#8C3024", "#5B0E08"],
                N=256,
            )
            cmap_c = LinearSegmentedColormap.from_list(
                "c_orig",
                ["#F6F8FC", "#DAE3F0", "#A6B9D8", "#6B8EC2", "#3A64A4", "#1F4483"],
                N=256,
            )
            cmap_d = LinearSegmentedColormap.from_list(
                "d_orig",
                ["#F2EFE9", "#DFD7C8", "#BBA990", "#9F8562", "#846B47", "#675031"],
                N=256,
            )

    return {
        "grp_colors": grp_colors,
        "tp_color": tp_color,
        "fp_color": fp_color,
        "venn_l_outer": venn_l_outer,
        "venn_l_inner": venn_l_inner,
        "venn_r_outer": venn_r_outer,
        "venn_r_inner": venn_r_inner,
        "cmap_tp": cmap_tp,
        "cmap_fp": cmap_fp,
        "cmap_c": cmap_c,
        "cmap_d": cmap_d,
    }


def _luminance(rgba):
    r, g, b = rgba[:3]
    return 0.299 * r + 0.587 * g + 0.114 * b


def _build_panel_a_matrices():
    tp = np.array([
        [1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.44, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.37, 0.31, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.48, 0.35, 0.33, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.52, 0.39, 0.36, 0.65, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.50, 0.37, 0.35, 0.62, 0.72, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.52, 0.38, 0.36, 0.63, 0.74, 0.79, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.45, 0.32, 0.30, 0.56, 0.58, 0.56, 0.57, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.50, 0.36, 0.34, 0.60, 0.67, 0.64, 0.65, 0.64, 1.00, 0.00, 0.00, 0.00, 0.00],
        [0.49, 0.35, 0.33, 0.59, 0.66, 0.67, 0.67, 0.61, 0.71, 1.00, 0.00, 0.00, 0.00],
        [0.50, 0.36, 0.34, 0.60, 0.67, 0.68, 0.70, 0.63, 0.72, 0.80, 1.00, 0.00, 0.00],
        [0.37, 0.27, 0.26, 0.46, 0.48, 0.45, 0.46, 0.39, 0.45, 0.44, 0.45, 1.00, 0.00],
        [0.35, 0.26, 0.26, 0.42, 0.44, 0.43, 0.43, 0.37, 0.42, 0.42, 0.42, 0.46, 1.00],
    ], dtype=float)

    fp = np.array([
        [1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.01, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.01, 0.01, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.01, 0.01, 0.01, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.02, 0.01, 0.01, 0.04, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.02, 0.01, 0.01, 0.03, 0.08, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.01, 0.01, 0.01, 0.03, 0.07, 0.12, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.01, 0.01, 0.01, 0.03, 0.05, 0.04, 0.03, 1.00, 0.00, 0.00, 0.00, 0.00, 0.00],
        [0.02, 0.01, 0.01, 0.06, 0.34, 0.16, 0.13, 0.07, 1.00, 0.00, 0.00, 0.00, 0.00],
        [0.02, 0.01, 0.01, 0.05, 0.21, 0.23, 0.19, 0.05, 0.25, 1.00, 0.00, 0.00, 0.00],
        [0.01, 0.01, 0.01, 0.04, 0.19, 0.21, 0.22, 0.04, 0.23, 0.34, 1.00, 0.00, 0.00],
        [0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 1.00, 0.00],
        [0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01, 0.02, 1.00],
    ], dtype=float)
    return tp, fp


def _draw_tri_heatmap(fig, ax, mat, cmap, title, labels, label_colors, draw_brackets=False, grp_info=None):
    n = mat.shape[0]
    masked = np.ma.array(mat, mask=np.triu(np.ones((n, n), dtype=bool), k=1))
    cmap_copy = cmap.copy()
    cmap_copy.set_bad(color="#FFFFFF")

    im = ax.imshow(masked, cmap=cmap_copy, vmin=0.0, vmax=1.0, aspect="equal", interpolation="nearest")

    # Crisp thin white grid lines inside lower triangle
    for i in range(n):
        for j in range(i + 1):
            rect = patches.Rectangle(
                (j - 0.5, i - 0.5), 1.0, 1.0,
                linewidth=0.45, edgecolor="#FFFFFF", facecolor="none", zorder=2,
            )
            ax.add_patch(rect)

    ax.set_xticks(np.arange(n))
    ax.set_yticks(np.arange(n))
    ax.set_xticklabels(labels, rotation=90, fontsize=8.8, va="top", ha="center")
    ax.set_yticklabels(labels, fontsize=8.8, va="center", ha="right")
    ax.tick_params(axis="both", length=2.2, pad=2.5, width=0.6, color="#333333")

    for tick_label, col in zip(ax.get_xticklabels(), label_colors):
        tick_label.set_color(col)
    for tick_label, col in zip(ax.get_yticklabels(), label_colors):
        tick_label.set_color(col)

    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(False)

    ax.set_title(title, fontsize=12.5, pad=8, color="#1A1A1A", fontweight="normal")

    # Inset horizontal colorbar in upper-right empty triangle
    cax = ax.inset_axes([0.52, 0.80, 0.42, 0.068])
    cb = fig.colorbar(im, cax=cax, orientation="horizontal", ticks=[0, 1])
    cb.outline.set_linewidth(0.45)
    cb.outline.set_edgecolor("#444444")
    cb.ax.tick_params(labelsize=8.6, length=0, pad=2.0)
    cb.ax.set_xticklabels(["0", "1"], color="#1A1A1A")
    cax.set_title("杰卡德指数", fontsize=9.2, pad=4.0, color="#1A1A1A")

    # Group brackets on the left of the first heatmap
    if draw_brackets and grp_info:
        for name, i0, i1, col in grp_info:
            x_b = -0.34
            y_top = i0 - 0.35
            y_bot = i1 + 0.35
            y_mid = 0.5 * (y_top + y_bot)
            ax.plot(
                [x_b, x_b - 0.025, x_b - 0.025, x_b],
                [y_top, y_top, y_bot, y_bot],
                transform=ax.get_yaxis_transform(),
                color="#333333", lw=0.75, clip_on=False,
            )
            ax.plot(
                [x_b - 0.025, x_b - 0.048],
                [y_mid, y_mid],
                transform=ax.get_yaxis_transform(),
                color="#333333", lw=0.75, clip_on=False,
            )
            ax.text(
                x_b - 0.062, y_mid, name,
                transform=ax.get_yaxis_transform(),
                color=col, fontsize=9.2, ha="right", va="center",
                fontweight="normal", clip_on=False,
            )


def _draw_panel_b(fig, theme):
    # Top ellipse diagram axes
    ax_v = fig.add_axes([0.605, 0.768, 0.388, 0.200])
    ax_v.set_xlim(0.0, 1.0)
    ax_v.set_ylim(0.0, 1.0)
    ax_v.axis("off")

    # Titles above overlapping ellipses
    ax_v.text(0.24, 0.86, "短序列模式", ha="center", va="bottom", fontsize=10.5, color="#1A1A1A")
    ax_v.text(0.24, 0.74, "(方法A1 短窗 200x)", ha="center", va="bottom", fontsize=8.6, color="#2C2C2C")
    ax_v.text(0.56, 0.86, "长序列模式", ha="center", va="bottom", fontsize=10.5, color="#1A1A1A")
    ax_v.text(0.56, 0.74, "(方法B1 长窗 60x)", ha="center", va="bottom", fontsize=8.6, color="#2C2C2C")

    # Four overlapping ellipses (outer = raw signals, inner = call set)
    e_lo = patches.Ellipse((0.28, 0.45), 0.45, 0.35, facecolor=theme["venn_l_outer"], alpha=0.78, edgecolor="none", zorder=1)
    e_ro = patches.Ellipse((0.52, 0.45), 0.45, 0.35, facecolor=theme["venn_r_outer"], alpha=0.78, edgecolor="none", zorder=1)
    e_li = patches.Ellipse((0.32, 0.45), 0.31, 0.25, facecolor=theme["venn_l_inner"], alpha=0.78, edgecolor="none", zorder=2)
    e_ri = patches.Ellipse((0.48, 0.45), 0.31, 0.25, facecolor=theme["venn_r_inner"], alpha=0.78, edgecolor="none", zorder=2)
    for e in (e_lo, e_ro, e_li, e_ri):
        ax_v.add_patch(e)

    # Region labels
    for txt, xp in [("S4", 0.145), ("S2", 0.275), ("S1", 0.40), ("S3", 0.525), ("S5", 0.652)]:
        ax_v.text(xp, 0.45, txt, ha="center", va="center", fontsize=9.8, color="#FFFFFF", fontweight="normal", zorder=4)

    # Legend on the right of the ellipses
    c_call = patches.Ellipse((0.79, 0.57), 0.044, 0.115, facecolor="#8E8E8E", edgecolor="none")
    c_raw = patches.Ellipse((0.79, 0.34), 0.044, 0.115, facecolor="#E4E4E4", edgecolor="none")
    ax_v.add_patch(c_call)
    ax_v.add_patch(c_raw)
    ax_v.text(0.825, 0.57, "判定集合", ha="left", va="center", fontsize=8.8, color="#1A1A1A")
    ax_v.text(0.825, 0.34, "原始信号", ha="left", va="center", fontsize=8.8, color="#1A1A1A")

    # Bracket beneath S2-S1-S3 -> 高置信度
    ax_v.plot([0.275, 0.275, 0.525, 0.525], [0.27, 0.21, 0.21, 0.27], color="#222222", lw=0.75)
    ax_v.plot([0.40, 0.40], [0.21, 0.135], color="#222222", lw=0.75)
    ax_v.text(0.40, 0.105, "高置信度", ha="center", va="top", fontsize=9.8, color="#1A1A1A")

    # Bottom stacked bar charts (single unified axis for perfect y alignment)
    ax_b = fig.add_axes([0.655, 0.558, 0.335, 0.198])

    x_left = np.array([0.0, 1.0, 2.0, 3.0, 4.0])
    tp_left = np.array([141, 21, 90, 20, 24], dtype=float)
    fp_left = np.array([0, 4, 20, 30, 114], dtype=float)
    top_tags_l = ["S1", "S2", "S3", "S4", "S5"]
    xlabels_l = ["短判&长判", "短判&长信", "长判&短信", "仅短判", "仅长判"]

    x_right = np.array([6.05, 7.05, 8.05])
    tp_right = np.array([89, 20, 24], dtype=float)
    fp_right = np.array([2, 10, 11], dtype=float)
    top_tags_r = ["S3'", "S4'", "S5'"]
    xlabels_r = ["长判&短信'", "仅短判'", "仅长判'"]

    bw = 0.78
    ax_b.bar(x_left, tp_left, width=bw, color=theme["tp_color"], edgecolor="none", zorder=2)
    ax_b.bar(x_left, fp_left, width=bw, bottom=tp_left, color=theme["fp_color"], edgecolor="none", zorder=2)
    ax_b.bar(x_right, tp_right, width=bw, color=theme["tp_color"], edgecolor="none", zorder=2)
    ax_b.bar(x_right, fp_right, width=bw, bottom=tp_right, color=theme["fp_color"], edgecolor="none", zorder=2)

    for xi, tot, tag in zip(x_left, tp_left + fp_left, top_tags_l):
        ax_b.text(xi, tot + 4.5, tag, ha="center", va="bottom", fontsize=9.2, color="#1A1A1A")
    for xi, tot, tag in zip(x_right, tp_right + fp_right, top_tags_r):
        ax_b.text(xi, tot + 4.5, tag, ha="center", va="bottom", fontsize=9.2, color="#1A1A1A")

    # Subtle shaded arrow between left and right bar groups
    arrow = patches.FancyArrowPatch(
        (4.62, 66), (5.50, 66),
        arrowstyle="Simple,tail_width=7.5,head_width=15,head_length=8.5",
        facecolor="#5C5C5C", edgecolor="none", zorder=3,
    )
    ax_b.add_patch(arrow)

    ax_b.set_xlim(-0.55, 8.65)
    ax_b.set_ylim(0, 165)
    ax_b.set_yticks([0, 50, 100, 150])
    ax_b.set_ylabel("正例与假例数量", fontsize=9.4, color="#1A1A1A", labelpad=5)

    all_x = np.concatenate([x_left, x_right])
    all_lbl = xlabels_l + xlabels_r
    ax_b.set_xticks(all_x)
    ax_b.set_xticklabels(all_lbl, rotation=38, ha="right", rotation_mode="anchor", fontsize=8.4, color="#1A1A1A")
    ax_b.tick_params(axis="y", labelsize=8.8, length=3, width=0.7, color="#333333")
    ax_b.tick_params(axis="x", length=2.5, width=0.7, color="#333333", pad=2.0)

    ax_b.spines["top"].set_visible(False)
    ax_b.spines["right"].set_visible(False)
    ax_b.spines["bottom"].set_visible(False)
    ax_b.spines["left"].set_linewidth(0.75)
    ax_b.spines["left"].set_color("#333333")
    # Two separate bottom baseline segments matching original layout
    ax_b.plot([-0.55, 4.55], [0, 0], color="#333333", lw=0.9, clip_on=False, zorder=4)
    ax_b.plot([5.55, 8.58], [0, 0], color="#333333", lw=0.9, clip_on=False, zorder=4)


def _draw_panel_c(fig, theme):
    counts = np.array([
        [8, 2, 38, 9, 18],
        [10, 6, 23, 8, 4],
        [54, 10, 17, 2, 2],
        [69, 3, 11, 0, 0],
        [50, 0, 36, 5, 12],
        [52, 8, 28, 7, 3],
        [39, 13, 25, 7, 9],
        [132, 20, 76, 19, 19],
        [9, 1, 13, 0, 5],
    ], dtype=float)

    cell_texts = [
        ["8", "2", "38", "9(10)", "18"],
        ["10", "6", "23(24)", "8", "4"],
        ["54", "10", "17", "2", "2"],
        ["69", "3", "11", "0", "0"],
        ["50", "0", "36", "5", "12"],
        ["52", "8", "28", "7", "3"],
        ["39", "13", "25(26)", "7(8)", "9"],
        ["132", "20", "76(77)", "19(20)", "19"],
        ["9", "1", "13", "0", "5"],
    ]

    # Column-wise percentages within each of the 3 stratification blocks
    pct = np.zeros_like(counts)
    for r0, r1 in ((0, 4), (4, 7), (7, 9)):
        sub = counts[r0:r1]
        col_sum = sub.sum(axis=0, keepdims=True)
        pct[r0:r1] = np.where(col_sum > 0, sub / col_sum, 0.0)

    ax = fig.add_axes([0.185, 0.165, 0.205, 0.268])
    cmap_c = theme["cmap_c"]
    im = ax.imshow(pct, cmap=cmap_c, vmin=0.0, vmax=1.0, aspect="auto", interpolation="nearest")

    n_rows, n_cols = pct.shape
    for i in range(n_rows):
        for j in range(n_cols):
            rgba = cmap_c(pct[i, j])
            txt_col = "#FFFFFF" if _luminance(rgba) < 0.56 else "#222222"
            ax.text(
                j, i, cell_texts[i][j],
                ha="center", va="center", fontsize=8.5, color=txt_col, fontweight="normal",
            )

    # Outer border and block separator lines
    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_visible(True)
        ax.spines[sp].set_linewidth(0.85)
        ax.spines[sp].set_color("#222222")
    ax.axhline(3.5, color="#222222", lw=0.85)
    ax.axhline(6.5, color="#222222", lw=0.85)

    row_labels = [
        "0% < 占比 ≤ 1%",
        "1% < 占比 ≤ 3%",
        "3% < 占比 ≤ 5%",
        "5% < 占比 ≤ 16.5%",
        "长度 ≤ 1K",
        "1K < 长度 ≤ 5K",
        "长度 > 5K",
        "高唯一性区间",
        "非唯一性区间",
    ]
    ax.set_yticks(np.arange(n_rows))
    ax.set_yticklabels(row_labels, fontsize=8.6, color="#1A1A1A")
    ax.set_xticks(np.arange(n_cols))
    ax.set_xticklabels(
        ["短判&长判", "短判&长信", "长判&短信'", "仅短判'", "仅长判'"],
        rotation=38, ha="right", rotation_mode="anchor", fontsize=8.5, color="#1A1A1A",
    )
    ax.tick_params(axis="both", length=0, pad=4.0)

    # Top column headers (S1..S5') and main title
    top_headers = ["S1", "S2", "S3'\n(S3)", "S4'\n(S4)", "S5'"]
    for j, th in enumerate(top_headers):
        ax.text(j, -0.62, th, ha="center", va="bottom", fontsize=9.2, color="#1A1A1A", clip_on=False)
    ax.text(2.0, -1.78, "真正例", ha="center", va="bottom", fontsize=12.0, color="#1A1A1A", fontweight="normal", clip_on=False)

    # Left stratification group labels with vertical separator line
    groups_c = [
        ("混合占比 (%)", 0, 3),
        ("跨度长度", 4, 6),
        ("区间特性", 7, 8),
    ]
    for gname, r0, r1 in groups_c:
        ym = 0.5 * (r0 + r1)
        ax.plot([-0.68, -0.68], [r0 - 0.36, r1 + 0.36], transform=ax.get_yaxis_transform(), color="#333333", lw=0.75, clip_on=False)
        ax.text(-0.74, ym, gname, transform=ax.get_yaxis_transform(), rotation=90, ha="right", va="center", fontsize=9.2, color="#1A1A1A", clip_on=False)

    # Bottom x-axis label
    fig.text(0.288, 0.048, "支持类型", ha="center", va="center", fontsize=9.6, color="#1A1A1A")

    # Colorbar to the right
    cax = fig.add_axes([0.402, 0.215, 0.013, 0.138])
    cb = fig.colorbar(im, cax=cax, orientation="vertical", ticks=[0.0, 1.0])
    cb.outline.set_visible(False)
    cb.ax.tick_params(labelsize=8.6, length=0, pad=3.5)
    cb.ax.set_yticklabels(["0%", "100%"], color="#1A1A1A")
    cax.set_title("占比", fontsize=9.2, pad=6.0, color="#1A1A1A", loc="left")


def _draw_panel_d(fig, theme):
    m1 = np.array([
        [np.nan, 0.50, 0.60, 0.65, 0.66],
        [0.21, 0.17, 0.19, 0.19, 0.20],
        [0.42, 0.35, 0.37, 0.40, 0.40],
        [0.54, 0.43, 0.46, 0.50, 0.51],
        [0.55, 0.45, 0.50, 0.54, 0.54],
        [0.50, 0.41, 0.45, 0.48, 0.49],
    ])
    m2 = np.array([
        [np.nan, 0.50, 0.60, 0.65, 0.66],
        [0.21, 0.46, 0.55, 0.57, 0.58],
        [0.42, 0.54, 0.64, 0.67, 0.70],
        [0.54, 0.60, 0.70, 0.74, 0.77],
        [0.55, 0.62, 0.72, 0.76, 0.79],
        [0.50, 0.61, 0.71, 0.76, 0.79],
    ])
    m3 = np.array([
        [np.nan, 0.50, 0.60, 0.65, 0.66],
        [0.21, 0.59, 0.70, 0.76, 0.79],
        [0.42, 0.62, 0.72, 0.77, 0.80],
        [0.54, 0.66, 0.75, 0.79, 0.81],
        [0.55, 0.68, 0.75, 0.79, 0.81],
        [0.50, 0.65, 0.74, 0.77, 0.80],
    ])

    titles = [
        "简单交集\n(S1)",
        "原始信号找回\n(S1-3)",
        "原始信号找回\n与单平台支持\n(S1, 2, 3', 4', 5')",
    ]
    xs = [0.505, 0.675, 0.845]
    w, h, y0 = 0.138, 0.268, 0.122

    ylabels = ["0x", "50x", "100x", "200x", "300x", "432x"]
    xlabels = ["0x", "30x", "60x", "90x", "104x"]
    cmap_d = theme["cmap_d"].copy()
    cmap_d.set_bad(color="#FFFFFF")

    vmin, vmax = 0.15, 0.84
    norm_fn = lambda val: np.clip((val - vmin) / (vmax - vmin), 0.0, 1.0)

    for idx, (mat, ttl, xp) in enumerate(zip([m1, m2, m3], titles, xs)):
        ax = fig.add_axes([xp, y0, w, h])
        masked = np.ma.masked_invalid(mat)
        ax.imshow(masked, cmap=cmap_d, vmin=vmin, vmax=vmax, aspect="auto", interpolation="nearest")

        n_r, n_c = mat.shape
        for i in range(n_r):
            for j in range(n_c):
                val = mat[i, j]
                if np.isnan(val):
                    continue
                rect = patches.Rectangle(
                    (j - 0.5, i - 0.5), 1.0, 1.0,
                    linewidth=0.55, edgecolor="#FFFFFF", facecolor="none", zorder=2,
                )
                ax.add_patch(rect)
                rgba = cmap_d(norm_fn(val))
                txt_col = "#FFFFFF" if _luminance(rgba) < 0.62 else "#262626"
                ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=8.6, color=txt_col, zorder=3)

        # Separator lines for single-mode baselines (row 0 and col 0)
        ax.axhline(0.5, color="#1A1A1A", lw=0.95, zorder=4)
        ax.axvline(0.5, color="#1A1A1A", lw=0.95, zorder=4)

        # Highlighted benchmark cell: (200x, 60x) -> (row=3, col=2)
        hi_rect = patches.Rectangle(
            (2 - 0.5, 3 - 0.5), 1.0, 1.0,
            linewidth=1.15, edgecolor="#111111", facecolor="none", zorder=5,
        )
        ax.add_patch(hi_rect)

        for sp in ("top", "right", "bottom", "left"):
            ax.spines[sp].set_visible(True)
            ax.spines[sp].set_linewidth(0.85)
            ax.spines[sp].set_color("#222222")

        ax.set_xticks(np.arange(n_c))
        ax.set_xticklabels(xlabels, fontsize=8.6, color="#1A1A1A")
        ax.set_yticks(np.arange(n_r))
        ax.set_yticklabels(ylabels, fontsize=8.6, color="#1A1A1A")
        ax.tick_params(axis="both", length=2.2, width=0.65, color="#222222", pad=2.5)
        ax.set_xlabel("长窗模式", fontsize=9.4, color="#1A1A1A", labelpad=5.5)
        if idx == 0:
            ax.set_ylabel("短窗模式", fontsize=9.4, color="#1A1A1A", labelpad=5.5)

        ax.set_title(ttl, fontsize=10.4, color="#1A1A1A", pad=12 if idx < 2 else 10, linespacing=1.22)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    theme = _resolve_theme()
    fig = plt.figure(figsize=(15.33, 10.0), facecolor="#FFFFFF")

    # Invisible corner anchors to preserve exact target aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.996, ".", color="#FFFFFF", fontsize=1)
    fig.text(0.998, 0.002, ".", color="#FFFFFF", fontsize=1)

    # Panel labels (A, B, C, D)
    panel_lbl_kw = dict(fontsize=14.0, fontweight="bold", color="#111111", ha="left", va="top")
    fig.text(0.008, 0.985, "A", **panel_lbl_kw)
    fig.text(0.605, 0.985, "B", **panel_lbl_kw)
    fig.text(0.008, 0.455, "C", **panel_lbl_kw)
    fig.text(0.452, 0.455, "D", **panel_lbl_kw)

    # Panel A: Dual lower-triangular Jaccard heatmaps
    tp_mat, fp_mat = _build_panel_a_matrices()
    gc = theme["grp_colors"]
    method_labels = [
        "方法A1", "方法A2", "方法A3",
        "方法B1", "方法B2", "方法B3", "方法B4",
        "方法C1", "方法C2", "方法C3", "方法C4",
        "方法D1", "方法D2",
    ]
    label_colors = (
        [gc[0]] * 3
        + [gc[1]] * 4
        + [gc[2]] * 4
        + [gc[3]] * 2
    )
    grp_info = [
        ("短窗组", 0, 2, gc[0]),
        ("长窗组", 3, 6, gc[1]),
        ("连续组", 7, 10, gc[2]),
        ("定向组", 11, 12, gc[3]),
    ]

    ax_a1 = fig.add_axes([0.125, 0.598, 0.195, 0.298])
    ax_a2 = fig.add_axes([0.400, 0.598, 0.195, 0.298])
    _draw_tri_heatmap(fig, ax_a1, tp_mat, theme["cmap_tp"], "真正例", method_labels, label_colors, draw_brackets=True, grp_info=grp_info)
    _draw_tri_heatmap(fig, ax_a2, fp_mat, theme["cmap_fp"], "假正例", method_labels, label_colors, draw_brackets=False)

    # Panel B: Venn diagram + stacked TP/FP bar charts
    _draw_panel_b(fig, theme)

    # Panel C: Stratified TP heatmap
    _draw_panel_c(fig, theme)

    # Panel D: Three depth-combination recall heatmaps
    _draw_panel_d(fig, theme)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
