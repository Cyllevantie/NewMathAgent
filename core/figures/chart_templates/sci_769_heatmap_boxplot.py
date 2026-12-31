# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, FancyBboxPatch
from matplotlib.lines import Line2D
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


def _blend_white(hex_color, alpha):
    """Blend hex_color with white (alpha=1 keeps original, alpha=0 gives white)."""
    r, g, b = mcolors.to_rgb(hex_color)
    return (1.0 - alpha + alpha * r, 1.0 - alpha + alpha * g, 1.0 - alpha + alpha * b)


def _get_colors():
    recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if recolor:
        pal = list(get_palette("auto"))
        while len(pal) < 8:
            pal = pal + pal
        c_ctrl = pal[0]
        c_exp = pal[1]
        evt_colors = {
            1: pal[2],  # A类偏移
            2: pal[1],  # B类截断
            3: pal[3],  # 内部删减
            4: pal[4],  # 内部增补
            5: pal[0],  # 移位删减
            6: pal[5],  # 移位增补
            7: pal[6],  # 边界切换
            8: "#111111",  # 复合事件
        }
        dom_a = _blend_white(pal[2], 0.55)
        dom_b = _blend_white(pal[3], 0.55)
        bar_gray = _blend_white(pal[7], 0.45)
    else:
        c_ctrl = "#4C76F0"
        c_exp = "#C3514E"
        evt_colors = {
            1: "#FCDB21",  # A类偏移 (yellow)
            2: "#D91E18",  # B类截断 (red)
            3: "#1AA34A",  # 内部删减 (green)
            4: "#5BC8E8",  # 内部增补 (cyan)
            5: "#1C75BC",  # 移位删减 (blue)
            6: "#6F2DA8",  # 移位增补 (purple)
            7: "#F36F21",  # 边界切换 (orange)
            8: "#000000",  # 复合事件 (black)
        }
        dom_a = "#F6B48F"
        dom_b = "#FBD795"
        bar_gray = "#949DA2"

    return {
        "ctrl": c_ctrl,
        "exp": c_exp,
        "ctrl_light": _blend_white(c_ctrl, 0.55),
        "exp_light": _blend_white(c_exp, 0.48),
        "evt": evt_colors,
        "bg_cell": "#C7C7C9",
        "dom_a": dom_a,
        "dom_b": dom_b,
        "bar_gray": bar_gray,
        "recolor": recolor,
    }


def _style_top_right_off(ax, lw=1.0):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(lw)
    ax.spines["bottom"].set_linewidth(lw)
    ax.tick_params(axis="both", which="major", width=lw, length=3.2, labelsize=8.5, pad=2.5)


def _draw_bar_with_bracket(ax, vals, errs, colors, x_pos, width, p_text, or_text, y_bracket, h_left, h_right):
    for x, v, (elo, ehi), col in zip(x_pos, vals, errs, colors):
        ax.bar(x, v, width=width, color=col, edgecolor="#111111", linewidth=1.15, zorder=3)
        ax.errorbar(
            x, v, yerr=[[v - elo], [ehi - v]],
            fmt="none", ecolor="#111111", elinewidth=1.25, capsize=5.0, capthick=1.25, zorder=4
        )
    x0, x1 = x_pos[0], x_pos[1]
    ax.plot([x0, x0, x1, x1], [h_left, y_bracket, y_bracket, h_right], color="#111111", lw=0.95, zorder=5)
    xm = 0.5 * (x0 + x1)
    dy = (ax.get_ylim()[1] - ax.get_ylim()[0]) * 0.015
    ax.text(xm, y_bracket + dy, f"{p_text}\n{or_text}", ha="center", va="bottom",
            fontsize=7.7, linespacing=1.18, color="#111111")


def _build_oncoprint_data(rng):
    # 10 rows x 74 affected columns (N=190, combined=39%)
    # Rows: MOD-01..MOD-10
    n_ad = 74
    mat_ad = np.zeros((10, n_ad), dtype=int)

    # Row 0 (MOD-01): 27 events across cols 0..26 (14%)
    r0_types = [1, 1, 1, 1, 2, 1, 1, 1, 8, 1, 1, 1, 1, 2, 1, 1, 1, 2, 2, 1, 2, 1, 1, 1, 1, 1, 1]
    for i, t in enumerate(r0_types):
        mat_ad[0, i] = t

    # Row 1 (*MOD-02): 19 events (10%) -> 2 co-occur with MOD-01 (cols 1, 5), plus cols 27..43
    mat_ad[1, 1] = 2
    mat_ad[1, 5] = 2
    r1_types = [2, 1, 5, 1, 1, 2, 2, 1, 1, 8, 1, 1, 2, 2, 1, 1, 1]
    for i, t in enumerate(r1_types):
        mat_ad[1, 27 + i] = t

    # Row 2 (*MOD-03): 10 events (5%) -> 1 co-occur with MOD-02 (col 27), plus cols 44..52
    mat_ad[2, 27] = 2
    r2_types = [2, 2, 2, 1, 2, 2, 2, 2, 1]
    for i, t in enumerate(r2_types):
        mat_ad[2, 44 + i] = t

    # Row 3 (*MOD-04): 9 events (5%) -> co-occur at 2,3,27,44 + new cols 53..57
    mat_ad[3, 2] = 1
    mat_ad[3, 3] = 8
    mat_ad[3, 27] = 1
    mat_ad[3, 44] = 1
    r3_types = [8, 1, 1, 1, 1]
    for i, t in enumerate(r3_types):
        mat_ad[3, 53 + i] = t

    # Row 4 (*MOD-05): 8 events (4%) -> co-occur at 4,45 + new cols 58..62
    mat_ad[4, 4] = 1
    mat_ad[4, 45] = 1
    mat_ad[4, 58] = 1
    mat_ad[4, 59] = 1
    mat_ad[4, 60] = 1
    mat_ad[4, 61] = 1
    mat_ad[4, 62] = 7
    mat_ad[4, 7] = 1

    # Row 5 (MOD-06): 7 events (4%) -> co-occur at 28,46 + new cols 63..66
    mat_ad[5, 28] = 1
    mat_ad[5, 46] = 1
    mat_ad[5, 63] = 1
    mat_ad[5, 64] = 1
    mat_ad[5, 65] = 1
    mat_ad[5, 10] = 1
    mat_ad[5, 31] = 1

    # Row 6 (*MOD-07): 6 events (3%) -> co-occur at 4,45 + new cols 66..69
    mat_ad[6, 4] = 1
    mat_ad[6, 45] = 1
    mat_ad[6, 66] = 1
    mat_ad[6, 67] = 1
    mat_ad[6, 68] = 1
    mat_ad[6, 69] = 1

    # Row 7 (MOD-08): 5 events (3%) -> co-occur at 3,27,44 + cols 70,71
    mat_ad[7, 3] = 1
    mat_ad[7, 27] = 1
    mat_ad[7, 44] = 1
    mat_ad[7, 70] = 5
    mat_ad[7, 71] = 1

    # Row 8 (MOD-09): 3 events (2%) -> co-occur at 6,7 + col 72
    mat_ad[8, 6] = 1
    mat_ad[8, 7] = 1
    mat_ad[8, 72] = 1

    # Row 9 (MOD-10): 3 events (2%) -> co-occur at 48 + col 72,73
    mat_ad[9, 48] = 1
    mat_ad[9, 72] = 2
    mat_ad[9, 73] = 1

    # Multi-hit triangles matching reference clusters
    tri_cols = [0, 1, 2, 3, 4, 5, 6, 7, 8, 27, 28, 29, 44, 45, 46, 47, 48, 66]

    # Control matrix: 10 rows x 24 affected columns (N=121, combined=20%)
    n_ct = 24
    mat_ct = np.zeros((10, n_ct), dtype=int)
    ct_r0 = [2, 2, 2, 1, 1, 8, 1, 1, 1, 1, 1]  # 11 -> 9%
    for i, t in enumerate(ct_r0):
        mat_ct[0, i] = t
    ct_r1 = [6, 2, 2, 1, 2, 2]  # 6 -> 5%
    for i, t in enumerate(ct_r1):
        mat_ct[1, 11 + i] = t
    mat_ct[2, 17] = 2  # 2 -> 2%
    mat_ct[2, 18] = 2
    mat_ct[3, 19] = 1  # 2 -> 2%
    mat_ct[3, 20] = 1
    mat_ct[5, 21] = 1  # 2 -> 2%
    mat_ct[5, 22] = 1
    mat_ct[6, 23] = 1  # 1 -> 1%

    return mat_ad, tri_cols, mat_ct


def _draw_lollipop_panel(ax, title_right, exp_n, ctrl_n, domains, lollipops_up, lollipops_dn,
                         evt_colors, bar_gray, show_ylabel=True):
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-2.55, 2.55)

    # Central protein bar
    bar_h = 0.85
    ax.add_patch(Rectangle((0.0, -bar_h / 2), 1.0, bar_h, facecolor=bar_gray,
                           edgecolor="#222222", linewidth=0.95, zorder=3))

    # Domains
    for d in domains:
        x0, x1, dcolor, dlabel, arrows = d
        dh = bar_h * 1.48
        ax.add_patch(Rectangle((x0, -dh / 2), x1 - x0, dh, facecolor=dcolor,
                               edgecolor="#222222", linewidth=0.9, zorder=4))
        if dlabel:
            lx, ly, ha, va = dlabel
            ax.text(lx, ly, dlabel_text := d["text"], ha=ha, va=va, fontsize=7.6, color="#111111")
            if arrows:
                for ax_t, ay_t, sx_t, sy_t in arrows:
                    ax.annotate(
                        "", xy=(ax_t, ay_t), xytext=(sx_t, sy_t),
                        arrowprops=dict(arrowstyle="->", color="#111111", lw=0.85, shrinkA=0, shrinkB=0),
                        zorder=5,
                    )

    # Stems and heads (up: experimental, down: control)
    for x, h, etype in lollipops_up:
        y_top = bar_h / 2 + h * 0.72
        ax.plot([x, x], [bar_h / 2, y_top], color="#999999", lw=0.85, zorder=2)
        ax.scatter([x], [y_top], s=18, color=evt_colors[etype], edgecolors="none", zorder=6)

    for x, h, etype in lollipops_dn:
        y_bot = -bar_h / 2 - h * 0.72
        ax.plot([x, x], [-bar_h / 2, y_bot], color="#999999", lw=0.85, zorder=2)
        ax.scatter([x], [y_bot], s=18, color=evt_colors[etype], edgecolors="none", zorder=6)

    # Titles and labels
    ax.text(0.0, 2.38, f"实验组 (n = {exp_n})", ha="left", va="bottom",
            fontsize=8.3, fontweight="bold", color="#111111")
    ax.text(1.0, 2.38, title_right, ha="right", va="bottom",
            fontsize=8.5, color="#111111")
    ax.text(0.0, -2.50, f"基准组 (n = {ctrl_n})", ha="left", va="top",
            fontsize=8.3, fontweight="bold", color="#111111")

    ax.set_xticks([])
    yticks = [-bar_h / 2 - 1.44, -bar_h / 2 - 0.72, 0.0, bar_h / 2 + 0.72, bar_h / 2 + 1.44]
    ax.set_yticks(yticks)
    ax.set_yticklabels(["2", "1", "0", "1", "2"], fontsize=7.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_linewidth(0.9)
    ax.tick_params(axis="y", width=0.9, length=2.8, pad=2.0)
    if show_ylabel:
        ax.set_ylabel("样本频次", fontsize=8.4, labelpad=3)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(20260769)
    C = _get_colors()

    # Exact aspect ratio 2905 / 3615 = 0.8036
    fig = plt.figure(figsize=(10.0, 12.44), facecolor="#FFFFFF")

    # Tiny invisible corner anchors to preserve exact aspect ratio under bbox_inches="tight"
    ax_bg = fig.add_axes([0.0, 0.0, 1.0, 1.0], zorder=-10)
    ax_bg.set_xlim(0, 1)
    ax_bg.set_ylim(0, 1)
    ax_bg.axis("off")
    ax_bg.plot([0.002, 0.998], [0.002, 0.998], alpha=0.0, lw=0)

    # =========================================================================
    # Panel A: Sensitive list bar plot
    # =========================================================================
    ax_a = fig.add_axes([0.072, 0.830, 0.145, 0.116])
    ax_a.set_ylim(0, 7.0e-6)
    _draw_bar_with_bracket(
        ax_a,
        vals=[4.35e-6, 5.45e-6],
        errs=[(3.82e-6, 4.88e-6), (4.98e-6, 5.95e-6)],
        colors=[C["ctrl"], C["exp"]],
        x_pos=[0, 1],
        width=0.80,
        p_text="p = 0.001",
        or_text="OR = 1.26",
        y_bracket=6.30e-6,
        h_left=5.02e-6,
        h_right=6.05e-6,
    )
    ax_a.set_xlim(-0.62, 1.62)
    ax_a.set_xticks([0, 1])
    ax_a.set_xticklabels(["基准", "实验"], fontsize=8.4)
    ax_a.set_yticks([0.0, 2e-6, 4e-6, 6e-6])
    ax_a.set_yticklabels(["0e+00", "2e-06", "4e-06", "6e-06"], fontsize=7.6)
    ax_a.set_ylabel("单点扰动密度 (每单位)", fontsize=8.4, labelpad=3)
    ax_a.text(0.5, 1.21, "灵敏集合", transform=ax_a.transAxes, ha="center", va="bottom",
              fontsize=9.4, color="#111111")
    _style_top_right_off(ax_a, lw=0.95)

    # =========================================================================
    # Panel B: Stringent list bar plot
    # =========================================================================
    ax_b = fig.add_axes([0.312, 0.830, 0.145, 0.116])
    ax_b.set_ylim(0, 1.62e-6)
    _draw_bar_with_bracket(
        ax_b,
        vals=[7.05e-7, 1.11e-6],
        errs=[(5.35e-7, 9.15e-7), (9.05e-7, 1.38e-6)],
        colors=[C["ctrl"], C["exp"]],
        x_pos=[0, 1],
        width=0.80,
        p_text="p = 0.008",
        or_text="OR = 1.58",
        y_bracket=1.45e-6,
        h_left=9.5e-7,
        h_right=1.40e-6,
    )
    ax_b.set_xlim(-0.62, 1.62)
    ax_b.set_xticks([0, 1])
    ax_b.set_xticklabels(["基准", "实验"], fontsize=8.4)
    ax_b.set_yticks([0.0, 5e-7, 1e-6])
    ax_b.set_yticklabels(["0e+00", "5e-07", "1e-06"], fontsize=7.6)
    ax_b.set_ylabel("单点扰动密度 (每单位)", fontsize=8.4, labelpad=3)
    ax_b.text(0.5, 1.21, "严格集合", transform=ax_b.transAxes, ha="center", va="bottom",
              fontsize=9.4, color="#111111")
    _style_top_right_off(ax_b, lw=0.95)

    # =========================================================================
    # Panel C: Forest plot (effect size)
    # =========================================================================
    ax_c = fig.add_axes([0.568, 0.830, 0.128, 0.118])
    labels_c = ["指标延迟", "采样覆盖度", "运行时长", "属性：类别A", "组别：实验组"]
    pts_c = [-0.015, 0.35, 0.34, 0.06, 0.51]
    lo_c = [-0.145, 0.13, 0.12, -0.43, 0.03]
    hi_c = [0.115, 0.59, 0.56, 0.54, 1.00]
    p_c = ["", "p = 0.002", "p = 0.002", "", "p = 0.03"]
    y_c = np.arange(len(labels_c))

    ax_c.axvline(0.0, color="#111111", linestyle=(0, (4, 3.5)), lw=1.05, zorder=1)
    for y, p, lo, hi, pt_txt in zip(y_c, pts_c, lo_c, hi_c, p_c):
        ax_c.errorbar(
            p, y, xerr=[[p - lo], [hi - p]],
            fmt="o", color="#111111", ecolor="#111111",
            markersize=3.8, elinewidth=1.05, capsize=2.8, capthick=1.0, zorder=3
        )
        if pt_txt:
            ax_c.text(p, y + 0.25, pt_txt, ha="center", va="bottom", fontsize=7.4, color="#111111")

    ax_c.set_ylim(-0.55, 4.7)
    ax_c.set_xlim(-0.52, 1.08)
    ax_c.set_yticks(y_c)
    ax_c.set_yticklabels(labels_c, fontsize=7.9)
    ax_c.set_xticks([-0.5, 0.0, 0.5, 1.0])
    ax_c.set_xticklabels(["-0.5", "0.0", "0.5", "1.0"], fontsize=7.6)
    ax_c.set_xlabel("效应量", fontsize=8.4, labelpad=3)
    _style_top_right_off(ax_c, lw=0.95)

    # =========================================================================
    # Panel D: Two paired bar plots (正反馈组 / 负反馈组)
    # =========================================================================
    ax_d = fig.add_axes([0.770, 0.830, 0.212, 0.116])
    ax_d.set_ylim(0, 8.0e-6)
    # Pair 1: 正反馈组
    _draw_bar_with_bracket(
        ax_d,
        vals=[4.58e-6, 4.62e-6],
        errs=[(3.72e-6, 5.62e-6), (3.88e-6, 5.50e-6)],
        colors=[C["ctrl"], C["exp"]],
        x_pos=[0.0, 0.90],
        width=0.72,
        p_text="p = 1",
        or_text="OR = 1.01",
        y_bracket=5.95e-6,
        h_left=5.70e-6,
        h_right=5.60e-6,
    )
    # Pair 2: 负反馈组
    _draw_bar_with_bracket(
        ax_d,
        vals=[4.52e-6, 6.45e-6],
        errs=[(3.65e-6, 5.52e-6), (5.65e-6, 7.30e-6)],
        colors=[C["ctrl"], C["exp"]],
        x_pos=[2.35, 3.25],
        width=0.72,
        p_text="p = 0.003",
        or_text="OR = 1.40",
        y_bracket=7.55e-6,
        h_left=5.70e-6,
        h_right=7.38e-6,
    )
    ax_d.set_xlim(-0.58, 3.83)
    ax_d.set_xticks([0.0, 0.90, 2.35, 3.25])
    ax_d.set_xticklabels(["基准", "实验", "基准", "实验"], fontsize=8.0)
    ax_d.set_yticks([0.0, 2e-6, 4e-6, 6e-6])
    ax_d.set_yticklabels(["0e+00", "2e-06", "4e-06", "6e-06"], fontsize=7.6)
    ax_d.set_ylabel("单点扰动密度 (每单位)", fontsize=8.4, labelpad=3)
    trans_dx = ax_d.get_xaxis_transform()
    ax_d.text(0.45, 1.22, "正反馈组", transform=trans_dx, ha="center", va="bottom",
              fontsize=9.2, color="#111111", clip_on=False)
    ax_d.text(2.80, 1.22, "负反馈组", transform=trans_dx, ha="center", va="bottom",
              fontsize=9.2, color="#111111", clip_on=False)
    _style_top_right_off(ax_d, lw=0.95)

    # =========================================================================
    # Panel E: OncoPrint matrix heatmap (Left: 实验组 N=190, Right: 基准组 N=121)
    # =========================================================================
    mat_ad, tri_cols, mat_ct = _build_oncoprint_data(rng)
    mod_names = ["MOD-01", "*MOD-02", "*MOD-03", "*MOD-04", "*MOD-05",
                 "MOD-06", "*MOD-07", "MOD-08", "MOD-09", "MOD-10"]
    pct_ad = ["14%", "10%", "5%", "5%", "4%", "4%", "3%", "3%", "2%", "2%"]
    pct_ct = ["9%", "5%", "2%", "2%", "0%", "2%", "1%", "0%", "0%", "0%"]

    # Draw Left Matrix (AD, 74 cols)
    ax_e1 = fig.add_axes([0.088, 0.515, 0.618, 0.232])
    n_rows, n_ad = mat_ad.shape
    for r in range(n_rows):
        for c in range(n_ad):
            val = mat_ad[r, c]
            col = C["bg_cell"] if val == 0 else C["evt"][val]
            ax_e1.add_patch(Rectangle((c, n_rows - 1 - r), 0.90, 0.93, facecolor=col, edgecolor="none"))

    # Black downward triangles for multi-hit columns
    for c in tri_cols:
        ax_e1.plot([c + 0.45], [n_rows + 0.25], marker="v", markersize=4.0,
                   color="#111111", clip_on=False, linestyle="none")

    ax_e1.set_xlim(0, n_ad)
    ax_e1.set_ylim(0, n_rows)
    ax_e1.set_yticks(np.arange(n_rows) + 0.46)
    ax_e1.set_yticklabels(mod_names[::-1], fontsize=8.8, style="italic", color="#111111")
    ax_e1.set_xticks([])
    for sp in ax_e1.spines.values():
        sp.set_visible(False)
    ax_e1.tick_params(axis="y", length=0, pad=5)

    # Percentages on right edge of left matrix
    for r, ptxt in enumerate(pct_ad):
        ax_e1.text(n_ad + 0.6, n_rows - 1 - r + 0.46, ptxt, ha="left", va="center",
                   fontsize=8.3, color="#111111")
    ax_e1.text(n_ad + 3.2, -0.58, "(合计) 39%", ha="right", va="top",
               fontsize=8.3, color="#111111")
    ax_e1.text(n_ad / 2, n_rows + 0.72, "实验组队列 (N = 190)",
               ha="center", va="bottom", fontsize=9.8, fontweight="bold", color="#111111")

    # Draw Right Matrix (Control, 24 cols)
    ax_e2 = fig.add_axes([0.752, 0.515, 0.200, 0.232])
    n_ct = mat_ct.shape[1]
    for r in range(n_rows):
        for c in range(n_ct):
            val = mat_ct[r, c]
            col = C["bg_cell"] if val == 0 else C["evt"][val]
            ax_e2.add_patch(Rectangle((c, n_rows - 1 - r), 0.90, 0.93, facecolor=col, edgecolor="none"))

    ax_e2.set_xlim(0, n_ct)
    ax_e2.set_ylim(0, n_rows)
    ax_e2.set_yticks([])
    ax_e2.set_xticks([])
    for sp in ax_e2.spines.values():
        sp.set_visible(False)

    for r, ptxt in enumerate(pct_ct):
        ax_e2.text(n_ct + 0.25, n_rows - 1 - r + 0.46, ptxt, ha="left", va="center",
                   fontsize=8.3, color="#111111")
    ax_e2.text(n_ct + 1.5, -0.58, "(合计) 20%", ha="right", va="top",
               fontsize=8.3, color="#111111")
    ax_e2.text(n_ct / 2, n_rows + 0.72, "基准组队列 (N = 121)",
               ha="center", va="bottom", fontsize=9.8, fontweight="bold", color="#111111")

    # Legend for Panel E (2 rows x 4 columns under left matrix; ncol fills column-by-column)
    leg_items = [
        (1, "A类偏移"), (2, "B类截断"), (3, "内部删减"), (4, "内部增补"),
        (5, "移位删减"), (6, "移位增补"), (7, "边界切换"), (8, "复合事件"),
    ]
    leg_handles = [
        Line2D([0], [0], marker="s", color="none", markerfacecolor=C["evt"][k],
               markeredgecolor="none", markersize=6.2, label=lbl)
        for k, lbl in leg_items
    ]
    fig.legend(
        handles=leg_handles, ncol=4, frameon=False,
        loc="upper left", bbox_to_anchor=(0.075, 0.512),
        fontsize=8.3, handletextpad=0.30, columnspacing=1.8, labelspacing=0.45,
        borderaxespad=0.0,
    )

    # =========================================================================
    # Panel F: Two stacked lollipop / domain diagrams
    # =========================================================================
    ax_f1 = fig.add_axes([0.068, 0.352, 0.402, 0.082])
    dom_f1 = [
        {
            0: 0.56, 1: 0.76, "text": "核心域",
        }
    ]
    domains_1 = [
        (0.56, 0.76, C["dom_a"], (0.79, -1.75, "center", "top"),
         [(0.74, -0.72, 0.76, -1.62), (0.91, -0.72, 0.85, -1.62)]),
    ]
    # Use helper dictionaries for domains
    def _draw_f1():
        ax = ax_f1
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-2.35, 2.35)
        bar_h = 0.82
        ax.add_patch(Rectangle((0.0, -bar_h / 2), 1.0, bar_h, facecolor=C["bar_gray"],
                               edgecolor="#222222", lw=0.95, zorder=3))
        dh = bar_h * 1.48
        # Two core domain segments
        ax.add_patch(Rectangle((0.56, -dh / 2), 0.20, dh, facecolor=C["dom_a"],
                               edgecolor="#222222", lw=0.9, zorder=4))
        ax.add_patch(Rectangle((0.91, -dh / 2), 0.028, dh, facecolor=C["dom_a"],
                               edgecolor="#222222", lw=0.9, zorder=4))
        ax.text(0.81, -1.80, "核心域", ha="center", va="top", fontsize=7.8, color="#111111")
        ax.annotate("", xy=(0.74, -dh / 2 - 0.05), xytext=(0.78, -1.66),
                    arrowprops=dict(arrowstyle="->", color="#111111", lw=0.85, shrinkA=0, shrinkB=0))
        ax.annotate("", xy=(0.91, -dh / 2 - 0.05), xytext=(0.86, -1.66),
                    arrowprops=dict(arrowstyle="->", color="#111111", lw=0.85, shrinkA=0, shrinkB=0))

        # Experimental lollipops (n=19 total carriers)
        up1 = [
            (0.06, 1, 2), (0.23, 1, 2), (0.43, 1, 2), (0.47, 1, 2), (0.50, 1, 2),
            (0.55, 1, 1), (0.58, 1, 1), (0.60, 1, 1), (0.62, 1, 1), (0.635, 1, 1),
            (0.66, 1, 2), (0.67, 1, 1), (0.68, 1, 1), (0.69, 1, 1), (0.71, 1, 2),
            (0.89, 1, 1), (0.915, 1, 2), (0.928, 1, 1), (0.955, 1, 1),
        ]
        # Control lollipops (n=6)
        dn1 = [
            (0.42, 1, 2), (0.45, 1, 2), (0.48, 1, 6), (0.62, 1, 2), (0.69, 1, 2), (0.91, 1, 2)
        ]
        for x, h, et in up1:
            yt = bar_h / 2 + h * 0.88
            ax.plot([x, x], [bar_h / 2, yt], color="#A0A0A0", lw=0.8, zorder=2)
            ax.scatter([x], [yt], s=16, color=C["evt"][et], edgecolors="none", zorder=6)
        for x, h, et in dn1:
            yb = -bar_h / 2 - h * 0.88
            ax.plot([x, x], [-bar_h / 2, yb], color="#A0A0A0", lw=0.8, zorder=2)
            ax.scatter([x], [yb], s=16, color=C["evt"][et], edgecolors="none", zorder=6)

        ax.text(0.0, 2.22, "实验组 (n = 19)", ha="left", va="bottom",
                fontsize=8.2, fontweight="bold", color="#111111")
        ax.text(1.0, 2.22, r"$\mathit{MOD\text{-}02}$: CH-02A", ha="right", va="bottom",
                fontsize=8.4, color="#111111")
        ax.text(0.0, -2.28, "基准组 (n = 6)", ha="left", va="top",
                fontsize=8.2, fontweight="bold", color="#111111")
        ax.set_xticks([])
        ytks = [-bar_h / 2 - 1.50, -bar_h / 2 - 0.88, 0.0, bar_h / 2 + 0.88, bar_h / 2 + 1.50]
        ax.set_yticks(ytks)
        ax.set_yticklabels(["2", "1", "0", "1", "2"], fontsize=7.4)
        for sp in ["top", "right", "bottom"]:
            ax.spines[sp].set_visible(False)
        ax.spines["left"].set_linewidth(0.9)
        ax.tick_params(axis="y", width=0.9, length=2.8, pad=2.0)
        ax.set_ylabel("样本频次", fontsize=8.2, labelpad=2.5)

    _draw_f1()

    ax_f2 = fig.add_axes([0.068, 0.228, 0.402, 0.082])
    def _draw_f2():
        ax = ax_f2
        ax.set_xlim(-0.02, 1.02)
        ax.set_ylim(-2.35, 2.35)
        bar_h = 0.82
        ax.add_patch(Rectangle((0.0, -bar_h / 2), 1.0, bar_h, facecolor=C["bar_gray"],
                               edgecolor="#222222", lw=0.95, zorder=3))
        dh = bar_h * 1.48
        ax.add_patch(Rectangle((0.10, -dh / 2), 0.115, dh, facecolor=C["dom_a"],
                               edgecolor="#222222", lw=0.9, zorder=4))
        ax.add_patch(Rectangle((0.95, -dh / 2), 0.048, dh, facecolor=C["dom_b"],
                               edgecolor="#222222", lw=0.9, zorder=4))
        ax.text(0.158, -dh / 2 - 0.28, "域-A", ha="center", va="top", fontsize=7.6, color="#111111")
        ax.text(0.974, -dh / 2 - 0.28, "域-B", ha="center", va="top", fontsize=7.6, color="#111111")

        # Experimental lollipops (n=10)
        up2 = [
            (0.24, 1, 2), (0.31, 1, 2), (0.41, 1, 2), (0.45, 1, 2), (0.49, 1, 1),
            (0.51, 2, 2), (0.52, 1, 2), (0.54, 1, 2), (0.91, 1, 2),
        ]
        # Control lollipops (n=2)
        dn2 = [(0.42, 1, 2), (0.58, 1, 2)]
        for x, h, et in up2:
            yt = bar_h / 2 + h * 0.72
            ax.plot([x, x], [bar_h / 2, yt], color="#A0A0A0", lw=0.8, zorder=2)
            ax.scatter([x], [yt], s=16, color=C["evt"][et], edgecolors="none", zorder=6)
        for x, h, et in dn2:
            yb = -bar_h / 2 - h * 0.72
            ax.plot([x, x], [-bar_h / 2, yb], color="#A0A0A0", lw=0.8, zorder=2)
            ax.scatter([x], [yb], s=16, color=C["evt"][et], edgecolors="none", zorder=6)

        ax.text(0.0, 2.22, "实验组 (n = 10)", ha="left", va="bottom",
                fontsize=8.2, fontweight="bold", color="#111111")
        ax.text(1.0, 2.22, r"$\mathit{MOD\text{-}03}$: CH-03A", ha="right", va="bottom",
                fontsize=8.4, color="#111111")
        ax.text(0.0, -2.28, "基准组 (n = 2)", ha="left", va="top",
                fontsize=8.2, fontweight="bold", color="#111111")
        ax.set_xticks([])
        ytks = [-bar_h / 2 - 1.44, -bar_h / 2 - 0.72, 0.0, bar_h / 2 + 0.72, bar_h / 2 + 1.44]
        ax.set_yticks(ytks)
        ax.set_yticklabels(["2", "1", "0", "1", "2"], fontsize=7.4)
        for sp in ["top", "right", "bottom"]:
            ax.spines[sp].set_visible(False)
        ax.spines["left"].set_linewidth(0.9)
        ax.tick_params(axis="y", width=0.9, length=2.8, pad=2.0)
        ax.set_ylabel("样本频次", fontsize=8.2, labelpad=2.5)

    _draw_f2()

    # =========================================================================
    # Panel G: Grouped log-scale jitter + boxplot (4 groups)
    # =========================================================================
    ax_g = fig.add_axes([0.558, 0.242, 0.422, 0.168])
    trans_gx = ax_g.get_xaxis_transform()
    groups_g = [
        ("全部模块", "p = 0.003", "增幅 6%", 0.0040, 0.0042, 0.65, 0.76, 300, 420),
        ("负反馈组", "p = 0.013", "增幅 10%", 0.0031, 0.0035, 0.62, 0.76, 140, 210),
        ("基线相关组", "p = 0.002", "增幅 15%", 0.0041, 0.0046, 0.60, 0.74, 150, 230),
        ("实验富集组", "p = 0.006", "增幅 40%", 0.0033, 0.0047, 0.62, 0.80, 95, 140),
    ]

    x_centers = []
    x_tick_pos = []
    x_tick_lbl = []
    for i, (gname, ptxt, inc_txt, m_ct, m_ex, s_ct, s_ex, n_ct, n_ex) in enumerate(groups_g):
        xc = i * 2.55
        x0, x1 = xc, xc + 0.96
        x_centers.append(0.5 * (x0 + x1))
        x_tick_pos.extend([x0, x1])
        x_tick_lbl.extend(["基准", "实验"])

        # Synthetic heavy-tailed log-normal distributions clamped cleanly above 0.0014
        vals_ct = np.clip(np.exp(rng.normal(np.log(m_ct), s_ct, size=n_ct)), 0.0015, 0.26)
        vals_ex = np.clip(np.exp(rng.normal(np.log(m_ex), s_ex, size=n_ex)), 0.0015, 0.42)
        if i == 0:
            vals_ex[:8] = rng.uniform(0.10, 0.38, size=8)
            vals_ct[:4] = rng.uniform(0.05, 0.14, size=4)
        elif i == 1:
            vals_ex[:5] = rng.uniform(0.10, 0.36, size=5)
        elif i == 2:
            vals_ex[:5] = rng.uniform(0.08, 0.34, size=5)
        elif i == 3:
            vals_ex[:4] = rng.uniform(0.08, 0.28, size=4)

        for x, vals, c_dot, c_box in [(x0, vals_ct, C["ctrl"], C["ctrl_light"]),
                                      (x1, vals_ex, C["exp"], C["exp_light"])]:
            jit = rng.uniform(-0.18, 0.18, size=len(vals))
            ax_g.scatter(x + jit, vals, s=8.0, color=c_dot, alpha=0.68, edgecolors="none", zorder=2)

            q1, med, q3 = np.percentile(vals, [25, 50, 75])
            iqr = q3 - q1
            wlo = np.min(vals[vals >= q1 - 1.5 * iqr])
            whi = np.max(vals[vals <= q3 + 1.5 * iqr])
            ax_g.add_patch(Rectangle((x - 0.32, q1), 0.64, q3 - q1,
                                     facecolor=c_box, edgecolor="#111111", lw=1.05, alpha=0.86, zorder=4))
            ax_g.plot([x - 0.32, x + 0.32], [med, med], color="#111111", lw=2.3, zorder=5)
            ax_g.plot([x, x], [q3, whi], color="#111111", lw=1.05, zorder=3)
            ax_g.plot([x, x], [wlo, q1], color="#111111", lw=1.05, zorder=3)

        # Top horizontal rule + labels in axes-y coordinates (clean zero-overlap spacing)
        ax_g.plot([x0 - 0.35, x1 + 0.35], [1.03, 1.03], transform=trans_gx,
                  color="#111111", lw=0.95, clip_on=False)
        ax_g.text(0.5 * (x0 + x1), 1.05, f"{ptxt}\n{inc_txt}", transform=trans_gx,
                  ha="center", va="bottom", fontsize=7.2, linespacing=1.18, color="#111111", clip_on=False)
        ax_g.text(0.5 * (x0 + x1), 1.24, gname, transform=trans_gx,
                  ha="center", va="bottom", fontsize=8.6, color="#111111", clip_on=False)

    ax_g.set_yscale("log")
    ax_g.set_ylim(0.0014, 0.52)
    ax_g.set_xlim(-0.65, x_tick_pos[-1] + 0.65)
    ax_g.set_yticks([0.003, 0.010, 0.030, 0.100, 0.300])
    ax_g.set_yticklabels(["0.003", "0.010", "0.030", "0.100", "0.300"], fontsize=7.8)
    ax_g.minorticks_off()
    ax_g.set_xticks(x_tick_pos)
    ax_g.set_xticklabels(x_tick_lbl, fontsize=7.8)
    ax_g.set_ylabel("扰动幅值占比", fontsize=8.4, labelpad=3)
    _style_top_right_off(ax_g, lw=0.95)

    # =========================================================================
    # Panel H: Significance Manhattan plot
    # =========================================================================
    ax_h = fig.add_axes([0.062, 0.044, 0.530, 0.162])
    n_genes = 115
    xg = np.arange(n_genes)
    # Mostly near 0, last few rise steeply
    y_ct = np.abs(rng.normal(0.0, 0.015, size=n_genes))
    y_ex = np.abs(rng.normal(0.0, 0.015, size=n_genes))
    # Small scattered blips
    y_ct[[68, 92, 101]] = [0.65, 0.72, 0.55]
    y_ex[[108, 109, 110, 111]] = [0.15, 0.30, 0.42, 0.48]
    # Top significant modules
    y_ct[[112, 113, 114]] = [0.55, 2.02, 3.35]
    y_ex[[112, 113, 114]] = [4.25, 4.98, 8.72]

    ax_h.axhline(1.30, color="#111111", linestyle=(0, (5, 4.5)), lw=1.0, zorder=1)
    # Vertical tiny red/blue ticks at base matching reference
    for idx_b in [10, 22, 35, 50, 68, 81, 95, 105]:
        ax_h.plot([idx_b, idx_b], [0.0, 0.25], color=C["exp"], lw=0.8, alpha=0.7)

    ax_h.scatter(xg, y_ct, s=11, color=C["ctrl"], edgecolors="none", zorder=3, label="基准")
    ax_h.scatter(xg, y_ex, s=11, color=C["exp"], edgecolors="none", zorder=4, label="实验")

    # Italic gene/module labels on right
    ax_h.text(113.0, 8.72, "MOD-01", ha="right", va="center", fontsize=8.0, style="italic", color=C["exp"])
    ax_h.text(112.0, 5.05, "MOD-03", ha="right", va="center", fontsize=8.0, style="italic", color=C["exp"])
    ax_h.text(111.0, 4.18, "MOD-02", ha="right", va="center", fontsize=8.0, style="italic", color=C["exp"])
    ax_h.text(112.8, 3.22, "MOD-01", ha="right", va="center", fontsize=8.0, style="italic", color=C["ctrl"])
    ax_h.text(111.8, 2.15, "MOD-02", ha="right", va="center", fontsize=8.0, style="italic", color=C["ctrl"])

    ax_h.set_xlim(-2, 117)
    ax_h.set_ylim(-0.25, 9.5)
    ax_h.set_xticks([])
    ax_h.set_yticks([0.0, 2.5, 5.0, 7.5])
    ax_h.set_yticklabels(["0.0", "2.5", "5.0", "7.5"], fontsize=7.8)
    ax_h.set_xlabel("模块", fontsize=8.5, labelpad=4)
    ax_h.set_ylabel(r"$-\log_{10}$(校正 p 值)", fontsize=8.5, labelpad=3)
    _style_top_right_off(ax_h, lw=0.95)

    # Legend on right side of Panel H
    leg_h = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C["ctrl"], markersize=5.2, label="基准"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=C["exp"], markersize=5.2, label="实验"),
    ]
    ax_h.legend(handles=leg_h, loc="center left", bbox_to_anchor=(1.02, 0.56),
                frameon=False, fontsize=8.3, handletextpad=0.35, labelspacing=0.6)

    # =========================================================================
    # Panel I: Inset selection ratio forest plot (inside Panel H)
    # =========================================================================
    ax_i = fig.add_axes([0.212, 0.118, 0.255, 0.088])
    cats_i = ["全部", "A类偏移", "B类截断", "边界切换"]
    xi = np.arange(len(cats_i))
    ct_m = [1.22, 1.18, 1.62, 1.48]
    ct_lo = [0.95, 0.90, 1.05, 0.45]
    ct_hi = [1.62, 1.62, 2.55, 3.62]
    ex_m = [1.28, 1.16, 2.45, 1.45]
    ex_lo = [1.05, 0.92, 1.62, 0.65]
    ex_hi = [1.60, 1.50, 3.60, 2.75]

    ax_i.axhline(1.0, color="#111111", linestyle=(0, (5, 4)), lw=0.95, zorder=1)
    dx = 0.12
    for k in xi:
        ax_i.plot([k - dx, k - dx], [ct_lo[k], ct_hi[k]], color=C["ctrl"], lw=1.35, zorder=2)
        ax_i.scatter([k - dx], [ct_m[k]], s=24, color=C["ctrl"], zorder=3)
        ax_i.plot([k + dx, k + dx], [ex_lo[k], ex_hi[k]], color=C["exp"], lw=1.35, zorder=2)
        ax_i.scatter([k + dx], [ex_m[k]], s=24, color=C["exp"], zorder=3)

    ax_i.text(0 + dx, 1.66, "*", ha="center", va="bottom", fontsize=11.0, color="#111111")
    ax_i.text(2 + dx, 3.64, "*", ha="center", va="bottom", fontsize=11.0, color="#111111")

    ax_i.set_xlim(-0.52, 3.52)
    ax_i.set_ylim(0.55, 3.85)
    ax_i.set_xticks(xi)
    ax_i.set_xticklabels(cats_i, fontsize=7.6)
    ax_i.set_yticks([1, 2, 3])
    ax_i.set_yticklabels(["1", "2", "3"], fontsize=7.6)
    ax_i.set_xlabel("扰动类型", fontsize=8.0, labelpad=2.0)
    ax_i.set_ylabel("选择比 (N/S)", fontsize=8.0, labelpad=2.0)
    ax_i.set_facecolor("#FFFFFF")
    _style_top_right_off(ax_i, lw=0.9)

    # =========================================================================
    # Panel J: Normalized positively selected counts bar chart
    # =========================================================================
    ax_j = fig.add_axes([0.718, 0.044, 0.262, 0.148])
    xj = [0.0, 0.96, 2.35, 3.31]
    vj = [1.0, 1.37, 1.0, 4.52]
    cj = [C["ctrl"], C["exp"], C["ctrl"], C["exp"]]
    ax_j.bar(xj, vj, width=0.78, color=cj, edgecolor="#111111", lw=1.2, zorder=3)

    ax_j.plot([-0.38, 1.34], [4.94, 4.94], color="#111111", lw=0.95, clip_on=False)
    ax_j.text(0.48, 5.06, "增幅 37%", ha="center", va="bottom", fontsize=7.6, color="#111111", clip_on=False)
    ax_j.text(0.48, 5.58, "全部模块", ha="center", va="bottom", fontsize=8.6, color="#111111", clip_on=False)

    ax_j.plot([1.97, 3.69], [4.94, 4.94], color="#111111", lw=0.95, clip_on=False)
    ax_j.text(2.83, 5.06, "增幅 352%", ha="center", va="bottom", fontsize=7.6, color="#111111", clip_on=False)
    ax_j.text(2.83, 5.58, "实验富集组", ha="center", va="bottom", fontsize=8.6, color="#111111", clip_on=False)

    ax_j.set_xlim(-0.62, 3.93)
    ax_j.set_ylim(0.0, 4.82)
    ax_j.set_xticks(xj)
    ax_j.set_xticklabels(["基准", "实验", "基准", "实验"], fontsize=8.0)
    ax_j.set_yticks([0, 1, 2, 3, 4])
    ax_j.set_yticklabels(["0", "1", "2", "3", "4"], fontsize=7.8)
    ax_j.set_ylabel("归一化正向筛选计数", fontsize=8.3, labelpad=3)
    _style_top_right_off(ax_j, lw=0.95)

    # =========================================================================
    # Panel Letters A - J
    # =========================================================================
    panel_letters = [
        ("A", 0.015, 0.985),
        ("B", 0.258, 0.985),
        ("C", 0.486, 0.985),
        ("D", 0.718, 0.985),
        ("E", 0.015, 0.778),
        ("F", 0.015, 0.464),
        ("G", 0.494, 0.464),
        ("H", 0.015, 0.214),
        ("I", 0.174, 0.214),
        ("J", 0.662, 0.214),
    ]
    for letter, px, py in panel_letters:
        fig.text(px, py, letter, fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
