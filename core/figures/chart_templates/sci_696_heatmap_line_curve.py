# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle, Polygon
import numpy as np
from scipy.interpolate import PchipInterpolator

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


def _blend_hex(hex_color, target_hex, alpha):
    """Blend hex_color toward target_hex by fraction alpha in [0, 1]."""
    c1 = np.array(mcolors.to_rgb(hex_color))
    c2 = np.array(mcolors.to_rgb(target_hex))
    return mcolors.to_hex(np.clip(c1 * (1.0 - alpha) + c2 * alpha, 0.0, 1.0))


def _resolve_theme():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor_active = bool(pal_env or custom_env or cmap_env)

    if not recolor_active:
        return dict(
            recolor=False,
            c_blue="#0078BD",
            c_orange="#EC8D32",
            c_green="#6F993B",
            c_red="#CC2D2A",
            bg_fig="#F9F6F0",
            bg_left="#EEF5F9",
            bg_mid="#F6F3EF",
            bg_right="#ECD6CA",
            baseline="#8B8FA8",
            divider="#9396AA",
            text_dark="#121212",
            text_stage="#4E5861",
        )

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 4:
            pal = (pal * 4)[:4]
        c_blue, c_orange, c_green, c_red = pal[0], pal[1], pal[2], pal[3]
    else:
        cmap = plt.get_cmap(cmap_env)
        c_blue = mcolors.to_hex(cmap(0.18))
        c_orange = mcolors.to_hex(cmap(0.76))
        c_green = mcolors.to_hex(cmap(0.45))
        c_red = mcolors.to_hex(cmap(0.92))

    return dict(
        recolor=True,
        c_blue=c_blue,
        c_orange=c_orange,
        c_green=c_green,
        c_red=c_red,
        bg_fig=_blend_hex("#FFFFFF", c_green, 0.08),
        bg_left=_blend_hex("#FFFFFF", c_blue, 0.28),
        bg_mid=_blend_hex("#FFFFFF", c_green, 0.14),
        bg_right=_blend_hex("#FFFFFF", c_orange, 0.30),
        baseline=_blend_hex("#666666", c_blue, 0.35),
        divider=_blend_hex("#777777", c_red, 0.28),
        text_dark="#141414",
        text_stage=_blend_hex("#3A4045", c_blue, 0.30),
    )


def _smooth_curve(pts, x_grid):
    pts = np.asarray(pts, dtype=float)
    x_p, y_p = pts[:, 0], pts[:, 1]
    interp = PchipInterpolator(x_p, y_p, extrapolate=False)
    y_out = interp(x_grid)
    mask = (x_grid >= x_p[0]) & (x_grid <= x_p[-1])
    return x_grid[mask], y_out[mask]


def _draw_callout(ax, x_anchor, x_text, y_text, line_y, label, color,
                  weight="normal", fontsize=10.5, ha="center", va="center",
                  tbar_half=2.4, tbar_offset=0.0, text_pad=0.018, lw=0.95):
    """Draw a Cell-style T-bar callout with vertical leader line to curve point (x_anchor, line_y)."""
    # Direction: above curve (y_text > line_y) or below curve (y_text < line_y)
    is_above = y_text >= line_y
    if is_above:
        y_bar = y_text - text_pad + tbar_offset
        t_va = "bottom"
        t_y = y_bar + 0.014
    else:
        y_bar = y_text + text_pad + tbar_offset
        t_va = "top"
        t_y = y_bar - 0.014

    # Vertical leader line from curve to T-bar
    ax.plot([x_anchor, x_anchor], [line_y, y_bar], color=color, lw=lw, zorder=6, solid_capstyle="butt")
    # Horizontal T-bar underline centered at x_text (connecting cleanly with x_anchor)
    bar_l = min(x_text - tbar_half, x_anchor)
    bar_r = max(x_text + tbar_half, x_anchor)
    ax.plot([bar_l, bar_r], [y_bar, y_bar], color=color, lw=lw, zorder=6, solid_capstyle="butt")
    ax.text(
        x_text, t_y, label,
        color=color, fontsize=fontsize, fontweight=weight,
        ha=ha, va=t_va, linespacing=1.18, zorder=7,
    )


def _draw_two_line_mixed_callout(ax, x_anchor, y_bar, line_y, line1, line2, color,
                                 w1="bold", w2="normal", fontsize=10.2, tbar_half=4.2, lw=0.95):
    """Cell-style callout with bold top line and regular/bold bottom line above a T-bar."""
    ax.plot([x_anchor, x_anchor], [line_y, y_bar], color=color, lw=lw, zorder=6, solid_capstyle="butt")
    ax.plot([x_anchor - tbar_half, x_anchor + tbar_half], [y_bar, y_bar], color=color, lw=lw, zorder=6)
    ax.text(x_anchor, y_bar + 0.068, line1, color=color, fontsize=fontsize, fontweight=w1,
            ha="center", va="bottom", zorder=7)
    ax.text(x_anchor, y_bar + 0.012, line2, color=color, fontsize=fontsize - 0.2, fontweight=w2,
            ha="center", va="bottom", zorder=7)


def build_figure():
    th = _resolve_theme()
    c_blue = th["c_blue"]
    c_orange = th["c_orange"]
    c_green = th["c_green"]
    c_red = th["c_red"]

    # Match reference aspect ratio 3333 / 2315 = 1.4397
    fig = plt.figure(figsize=(13.33, 9.26), facecolor=th["bg_fig"])

    # Corner invisible anchors to lock aspect ratio under bbox_inches="tight"
    fig.text(0.001, 0.001, ".", fontsize=1, color=th["bg_fig"], alpha=0.01)
    fig.text(0.999, 0.999, ".", fontsize=1, color=th["bg_fig"], alpha=0.01)

    # Outer subtle border line mimicking Cell layout framing? Keep clean native borderless margin
    # Main plot axes
    ax = fig.add_axes([0.044, 0.080, 0.931, 0.752])
    ax.set_xlim(0.0, 100.0)
    ax.set_ylim(-1.00, 1.11)

    # ---- Horizontal background gradient (NO DISEASE -> PRESYMPTOMATIC -> SYMPTOMATIC) ----
    grad_cmap = mcolors.LinearSegmentedColormap.from_list(
        "stage_bg",
        [(0.00, th["bg_left"]), (0.102, th["bg_left"]), (0.42, th["bg_mid"]), (0.668, _blend_hex(th["bg_mid"], th["bg_right"], 0.45)), (1.00, th["bg_right"])],
    )
    grad_arr = np.linspace(0.0, 1.0, 512)[None, :]
    ax.imshow(
        grad_arr, aspect="auto", extent=[0.0, 100.0, -1.00, 1.11],
        origin="lower", cmap=grad_cmap, zorder=0, interpolation="bicubic",
    )

    # ---- Stage divider vertical lines ----
    x_s1, x_s2 = 10.2, 66.8
    ax.axvline(x_s1, color=th["divider"], lw=1.1, zorder=1)
    ax.axvline(x_s2, color=th["divider"], lw=1.1, zorder=1)

    # ---- Thick baseline bar at y = 0 ----
    ax.axhline(0.0, color=th["baseline"], lw=4.0, zorder=2, solid_capstyle="butt")

    # ---- Subtle top frame & bold left/bottom axes spines ----
    ax.spines["top"].set_color("#C9C7C2")
    ax.spines["top"].set_linewidth(0.8)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(th["text_dark"])
    ax.spines["left"].set_linewidth(2.0)
    ax.spines["bottom"].set_color(th["text_dark"])
    ax.spines["bottom"].set_linewidth(2.0)
    ax.set_xticks([])
    ax.set_yticks([])

    # ---- Curves (digitized 1:1 from reference trajectories) ----
    xg = np.linspace(0.0, 100.0, 600)

    def plot_pts(pts, color, ls="-", lw=2.8, zorder=4):
        xs, ys = _smooth_curve(pts, xg)
        ax.plot(xs, ys, color=color, linestyle=ls, linewidth=lw,
                solid_capstyle="round", dash_capstyle="round", zorder=zorder)
        return PchipInterpolator(np.asarray(pts)[:, 0], np.asarray(pts)[:, 1], extrapolate=False)

    # Custom dash styles matching Cell figure crispness
    LS_SOLID = "-"
    LS_DASH = (0, (4.8, 2.8))
    LS_DOT = (0, (0.75, 2.15))
    LS_DASHDOT = (0, (3.2, 2.1, 0.75, 2.1))

    # 1. Blue curves (沉积负荷)
    f_amy = plot_pts(
        [(10.2, 0.00), (16.0, 0.032), (24.0, 0.095), (34.0, 0.21), (45.0, 0.35),
         (56.0, 0.49), (66.8, 0.61), (78.0, 0.72), (88.0, 0.765), (95.0, 0.755), (100.0, 0.725)],
        c_blue, LS_SOLID, lw=3.4, zorder=5,
    )
    f_p217 = plot_pts(
        [(10.2, 0.00), (18.0, 0.028), (28.0, 0.105), (39.0, 0.215), (50.0, 0.335),
         (62.0, 0.44), (74.0, 0.505), (86.0, 0.54), (100.0, 0.555)],
        c_blue, LS_DOT, lw=3.0, zorder=4,
    )
    f_p181 = plot_pts(
        [(18.0, 0.00), (26.0, 0.025), (35.0, 0.09), (46.0, 0.205), (57.0, 0.305),
         (68.0, 0.375), (80.0, 0.41), (90.0, 0.398), (96.0, 0.358), (100.0, 0.312)],
        c_blue, LS_DOT, lw=3.0, zorder=4,
    )
    f_ab42 = plot_pts(
        [(10.2, 0.00), (19.0, -0.055), (30.0, -0.145), (42.0, -0.27), (54.0, -0.41),
         (66.8, -0.56), (78.0, -0.68), (89.0, -0.785), (96.0, -0.825), (100.0, -0.84)],
        c_blue, LS_DOT, lw=3.0, zorder=4,
    )

    # 2. Green curves (响应波动)
    f_gfap = plot_pts(
        [(12.5, 0.00), (20.0, 0.045), (29.0, 0.128), (40.0, 0.252), (51.0, 0.382),
         (63.0, 0.495), (75.0, 0.578), (88.0, 0.635), (100.0, 0.665)],
        c_green, LS_DOT, lw=3.0, zorder=4,
    )
    f_strem2 = plot_pts(
        [(56.0, 0.00), (64.0, 0.025), (72.0, 0.072), (80.0, 0.135), (88.0, 0.195),
         (95.0, 0.222), (100.0, 0.212)],
        c_green, LS_DASH, lw=2.9, zorder=4,
    )

    # 3. Orange curves (结构缠结)
    f_tau_pet = plot_pts(
        [(54.5, 0.00), (60.0, 0.055), (66.8, 0.185), (73.0, 0.355), (79.0, 0.535),
         (85.0, 0.705), (91.0, 0.845), (96.0, 0.935), (100.0, 0.985)],
        c_orange, LS_SOLID, lw=3.4, zorder=5,
    )
    f_mtbr = plot_pts(
        [(55.2, 0.00), (61.0, 0.042), (68.0, 0.155), (75.0, 0.325), (82.0, 0.505),
         (89.0, 0.668), (95.0, 0.768), (100.0, 0.818)],
        c_orange, LS_DOT, lw=3.0, zorder=4,
    )
    f_tau368 = plot_pts(
        [(55.0, 0.00), (62.0, -0.032), (69.0, -0.095), (76.0, -0.225), (83.0, -0.375),
         (90.0, -0.505), (96.0, -0.585), (100.0, -0.62)],
        c_orange, LS_DASH, lw=2.9, zorder=4,
    )

    # 4. Red curves (性能退化)
    f_ttau = plot_pts(
        [(23.0, 0.00), (32.0, 0.032), (42.0, 0.118), (53.0, 0.245), (64.0, 0.375),
         (75.0, 0.468), (87.0, 0.532), (100.0, 0.565)],
        c_red, LS_DOT, lw=3.0, zorder=4,
    )
    f_bdtau = plot_pts(
        [(24.5, 0.00), (33.5, 0.024), (43.5, 0.105), (54.5, 0.228), (65.5, 0.355),
         (76.5, 0.448), (88.0, 0.515), (100.0, 0.548)],
        c_red, LS_DASHDOT, lw=2.8, zorder=4,
    )
    f_p205 = plot_pts(
        [(33.0, 0.00), (42.0, 0.035), (52.0, 0.118), (63.0, 0.222), (74.0, 0.292),
         (86.0, 0.318), (100.0, 0.322)],
        c_red, LS_DASH, lw=2.9, zorder=4,
    )
    f_nfl = plot_pts(
        [(54.5, 0.00), (63.0, 0.026), (72.0, 0.095), (81.0, 0.205), (90.0, 0.302),
         (96.0, 0.348), (100.0, 0.368)],
        c_red, LS_DOT, lw=3.0, zorder=4,
    )
    f_fdg = plot_pts(
        [(41.0, 0.00), (50.0, -0.022), (58.0, -0.088), (66.8, -0.215), (75.0, -0.375),
         (83.0, -0.525), (91.0, -0.635), (96.0, -0.682), (100.0, -0.702)],
        c_red, LS_SOLID, lw=3.3, zorder=5,
    )
    f_mri = plot_pts(
        [(58.0, 0.00), (65.0, -0.032), (72.0, -0.105), (79.0, -0.225), (86.0, -0.365),
         (93.0, -0.478), (100.0, -0.538)],
        c_red, LS_SOLID, lw=3.3, zorder=5,
    )

    # ---- Callout Annotations (all domain-desensitized Chinese, Cell T-bar style) ----
    # Blue callouts (above baseline)
    _draw_callout(
        ax, 17.7, 17.7, 0.335, float(f_amy(17.7)),
        "成像-A\n(负荷)", c_blue, weight="bold", fontsize=11.4,
        tbar_half=3.3, text_pad=0.015, lw=1.05,
    )
    _draw_two_line_mixed_callout(
        ax, 29.6, 0.495, float(f_p217(29.6)),
        "指标 M1 与", "指标 M2", c_blue,
        w1="bold", w2="normal", fontsize=10.9, tbar_half=4.2, lw=1.05,
    )
    _draw_callout(
        ax, 34.4, 34.4, 0.352, float(f_p181(34.4)),
        "指标 M3", c_blue, weight="bold", fontsize=10.9,
        tbar_half=3.4, text_pad=0.015, lw=1.05,
    )

    # Blue callout (below baseline)
    _draw_callout(
        ax, 20.2, 20.2, -0.305, float(f_ab42(20.2)),
        "指标 B1 与\nB1/B2", c_blue, weight="bold", fontsize=11.0,
        tbar_half=3.9, text_pad=0.015, lw=1.05,
    )

    # Green callouts
    _draw_callout(
        ax, 24.5, 24.5, 0.372, float(f_gfap(24.5)),
        "响应 G1", c_green, weight="normal", fontsize=10.9,
        tbar_half=3.0, text_pad=0.015, lw=1.05,
    )
    _draw_callout(
        ax, 87.0, 87.0, 0.088, float(f_strem2(87.0)),
        "响应 S2", c_green, weight="normal", fontsize=10.9,
        tbar_half=3.1, text_pad=0.015, lw=1.05,
    )

    # Orange callouts
    _draw_callout(
        ax, 55.8, 55.8, 0.625, float(f_tau_pet(55.8)),
        "成像-B\n(表层)", c_orange, weight="bold", fontsize=11.4,
        tbar_half=3.4, text_pad=0.015, lw=1.05,
    )
    _draw_callout(
        ax, 61.5, 61.5, 0.778, float(f_mtbr(61.5)),
        "指标 R243", c_orange, weight="normal", fontsize=10.8,
        tbar_half=4.2, text_pad=0.015, lw=1.05,
    )
    _draw_callout(
        ax, 60.6, 60.6, -0.345, float(f_tau368(60.6)),
        "比值 R368/T", c_orange, weight="normal", fontsize=10.8,
        tbar_half=4.4, text_pad=0.015, lw=1.05,
    )

    # Red callouts
    _draw_callout(
        ax, 39.5, 39.5, 0.445, float(f_ttau(39.5)),
        "总指标 T", c_red, weight="bold", fontsize=11.0,
        tbar_half=3.2, text_pad=0.015, lw=1.05,
    )
    _draw_callout(
        ax, 43.6, 43.6, 0.618, float(f_bdtau(43.6)),
        "源生指标 T-B", c_red, weight="normal", fontsize=10.4,
        tbar_half=4.3, text_pad=0.015, lw=1.05,
    )
    _draw_callout(
        ax, 48.5, 48.5, 0.515, float(f_p205(48.5)),
        "指标 M4", c_red, weight="normal", fontsize=10.8,
        tbar_half=3.2, text_pad=0.015, lw=1.05,
    )
    # NfL label pointing to red bundle at x=72.6 (matching reference geometry)
    _draw_callout(
        ax, 72.6, 72.6, 0.858, float(f_ttau(72.6)),
        "退化指标 L1", c_red, weight="bold", fontsize=11.2,
        tbar_half=3.8, text_pad=0.015, lw=1.05,
    )
    _draw_callout(
        ax, 51.5, 51.5, -0.175, float(f_fdg(51.5)),
        "成像-C\n(能耗)", c_red, weight="bold", fontsize=11.2,
        tbar_half=3.4, text_pad=0.015, lw=1.05,
    )
    _draw_callout(
        ax, 83.8, 83.8, -0.095, float(f_mri(83.8)),
        "成像-D (容积)", c_red, weight="bold", fontsize=11.2,
        tbar_half=5.2, text_pad=0.015, lw=1.05,
    )

    # ---- Stage labels inside plot near bottom ----
    ax.text(5.1, -0.922, "基准\n稳态期", color=th["text_stage"], fontsize=10.2,
            ha="center", va="center", linespacing=1.30, zorder=5)
    ax.text(38.5, -0.945, "潜伏演进期", color=th["text_stage"], fontsize=10.4,
            ha="center", va="center", zorder=5)
    ax.text(83.4, -0.945, "显性响应期", color=th["text_stage"], fontsize=10.4,
            ha="center", va="center", zorder=5)

    # ---- Upward black triangle under bottom spine at x = 10.2 ----
    tri = Polygon(
        [(x_s1, -1.005), (x_s1 - 0.65, -1.048), (x_s1 + 0.65, -1.048)],
        closed=True, facecolor=th["text_dark"], edgecolor="none", clip_on=False, zorder=8,
    )
    ax.add_patch(tri)
    ax.text(x_s1, -1.068, "约 20 周期前\n出现显性偏离", color=th["text_dark"], fontsize=10.5,
            ha="center", va="top", linespacing=1.22, clip_on=False, zorder=8)

    # ---- Axis Labels ----
    fig.text(0.024, 0.456, "相对基线变化量", color=th["text_dark"],
             fontsize=13.2, fontweight="bold", rotation=90, ha="center", va="center")
    fig.text(0.509, 0.042, "系统演进全周期序列", color=th["text_dark"],
             fontsize=13.4, fontweight="bold", ha="center", va="center")

    # ---- Top Legend Banner (3 columns matching reference exactly) ----
    y_title = 0.958
    y_row1 = 0.916
    y_row2 = 0.880

    # Vertical column separators
    fig.add_artist(Line2D([0.398, 0.398], [0.866, 0.968], transform=fig.transFigure,
                          color="#666666", lw=0.9))
    fig.add_artist(Line2D([0.788, 0.788], [0.866, 0.968], transform=fig.transFigure,
                          color="#666666", lw=0.9))

    # Column 1: Type of biomarker -> 指标采集方式
    fig.text(0.214, y_title, "指标采集方式", color=th["text_dark"],
             fontsize=12.6, fontweight="bold", ha="center", va="center")

    leg_y = 0.898
    fig.add_artist(Line2D([0.048, 0.098], [leg_y, leg_y], transform=fig.transFigure,
                          color=th["text_dark"], lw=3.2, solid_capstyle="butt"))
    fig.text(0.107, leg_y, "成像监测", color=th["text_dark"], fontsize=11.0, ha="left", va="center")

    fig.add_artist(Line2D([0.166, 0.216], [leg_y, leg_y], transform=fig.transFigure,
                          color=th["text_dark"], lw=2.9, linestyle=(0, (4.8, 2.8)), dash_capstyle="butt"))
    fig.text(0.225, leg_y, "通道采样", color=th["text_dark"], fontsize=11.0, ha="left", va="center")

    fig.add_artist(Line2D([0.281, 0.331], [leg_y, leg_y], transform=fig.transFigure,
                          color=th["text_dark"], lw=3.0, linestyle=(0, (0.75, 2.15)), dash_capstyle="round"))
    fig.text(0.339, leg_y, "通道与\n全域采样", color=th["text_dark"], fontsize=10.4,
             ha="left", va="center", linespacing=1.18)

    # Column 2: Closest pathologic correlation -> 核心机理关联
    fig.text(0.593, y_title, "核心机理关联", color=th["text_dark"],
             fontsize=12.6, fontweight="bold", ha="center", va="center")

    sw_w, sw_h = 0.0138, 0.0198
    items_c2 = [
        (0.432, y_row1, c_blue, "沉积负荷"),
        (0.432, y_row2, c_green, "响应波动"),
        (0.606, y_row1, c_orange, "结构缠结"),
        (0.606, y_row2, c_red, "性能退化"),
    ]
    for sx, sy, col, lbl in items_c2:
        fig.add_artist(Rectangle((sx, sy - sw_h / 2.0), sw_w, sw_h,
                                 transform=fig.transFigure, facecolor=col, edgecolor="none"))
        fig.text(sx + sw_w + 0.008, sy, lbl, color=th["text_dark"],
                 fontsize=11.0, ha="left", va="center")

    # Column 3: Stage of development -> 验证成熟度
    fig.text(0.888, y_title, "验证成熟度", color=th["text_dark"],
             fontsize=12.6, fontweight="bold", ha="center", va="center")
    fig.text(0.888, y_row1, "已部署验证", color=th["text_dark"],
             fontsize=11.3, fontweight="bold", ha="center", va="center")
    fig.text(0.888, y_row2, "试验评估中", color=th["text_dark"],
             fontsize=11.0, fontweight="normal", ha="center", va="center")

    # Note: add thin clean figure-edge border matching Cell card? Keep native clean background.
    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    main()
