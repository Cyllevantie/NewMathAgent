import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.patches import Rectangle
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors():
    use_custom = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if use_custom:
        pal = list(get_palette("auto"))
        while len(pal) < 6:
            pal = pal + pal
        colors = {
            "green_bar": pal[0],
            "area_top": pal[1],
            "area_bot": pal[2],
            "c1": pal[1],
            "c2": pal[3],
            "comb_obs": pal[2],
            "comb_exp": "#1A1A1A",
        }
    else:
        colors = {
            "green_bar": "#009345",
            "area_top": "#F08865",
            "area_bot": "#4E9CC2",
            "c1": "#ED6C3D",
            "c2": "#7E57A0",
            "comb_obs": "#3B57A6",
            "comb_exp": "#151515",
        }

    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
    else:
        cmap = LinearSegmentedColormap.from_list(
            "antag_black_synergy",
            [
                (0.00, "#0082F3"),
                (0.22, "#0058A8"),
                (0.42, "#001933"),
                (0.50, "#030302"),
                (0.58, "#262600"),
                (0.78, "#9E9B00"),
                (1.00, "#F5F200"),
            ],
            N=256,
        )
    return colors, cmap


def _build_heatmap_data():
    """Return 3 x 4 list of (4, 10) D-score arrays."""
    # Rows: 基准对照, 抑制态 E, 阻尼态 D
    # Cols: 预处理时间 -24, -4, -1, 0 h
    # Each matrix: y=[0, 1, 10, 100], x=[0.01, 0.02, 0.039, 0.078, 0.16, 0.31, 0.63, 1.25, 2.5, 5]
    row0 = [
        # -24 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.01, 0.00, 0.00, 0.00, -0.02, -0.04, -0.06, -0.08, -0.09, -0.10],
            [0.07, 0.08, 0.12, 0.10, 0.07, 0.04, 0.00, -0.04, -0.08, -0.12],
            [0.01, 0.02, 0.03, 0.02, -0.02, -0.06, -0.11, -0.14, -0.17, -0.21],
        ]),
        # -4 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.01, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.06, 0.10, 0.13, 0.16, 0.14, 0.18, 0.13, 0.11, 0.06, 0.00],
            [0.12, 0.14, 0.17, 0.17, 0.12, 0.10, 0.02, -0.04, -0.10, -0.15],
        ]),
        # -1 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.00, 0.01, 0.03, 0.02, 0.01, 0.00, 0.00, 0.00],
            [0.08, 0.13, 0.18, 0.18, 0.21, 0.19, 0.15, 0.11, 0.09, 0.05],
            [0.14, 0.18, 0.20, 0.19, 0.18, 0.14, 0.09, 0.05, 0.01, -0.03],
        ]),
        # 0 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.01, 0.00, 0.00, 0.01, 0.01, 0.04, 0.02, 0.02, 0.00],
            [0.07, 0.12, 0.17, 0.18, 0.18, 0.15, 0.17, 0.13, 0.10, 0.06],
            [0.15, 0.20, 0.20, 0.19, 0.16, 0.13, 0.11, 0.07, -0.01, -0.08],
        ]),
    ]

    row1 = [
        # -24 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.00, 0.00, -0.01, -0.02, -0.03, -0.02, -0.04, -0.05],
            [0.14, 0.14, 0.18, 0.12, 0.13, 0.10, 0.03, -0.04, -0.08, -0.14],
            [0.12, 0.14, 0.12, 0.09, 0.05, 0.02, -0.05, -0.11, -0.16, -0.22],
        ]),
        # -4 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.01, 0.00, 0.00, 0.00, 0.02],
            [0.09, 0.16, 0.19, 0.26, 0.16, 0.17, 0.13, 0.09, 0.09, 0.04],
            [0.28, 0.34, 0.40, 0.39, 0.34, 0.29, 0.23, 0.14, 0.10, 0.02],
        ]),
        # -1 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.00, 0.00, 0.01, 0.00, 0.00, 0.02, 0.00, 0.01],
            [0.10, 0.18, 0.23, 0.25, 0.28, 0.21, 0.19, 0.18, 0.12, 0.07],
            [0.26, 0.34, 0.39, 0.39, 0.37, 0.29, 0.27, 0.18, 0.12, 0.05],
        ]),
        # 0 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.01, 0.02, 0.00, 0.03, 0.01, 0.03, 0.00, 0.01],
            [0.11, 0.15, 0.21, 0.25, 0.22, 0.24, 0.18, 0.16, 0.14, 0.07],
            [0.26, 0.35, 0.39, 0.40, 0.38, 0.34, 0.26, 0.24, 0.16, 0.06],
        ]),
    ]

    row2 = [
        # -24 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, -0.06, -0.09, -0.04, 0.00, 0.01, 0.02, 0.03, 0.04],
            [0.00, 0.01, 0.00, 0.00, 0.02, 0.02, 0.02, 0.02, 0.03, 0.04],
        ]),
        # -4 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.01, 0.01, 0.03, 0.08, 0.11],
            [0.00, 0.00, 0.01, 0.01, 0.00, 0.00, 0.00, 0.00, 0.01, 0.01],
        ]),
        # -1 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.01, 0.02, 0.04, 0.08, 0.11],
            [0.00, 0.00, 0.01, 0.01, 0.01, 0.00, 0.00, 0.00, 0.00, 0.00],
        ]),
        # 0 h
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],
            [0.00, 0.00, 0.00, 0.00, 0.01, 0.01, 0.01, 0.03, 0.07, 0.11],
            [0.00, 0.00, 0.01, 0.01, 0.01, 0.01, 0.01, 0.00, 0.00, 0.00],
        ]),
    ]

    return [row0, row1, row2]


def _style_mini_ax(ax, bg_color):
    ax.set_facecolor(bg_color)
    ax.set_xlim(0, 48)
    ax.set_ylim(0, 1.04)
    ax.set_xticks([0, 24, 48])
    ax.set_xticklabels(["0", "24", "48"], fontsize=8.8)
    ax.set_yticks([0.0, 0.5, 1.0])
    ax.set_yticklabels(["0.0", "0.5", "1.0"], fontsize=8.8)
    ax.set_xlabel("时间 (h)", fontsize=9.2, labelpad=2.5)
    ax.set_ylabel("响应率", fontsize=9.2, labelpad=2.0)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#222222")
    ax.spines["bottom"].set_color("#222222")
    ax.tick_params(axis="both", length=3.0, width=0.8, pad=2.0, color="#222222")


def _draw_panel_a(fig, colors):
    ax = fig.add_axes([0.042, 0.675, 0.300, 0.280])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10)
    ax.axis("off")

    # Section title & underline
    ax.text(0.15, 8.75, "分时动态调制分析 (tskMP) 流程", fontsize=10.5, color="#1A1A1A",
            ha="left", va="bottom", fontweight="normal")
    ax.plot([0.12, 9.85], [8.50, 8.50], color="#444444", lw=0.9)

    # Sub-header above arrows
    ax.text(1.75, 7.35, "输入脉冲\n加载", fontsize=9.5, color="#1A1A1A",
            ha="center", va="center", linespacing=1.18)

    # Downward arrows at -24, -4, -1, 0
    x_ticks = [0.68, 1.85, 2.32, 2.74]
    y_arrow_top = 6.65
    y_arrow_bot = 5.45
    for xt in x_ticks:
        ax.annotate(
            "",
            xy=(xt, y_arrow_bot),
            xytext=(xt, y_arrow_top),
            arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.38", color="#1A1A1A", lw=1.05),
        )

    # Additional stacked arrows at x=0
    for y_row, label in [
        (5.98, "基准或因子 A (0, 1, 10, 100 nM)"),
        (4.78, "基准、因子 B 或 C (10 档梯度)"),
        (3.58, "基准、阻尼 D (1 μM) 或抑制 E (25 μM)"),
    ]:
        if y_row < 5.5:
            ax.annotate(
                "",
                xy=(2.74, y_row - 0.58),
                xytext=(2.74, y_row + 0.36),
                arrowprops=dict(arrowstyle="-|>,head_width=0.22,head_length=0.38", color="#1A1A1A", lw=1.05),
            )
        ax.text(2.98, y_row - 0.12, label, fontsize=9.3, color="#1A1A1A", ha="left", va="center")

    # Timeline axis at y = 2.05
    y_line = 2.05
    bar_x0, bar_x1 = 2.74, 8.65
    bar_h = 0.72
    ax.plot([0.30, 1.15], [y_line, y_line], color="#1A1A1A", lw=1.15)
    ax.plot([1.35, 9.25], [y_line, y_line], color="#1A1A1A", lw=1.15)

    # Double diagonal axis break between -24 and -4
    for dx in (-0.06, 0.07):
        ax.plot([1.19 + dx, 1.31 + dx], [y_line - 0.24, y_line + 0.24], color="#1A1A1A", lw=0.9)

    # Green imaging bar from 0 to 48
    rect = Rectangle((bar_x0, y_line), bar_x1 - bar_x0, bar_h,
                     facecolor=colors["green_bar"], edgecolor="#1A1A1A", lw=0.85, zorder=3)
    ax.add_patch(rect)

    # Ticks and tick labels
    tick_specs = [
        (0.68, "-24"),
        (1.85, "-4"),
        (2.32, "-1"),
        (2.74, "0"),
        (8.65, "48"),
    ]
    for xt, txt in tick_specs:
        ax.plot([xt, xt], [y_line - 0.16, y_line], color="#1A1A1A", lw=0.95)
        ax.text(xt, y_line - 0.36, txt, fontsize=8.8, color="#1A1A1A", ha="center", va="top")

    # Green monitoring text & x-axis label
    ax.text((bar_x0 + bar_x1) / 2.0, 1.38, "连续时序监测", fontsize=9.2,
            color=colors["green_bar"], ha="center", va="top", fontweight="normal")
    ax.text((bar_x0 + bar_x1) / 2.0, 0.35, "时间 (h)", fontsize=9.5,
            color="#1A1A1A", ha="center", va="top")


def _draw_panel_b(fig, colors):
    # Shaded background container spanning all three subpanels
    bg_ax = fig.add_axes([0.365, 0.675, 0.592, 0.285], zorder=0)
    bg_ax.set_xlim(0, 1.0)
    bg_ax.set_ylim(0, 1.0)
    bg_ax.axis("off")

    # Title and horizontal divider
    bg_ax.text(0.50, 0.90, "协同交互响应计算", fontsize=10.5, color="#1A1A1A", ha="center", va="bottom")
    bg_ax.plot([0.00, 1.00], [0.87, 0.87], color="#444444", lw=0.9)

    # Three contiguous shaded boxes: i, ii, iii
    bg_i = "#F1F1F3"
    bg_ii = "#E6E7E9"
    bg_iii = "#D1D2D4"
    bg_ax.add_patch(Rectangle((0.00, 0.00), 0.212, 0.862, facecolor=bg_i, edgecolor="none"))
    bg_ax.add_patch(Rectangle((0.212, 0.00), 0.388, 0.862, facecolor=bg_ii, edgecolor="none"))
    bg_ax.add_patch(Rectangle((0.600, 0.00), 0.400, 0.862, facecolor=bg_iii, edgecolor="none"))

    # Italic subpanel labels
    bg_ax.text(0.012, 0.835, "i", fontsize=10.5, style="italic", color="#1A1A1A", ha="left", va="top")
    bg_ax.text(0.225, 0.835, "ii", fontsize=10.5, style="italic", color="#1A1A1A", ha="left", va="top")
    bg_ax.text(0.613, 0.835, "iii", fontsize=10.5, style="italic", color="#1A1A1A", ha="left", va="top")

    # --- Subpanel i formula ---
    bg_ax.text(0.036, 0.720, r"$\mathrm{nRF^{AUC}} =$", fontsize=9.4, color="#1A1A1A", ha="left", va="center")
    bg_ax.text(0.148, 0.775, r"$\mathrm{RF^{AUC}}$", fontsize=9.0, color=colors["area_bot"],
               ha="center", va="center", fontweight="bold")
    bg_ax.plot([0.112, 0.184], [0.720, 0.720], color="#1A1A1A", lw=0.95)
    bg_ax.text(0.148, 0.660, r"$\mathrm{RF^{MaxAUC}}$", fontsize=9.0, color=colors["area_top"],
               ha="center", va="center", fontweight="bold")

    # --- Subpanel ii title & equations ---
    bg_ax.text(0.312, 0.748, "单因素\n响应", fontsize=9.4, color="#1A1A1A",
               ha="center", va="center", linespacing=1.18)

    x_eq2 = 0.398
    bg_ax.text(x_eq2, 0.770, r"$\mathrm{nRF^{AUC}}$ (示例)", fontsize=9.2, color="#1A1A1A", ha="left", va="center")
    bg_ax.plot([x_eq2, x_eq2 + 0.145], [0.725, 0.725], color="#333333", lw=0.8)
    bg_ax.text(x_eq2, 0.655, "C1 = 0.17", fontsize=9.3, color=colors["c1"], ha="left", va="center", fontweight="normal")
    bg_ax.text(x_eq2, 0.565, "C2 = 0.01", fontsize=9.3, color=colors["c2"], ha="left", va="center", fontweight="normal")

    bg_ax.text(x_eq2, 0.410, "预期响应 (Bliss):", fontsize=9.2, color="#1A1A1A", ha="left", va="center")
    bg_ax.plot([x_eq2, x_eq2 + 0.165], [0.365, 0.365], color="#333333", lw=0.8)
    bg_ax.text(x_eq2, 0.285, "=", fontsize=8.4, color="#1A1A1A", ha="left", va="center")
    bg_ax.text(x_eq2 + 0.016, 0.285, "C1", fontsize=8.4, color=colors["c1"], ha="left", va="center")
    bg_ax.text(x_eq2 + 0.041, 0.285, "+", fontsize=8.4, color="#1A1A1A", ha="left", va="center")
    bg_ax.text(x_eq2 + 0.056, 0.285, "C2", fontsize=8.4, color=colors["c2"], ha="left", va="center")
    bg_ax.text(x_eq2 + 0.081, 0.285, "−(", fontsize=8.4, color="#1A1A1A", ha="left", va="center")
    bg_ax.text(x_eq2 + 0.101, 0.285, "C1", fontsize=8.4, color=colors["c1"], ha="left", va="center")
    bg_ax.text(x_eq2 + 0.125, 0.285, "×", fontsize=8.4, color="#1A1A1A", ha="left", va="center")
    bg_ax.text(x_eq2 + 0.139, 0.285, "C2", fontsize=8.4, color=colors["c2"], ha="left", va="center")
    bg_ax.text(x_eq2 + 0.162, 0.285, ")", fontsize=8.4, color="#1A1A1A", ha="left", va="center")
    bg_ax.text(x_eq2, 0.195, "= 0.18", fontsize=9.3, color="#1A1A1A", ha="left", va="center")

    # --- Subpanel iii title & equations ---
    bg_ax.text(0.692, 0.748, "组合\n响应", fontsize=9.4, color="#1A1A1A",
               ha="center", va="center", linespacing=1.18)

    x_eq3 = 0.824
    bg_ax.text(x_eq3, 0.770, r"$\mathrm{nRF^{AUC}}$ (示例)", fontsize=9.2, color="#1A1A1A", ha="left", va="center")
    bg_ax.plot([x_eq3, x_eq3 + 0.145], [0.725, 0.725], color="#333333", lw=0.8)
    bg_ax.text(x_eq3, 0.655, r"$\mathrm{C1+C2^{Obs}}$ = 0.45", fontsize=8.6, color=colors["comb_obs"],
               ha="left", va="center", fontweight="normal")
    bg_ax.text(x_eq3, 0.565, r"$\mathrm{C1+C2^{Expect}}$ = 0.18", fontsize=8.6, color=colors["comb_exp"],
               ha="left", va="center")

    bg_ax.text(x_eq3, 0.410, "偏离度 (D 值):", fontsize=9.2, color="#1A1A1A", ha="left", va="center")
    bg_ax.plot([x_eq3, x_eq3 + 0.165], [0.365, 0.365], color="#333333", lw=0.8)
    bg_ax.text(x_eq3, 0.285, "=", fontsize=8.2, color="#1A1A1A", ha="left", va="center")
    bg_ax.text(x_eq3 + 0.014, 0.285, r"$\mathrm{C1+C2^{Obs}}$", fontsize=7.5, color=colors["comb_obs"],
               ha="left", va="center")
    bg_ax.text(x_eq3 + 0.084, 0.285, "−", fontsize=8.2, color="#1A1A1A", ha="left", va="center")
    bg_ax.text(x_eq3 + 0.098, 0.285, r"$\mathrm{C1+C2^{Expect}}$", fontsize=7.5, color=colors["comb_exp"],
               ha="left", va="center")
    bg_ax.text(x_eq3, 0.195, "= 0.27", fontsize=9.3, color="#1A1A1A", ha="left", va="center")

    # Shared kinetic time series curves (smooth deterministic curves matching ref)
    t = np.linspace(0, 48, 200)
    # Curve C1 (single factor 1) ~ AUC 0.17
    y_c1 = 0.325 * (1.0 / (1.0 + np.exp(-0.115 * (t - 22.0))))
    y_c1 = np.maximum(0.0, y_c1 - y_c1[0])
    y_c1 = y_c1 * (0.315 / y_c1[-1])
    # Curve C2 (single factor 2) ~ AUC 0.01
    y_c2 = 0.042 * np.clip((t - 26.0) / 22.0, 0.0, 1.0) ** 1.35
    # Expected Bliss combination curve ~ AUC 0.18
    y_exp = y_c1 + y_c2 - y_c1 * y_c2
    # Observed combination curve ~ AUC 0.45
    y_obs = 0.855 * (1.0 / (1.0 + np.exp(-0.125 * (t - 20.5))))
    y_obs = np.maximum(0.0, y_obs - y_obs[0])
    y_obs = y_obs * (0.835 / y_obs[-1])

    # Inset axis i
    ax1 = fig.add_axes([0.402, 0.728, 0.060, 0.108], zorder=2)
    _style_mini_ax(ax1, bg_i)
    ax1.fill_between(t, y_exp, 1.0, color=colors["area_top"], alpha=0.95, linewidth=0)
    ax1.fill_between(t, 0.0, y_exp, color=colors["area_bot"], alpha=0.95, linewidth=0)
    ax1.plot(t, y_exp, color="#151515", lw=2.3)

    # Inset axis ii
    ax2 = fig.add_axes([0.520, 0.728, 0.056, 0.108], zorder=2)
    _style_mini_ax(ax2, bg_ii)
    ax2.plot(t, y_c1, color=colors["c1"], lw=2.5)
    ax2.plot(t, y_c2, color=colors["c2"], lw=2.5)
    ax2.text(50.5, y_c1[-1] + 0.02, "C1", fontsize=8.6, color=colors["c1"], ha="left", va="center", clip_on=False)
    ax2.text(50.5, y_c2[-1] + 0.01, "C2", fontsize=8.6, color=colors["c2"], ha="left", va="center", clip_on=False)

    # Inset axis iii
    ax3 = fig.add_axes([0.754, 0.728, 0.048, 0.108], zorder=2)
    _style_mini_ax(ax3, bg_iii)
    ax3.plot(t, y_obs, color=colors["comb_obs"], lw=2.5)
    ax3.plot(t, y_exp, color=colors["comb_exp"], lw=2.5)
    ax3.text(49.5, y_obs[-1] + 0.03, r"$\mathrm{C1+C2^{Obs}}$", fontsize=7.4,
             color=colors["comb_obs"], ha="left", va="center", clip_on=False)
    ax3.text(49.5, y_exp[-1] + 0.04, r"$\mathrm{C1+C2^{Expect}}$", fontsize=7.4,
             color=colors["comb_exp"], ha="left", va="center", clip_on=False)


def _draw_panel_c(fig, cmap):
    mats = _build_heatmap_data()
    col_titles = ["-24", "-4", "-1", "0"]
    row_titles = ["基准对照", "抑制态 E", "阻尼态 D"]
    y_labels = ["0", "1", "10", "100"]
    x_labels = ["0.01", "0.02", "0.039", "0.078", "0.16", "0.31", "0.63", "1.25", "2.5", "5"]

    x_start = 0.095
    y_top = 0.448
    hm_w = 0.166
    hm_h = 0.123
    x_gap = 0.028
    y_gap = 0.031

    # Master title centered above the 4 columns
    grid_left = x_start
    grid_right = x_start + 4 * hm_w + 3 * x_gap
    grid_cx = (grid_left + grid_right) / 2.0
    fig.text(grid_cx, y_top + hm_h + 0.044, "因子 A 对体系 X 响应状态的调制矩阵",
             fontsize=11.0, color="#1A1A1A", ha="center", va="bottom")

    # Pretreatment label to the right of column headers
    fig.text(grid_right + 0.016, y_top + hm_h + 0.012, "预处理 (h)",
             fontsize=9.8, color="#1A1A1A", ha="left", va="bottom")

    im_ref = None
    for r in range(3):
        y0 = y_top - r * (hm_h + y_gap)
        for c in range(4):
            x0 = x_start + c * (hm_w + x_gap)
            ax = fig.add_axes([x0, y0, hm_w, hm_h])
            im_ref = ax.imshow(
                mats[r][c],
                cmap=cmap,
                vmin=-0.4,
                vmax=0.4,
                aspect="auto",
                interpolation="nearest",
            )

            # Cell separator lines
            ax.set_xticks(np.arange(-0.5, 10, 1), minor=True)
            ax.set_yticks(np.arange(-0.5, 4, 1), minor=True)
            ax.grid(which="minor", color="#1A1A1A", linestyle="-", linewidth=0.55)
            ax.tick_params(which="minor", bottom=False, left=False)

            # Major ticks
            ax.set_xticks(np.arange(10))
            ax.set_yticks(np.arange(4))
            ax.tick_params(axis="x", which="major", direction="out", length=4.0, width=0.8, color="#1A1A1A", pad=2.5)
            ax.tick_params(axis="y", which="major", direction="out", length=4.0, width=0.8, color="#1A1A1A", pad=2.5)

            if r == 0:
                ax.set_title(col_titles[c], fontsize=9.8, color="#1A1A1A", pad=6.0)

            if c == 0:
                ax.set_yticklabels(y_labels, fontsize=9.3, color="#1A1A1A")
            else:
                ax.set_yticklabels([])

            if r == 2:
                ax.set_xticklabels(x_labels, fontsize=9.0, color="#1A1A1A", rotation=90, ha="center", va="top")
            else:
                ax.set_xticklabels([])

            # Clean black border
            for sp in ax.spines.values():
                sp.set_visible(True)
                sp.set_color("#1A1A1A")
                sp.set_linewidth(0.85)

        # Row group label on far right of column 3
        fig.text(
            grid_right + 0.016,
            y0 + hm_h / 2.0,
            row_titles[r],
            fontsize=9.8,
            color="#1A1A1A",
            ha="left",
            va="center",
            rotation=-90,
        )

    # Master axis labels
    grid_bottom = y_top - 2 * (hm_h + y_gap)
    grid_cy = (grid_bottom + y_top + hm_h) / 2.0
    fig.text(0.052, grid_cy, "调控因子 A (nM)", fontsize=10.5, color="#1A1A1A",
             ha="center", va="center", rotation=90)
    fig.text(grid_cx, grid_bottom - 0.088, "激励因子 C (μM)", fontsize=10.5, color="#1A1A1A",
             ha="center", va="top")

    # Colorbar centered vertically between rows 0 and 2
    cb_w = 0.0155
    cb_h = 0.165
    cb_x = grid_right + 0.049
    cb_y = grid_cy - cb_h / 2.0
    cax = fig.add_axes([cb_x, cb_y, cb_w, cb_h])
    cbar = fig.colorbar(im_ref, cax=cax)
    cbar.set_ticks([-0.4, -0.2, 0.0, 0.2, 0.4])
    cbar.set_ticklabels(["-0.4", "-0.2", "0", "0.2", "0.4"])
    cbar.ax.tick_params(labelsize=9.0, length=3.0, width=0.8, color="#1A1A1A", pad=2.5)
    cbar.outline.set_edgecolor("#1A1A1A")
    cbar.outline.set_linewidth(0.85)

    # Colorbar annotations
    fig.text(cb_x + cb_w / 2.0, cb_y + cb_h + 0.014, "协同增强", fontsize=9.2, style="italic",
             color="#1A1A1A", ha="center", va="bottom")
    fig.text(cb_x + cb_w / 2.0, cb_y - 0.014, "拮抗抑制", fontsize=9.2, style="italic",
             color="#1A1A1A", ha="center", va="top")
    fig.text(cb_x + cb_w + 0.040, cb_y + cb_h / 2.0, "D 值", fontsize=9.6, color="#1A1A1A",
             ha="center", va="center", rotation=-90)


def main():
    out_png = Path(
        sys.argv[1] if len(sys.argv) > 1 else os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, cmap = _resolve_colors()

    fig = plt.figure(figsize=(13.5, 7.2), facecolor="#FFFFFF")

    _draw_panel_a(fig, colors)
    _draw_panel_b(fig, colors)
    _draw_panel_c(fig, cmap)

    # Top-level bold panel letters A, B, C
    fig.text(0.025, 0.945, "A", fontsize=17.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.352, 0.945, "B", fontsize=17.5, fontweight="bold", color="#111111", ha="left", va="center")
    fig.text(0.025, 0.642, "C", fontsize=17.5, fontweight="bold", color="#111111", ha="left", va="center")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
