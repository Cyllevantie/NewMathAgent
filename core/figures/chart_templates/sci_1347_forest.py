import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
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


def _blend_with_white(hex_color, weight):
    """Blend a hex color toward white; weight=1 returns original, weight=0 returns white."""
    hx = hex_color.lstrip("#")
    r, g, b = int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
    r = int(round(255 * (1 - weight) + r * weight))
    g = int(round(255 * (1 - weight) + g * weight))
    b = int(round(255 * (1 - weight) + b * weight))
    return f"#{r:02X}{g:02X}{b:02X}"


def _resolve_colors():
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if recolor:
        pal = get_palette("auto")
        c_red = pal[0]
        c_blue = pal[1] if len(pal) > 1 else pal[0]
        c_slate = pal[2] if len(pal) > 2 else "#6B7C88"
        c_extra = pal[3] if len(pal) > 3 else pal[0]
        return {
            "red": c_red,
            "red_line": c_red,
            "blue": c_blue,
            "slate": c_slate,
            "box_blue": _blend_with_white(c_blue, 0.30),
            "box_gray": _blend_with_white(c_slate, 0.25),
            "c_bg": _blend_with_white(c_slate, 0.12),
            "d_band": _blend_with_white(c_red, 0.18),
            "e_bg_light": _blend_with_white(c_extra, 0.16),
            "e_bg_dark": _blend_with_white(c_extra, 0.36),
            "g_bg": _blend_with_white(c_red, 0.13),
            "h_bg": _blend_with_white(c_extra, 0.18),
            "ink": "#181818",
            "muted": "#9EA0A5",
        }
    return {
        "red": "#EC1C24",
        "red_line": "#CD3628",
        "blue": "#2E52A8",
        "slate": "#7D8E98",
        "box_blue": "#D9E5F1",
        "box_gray": "#D4D5D7",
        "c_bg": "#F4F5F6",
        "d_band": "#FCEFE6",
        "e_bg_light": "#EBF1E7",
        "e_bg_dark": "#C6D4B3",
        "g_bg": "#FAF4EE",
        "h_bg": "#ECF2E8",
        "ink": "#0A0A0A",
        "muted": "#B6B8BC",
    }


def _style_minimal_ax(ax, facecolor="none"):
    ax.set_facecolor(facecolor)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#2A2A2A")
    ax.spines["bottom"].set_color("#2A2A2A")
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.tick_params(axis="both", colors="#1A1A1A", width=0.8, length=3.2, labelsize=9.2)


def _draw_ribbon(ax, x_max, y0, y1, ci0, ci1, color, lw=2.8, alpha=0.28, z=2):
    x = np.linspace(0, x_max, 80)
    t = x / x_max
    ym = y0 + (y1 - y0) * t
    # Slightly curved CI width that widens toward high x
    ci = ci0 + (ci1 - ci0) * (t ** 1.15)
    ax.fill_between(x, ym - ci, ym + ci, color=color, alpha=alpha, lw=0, zorder=z)
    ax.plot(x, ym, color=color, lw=lw, solid_capstyle="butt", zorder=z + 1)


def main():
    rng = np.random.default_rng(202604)
    col = _resolve_colors()

    fig = plt.figure(figsize=(13.10, 10.00), facecolor="#FFFFFF")

    # ------------------------------------------------------------------
    # Panel letters (Nature style bold lowercase)
    # ------------------------------------------------------------------
    panel_tags = [
        ("a", 0.012, 0.976),
        ("b", 0.312, 0.976),
        ("c", 0.785, 0.976),
        ("d", 0.012, 0.692),
        ("e", 0.288, 0.692),
        ("f", 0.288, 0.228),
        ("g", 0.635, 0.692),
        ("h", 0.635, 0.228),
    ]
    for tag, tx, ty in panel_tags:
        fig.text(tx, ty, tag, fontsize=12.5, fontweight="bold", color="#000000", ha="left", va="top")

    # ------------------------------------------------------------------
    # Panel a: Dual-y-axis line plot
    # ------------------------------------------------------------------
    ax_a = fig.add_axes([0.075, 0.768, 0.175, 0.188])
    _style_minimal_ax(ax_a, facecolor="#FFFFFF")

    # Left-axis curves (Δ普鲁克相关系数 ×10^-2)
    x_fg = np.array([1.5, 2.5, 3.5, 4.5])
    y_fg = np.array([2.64, 1.15, 0.65, 0.77])
    x_mn = np.array([1.65, 2.65, 3.65, 4.65])
    y_mn = np.array([0.97, 0.43, 0.49, 1.01])

    # Right-axis raw correlation mapped cleanly onto left y-space (log-like visual spacing matching ref)
    def _r_to_left(r):
        r = np.asarray(r, dtype=float)
        return 0.28 + 1.38 * (np.log(r) - np.log(0.2)) / (np.log(1.0) - np.log(0.2))

    x_bg = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    r_fg = np.array([0.37, 0.40, 0.41, 0.415, 0.42])
    r_mn = np.array([0.21, 0.222, 0.228, 0.233, 0.238])

    ax_a.plot(x_bg, _r_to_left(r_fg), color=col["muted"], lw=1.05, marker="o",
              ms=3.3, mfc="#FFFFFF", mec=col["muted"], mew=0.8, zorder=1)
    ax_a.plot(x_bg, _r_to_left(r_mn), color=col["muted"], lw=1.05, ls="--", marker="s",
              ms=3.0, mfc="#FFFFFF", mec=col["muted"], mew=0.8, zorder=1)

    ax_a.plot(x_fg, y_fg, color=col["ink"], lw=1.65, marker="o", ms=4.6,
              mfc=col["ink"], mec=col["ink"], zorder=3, label="物料组类")
    ax_a.plot(x_mn, y_mn, color=col["ink"], lw=1.55, ls="--", marker="s", ms=4.0,
              mfc=col["ink"], mec=col["ink"], zorder=3, label="宏观组分")

    # Significance bracket between x=1.5 and x=2.5
    by = 2.86
    ax_a.plot([1.5, 1.5, 2.5, 2.5], [2.74, by, by, 2.74], color="#1A1A1A", lw=0.85, clip_on=False)
    ax_a.text(2.0, by + 0.08, r"$P = 2.5 \times 10^{-5}$", ha="center", va="bottom",
              fontsize=9.3, color="#000000")

    ax_a.set_xlim(0.65, 5.45)
    ax_a.set_ylim(0.0, 3.05)
    ax_a.set_xticks([1, 2, 3, 4, 5])
    ax_a.set_yticks([0, 1, 2, 3])
    ax_a.set_xlabel("输入暴露天数", fontsize=10.2, labelpad=4)
    ax_a.set_ylabel("— Δ普鲁克相关系数\n" + r"($\times 10^{-2}$)", fontsize=9.8, labelpad=4)

    leg_a = ax_a.legend(loc="center right", bbox_to_anchor=(0.98, 0.68), frameon=False,
                        fontsize=9.0, handlelength=2.1, handletextpad=0.5, labelspacing=0.45)
    for t in leg_a.get_texts():
        t.set_color("#111111")

    # Right axis overlay with log-spaced ticks matching reference
    ax_ar = ax_a.twinx()
    ax_ar.set_ylim(ax_a.get_ylim())
    ax_ar.spines["top"].set_visible(False)
    ax_ar.spines["left"].set_visible(False)
    ax_ar.spines["bottom"].set_visible(False)
    ax_ar.spines["right"].set_color("#333333")
    ax_ar.spines["right"].set_linewidth(0.85)
    ax_ar.spines["right"].set_bounds(0.0, 2.66)
    rticks = [0.2, 0.4, 0.6, 0.8, 1.0]
    ax_ar.set_yticks([_r_to_left(v) for v in rticks])
    ax_ar.set_yticklabels([f"{v:.1f}" for v in rticks], fontsize=8.8, color="#1A1A1A")
    ax_ar.tick_params(axis="y", width=0.75, length=2.8, pad=3)
    ax_ar.set_ylabel("— 普鲁克相关系数", fontsize=9.5, labelpad=7)

    # ------------------------------------------------------------------
    # Panel b: Conceptual DAG schematic
    # ------------------------------------------------------------------
    ax_b = fig.add_axes([0.320, 0.742, 0.430, 0.232])
    ax_b.set_xlim(0, 10)
    ax_b.set_ylim(0, 5.2)
    ax_b.axis("off")

    # Header above left box
    ax_b.text(1.78, 4.92, "前期 2 日暴露", ha="center", va="center", fontsize=10.5, color="#111111")

    # Left blue rounded box
    box_l = FancyBboxPatch(
        (0.22, 0.72), 3.22, 3.68,
        boxstyle="round,pad=0.06,rounding_size=0.35",
        facecolor=col["box_blue"], edgecolor="none", zorder=1
    )
    ax_b.add_patch(box_l)
    ax_b.text(2.14, 3.62, "强扰动因子", ha="center", va="center", fontsize=10.4, color="#111111", zorder=3)
    ax_b.text(2.14, 2.55, "液态输入", ha="center", va="center", fontsize=10.4, color="#111111", zorder=3)
    ax_b.text(2.14, 1.48, "常规输入量", ha="center", va="center", fontsize=10.4, color="#111111", zorder=3)

    # Dashed bidirectional curved arrow inside left box
    dash_arr = FancyArrowPatch(
        (0.95, 3.55), (0.95, 1.50),
        connectionstyle="arc3,rad=0.42",
        arrowstyle="<|-|>,head_length=3.8,head_width=2.4",
        linestyle=(0, (3.2, 2.6)), lw=1.1, color="#1A1A1A", zorder=3
    )
    ax_b.add_patch(dash_arr)

    # Center text
    ax_b.text(4.84, 2.55, "系统状态谱", ha="center", va="center", fontsize=11.0, color="#111111", zorder=3)

    # Right top gray rounded box
    box_rt = FancyBboxPatch(
        (6.22, 3.12), 3.45, 1.25,
        boxstyle="round,pad=0.05,rounding_size=0.30",
        facecolor=col["box_gray"], edgecolor="none", zorder=1
    )
    ax_b.add_patch(box_rt)
    ax_b.text(7.94, 3.74, "节点级恒定量", ha="center", va="center", fontsize=10.4, color="#111111", zorder=3)

    # Right bottom blue rounded box
    box_rb = FancyBboxPatch(
        (6.22, 0.72), 3.45, 1.25,
        boxstyle="round,pad=0.05,rounding_size=0.30",
        facecolor=col["box_blue"], edgecolor="none", zorder=1
    )
    ax_b.add_patch(box_rb)
    ax_b.text(7.94, 1.34, "相对切换时刻", ha="center", va="center", fontsize=10.4, color="#111111", zorder=3)

    # Three curved arrows pointing into 系统状态谱
    arr_l = FancyArrowPatch(
        (3.52, 3.38), (4.62, 3.22),
        connectionstyle="arc3,rad=-0.65",
        arrowstyle="->,head_length=4.5,head_width=3.0",
        lw=1.2, color="#1A1A1A", zorder=3
    )
    arr_rt = FancyArrowPatch(
        (6.14, 3.52), (5.06, 3.22),
        connectionstyle="arc3,rad=0.62",
        arrowstyle="->,head_length=4.5,head_width=3.0",
        lw=1.2, color="#1A1A1A", zorder=3
    )
    arr_rb = FancyArrowPatch(
        (6.14, 1.42), (5.06, 1.88),
        connectionstyle="arc3,rad=-0.62",
        arrowstyle="->,head_length=4.5,head_width=3.0",
        lw=1.2, color="#1A1A1A", zorder=3
    )
    for ar in (arr_l, arr_rt, arr_rb):
        ax_b.add_patch(ar)

    # ------------------------------------------------------------------
    # Panel c: Conditioning / Switching mode forest plot
    # ------------------------------------------------------------------
    ax_c = fig.add_axes([0.858, 0.768, 0.124, 0.188])
    _style_minimal_ax(ax_c, facecolor=col["c_bg"])

    c_labels = ["强切换模式", "温和切换模式", "非切换模式"]
    c_data = [
        (1.915, 1.78, 2.06),
        (1.890, 1.74, 2.05),
        (2.060, 1.90, 2.23),
    ]
    for i, (est, lo, hi) in enumerate(c_data):
        y = 2 - i
        ax_c.plot([lo, hi], [y, y], color=col["ink"], lw=4.2, solid_capstyle="butt", zorder=2)
        ax_c.scatter([est], [y], s=58, color=col["ink"], zorder=3)

    ax_c.set_yticks([2, 1, 0])
    ax_c.set_yticklabels(c_labels, fontsize=9.8, color="#111111")
    ax_c.set_ylim(-0.55, 2.55)
    ax_c.set_xlim(1.72, 2.28)
    ax_c.set_xticks([1.8, 2.0, 2.2])
    ax_c.set_xticklabels(["1.8", "2.0", "2.2"], fontsize=9.2)
    ax_c.set_xlabel("ln(多样性)", fontsize=10.2, labelpad=4)

    # ------------------------------------------------------------------
    # Panel d: Tall forest plot (21 rows)
    # ------------------------------------------------------------------
    ax_d = fig.add_axes([0.105, 0.056, 0.168, 0.620])
    _style_minimal_ax(ax_d, facecolor="#FFFFFF")

    d_rows = [
        ("扰动", -0.21, -0.37, -0.05, True, False),
        ("辅流", -0.14, -0.33, 0.04, False, False),
        ("主流", -0.04, -0.19, 0.11, False, False),
        ("扰动 × 物料A", -0.27, -0.47, -0.08, True, True),
        ("物料A", -0.03, -0.14, 0.08, False, False),
        ("扰动 × 物料B", -0.01, -0.16, 0.14, False, True),
        ("物料B", 0.05, -0.04, 0.14, False, False),
        ("扰动 × 物料C", 0.11, -0.13, 0.35, False, True),
        ("物料C", 0.09, -0.05, 0.23, False, False),
        ("扰动 × 物料D", 0.33, -0.64, 1.29, False, True),
        ("物料D", -0.20, -0.79, 0.40, False, False),
        ("扰动 × 物料E", 0.21, -0.56, 0.98, False, True),
        ("物料E", 0.03, -0.41, 0.47, False, False),
        ("扰动 × 物料F", -0.09, -0.54, 0.36, False, True),
        ("物料F", 0.11, -0.06, 0.28, False, False),
        ("扰动 × 物料G", -0.06, -0.52, 0.40, False, True),
        ("物料G", -0.08, -0.36, 0.20, False, False),
        ("扰动 × 物料H", -0.19, -0.91, 0.52, False, True),
        ("物料H", 0.34, -0.13, 0.81, False, False),
        ("扰动 × 物料I", -0.01, -0.51, 0.49, False, True),
        ("物料I", -0.08, -0.39, 0.22, False, False),
    ]
    n_d = len(d_rows)
    for i, (lbl, est, lo, hi, is_red, shaded) in enumerate(d_rows):
        y = n_d - 1 - i
        if shaded:
            ax_d.axhspan(y - 0.5, y + 0.5, color=col["d_band"], zorder=0)
    ax_d.axvline(0.0, color=col["blue"], lw=3.0, zorder=1)
    for i, (lbl, est, lo, hi, is_red, shaded) in enumerate(d_rows):
        y = n_d - 1 - i
        c = col["red"] if is_red else col["ink"]
        ax_d.plot([lo, hi], [y, y], color=c, lw=3.6, solid_capstyle="butt", zorder=2)
        ax_d.scatter([est], [y], s=48, color=c, zorder=3)

    ax_d.set_yticks([n_d - 1 - i for i in range(n_d)])
    ax_d.set_yticklabels([r[0] for r in d_rows], fontsize=9.4, color="#111111")
    ax_d.set_ylim(-0.62, n_d - 0.38)
    ax_d.set_xlim(-1.02, 1.40)
    ax_d.set_xticks([-0.5, 0.0, 0.5, 1.0])
    ax_d.set_xticklabels(["−0.5", "0", "0.5", "1.0"], fontsize=9.2)
    ax_d.set_xlabel("ln(多样性) 变化量", fontsize=10.2, labelpad=4)

    # ------------------------------------------------------------------
    # Panel e: Compact forest plot (9 rows, alternating sage bands)
    # ------------------------------------------------------------------
    ax_e = fig.add_axes([0.376, 0.336, 0.220, 0.340])
    _style_minimal_ax(ax_e, facecolor=col["e_bg_light"])

    e_rows = [
        ("扰动", -0.20, -0.36, -0.04, True, False),
        ("辅流", -0.17, -0.35, 0.01, False, False),
        ("主流", -0.04, -0.20, 0.12, False, False),
        ("扰动 × 指标X", -0.22, -0.45, 0.00, True, True),
        ("指标X", 0.03, -0.11, 0.17, False, False),
        ("扰动 × 指标Y", 0.76, -0.55, 2.13, False, True),
        ("指标Y", -0.55, -1.56, 0.49, False, False),
        ("扰动 × 指标Z", 0.00, -0.36, 0.39, False, True),
        ("指标Z", 0.26, 0.02, 0.50, True, False),
    ]
    n_e = len(e_rows)
    for i, (lbl, est, lo, hi, is_red, shaded) in enumerate(e_rows):
        y = n_e - 1 - i
        if shaded:
            ax_e.axhspan(y - 0.5, y + 0.5, color=col["e_bg_dark"], zorder=0)
    ax_e.axvline(0.0, color=col["blue"], lw=3.0, zorder=1)
    for i, (lbl, est, lo, hi, is_red, shaded) in enumerate(e_rows):
        y = n_e - 1 - i
        c = col["red"] if is_red else col["ink"]
        ax_e.plot([lo, hi], [y, y], color=c, lw=3.8, solid_capstyle="butt", zorder=2)
        ax_e.scatter([est], [y], s=52, color=c, zorder=3)

    ax_e.set_yticks([n_e - 1 - i for i in range(n_e)])
    ax_e.set_yticklabels([r[0] for r in e_rows], fontsize=9.6, color="#111111")
    ax_e.set_ylim(-0.62, n_e - 0.38)
    ax_e.set_xlim(-1.68, 2.30)
    ax_e.set_xticks([-1, 0, 1, 2])
    ax_e.set_xticklabels(["−1", "0", "1", "2"], fontsize=9.2)
    ax_e.set_xlabel("ln(多样性) 变化量", fontsize=10.2, labelpad=4)

    # ------------------------------------------------------------------
    # Panel f: Dual scatter + regression lines
    # ------------------------------------------------------------------
    ax_f1 = fig.add_axes([0.328, 0.056, 0.132, 0.168])
    ax_f2 = fig.add_axes([0.484, 0.056, 0.132, 0.168])

    # Unexposed scatter (left)
    _style_minimal_ax(ax_f1, facecolor="#FFFFFF")
    x1 = np.concatenate([
        rng.gamma(shape=1.6, scale=42, size=310),
        rng.uniform(120, 340, size=50),
    ])
    x1 = np.clip(x1, 0, 348)
    y1 = 1.96 - 0.0007 * x1 + rng.normal(0, 0.62, size=len(x1))
    y1 = np.clip(y1, 0.10, 3.65)
    ax_f1.scatter(x1, y1, s=11, color=col["slate"], alpha=0.30, edgecolors="none", zorder=1)
    xs1 = np.linspace(0, 348, 80)
    ym1 = 1.94 - 0.00075 * xs1
    ci1 = 0.13 + 0.00052 * xs1
    ax_f1.fill_between(xs1, ym1 - ci1, ym1 + ci1, color=col["slate"], alpha=0.35, lw=0, zorder=2)
    ax_f1.plot(xs1, ym1, color=col["slate"], lw=2.8, zorder=3)
    ax_f1.text(0.96, 0.96, r"$\rho = 0.04$" + "\n" + r"$P = 0.28$",
               transform=ax_f1.transAxes, ha="right", va="top", fontsize=9.2, color="#111111")
    ax_f1.set_xlim(-18, 375)
    ax_f1.set_ylim(-0.08, 4.05)
    ax_f1.set_xticks([0, 100, 300])
    ax_f1.set_yticks([0, 1, 2, 3, 4])
    ax_f1.set_ylabel("ln(多样性)", fontsize=10.2, labelpad=4)

    # Exposed scatter (right)
    _style_minimal_ax(ax_f2, facecolor="#FFFFFF")
    x2 = np.concatenate([
        rng.gamma(shape=1.45, scale=44, size=290),
        rng.uniform(100, 325, size=35),
    ])
    x2 = np.clip(x2, 0, 325)
    y2 = 1.62 - 0.0036 * x2 + rng.normal(0, 0.68, size=len(x2))
    y2 = np.clip(y2, 0.06, 3.55)
    ax_f2.scatter(x2, y2, s=11, color=col["red_line"], alpha=0.30, edgecolors="none", zorder=1)
    xs2 = np.linspace(0, 325, 80)
    ym2 = 1.62 - 0.00365 * xs2
    ci2 = 0.14 + 0.00058 * xs2
    ax_f2.fill_between(xs2, ym2 - ci2, ym2 + ci2, color=col["red_line"], alpha=0.32, lw=0, zorder=2)
    ax_f2.plot(xs2, ym2, color=col["red_line"], lw=2.8, zorder=3)
    ax_f2.text(0.96, 0.96, r"$\rho = -0.2$" + "\n" + r"$P < 0.01$",
               transform=ax_f2.transAxes, ha="right", va="top", fontsize=9.2, color="#111111")
    ax_f2.set_xlim(-18, 375)
    ax_f2.set_ylim(-0.08, 4.05)
    ax_f2.set_xticks([0, 100, 300])
    ax_f2.set_yticks([0, 1, 2, 3, 4])
    ax_f2.set_yticklabels([])

    fig.text(0.471, 0.012, "物料A 投入量 (g)", ha="center", va="bottom", fontsize=10.2, color="#111111")

    # ------------------------------------------------------------------
    # Panel g: 3x3 food-group-analog predicted diversity grid
    # ------------------------------------------------------------------
    g_specs = [
        ("物料A", 39.0, [0, 10, 20, 30], 2.08, 2.02, 0.22, 0.44, 1.97, 0.72, 0.22, 0.50),
        ("物料B", 48.0, [0, 20, 40], 2.05, 2.25, 0.20, 0.64, 1.82, 2.04, 0.22, 0.52),
        ("物料C", 30.0, [0, 10, 20, 30], 2.05, 2.38, 0.20, 0.48, 1.79, 2.40, 0.22, 0.56),
        ("物料D", 5.2, [0, 2, 4], 2.03, 2.15, 0.20, 0.48, 1.82, 1.88, 0.24, 0.50),
        ("物料E", 11.0, [0, 3, 6, 9], 2.04, 2.18, 0.20, 0.84, 1.81, 2.12, 0.24, 0.58),
        ("物料F", 20.5, [0, 5, 10, 15, 20], 2.04, 2.32, 0.20, 0.58, 1.82, 1.89, 0.22, 0.52),
        ("物料G", 13.0, [0, 5, 10], 2.05, 1.98, 0.20, 0.36, 1.82, 1.62, 0.24, 0.50),
        ("物料H", 12.5, [0, 5, 10], 2.04, 2.48, 0.20, 0.54, 1.83, 1.96, 0.24, 0.52),
        ("物料I", 12.0, [0, 3, 6, 9, 12], 2.04, 2.02, 0.20, 0.38, 1.83, 1.72, 0.22, 0.45),
    ]
    g_xs = [0.674, 0.788, 0.902]
    g_ys = [0.586, 0.458, 0.330]
    g_w, g_h = 0.088, 0.082

    for idx, spec in enumerate(g_specs):
        r, c_idx = divmod(idx, 3)
        title, xmax, xticks, gy0, gy1, gci0, gci1, ry0, ry1, rci0, rci1 = spec
        ax = fig.add_axes([g_xs[c_idx], g_ys[r], g_w, g_h])
        _style_minimal_ax(ax, facecolor=col["g_bg"])
        _draw_ribbon(ax, xmax, gy0, gy1, gci0, gci1, col["slate"], lw=2.8, alpha=0.35, z=2)
        _draw_ribbon(ax, xmax, ry0, ry1, rci0, rci1, col["red_line"], lw=2.8, alpha=0.34, z=4)
        ax.set_title(title, fontsize=10.0, pad=4.5, color="#111111")
        ax.set_xlim(-0.02 * xmax, xmax * 1.02)
        ax.set_ylim(-0.15, 3.35)
        ax.set_xticks(xticks)
        ax.set_xticklabels([str(v) for v in xticks], fontsize=8.8)
        ax.set_yticks([0, 1, 2, 3])
        ax.set_yticklabels(["0", "1", "2", "3"], fontsize=8.8)
        ax.tick_params(length=2.6, pad=2.5)
        if c_idx == 0:
            ax.set_ylabel("预测\nln(多样性)", fontsize=9.4, labelpad=3)

    fig.text(0.835, 0.284, "物料组投入量 (g, ×10)", ha="center", va="bottom", fontsize=10.2, color="#111111")

    # ------------------------------------------------------------------
    # Panel h: Shared legend + 1x3 macronutrient-analog predicted diversity
    # ------------------------------------------------------------------
    fig.text(0.835, 0.218, "强扰动工况:", ha="center", va="center", fontsize=10.2, color="#111111")

    # Custom horizontal legend matching reference (thick bar inside translucent band)
    leg_ax = fig.add_axes([0.695, 0.168, 0.280, 0.040])
    leg_ax.set_xlim(0, 10)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")

    # Exposed item
    leg_ax.add_patch(Rectangle((1.15, 0.18), 0.90, 0.64, facecolor=col["red_line"], alpha=0.30, edgecolor="none"))
    leg_ax.plot([1.15, 2.05], [0.50, 0.50], color=col["red_line"], lw=3.0, solid_capstyle="butt")
    leg_ax.text(2.35, 0.50, "已暴露", ha="left", va="center", fontsize=9.8, color="#111111")

    # Not exposed item
    leg_ax.add_patch(Rectangle((5.45, 0.18), 0.90, 0.64, facecolor=col["slate"], alpha=0.34, edgecolor="none"))
    leg_ax.plot([5.45, 6.35], [0.50, 0.50], color=col["slate"], lw=3.0, solid_capstyle="butt")
    leg_ax.text(6.65, 0.50, "未暴露", ha="left", va="center", fontsize=9.8, color="#111111")

    h_specs = [
        ("指标Z", 17.0, [0, 5, 10, 15], 2.02, 2.52, 0.20, 0.42, 1.76, 2.18, 0.24, 0.40),
        ("指标Y", 5.2, [0, 2, 4], 2.16, 1.85, 0.22, 0.62, 1.85, 1.92, 0.24, 0.72),
        ("指标X", 32.0, [0, 10, 20, 30], 2.10, 2.25, 0.20, 0.38, 2.02, 1.38, 0.22, 0.45),
    ]
    for c_idx, spec in enumerate(h_specs):
        title, xmax, xticks, gy0, gy1, gci0, gci1, ry0, ry1, rci0, rci1 = spec
        ax = fig.add_axes([g_xs[c_idx], 0.056, g_w, g_h])
        _style_minimal_ax(ax, facecolor=col["h_bg"])
        _draw_ribbon(ax, xmax, gy0, gy1, gci0, gci1, col["slate"], lw=2.8, alpha=0.35, z=2)
        _draw_ribbon(ax, xmax, ry0, ry1, rci0, rci1, col["red_line"], lw=2.8, alpha=0.34, z=4)
        ax.set_title(title, fontsize=10.0, pad=4.5, color="#111111")
        ax.set_xlim(-0.02 * xmax, xmax * 1.02)
        ax.set_ylim(-0.15, 3.35)
        ax.set_xticks(xticks)
        ax.set_xticklabels([str(v) for v in xticks], fontsize=8.8)
        ax.set_yticks([0, 1, 2, 3])
        ax.set_yticklabels(["0", "1", "2", "3"], fontsize=8.8)
        ax.tick_params(length=2.6, pad=2.5)
        if c_idx == 0:
            ax.set_ylabel("预测\nln(多样性)", fontsize=9.4, labelpad=3)

    fig.text(0.835, 0.012, "宏观指标投入量 (g, ×10)", ha="center", va="bottom", fontsize=10.2, color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
