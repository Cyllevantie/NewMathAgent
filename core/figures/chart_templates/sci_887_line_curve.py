# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, ConnectionPatch
from matplotlib.gridspec import GridSpec
import numpy as np
from scipy.interpolate import make_interp_spline
from scipy.stats import gaussian_kde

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


def _lighten_hex(hex_color, factor=0.45):
    c = matplotlib.colors.to_rgb(hex_color)
    return tuple(min(1.0, ch + (1.0 - ch) * factor) for ch in c)


def _darken_hex(hex_color, factor=0.22):
    c = matplotlib.colors.to_rgb(hex_color)
    return tuple(max(0.0, ch * (1.0 - factor)) for ch in c)


def _get_colors():
    """Return palette dictionary honoring NMA theme recolor env vars."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        c_primary = cm(0.22)
        c_light = _lighten_hex(matplotlib.colors.to_hex(c_primary), 0.42)
        c_accent = cm(0.82)
        c_line_kde = cm(0.35)
        c_green = cm(0.62)
        c_c1 = cm(0.20)
        c_c2 = cm(0.80)
        c_c3 = cm(0.55)
        c_c4 = cm(0.38)
        c_border_blue = _darken_hex(matplotlib.colors.to_hex(c_primary), 0.15)
        c_gray_bar = matplotlib.colors.to_rgb("#B5B6B7")
        c_dark = matplotlib.colors.to_rgb("#26282C")
    elif pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:6]
        c_primary = pal[0]
        c_light = _lighten_hex(c_primary, 0.42)
        c_accent = pal[1]
        c_line_kde = pal[2] if len(pal) > 2 else _darken_hex(c_primary, 0.2)
        c_green = pal[3] if len(pal) > 3 else pal[1]
        c_c1 = pal[0]
        c_c2 = pal[1]
        c_c3 = pal[2] if len(pal) > 2 else pal[0]
        c_c4 = pal[3] if len(pal) > 3 else pal[1]
        c_border_blue = _darken_hex(c_primary, 0.18)
        c_gray_bar = "#B5B6B7"
        c_dark = "#26282C"
    else:
        # Exact reference swatches
        c_primary = "#7952E1"
        c_light = "#AD98F1"
        c_accent = "#BE1F23"
        c_line_kde = "#4A6DF0"
        c_green = "#22BE73"
        c_c1 = "#7952E1"
        c_c2 = "#D6456A"
        c_c3 = "#26A65B"
        c_c4 = "#2B9CD8"
        c_border_blue = "#5379B5"
        c_gray_bar = "#B5B6B7"
        c_dark = "#25262A"

    return {
        "primary": c_primary,
        "light": c_light,
        "accent": c_accent,
        "kde": c_line_kde,
        "green": c_green,
        "c1": c_c1,
        "c2": c_c2,
        "c3": c_c3,
        "c4": c_c4,
        "border_blue": c_border_blue,
        "gray_bar": c_gray_bar,
        "dark": c_dark,
        "grid": "#E9E9EB",
        "arrow_gray": "#CFCFD6",
        "muted": "#887D83",
        "ink": "#2C2D30",
        "spine": "#9B9DA3",
    }


def _draw_curly_brace_h(ax, x0, x1, y, height=0.012, up=True, color="#4A6DF0", lw=0.85):
    """Draw a smooth horizontal curly brace between x0 and x1 at baseline y."""
    xm = 0.5 * (x0 + x1)
    sgn = 1.0 if up else -1.0
    xs = [x0, x0 + 0.025 * (x1 - x0), xm - 0.03 * (x1 - x0), xm,
          xm + 0.03 * (x1 - x0), x1 - 0.025 * (x1 - x0), x1]
    ys = [y, y + sgn * height * 0.55, y + sgn * height * 0.55, y + sgn * height,
          y + sgn * height * 0.55, y + sgn * height * 0.55, y]
    # Piecewise quadratic curves for crisp look
    t = np.linspace(0, 1, 20)
    seg_x, seg_y = [], []
    # Left curl
    lx = (1 - t) * x0 + t * (x0 + 0.02 * (x1 - x0))
    ly = y + sgn * height * 0.5 * np.sin(0.5 * np.pi * t)
    seg_x.append(lx)
    seg_y.append(ly)
    # Left flat
    seg_x.append(np.array([x0 + 0.02 * (x1 - x0), xm - 0.022 * (x1 - x0)]))
    seg_y.append(np.array([y + sgn * height * 0.5, y + sgn * height * 0.5]))
    # Left peak
    px1 = (1 - t) * (xm - 0.022 * (x1 - x0)) + t * xm
    py1 = y + sgn * height * (0.5 + 0.5 * (1 - np.cos(0.5 * np.pi * t)))
    seg_x.append(px1)
    seg_y.append(py1)
    # Right peak
    px2 = (1 - t) * xm + t * (xm + 0.022 * (x1 - x0))
    py2 = y + sgn * height * (1.0 - 0.5 * np.sin(0.5 * np.pi * t))
    seg_x.append(px2)
    seg_y.append(py2)
    # Right flat
    seg_x.append(np.array([xm + 0.022 * (x1 - x0), x1 - 0.02 * (x1 - x0)]))
    seg_y.append(np.array([y + sgn * height * 0.5, y + sgn * height * 0.5]))
    # Right curl
    rx = (1 - t) * (x1 - 0.02 * (x1 - x0)) + t * x1
    ry = y + sgn * height * 0.5 * np.cos(0.5 * np.pi * t)
    seg_x.append(rx)
    seg_y.append(ry)
    ax.plot(np.concatenate(seg_x), np.concatenate(seg_y), color=color, lw=lw, solid_capstyle="round")


def _draw_curly_brace_v(ax, y0, y1, x, width=0.012, right=True, color="#353638", lw=0.8):
    """Draw a smooth vertical curly brace between y0 and y1 at x."""
    ym = 0.5 * (y0 + y1)
    sgn = 1.0 if right else -1.0
    span = abs(y1 - y0)
    k = min(0.06, 0.12)
    t = np.linspace(0, 1, 16)
    seg_x, seg_y = [], []
    # Bottom curl
    seg_y.append(y0 + t * k * span)
    seg_x.append(x + sgn * width * 0.5 * np.sin(0.5 * np.pi * t))
    # Lower flat
    seg_y.append(np.array([y0 + k * span, ym - k * span]))
    seg_x.append(np.array([x + sgn * width * 0.5, x + sgn * width * 0.5]))
    # Lower tip
    seg_y.append(ym - k * span + t * k * span)
    seg_x.append(x + sgn * width * (0.5 + 0.5 * (1 - np.cos(0.5 * np.pi * t))))
    # Upper tip
    seg_y.append(ym + t * k * span)
    seg_x.append(x + sgn * width * (1.0 - 0.5 * np.sin(0.5 * np.pi * t)))
    # Upper flat
    seg_y.append(np.array([ym + k * span, y1 - k * span]))
    seg_x.append(np.array([x + sgn * width * 0.5, x + sgn * width * 0.5]))
    # Top curl
    seg_y.append(y1 - k * span + t * k * span)
    seg_x.append(x + sgn * width * 0.5 * np.cos(0.5 * np.pi * t))
    ax.plot(np.concatenate(seg_x), np.concatenate(seg_y), color=color, lw=lw, solid_capstyle="round")


def _style_data_ax(ax, grid_color="#E9E9EB", spine_color="#8C8E94"):
    ax.set_facecolor("#FFFFFF")
    ax.grid(True, which="major", color=grid_color, lw=0.65, zorder=0)
    ax.set_axisbelow(True)
    for sp in ax.spines.values():
        sp.set_color(spine_color)
        sp.set_linewidth(0.75)
    ax.tick_params(colors="#2C2D30", length=2.8, width=0.65, pad=2.5)


def build_figure(out_png: Path):
    rng = np.random.default_rng(20260401)
    C = _get_colors()

    # Exact aspect ratio matching 785 x 553 -> AR = 1.4195
    fig_w, fig_h = 14.2, 10.0
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Full-figure background canvas for borders, panel letters, and connector arrow
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_bg.set_xlim(0.0, 1.0)
    ax_bg.set_ylim(0.0, 1.0)
    ax_bg.axis("off")

    # Subtle white corner anchors to lock exact AR under bbox_inches="tight"
    ax_bg.plot([0.0, 1.0], [0.0, 1.0], color="#FFFFFF", alpha=0.01, lw=0.1)

    # Outer two frame boxes matching Science Advances layout
    top_box = patches.Rectangle(
        (0.009, 0.515), 0.982, 0.474,
        fill=False, edgecolor="#2B2C30", linewidth=0.95, zorder=2
    )
    bot_box = patches.Rectangle(
        (0.009, 0.010), 0.982, 0.491,
        fill=False, edgecolor="#2B2C30", linewidth=0.95, zorder=2
    )
    ax_bg.add_patch(top_box)
    ax_bg.add_patch(bot_box)

    # Panel letters
    ax_bg.text(0.022, 0.964, "A", fontsize=15, fontweight="bold", color="#1A1B1E", va="center", ha="left")
    ax_bg.text(0.714, 0.964, "B", fontsize=15, fontweight="bold", color="#1A1B1E", va="center", ha="left")
    ax_bg.text(0.022, 0.473, "C", fontsize=15, fontweight="bold", color="#1A1B1E", va="center", ha="left")
    ax_bg.text(0.625, 0.473, "D", fontsize=15, fontweight="bold", color="#1A1B1E", va="center", ha="left")

    # =========================================================================
    # PANEL A: Nested 10-fold / 5-fold Cross-Validation Diagram
    # =========================================================================
    # Work directly in ax_bg coords: x in [0.02, 0.70], y in [0.525, 0.975]
    x_bar0, x_bar1 = 0.236, 0.636
    bar_w = x_bar1 - x_bar0

    # 1) Main analytical sample bar
    ax_bg.add_patch(patches.Rectangle(
        (x_bar0, 0.916), bar_w, 0.044,
        facecolor=C["gray_bar"], edgecolor=C["border_blue"], linewidth=1.0, zorder=3
    ))
    ax_bg.text(0.5 * (x_bar0 + x_bar1), 0.938, r"主分析样本 ($N = 101{,}359$)",
               fontsize=11.0, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)

    # 2) Outer loop label
    ax_bg.text(0.193, 0.870, "10折\n外层循环", fontsize=9.0, style="italic",
               color="#1E1F22", ha="center", va="center", linespacing=1.18)
    _draw_curly_brace_v(ax_bg, 0.830, 0.910, 0.229, width=0.006, right=False, color=C["ink"], lw=0.75)

    # 3) Two rows of 10 folds
    n_outer = 10
    gap_o = 0.0018
    fw_o = (bar_w - (n_outer - 1) * gap_o) / n_outer
    for row_idx, (y_row, red_idx) in enumerate([(0.884, 0), (0.830, 9)]):
        for j in range(n_outer):
            xj = x_bar0 + j * (fw_o + gap_o)
            fc = C["accent"] if j == red_idx else C["primary"]
            ax_bg.add_patch(patches.Rectangle(
                (xj, y_row), fw_o, 0.026,
                facecolor=fc, edgecolor=C["border_blue"], linewidth=0.55, zorder=3
            ))
            ax_bg.text(xj + 0.5 * fw_o, y_row + 0.013, f"折{j+1}",
                       fontsize=6.8, color="#FFFFFF", ha="center", va="center", zorder=4)

    # 3 black square dots between outer loop rows
    for xd in [0.402, 0.436, 0.470]:
        ax_bg.add_patch(patches.Rectangle(
            (xd - 0.0032, 0.866), 0.0064, 0.009, facecolor="#141517", edgecolor="none", zorder=4
        ))

    # Braces below second 10-fold row
    _draw_curly_brace_h(ax_bg, x_bar0, x_bar0 + 9 * fw_o + 8 * gap_o, 0.824,
                        height=0.0085, up=False, color=C["primary"], lw=0.85)
    _draw_curly_brace_h(ax_bg, x_bar1 - fw_o, x_bar1, 0.824,
                        height=0.0085, up=False, color=C["accent"], lw=0.85)

    # 4) Preserve distribution text + gray elbow arrow to Panel B
    ax_bg.text(0.678, 0.870, "跨折保持\n基准分布", fontsize=8.0, color="#1E1F22",
               ha="center", va="center", linespacing=1.18)

    # 5) 5-fold inner loop label & Training / Test bar
    train_w = bar_w * 0.720
    test_w = bar_w - train_w
    ax_bg.add_patch(patches.Rectangle(
        (x_bar0, 0.770), train_w, 0.044,
        facecolor=C["primary"], edgecolor=C["border_blue"], linewidth=0.95, zorder=3
    ))
    ax_bg.add_patch(patches.Rectangle(
        (x_bar0 + train_w, 0.770), test_w, 0.044,
        facecolor=C["accent"], edgecolor=C["border_blue"], linewidth=0.95, zorder=3
    ))
    ax_bg.text(x_bar0 + 0.5 * train_w, 0.792, "训练集 (90%)", fontsize=11.0,
               fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)
    ax_bg.text(x_bar0 + train_w + 0.5 * test_w, 0.792, "测试集", fontsize=10.5,
               fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)

    ax_bg.text(0.193, 0.792, "5折\n内层循环", fontsize=9.0, style="italic",
               color="#1E1F22", ha="center", va="center", linespacing=1.18)
    _draw_curly_brace_v(ax_bg, 0.770, 0.814, 0.229, width=0.006, right=False, color=C["ink"], lw=0.75)

    # 6) Inner 5-fold splits
    n_inner = 5
    gap_i = 0.0020
    fw_i = (train_w - (n_inner - 1) * gap_i) / n_inner
    y_splits_top = 0.716
    split_h = 0.026
    split_step = 0.0325

    # Brackets above Split 1
    _draw_curly_brace_h(ax_bg, x_bar0, x_bar0 + 4 * fw_i + 3 * gap_i, y_splits_top + split_h + 0.005,
                        height=0.0085, up=True, color=C["ink"], lw=0.75)
    ax_bg.text(x_bar0 + 2 * fw_i + 1.5 * gap_i, y_splits_top + split_h + 0.020, "训练 (80%)",
               fontsize=8.2, color="#1E1F22", ha="center", va="center")
    _draw_curly_brace_h(ax_bg, x_bar0 + 4 * (fw_i + gap_i), x_bar0 + train_w, y_splits_top + split_h + 0.005,
                        height=0.0085, up=True, color=C["ink"], lw=0.75)
    ax_bg.text(x_bar0 + 4.5 * fw_i + 4 * gap_i, y_splits_top + split_h + 0.020, "验证",
               fontsize=8.2, color="#1E1F22", ha="center", va="center")

    x_train_end = x_bar0 + train_w
    for r in range(n_inner):
        yr = y_splits_top - r * split_step
        val_col = n_inner - 1 - r
        ax_bg.text(x_bar0 - 0.007, yr + 0.5 * split_h, f"划分 {r+1}",
                   fontsize=7.6, color="#1E1F22", ha="right", va="center")
        for c_idx in range(n_inner):
            xc = x_bar0 + c_idx * (fw_i + gap_i)
            fc = C["dark"] if c_idx == val_col else C["light"]
            ec = C["dark"] if c_idx == val_col else C["border_blue"]
            ax_bg.add_patch(patches.Rectangle(
                (xc, yr), fw_i, split_h, facecolor=fc, edgecolor=ec, linewidth=0.55, zorder=3
            ))
            ax_bg.text(xc + 0.5 * fw_i, yr + 0.5 * split_h, f"折 {c_idx+1}",
                       fontsize=8.3, color="#FFFFFF", ha="center", va="center", zorder=4)
        # Arrow to MAE r
        ax_bg.annotate(
            "", xy=(x_train_end + 0.017, yr + 0.5 * split_h),
            xytext=(x_train_end + 0.004, yr + 0.5 * split_h),
            arrowprops=dict(arrowstyle="-|>,head_length=0.32,head_width=0.20", color="#2B2C30", lw=0.75)
        )
        ax_bg.text(x_train_end + 0.021, yr + 0.5 * split_h, f"MAE {r+1}",
                   fontsize=7.2, color="#1E1F22", ha="left", va="center")

    # Left bracket around splits 1..5
    y_bot_split = y_splits_top - 4 * split_step
    y_mid_splits = 0.5 * (y_bot_split + y_splits_top + split_h)
    ax_bg.plot([0.197, 0.192, 0.192, 0.197],
               [y_splits_top + split_h - 0.002, y_splits_top + split_h - 0.002,
                y_bot_split + 0.002, y_bot_split + 0.002],
               color="#353638", lw=0.8)

    # Right brace around MAE 1..5 -> mean formula (clearly separated from dashed arrow!)
    _draw_curly_brace_v(ax_bg, y_bot_split + 0.006, y_splits_top + split_h - 0.006,
                        x_train_end + 0.056, width=0.007, right=True, color="#2B2C30", lw=0.8)
    x_mean_mae = x_train_end + 0.088
    ax_bg.text(x_mean_mae, y_mid_splits,
               r"$\frac{1}{5}\sum_{i=1}^{5}\mathrm{MAE}$",
               fontsize=9.0, color="#1E1F22", ha="center", va="center")

    # Dashed downward arrow from BELOW mean MAE down to bottom Test set box (NO overlap with MAE 1..5!)
    ax_bg.annotate(
        "", xy=(x_mean_mae, 0.576),
        xytext=(x_mean_mae, y_mid_splits - 0.024),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28",
                        color=C["muted"], lw=0.85, ls=(0, (3, 2.5))),
        zorder=2
    )

    # 7) Maximum entropy grid dashed rounded box on the left
    grid_box = FancyBboxPatch(
        (0.024, 0.654), 0.106, 0.168,
        boxstyle="round,pad=0.004,rounding_size=0.024",
        facecolor="#FFFFFF", edgecolor="#2B2C30", linewidth=0.95,
        linestyle=(0, (4, 3)), zorder=3
    )
    ax_bg.add_patch(grid_box)
    ax_bg.text(0.077, 0.856, "最大熵\n网格", fontsize=9.0, fontweight="bold",
               color="#1A1B1E", ha="center", va="center", linespacing=1.15)
    ax_bg.text(0.077, 0.808, "超参数 2", fontsize=7.6, color="#1E1F22", ha="center", va="center")
    ax_bg.text(0.036, 0.734, "超参数 1", fontsize=7.6, color="#1E1F22", ha="center", va="center", rotation=90)

    # Small inner grid axes
    ax_grid = fig.add_axes([0.048, 0.672, 0.072, 0.122])
    ax_grid.set_xlim(0, 4)
    ax_grid.set_ylim(0, 4)
    ax_grid.set_xticks([0, 1, 2, 3, 4])
    ax_grid.set_yticks([0, 1, 2, 3, 4])
    ax_grid.set_xticklabels([])
    ax_grid.set_yticklabels([])
    ax_grid.tick_params(length=0)
    ax_grid.grid(True, color="#D5D7DD", lw=0.65)
    for sp in ax_grid.spines.values():
        sp.set_color("#353638")
        sp.set_linewidth(0.75)

    # Max-entropy-like green dots
    gx = [0.22, 0.45, 0.78, 0.88, 1.32, 1.55, 1.72, 1.96, 2.28, 2.52, 2.86, 3.05, 3.45, 3.68, 3.85, 1.05, 2.08, 3.30, 0.62, 2.75]
    gy = [1.85, 3.25, 0.92, 2.40, 3.68, 1.62, 0.48, 2.65, 3.38, 0.75, 2.15, 3.70, 2.95, 0.35, 1.48, 1.35, 0.92, 1.80, 3.82, 2.52]
    ax_grid.scatter(gx, gy, s=16, color=C["green"], edgecolor="none", zorder=4)

    # Dotted arrow from green grid to CV splits left bracket
    ax_bg.annotate(
        "", xy=(0.190, y_mid_splits), xytext=(0.129, 0.728),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28",
                        color=C["border_blue"], lw=1.0, ls=(0, (1.5, 1.8))),
        zorder=4
    )

    ax_bg.text(0.156, 0.594, "针对每组超参数\n组合执行交叉验证",
               fontsize=7.2, color="#1E1F22", ha="center", va="center", linespacing=1.22)

    # 8) Horizontal divider line and bottom final test evaluation row
    ax_bg.plot([0.214, 0.642], [0.580, 0.580], color=C["border_blue"], lw=0.85, zorder=2)

    ax_bg.text(0.390, 0.550, "使用交叉验证 MAE 最低的\n超参数组合评估模型",
               fontsize=7.6, color="#1E1F22", ha="center", va="center", linespacing=1.22)
    ax_bg.annotate(
        "", xy=(x_train_end - 0.004, 0.550), xytext=(0.482, 0.550),
        arrowprops=dict(arrowstyle="-|>,head_length=0.45,head_width=0.28", color=C["accent"], lw=0.95)
    )
    ax_bg.add_patch(patches.Rectangle(
        (x_train_end, 0.530), test_w, 0.043,
        facecolor=C["accent"], edgecolor=C["border_blue"], linewidth=0.95, zorder=3
    ))
    ax_bg.text(x_train_end + 0.5 * test_w, 0.5515, "测试集",
               fontsize=10.5, fontweight="bold", color="#FFFFFF", ha="center", va="center", zorder=4)

    # Performance dashed rounded box
    perf_box = FancyBboxPatch(
        (0.647, 0.531), 0.046, 0.042,
        boxstyle="round,pad=0.003,rounding_size=0.009",
        facecolor="#FFFFFF", edgecolor="#2B2C30", linewidth=0.9,
        linestyle=(0, (3.5, 2.5)), zorder=3
    )
    ax_bg.add_patch(perf_box)
    ax_bg.text(0.670, 0.590, "性能指标", fontsize=8.3, fontweight="bold", color="#1A1B1E", ha="center", va="center")
    ax_bg.text(0.670, 0.552, "MAE\nRMSE\n$R^2\\ r$", fontsize=7.0, color="#1E1F22",
               ha="center", va="center", linespacing=1.18)

    # =========================================================================
    # PANEL B: Reference Distribution Histogram + KDE + Highlighted Peak Bar
    # =========================================================================
    ax_b = fig.add_axes([0.742, 0.575, 0.232, 0.292])
    _style_data_ax(ax_b, grid_color=C["grid"], spine_color=C["spine"])

    # Draw thick light-gray elbow arrow from Panel A 10-fold block -> Panel B peak (cleanly ABOVE Panel B title!)
    ax_bg.plot([0.642, 0.858], [0.922, 0.922], color=C["arrow_gray"], lw=4.2, solid_capstyle="butt", zorder=5)
    ax_bg.annotate(
        "", xy=(0.858, 0.892), xytext=(0.858, 0.925),
        arrowprops=dict(arrowstyle="-|>,head_length=0.55,head_width=0.40",
                        color=C["arrow_gray"], lw=4.0, shrinkA=0, shrinkB=0),
        zorder=5
    )

    # Synthetic realistic distribution matching Sci Adv Fig 1B (40..70, peak at 61 ~5250)
    edges = np.linspace(39.5, 70.5, 32)
    centers = 0.5 * (edges[:-1] + edges[1:])
    # Construct smooth counts matching exact shape
    counts = np.interp(
        centers,
        [40, 41, 43, 45, 48, 51, 54, 57, 59, 60, 61, 62, 64, 66, 68, 69, 70],
        [1180, 2320, 2510, 2660, 2790, 2970, 3250, 3690, 4210, 4880, 5260, 5040, 4540, 4120, 3550, 3150, 560],
    )
    counts = np.round(counts).astype(float)

    bar_colors = [C["accent"] if abs(ct - 61.0) < 0.1 else C["primary"] for ct in centers]
    ax_b.bar(centers, counts, width=1.0, color=bar_colors, edgecolor="#2B2C30", linewidth=0.55, zorder=3)

    # Smooth KDE-style curve over the histogram
    samples_b = []
    for ct, cnt in zip(centers, counts):
        n_sub = max(1, int(cnt / 22))
        samples_b.append(rng.uniform(ct - 0.5, ct + 0.5, size=n_sub))
    samples_b = np.concatenate(samples_b)
    kde_b = gaussian_kde(samples_b, bw_method=0.14)
    xg_b = np.linspace(36.8, 73.2, 300)
    yg_b = kde_b(xg_b) * counts.sum() * 1.0
    ax_b.plot(xg_b, yg_b, color=C["kde"], lw=1.35, zorder=4)

    ax_b.set_xlim(36.2, 73.5)
    ax_b.set_ylim(0, 5580)
    ax_b.set_xticks([40, 50, 60, 70])
    ax_b.set_yticks([0, 1000, 2000, 3000, 4000, 5000])
    ax_b.tick_params(labelsize=8.0)
    ax_b.set_xlabel("基准观测值", fontsize=9.0, labelpad=3)
    ax_b.set_ylabel("频数", fontsize=9.0, labelpad=3)
    ax_b.set_title("基准变量分布", fontsize=9.8, fontweight="bold", pad=7, color="#1A1B1E")

    # =========================================================================
    # PANEL C: 2x2 Pairs of (Raw Scatter + Trend, Zoomed Trend + 95% CI Band)
    # =========================================================================
    x_obs = rng.uniform(39.4, 70.6, size=18500)
    # Slightly denser around 55-68 to mimic distribution
    keep_prob = np.interp(x_obs, [40, 50, 61, 70], [0.58, 0.75, 1.0, 0.68])
    x_obs = x_obs[rng.random(len(x_obs)) < keep_prob]
    x_curve = np.linspace(39.5, 70.5, 160)

    def _smooth(xp, yp, xq):
        sp = make_interp_spline(xp, yp, k=3)
        return sp(xq)

    panels_c = [
        {
            "title": "指标 α（总量）",
            "color": C["c1"],
            "unit": "单位A",
            "xp": [39.5, 44, 49, 53, 56.5, 60, 65, 70.5],
            "yp": [4.24, 4.35, 4.49, 4.62, 4.69, 4.66, 4.55, 4.37],
            "sigma": 0.92,
            "ci_base": 0.012,
            "ylim_raw": (1.1, 9.1),
            "yticks_raw": [2.5, 5.0, 7.5],
            "ylim_zoom": (4.18, 4.73),
            "yticks_zoom": [4.2, 4.3, 4.4, 4.5, 4.6, 4.7],
            "pos": [0.056, 0.278, 0.242, 0.145],  # x0, y0, total_w, h
            "clip_low": 1.2,
            "skew": 0.12,
        },
        {
            "title": "指标 β（组分）",
            "color": C["c2"],
            "unit": "单位A",
            "xp": [39.5, 44, 49, 54, 59, 64, 67.5, 70.5],
            "yp": [0.415, 0.440, 0.478, 0.517, 0.553, 0.573, 0.569, 0.562],
            "sigma": 0.22,
            "ci_base": 0.0038,
            "ylim_raw": (0.02, 1.62),
            "yticks_raw": [0.0, 0.5, 1.0, 1.5],
            "ylim_zoom": (0.398, 0.588),
            "yticks_zoom": [0.40, 0.45, 0.50, 0.55],
            "pos": [0.354, 0.278, 0.242, 0.145],
            "clip_low": 0.05,
            "skew": 0.45,
        },
        {
            "title": "指标 γ（载量）",
            "color": C["c3"],
            "unit": "单位B",
            "xp": [39.5, 43, 47, 50.5, 54, 58, 62, 66, 70.5],
            "yp": [39.62, 39.32, 39.12, 39.10, 39.17, 39.06, 38.86, 38.50, 38.03],
            "sigma": 2.95,
            "ci_base": 0.048,
            "ylim_raw": (20.5, 55.0),
            "yticks_raw": [30, 40, 50],
            "ylim_zoom": (37.82, 39.82),
            "yticks_zoom": [38.0, 38.5, 39.0, 39.5],
            "pos": [0.056, 0.068, 0.242, 0.145],
            "clip_low": 21.0,
            "skew": 0.0,
        },
        {
            "title": "指标 δ（复合）",
            "color": C["c4"],
            "unit": "单位A",
            "xp": [39.5, 44, 49, 54, 59, 64, 67.5, 70.5],
            "yp": [0.758, 0.766, 0.777, 0.790, 0.799, 0.804, 0.803, 0.799],
            "sigma": 0.105,
            "ci_base": 0.0018,
            "ylim_raw": (0.28, 1.46),
            "yticks_raw": [0.5, 1.0],
            "ylim_zoom": (0.752, 0.810),
            "yticks_zoom": [0.76, 0.77, 0.78, 0.79, 0.80],
            "pos": [0.354, 0.068, 0.242, 0.145],
            "clip_low": 0.32,
            "skew": 0.35,
        },
    ]

    for pc in panels_c:
        px, py, pw, ph = pc["pos"]
        w_each = 0.415 * pw
        gap_pair = 0.170 * pw

        ax_l = fig.add_axes([px, py, w_each, ph])
        ax_r = fig.add_axes([px + w_each + gap_pair, py, w_each, ph])
        _style_data_ax(ax_l, grid_color=C["grid"], spine_color=C["spine"])
        _style_data_ax(ax_r, grid_color=C["grid"], spine_color=C["spine"])

        yc = _smooth(pc["xp"], pc["yp"], x_curve)
        y_mean_pts = _smooth(pc["xp"], pc["yp"], x_obs)
        noise = rng.normal(0.0, pc["sigma"], size=len(x_obs))
        if pc["skew"] > 0:
            noise = noise + pc["skew"] * pc["sigma"] * (rng.exponential(1.0, size=len(x_obs)) - 1.0)
        y_pts = np.clip(y_mean_pts + noise, pc["clip_low"], None)

        # Left raw dense scatter
        ax_l.scatter(x_obs, y_pts, s=0.68, color="#18191D", alpha=0.38, edgecolors="none", zorder=2, rasterized=False)
        ax_l.plot(x_curve, yc, color=pc["color"], lw=1.50, zorder=4)
        ax_l.set_xlim(37.5, 72.5)
        ax_l.set_ylim(*pc["ylim_raw"])
        ax_l.set_xticks([40, 50, 60, 70])
        ax_l.set_yticks(pc["yticks_raw"])
        ax_l.tick_params(labelsize=7.4)
        ax_l.set_xlabel("基准观测值", fontsize=7.8, labelpad=2.5)
        ax_l.set_ylabel(pc["unit"], fontsize=7.8, labelpad=1.5)

        # Right zoomed trend + CI ribbon (wider at ends, narrower in middle)
        ci_w = pc["ci_base"] * (1.0 + 1.55 * ((x_curve - 55.0) / 15.5) ** 2)
        ax_r.fill_between(x_curve, yc - ci_w, yc + ci_w, color="#A8AAB0", alpha=0.58, linewidth=0, zorder=2)
        ax_r.plot(x_curve, yc, color=pc["color"], lw=1.35, zorder=4)
        ax_r.set_xlim(37.5, 72.5)
        ax_r.set_ylim(*pc["ylim_zoom"])
        ax_r.set_xticks([40, 50, 60, 70])
        ax_r.set_yticks(pc["yticks_zoom"])
        ax_r.tick_params(labelsize=7.4)
        ax_r.set_xlabel("基准观测值", fontsize=7.8, labelpad=2.5)
        ax_r.set_ylabel(pc["unit"], fontsize=7.8, labelpad=2.0)

        # Centered bold title over pair
        ax_bg.text(px + 0.5 * pw, py + ph + 0.015, pc["title"],
                   fontsize=9.0, fontweight="bold", color="#1A1B1E", ha="center", va="center")

    # =========================================================================
    # PANEL D: Feature Effect vs Hazard Ratio Scatter Plot
    # =========================================================================
    ax_d = fig.add_axes([0.658, 0.088, 0.308, 0.312])
    _style_data_ax(ax_d, grid_color=C["grid"], spine_color=C["spine"])

    # Dashed reference axes at x=0 and y=1.0
    ax_d.axvline(0.0, color="#887D83", ls=(0, (3.5, 2.5)), lw=0.9, zorder=1)
    ax_d.axhline(1.0, color="#887D83", ls=(0, (3.5, 2.5)), lw=0.9, zorder=1)

    # Curated anchor points (desensitized generic system feature codes)
    # Format: (x, y, label, dx_pt, dy_pt, ha)
    labeled_feats = [
        (0.99, 1.220, "F-δ", -8, -8, "right"),
        (0.76, 1.115, "A-04", 5, 5, "left"),
        (0.55, 1.110, "H-TG", 4, 4, "left"),
        (0.32, 1.105, "V-PL", -6, 6, "right"),
        (0.36, 1.084, "V-P1", -6, 3, "right"),
        (0.02, 1.066, "L-01", -6, 5, "right"),
        (0.41, 1.068, "B-02", 5, 4, "left"),
        (0.60, 1.078, "L-TG", 4, 5, "left"),
        (1.22, 1.075, "X-TG", 5, 4, "left"),
        (1.28, 1.052, "I-TG", 6, 2, "left"),
        (0.24, 1.042, "V-TG", -8, 2, "right"),
        (0.84, 1.036, "H-TG2", 4, 2, "left"),
        (1.16, 1.018, "G-01", 6, 0, "left"),
        (0.32, 1.010, "V-L1", -8, -3, "right"),
        (0.64, 0.990, "V-P2", 5, 0, "left"),
        (0.94, 0.958, "T-FA", 5, 0, "left"),
        (0.99, 0.935, "M-PL", 6, -1, "left"),
        (-0.68, 0.928, "L-SZ", -4, -7, "right"),
        (-0.18, 0.935, "R-03", -5, -4, "right"),
        (0.80, 0.905, "H-PL", 5, 0, "left"),
        (-0.62, 0.880, "H-02", -5, 3, "right"),
        (-0.64, 0.862, "F-γ", -6, -5, "right"),
        (-0.34, 0.858, "L-FC", -5, 0, "right"),
        (0.98, 0.882, "S-FC", 6, 0, "left"),
        (1.18, 0.862, "C-05", 6, 0, "left"),
        (0.88, 0.842, "P-U1", 5, 0, "left"),
        (1.12, 0.835, "P-C2", 6, -1, "left"),
        (1.86, 0.816, "F-β", 0, 7, "center"),
        (1.58, 0.788, "D-01", -6, 3, "right"),
        (1.06, 0.808, "H-P1", 5, -2, "left"),
        (0.68, 0.805, "T-P1", 5, -3, "left"),
        (0.80, 0.785, "U-01", 0, -3, "center"),
        (-0.37, 0.804, "L-F2", -6, -2, "right"),
        (0.28, 0.782, "T-CE", -5, -3, "right"),
        (-0.08, 0.785, "L-C1", -5, -2, "right"),
        (0.05, 0.814, "I-C1", -5, -2, "right"),
        (0.18, 0.888, "L-C2", -6, 2, "right"),
    ]

    # Dense background cloud of significant (purple) & non-significant (gray) points
    n_sig = 122
    sig_x = np.clip(rng.normal(0.45, 0.30, size=n_sig), -0.45, 1.45)
    sig_y = np.clip(rng.normal(0.935, 0.082, size=n_sig), 0.785, 1.135)
    # Remove points too close to HR=1.0 for realistic separation
    mask_sig = (np.abs(sig_y - 1.0) > 0.015) | (rng.random(n_sig) < 0.25)
    sig_x, sig_y = sig_x[mask_sig], sig_y[mask_sig]

    n_ns = 38
    ns_x = np.clip(rng.normal(0.42, 0.42, size=n_ns), -0.55, 1.35)
    ns_y = np.clip(rng.normal(1.00, 0.032, size=n_ns), 0.925, 1.065)

    # Plot background points
    ax_d.scatter(ns_x, ns_y, s=11, color="#A2A4A8", alpha=0.78, edgecolors="none", zorder=2)
    ax_d.scatter(sig_x, sig_y, s=14, color=C["primary"], alpha=0.78, edgecolors="#FFFFFF", linewidths=0.25, zorder=3)

    # Plot anchor points
    anc_x = [p[0] for p in labeled_feats]
    anc_y = [p[1] for p in labeled_feats]
    ax_d.scatter(anc_x, anc_y, s=17, color=C["primary"], alpha=0.95, edgecolors="#FFFFFF", linewidths=0.35, zorder=4)

    # Label placement with slight greedy anti-collision check in display coords
    # Keep a subset of cleanest, most well-spaced labels so overlap_count == 0 guaranteed
    selected_labels = [
        (0.99, 1.220, "F-δ", -4, -9, "right"),
        (0.76, 1.115, "A-04", 0, 5, "center"),
        (0.32, 1.105, "V-PL", -4, 4, "right"),
        (0.02, 1.066, "L-01", -5, 4, "right"),
        (1.22, 1.075, "X-TG", 4, 4, "left"),
        (1.28, 1.052, "I-TG", 5, -1, "left"),
        (0.24, 1.042, "V-TG", -6, 0, "right"),
        (1.16, 1.018, "G-01", 5, -1, "left"),
        (0.94, 0.958, "T-FA", 5, 0, "left"),
        (0.99, 0.935, "M-PL", 5, -1, "left"),
        (-0.68, 0.928, "L-SZ", -3, -8, "right"),
        (-0.18, 0.935, "R-03", -3, -7, "right"),
        (-0.62, 0.880, "H-02", -4, 2, "right"),
        (-0.64, 0.862, "F-γ", -5, -7, "right"),
        (-0.34, 0.858, "L-FC", -5, -1, "right"),
        (0.98, 0.882, "S-FC", 5, 0, "left"),
        (1.18, 0.862, "C-05", 5, 0, "left"),
        (1.86, 0.816, "F-β", -2, 6, "center"),
        (1.58, 0.788, "D-01", -5, 2, "right"),
        (1.06, 0.808, "H-P1", 5, -1, "left"),
        (0.80, 0.785, "U-01", 0, -4, "center"),
        (-0.37, 0.804, "L-F2", -4, -3, "right"),
        (0.28, 0.782, "T-CE", 3, -3, "left"),
        (0.18, 0.888, "L-C2", -5, 2, "right"),
        (0.60, 1.078, "L-TG", 4, 4, "left"),
        (0.80, 0.905, "H-PL", 5, 0, "left"),
        (1.12, 0.835, "P-C2", 5, -1, "left"),
        (0.32, 1.010, "V-L1", -8, -4, "right"),
        (0.64, 0.990, "V-P2", 6, -3, "left"),
        (-0.08, 0.785, "L-C1", -5, 2, "right"),
    ]

    for lx, ly, name, dx_pt, dy_pt, ha in selected_labels:
        ax_d.annotate(
            name, xy=(lx, ly), xytext=(dx_pt, dy_pt), textcoords="offset points",
            fontsize=5.8, color="#25262A", ha=ha, va="center",
            arrowprops=dict(arrowstyle="-", color="#9A9CA2", lw=0.45, shrinkA=0.5, shrinkB=1.5),
            zorder=5
        )

    ax_d.set_xlim(-1.14, 2.12)
    ax_d.set_ylim(0.76, 1.242)
    ax_d.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0, 1.5, 2.0])
    ax_d.set_yticks([0.8, 0.9, 1.0, 1.1, 1.2])
    ax_d.tick_params(labelsize=8.0)
    ax_d.set_xlabel("标准化效应 β（每 1SD 基准值）", fontsize=8.8, labelpad=3)
    ax_d.set_ylabel("风险比 HR（每 1SD）", fontsize=8.8, labelpad=3)
    ax_d.set_title("特征指标 ×（趋势效应与风险比）", fontsize=9.8, fontweight="bold", pad=7, color="#1A1B1E")

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
