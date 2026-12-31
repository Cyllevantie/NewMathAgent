import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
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


def _resolve_colors():
    """Return original exact colors unless recolor env vars are set."""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cus_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    recolor = bool(pal_env or cus_env or cmap_env)
    if not recolor:
        return {
            "a_lines": [
                "#8A0F14",  # M-A1 darkest maroon
                "#A31B20",  # M-A2 dark red
                "#E61F22",  # M-A3 bright red
                "#F2C6CB",  # M-A4 very light pink
                "#EA6C73",  # M-A5 coral red
                "#EB8FA7",  # M-A6 soft rose pink
                "#9B9B9B",  # M-A7 gray
                "#ABABAB",  # M-A8 light gray
                "#EC80B0",  # M-A9 lower pink
            ],
            "b_hi": [
                "#3B66AE",  # M-B1 royal blue
                "#2B8BC7",  # M-B2 cerulean blue
                "#63A6D9",  # M-B3 sky blue
            ],
            "b_grays": [
                "#6B6B6B", "#787878", "#8C8C8C", "#9A9A9A",
                "#858585", "#6E6E6E", "#9E9E9E", "#A6A6A6",
                "#7D7D7D", "#919191", "#686868", "#A3A3A3",
            ],
            "c_fill": "#FFC488",
            "d_fills": ["#FAD2D8", "#ED686E", "#8DCBF0", "#4D73B9"],
        }

    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        cols = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.12, 0.88, 10)]
    else:
        raw = list(get_palette("auto"))
        if len(raw) < 8:
            raw = (raw * 4)[:10]
        cols = [matplotlib.colors.to_hex(c) for c in raw[:10]]

    return {
        "a_lines": [
            cols[0], cols[1], cols[2], cols[3], cols[4],
            cols[5], cols[6], cols[7], cols[8 % len(cols)],
        ],
        "b_hi": [cols[0], cols[1], cols[2]],
        "b_grays": [cols[i % len(cols)] for i in range(3, 15)],
        "c_fill": cols[2],
        "d_fills": [cols[0], cols[1], cols[3], cols[4]],
    }


def _clean_axes(ax, show_left=True, show_bottom=True):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(show_left)
    ax.spines["bottom"].set_visible(show_bottom)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=3.0,
        width=0.9,
        color="#222222",
        pad=2.5,
    )


def _draw_violin_profile(ax, x_center, y_vals, half_widths, color, edge="#3A3A3A", lw=0.85, zorder=3):
    y_arr = np.asarray(y_vals, dtype=float)
    w_arr = np.asarray(half_widths, dtype=float)
    ax.fill_betweenx(
        y_arr,
        x_center - w_arr,
        x_center + w_arr,
        facecolor=color,
        edgecolor=edge,
        linewidth=lw,
        zorder=zorder,
        clip_on=False,
    )


def _draw_kde_violin(ax, x_center, centers, sigmas, weights, y_min, y_max, max_w, color,
                     edge="#3A3A3A", lw=0.85, clip_zero=True, n_pts=240, zorder=3):
    ys = np.linspace(y_min, y_max, n_pts)
    dens = np.zeros_like(ys)
    for mu, sg, wt in zip(centers, sigmas, weights):
        dens += wt * np.exp(-0.5 * ((ys - mu) / sg) ** 2)
    if dens.max() > 0:
        dens = dens / dens.max() * max_w
    # Smoothly close ends so outline joins cleanly
    if clip_zero and y_min <= 0.01:
        ys_plot = np.concatenate([[0.0], ys, [y_max]])
        w_plot = np.concatenate([[0.0], dens, [0.0]])
    else:
        ys_plot = np.concatenate([[y_min], ys, [y_max]])
        w_plot = np.concatenate([[0.0], dens, [0.0]])
    _draw_violin_profile(ax, x_center, ys_plot, w_plot, color, edge=edge, lw=lw, zorder=zorder)


def _draw_flat_whisker(ax, x_center, y_top, base_w=0.38, cap_w=0.06, color="#4A4A4A", lw=0.85, zorder=3):
    # Horizontal baseline segment at y=0
    ax.plot([x_center - base_w, x_center + base_w], [0.0, 0.0], color=color, lw=lw, zorder=zorder, clip_on=False)
    if y_top > 0:
        ax.plot([x_center, x_center], [0.0, y_top], color=color, lw=0.75, zorder=zorder, clip_on=False)
        ax.plot([x_center - cap_w, x_center + cap_w], [y_top, y_top], color=color, lw=0.75, zorder=zorder, clip_on=False)
        # subtle mid tick
        ax.plot([x_center - cap_w * 0.45, x_center + cap_w * 0.45], [0.08, 0.08], color=color, lw=0.65, zorder=zorder)


def _draw_thin_box_bar(ax, x_center, y_min, y_mid, y_max, half_w=0.38, mid_w=0.14, color="#FFC488", edge="#4A4A4A", lw=0.8):
    # Used for sparse low-spread control violin like C1 Control 1
    ax.plot([x_center - half_w, x_center + half_w], [y_mid, y_mid], color=edge, lw=lw, zorder=3)
    ax.plot([x_center, x_center], [y_min, y_max], color=edge, lw=lw * 0.85, zorder=3)
    ax.plot([x_center - mid_w, x_center + mid_w], [y_min, y_min], color=edge, lw=lw * 0.8, zorder=3)
    ax.plot([x_center - mid_w, x_center + mid_w], [y_max, y_max], color=edge, lw=lw * 0.8, zorder=3)
    ax.fill_betweenx([y_mid - 0.06, y_mid + 0.06], x_center - mid_w * 1.1, x_center + mid_w * 1.1,
                     facecolor=color, edgecolor=edge, linewidth=lw * 0.75, zorder=4)


def _draw_bracket(ax, x1, x2, y, h, label, fs=8.0, color="#222222", text_offset=0.10):
    ax.plot([x1, x1, x2, x2], [y - h, y, y, y - h], color=color, lw=0.85, clip_on=False, zorder=5)
    ax.text((x1 + x2) / 2.0, y + text_offset, label, ha="center", va="bottom",
            fontsize=fs, color=color, fontweight="normal", clip_on=False, zorder=5)


def build_figure(out_png: Path):
    colors = _resolve_colors()

    fig = plt.figure(figsize=(10.5, 7.95), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel A: top-left line plot
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.068, 0.590, 0.365, 0.350])
    _clean_axes(ax_a)

    x_t = np.array([0, 1, 2, 3], dtype=float)
    # Horizontal dashed reference lines at y = +/- 1
    ax_a.plot([0, 3], [1.0, 1.0], linestyle=(0, (6, 5)), color="#6E6E6E", lw=1.0, zorder=1)
    ax_a.plot([0, 3], [-1.0, -1.0], linestyle=(0, (6, 5)), color="#6E6E6E", lw=1.0, zorder=1)

    a_series = [
        ("M-A1", [0.0, 4.56, 5.05, 4.00], colors["a_lines"][0], 2.10, "#111111", 4.00),
        ("M-A2", [0.0, 3.40, 3.38, 3.24], colors["a_lines"][1], 2.05, "#111111", 3.24),
        ("M-A3", [0.0, 2.18, 3.05, 1.38], colors["a_lines"][2], 2.05, "#111111", 1.72),
        ("M-A4", [0.0, 1.20, 1.15, 0.99], colors["a_lines"][3], 1.90, "#111111", 1.38),
        ("M-A5", [0.0, 0.16, 1.02, 1.19], colors["a_lines"][4], 1.90, "#111111", 1.04),
        ("M-A6", [0.0, 0.80, 1.45, 1.03], colors["a_lines"][5], 1.90, "#111111", 0.70),
        ("M-A7", [0.0, 0.34, 0.44, 0.56], colors["a_lines"][6], 1.70, "#6E6E6E", 0.36),
        ("M-A8", [0.0, 0.88, 0.22, 0.48], colors["a_lines"][7], 1.70, "#6E6E6E", 0.02),
        ("M-A9", [0.0, -1.56, -1.17, -1.45], colors["a_lines"][8], 2.00, "#111111", -1.45),
    ]

    for lbl, ys, col, lw, tcol, ly in a_series:
        ax_a.plot(x_t, ys, color=col, lw=lw, solid_capstyle="round", solid_joinstyle="round", zorder=3)
        ax_a.text(3.06, ly, lbl, fontsize=8.3, style="italic", color=tcol,
                  va="center", ha="left", clip_on=False)

    ax_a.set_xlim(0.0, 3.08)
    ax_a.set_ylim(-2.05, 5.25)
    ax_a.set_xticks([0, 1, 2, 3])
    ax_a.set_xticklabels(["0", "12", "24", "48"], fontsize=10.2, color="#1A1A1A")
    ax_a.set_yticks([-2, 0, 2, 4])
    ax_a.set_yticklabels(["-2", "0", "2", "4"], fontsize=10.2, color="#1A1A1A")
    ax_a.set_ylabel("指标对数倍变化（Log2FC）", fontsize=11.0, color="#1A1A1A", labelpad=5)
    ax_a.set_xlabel("干预后时间（小时）", fontsize=11.0, color="#1A1A1A", labelpad=4)
    ax_a.set_title("模式A标志指标随时间变化", fontsize=11.5, color="#111111", loc="left", pad=8)

    fig.text(0.015, 0.955, "A", fontsize=16.5, fontweight="bold", color="#111111", va="center", ha="left")

    # ------------------------------------------------------------------
    # Panel B: top-right line plot
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.558, 0.590, 0.365, 0.350])
    _clean_axes(ax_b)

    ax_b.plot([0, 3], [1.0, 1.0], linestyle=(0, (6, 5)), color="#6E6E6E", lw=1.0, zorder=1)
    ax_b.plot([0, 3], [-1.0, -1.0], linestyle=(0, (6, 5)), color="#6E6E6E", lw=1.0, zorder=1)

    b_gray_series = [
        ("M-B04", [0.0, 1.84, 0.18, 1.02], 1.38),
        ("M-B05", [0.0, 1.54, 1.28, 0.80], 1.11),
        ("M-B06", [0.0, 0.54, 0.10, 0.84], 0.84),
        ("M-B07", [0.0, 0.10, 0.40, 0.68], 0.57),
        ("M-B08", [0.0, -0.10, -0.26, 0.48], 0.30),
        ("M-B09", [0.0, -0.04, -0.14, 0.08], 0.03),
        ("M-B10", [0.0, -0.28, -0.54, 0.00], -0.24),
        ("M-B11", [0.0, -0.68, -0.30, -0.54], -0.51),
        ("M-B12", [0.0, -0.94, -0.24, -0.78], -0.78),
        ("M-B13", [0.0, -1.20, -0.70, -1.02], -1.05),
        ("M-B14", [0.0, -1.26, -1.18, -0.68], -1.32),
        ("M-B15", [0.0, -0.44, -1.12, -1.14], -1.59),
    ]

    for idx, (lbl, ys, ly) in enumerate(b_gray_series):
        ax_b.plot(x_t, ys, color=colors["b_grays"][idx], lw=1.50, solid_capstyle="round",
                  solid_joinstyle="round", zorder=2)
        ax_b.text(3.06, ly, lbl, fontsize=6.7, style="italic", color="#686868",
                  va="center", ha="left", clip_on=False)

    b_hi_series = [
        ("M-B01", [0.0, 3.92, 3.47, 3.64], colors["b_hi"][0], 2.10, 3.64),
        ("M-B02", [0.0, 1.20, 1.77, 2.75], colors["b_hi"][1], 2.05, 2.75),
        ("M-B03", [0.0, 0.68, -0.06, 2.07], colors["b_hi"][2], 2.05, 2.07),
    ]
    for lbl, ys, col, lw, ly in b_hi_series:
        ax_b.plot(x_t, ys, color=col, lw=lw, solid_capstyle="round",
                  solid_joinstyle="round", zorder=4)
        ax_b.text(3.06, ly, lbl, fontsize=8.3, style="italic", color="#111111",
                  va="center", ha="left", clip_on=False)

    ax_b.set_xlim(0.0, 3.08)
    ax_b.set_ylim(-2.05, 5.25)
    ax_b.set_xticks([0, 1, 2, 3])
    ax_b.set_xticklabels(["0", "12", "24", "48"], fontsize=10.2, color="#1A1A1A")
    ax_b.set_yticks([-2, 0, 2, 4])
    ax_b.set_yticklabels(["-2", "0", "2", "4"], fontsize=10.2, color="#1A1A1A")
    ax_b.set_ylabel("指标对数倍变化（Log2FC）", fontsize=11.0, color="#1A1A1A", labelpad=5)
    ax_b.set_xlabel("干预后时间（小时）", fontsize=11.0, color="#1A1A1A", labelpad=4)
    ax_b.set_title("模式B标志指标随时间变化", fontsize=11.5, color="#111111", loc="left", pad=8)

    fig.text(0.506, 0.955, "B", fontsize=16.5, fontweight="bold", color="#111111", va="center", ha="left")

    # ------------------------------------------------------------------
    # Panel C: left 3 stacked violins + right 2 stacked violins + swatch legend
    # ------------------------------------------------------------------
    fig.text(0.015, 0.498, "C", fontsize=16.5, fontweight="bold", color="#111111", va="center", ha="left")

    c_fill = colors["c_fill"]
    c_labels = ["对照1", "实验1", "对照2", "实验2"]
    xs_c = [0, 1, 2, 3]

    # Left column: 3 rows
    c_left_pos = [
        [0.068, 0.365, 0.228, 0.112],  # C1
        [0.068, 0.232, 0.228, 0.112],  # C2
        [0.068, 0.098, 0.228, 0.112],  # C3
    ]
    c_right_pos = [
        [0.355, 0.365, 0.228, 0.112],  # C4
        [0.355, 0.232, 0.228, 0.112],  # C5
    ]

    # --- C1 (CDH5) ---
    ax_c1 = fig.add_axes(c_left_pos[0])
    _clean_axes(ax_c1)
    _draw_thin_box_bar(ax_c1, 0, 0.12, 0.72, 1.40, half_w=0.38, mid_w=0.14, color=c_fill)
    _draw_kde_violin(ax_c1, 1, [0.18, 0.85, 1.25, 1.72], [0.12, 0.25, 0.28, 0.24], [0.22, 0.52, 0.90, 0.48], 0.0, 2.25, 0.40, c_fill)
    _draw_flat_whisker(ax_c1, 2, 0.72, base_w=0.36, cap_w=0.07)
    _draw_kde_violin(ax_c1, 3, [0.20, 0.75, 1.15, 1.75], [0.13, 0.22, 0.28, 0.23], [0.20, 0.95, 0.55, 0.45], 0.0, 2.28, 0.40, c_fill)
    _draw_bracket(ax_c1, 0, 1, 4.45, 0.26, "****", fs=8.0, text_offset=0.06)
    _draw_bracket(ax_c1, 2, 3, 4.45, 0.26, "****", fs=8.0, text_offset=0.06)
    ax_c1.set_xlim(-0.55, 3.55)
    ax_c1.set_ylim(-0.08, 6.2)
    ax_c1.set_yticks([0, 2, 4, 6])
    ax_c1.set_yticklabels(["0", "2", "4", "6"], fontsize=9.2)
    ax_c1.set_xticks([])
    ax_c1.text(-0.48, 5.45, "IND-C1", fontsize=10.0, style="italic", color="#111111", va="bottom", ha="left")

    # --- C2 (CDH13) ---
    ax_c2 = fig.add_axes(c_left_pos[1])
    _clean_axes(ax_c2)
    _draw_flat_whisker(ax_c2, 0, 0.78, base_w=0.36, cap_w=0.07)
    _draw_kde_violin(ax_c2, 1, [0.06, 0.48, 1.05, 1.75, 2.45], [0.12, 0.25, 0.30, 0.34, 0.25], [1.0, 0.34, 0.20, 0.09, 0.05], 0.0, 2.85, 0.42, c_fill)
    _draw_flat_whisker(ax_c2, 2, 0.80, base_w=0.36, cap_w=0.07)
    # Sparse narrow whisker for Control-like Xenograft 2
    _draw_flat_whisker(ax_c2, 3, 2.15, base_w=0.36, cap_w=0.07)
    for ty in [0.45, 0.90, 1.30, 1.65, 1.98]:
        ax_c2.plot([2.96, 3.04], [ty, ty], color="#4A4A4A", lw=0.65, zorder=3)
    _draw_bracket(ax_c2, 0, 1, 4.45, 0.26, "*", fs=9.0, text_offset=0.04)
    _draw_bracket(ax_c2, 2, 3, 4.45, 0.26, "ns", fs=8.0, text_offset=0.14)
    ax_c2.set_xlim(-0.55, 3.55)
    ax_c2.set_ylim(-0.08, 6.2)
    ax_c2.set_yticks([0, 2, 4, 6])
    ax_c2.set_yticklabels(["0", "2", "4", "6"], fontsize=9.2)
    ax_c2.set_xticks([])
    ax_c2.set_ylabel("响应水平", fontsize=10.2, color="#1A1A1A", labelpad=5)
    ax_c2.text(-0.48, 5.45, "IND-C2", fontsize=10.0, style="italic", color="#111111", va="bottom", ha="left")

    # --- C3 (PECAM1) ---
    ax_c3 = fig.add_axes(c_left_pos[2])
    _clean_axes(ax_c3)
    _draw_kde_violin(ax_c3, 0, [1.45, 2.05, 2.52], [0.32, 0.34, 0.26], [0.68, 0.85, 0.72], 0.92, 2.86, 0.40, c_fill, clip_zero=False)
    _draw_kde_violin(ax_c3, 1, [0.55, 1.45, 2.28, 2.85, 3.35], [0.30, 0.36, 0.38, 0.30, 0.24], [0.16, 0.56, 0.95, 0.62, 0.25], 0.02, 3.72, 0.41, c_fill, clip_zero=False)
    _draw_kde_violin(ax_c3, 2, [0.22, 0.72, 1.28, 1.65], [0.15, 0.22, 0.22, 0.16], [0.28, 0.95, 0.68, 0.22], 0.02, 1.82, 0.38, c_fill, clip_zero=False)
    _draw_kde_violin(ax_c3, 3, [0.58, 1.45, 2.25, 2.95, 3.38], [0.28, 0.34, 0.40, 0.38, 0.22], [0.18, 0.52, 0.90, 0.95, 0.88], 0.02, 3.60, 0.42, c_fill, clip_zero=False)
    _draw_bracket(ax_c3, 0, 1, 4.45, 0.26, "**", fs=8.8, text_offset=0.04)
    _draw_bracket(ax_c3, 2, 3, 4.45, 0.26, "****", fs=8.0, text_offset=0.06)
    ax_c3.set_xlim(-0.55, 3.55)
    ax_c3.set_ylim(-0.08, 6.2)
    ax_c3.set_yticks([0, 2, 4, 6])
    ax_c3.set_yticklabels(["0", "2", "4", "6"], fontsize=9.2)
    ax_c3.set_xticks(xs_c)
    ax_c3.set_xticklabels(c_labels, fontsize=9.2, rotation=40, ha="right", color="#1A1A1A")
    ax_c3.text(-0.48, 5.45, "IND-C3", fontsize=10.0, style="italic", color="#111111", va="bottom", ha="left")

    # --- C4 (RAMP3) ---
    ax_c4 = fig.add_axes(c_right_pos[0])
    _clean_axes(ax_c4)
    _draw_kde_violin(ax_c4, 0, [0.35, 0.72, 0.95], [0.14, 0.16, 0.12], [0.32, 0.95, 0.48], 0.10, 1.12, 0.40, c_fill, clip_zero=False)
    _draw_kde_violin(ax_c4, 1, [0.14, 0.70, 1.25, 1.85], [0.12, 0.14, 0.14, 0.18], [0.85, 0.95, 0.56, 0.18], 0.0, 2.38, 0.41, c_fill)
    _draw_flat_whisker(ax_c4, 2, 0.78, base_w=0.36, cap_w=0.07)
    _draw_kde_violin(ax_c4, 3, [0.14, 0.72, 1.00], [0.12, 0.16, 0.12], [0.95, 0.80, 0.42], 0.0, 1.15, 0.39, c_fill)
    _draw_bracket(ax_c4, 0, 1, 4.45, 0.26, "***", fs=8.5, text_offset=0.04)
    _draw_bracket(ax_c4, 2, 3, 4.45, 0.26, "**", fs=8.5, text_offset=0.04)
    ax_c4.set_xlim(-0.55, 3.55)
    ax_c4.set_ylim(-0.08, 6.2)
    ax_c4.set_yticks([0, 2, 4, 6])
    ax_c4.set_yticklabels(["0", "2", "4", "6"], fontsize=9.2)
    ax_c4.set_xticks([])
    ax_c4.text(-0.48, 5.45, "IND-C4", fontsize=10.0, style="italic", color="#111111", va="bottom", ha="left")

    # --- C5 (TM4SF18) ---
    ax_c5 = fig.add_axes(c_right_pos[1])
    _clean_axes(ax_c5)
    _draw_kde_violin(ax_c5, 0, [0.08, 0.58], [0.10, 0.12], [0.95, 0.60], 0.0, 0.75, 0.36, c_fill)
    _draw_kde_violin(ax_c5, 1, [0.10, 0.58, 1.15, 1.58], [0.12, 0.16, 0.20, 0.16], [0.92, 0.88, 0.32, 0.10], 0.0, 1.82, 0.41, c_fill)
    _draw_flat_whisker(ax_c5, 2, 0.0, base_w=0.36, cap_w=0.07)
    _draw_flat_whisker(ax_c5, 3, 0.68, base_w=0.36, cap_w=0.07)
    _draw_bracket(ax_c5, 0, 1, 4.45, 0.26, "**", fs=8.5, text_offset=0.04)
    _draw_bracket(ax_c5, 2, 3, 4.45, 0.26, "ns", fs=8.0, text_offset=0.14)
    ax_c5.set_xlim(-0.55, 3.55)
    ax_c5.set_ylim(-0.08, 6.2)
    ax_c5.set_yticks([0, 2, 4, 6])
    ax_c5.set_yticklabels(["0", "2", "4", "6"], fontsize=9.2)
    ax_c5.set_xticks(xs_c)
    ax_c5.set_xticklabels(c_labels, fontsize=9.2, rotation=40, ha="right", color="#1A1A1A")
    ax_c5.text(-0.48, 5.45, "IND-C5", fontsize=10.0, style="italic", color="#111111", va="bottom", ha="left")

    # Legend swatch under right column of Panel C
    leg_c = fig.legend(
        handles=[Patch(facecolor=c_fill, edgecolor="none", label="A类通道单元")],
        loc="center",
        bbox_to_anchor=(0.468, 0.088),
        frameon=False,
        fontsize=10.8,
        handlelength=1.5,
        handleheight=1.5,
        handletextpad=0.65,
    )
    for text in leg_c.get_texts():
        text.set_color("#1A1A1A")

    # ------------------------------------------------------------------
    # Panel D: 2 stacked grouped violins + right vertical circle legend
    # ------------------------------------------------------------------
    fig.text(0.618, 0.498, "D", fontsize=16.5, fontweight="bold", color="#111111", va="center", ha="left")

    d_fills = colors["d_fills"]
    xs_d = [0.0, 0.85, 2.25, 3.10]
    d_xlabels = ["来源A", "来源B", "来源A", "来源B"]

    # --- D1 (ANKRD22) ---
    ax_d1 = fig.add_axes([0.668, 0.315, 0.218, 0.150])
    _clean_axes(ax_d1)
    _draw_flat_whisker(ax_d1, xs_d[0], 1.12, base_w=0.32, cap_w=0.05)
    _draw_kde_violin(ax_d1, xs_d[1], [0.08, 0.42, 0.85, 1.32, 1.65], [0.10, 0.20, 0.22, 0.22, 0.15],
                     [1.0, 0.35, 0.42, 0.56, 0.28], 0.0, 1.85, 0.34, d_fills[1])
    _draw_flat_whisker(ax_d1, xs_d[2], 0.68, base_w=0.32, cap_w=0.05)
    _draw_kde_violin(ax_d1, xs_d[3], [0.14, 0.72, 1.16, 1.62, 1.98], [0.14, 0.28, 0.26, 0.24, 0.12],
                     [0.42, 1.0, 0.82, 0.44, 0.32], 0.0, 2.08, 0.35, d_fills[3])
    _draw_bracket(ax_d1, xs_d[0], xs_d[1], 2.38, 0.15, "**", fs=9.0, text_offset=0.03)
    _draw_bracket(ax_d1, xs_d[2], xs_d[3], 2.38, 0.15, "**", fs=9.0, text_offset=0.03)
    ax_d1.set_xlim(-0.48, 3.58)
    ax_d1.set_ylim(-0.05, 3.15)
    ax_d1.set_yticks([0, 1, 2, 3])
    ax_d1.set_yticklabels(["0", "1", "2", "3"], fontsize=9.6)
    ax_d1.set_xticks([])
    ax_d1.text(-0.42, 2.75, "IND-D1", fontsize=10.3, style="italic", color="#111111", va="bottom", ha="left")

    # --- D2 (SLAMF8) ---
    ax_d2 = fig.add_axes([0.668, 0.138, 0.218, 0.150])
    _clean_axes(ax_d2)
    _draw_flat_whisker(ax_d2, xs_d[0], 1.12, base_w=0.32, cap_w=0.05)
    _draw_kde_violin(ax_d2, xs_d[1], [0.06, 0.36, 0.76, 1.12, 1.32], [0.09, 0.16, 0.19, 0.16, 0.12],
                     [1.0, 0.22, 0.65, 0.42, 0.15], 0.0, 1.44, 0.33, d_fills[1])
    _draw_flat_whisker(ax_d2, xs_d[2], 0.0, base_w=0.32, cap_w=0.05)
    _draw_flat_whisker(ax_d2, xs_d[3], 0.70, base_w=0.32, cap_w=0.05)
    _draw_bracket(ax_d2, xs_d[0], xs_d[1], 2.38, 0.15, "***", fs=8.8, text_offset=0.03)
    _draw_bracket(ax_d2, xs_d[2], xs_d[3], 2.38, 0.15, "ns", fs=8.4, text_offset=0.08)
    ax_d2.set_xlim(-0.48, 3.58)
    ax_d2.set_ylim(-0.05, 3.15)
    ax_d2.set_yticks([0, 1, 2, 3])
    ax_d2.set_yticklabels(["0", "1", "2", "3"], fontsize=9.6)
    ax_d2.set_xticks(xs_d)
    ax_d2.set_xticklabels(d_xlabels, fontsize=9.6, rotation=32, ha="right", color="#1A1A1A")
    ax_d2.text(-0.42, 2.75, "IND-D2", fontsize=10.3, style="italic", color="#111111", va="bottom", ha="left")

    # Shared y-label for Panel D centered across both D1 and D2
    fig.text(0.632, 0.302, "响应水平", fontsize=10.5, color="#1A1A1A", rotation=90, va="center", ha="center")
    # Shared x-label under Panel D
    fig.text(0.777, 0.045, "来源A与来源B协同单元", fontsize=10.8, color="#1A1A1A", va="center", ha="center")

    # Right-side vertical legend for Panel D
    d_leg_handles = [
        Line2D([0], [0], marker="o", color="w", label="对照 1", markerfacecolor=d_fills[0], markersize=10.5, markeredgewidth=0),
        Line2D([0], [0], marker="o", color="w", label="实验 1", markerfacecolor=d_fills[1], markersize=10.5, markeredgewidth=0),
        Line2D([0], [0], marker="o", color="w", label="对照 2", markerfacecolor=d_fills[2], markersize=10.5, markeredgewidth=0),
        Line2D([0], [0], marker="o", color="w", label="实验 2", markerfacecolor=d_fills[3], markersize=10.5, markeredgewidth=0),
    ]
    leg_d = fig.legend(
        handles=d_leg_handles,
        loc="center left",
        bbox_to_anchor=(0.892, 0.295),
        frameon=False,
        fontsize=10.2,
        labelspacing=0.68,
        handletextpad=0.45,
        borderaxespad=0.0,
    )
    for text in leg_d.get_texts():
        text.set_color("#1A1A1A")

    # Preserve exact full-canvas aspect ratio matching reference image (2973x2221, AR=1.339)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.08, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    out_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    build_figure(out_path)
