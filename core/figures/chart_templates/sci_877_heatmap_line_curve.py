# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Circle, Ellipse, Polygon, PathPatch
from matplotlib.path import Path as MplPath
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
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


def _resolve_colors():
    use_recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    if use_recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            base = ["#E06235", "#0B5251", "#148F43", "#C21833", "#2FA4D7", "#F39C2A", "#5B3794", "#7BC4DC"]
            pal = (pal + base)[:8]
        return {
            "cond_a": pal[0],
            "cond_b": pal[1],
            "gro": pal[2],
            "gro_neg": pal[2],
            "ribo": pal[3],
            "ribo_neg": pal[3],
            "h3k": pal[4],
            "kas": pal[5],
            "wgs": pal[6],
            "seg_p": pal[6],
            "seg_g": pal[2],
            "f_c1": pal[0],
            "f_c2": pal[4],
            "f_c3": pal[3],
            "f_c4": pal[7] if len(pal) > 7 else "#A8AFB2",
            "sch_shell": "#F2F2F2",
            "sch_core": pal[4],
            "sch_ring": pal[3],
            "sch_hub": pal[0],
            "sch_hybrid": pal[5],
            "recolor": True,
        }
    return {
        "cond_a": "#EC5A1C",
        "cond_b": "#0B5251",
        "gro": "#108E40",
        "gro_neg": "#7AC193",
        "ribo": "#BC1A34",
        "ribo_neg": "#DF6274",
        "h3k": "#289DD2",
        "kas": "#F59A23",
        "wgs": "#5B3290",
        "seg_p": "#3B3788",
        "seg_g": "#177E43",
        "f_c1": "#0077B6",
        "f_c2": "#7CC4DB",
        "f_c3": "#C42535",
        "f_c4": "#A8B0B2",
        "sch_shell": "#F3F2C9",
        "sch_core": "#6DB6D9",
        "sch_ring": "#D22630",
        "sch_hub": "#F4B07A",
        "sch_hybrid": "#CC1D86",
        "recolor": False,
    }


def _resolve_cmap():
    cmap_name = os.environ.get("NMA_FIG_CMAP")
    if cmap_name:
        return plt.get_cmap(cmap_name)
    return plt.get_cmap("RdYlBu")


def _panel_tag(fig, x, y, text):
    fig.text(x, y, text, fontsize=13.5, fontweight="bold", ha="left", va="top", color="#111111")


def _draw_x_cluster(ax, cx, cy, scale=0.022, angle=0.0, color="#2D78B4"):
    th = np.deg2rad(angle)
    ca, sa = np.cos(th), np.sin(th)
    for sign in (-1, 1):
        pts = np.array([
            [-scale * 0.42, -scale * 0.95],
            [sign * scale * 0.14, 0.0],
            [sign * scale * 0.42, scale * 0.95],
        ])
        pts[:, 0] *= sign
        rot_x = cx + pts[:, 0] * ca - pts[:, 1] * sa
        rot_y = cy + pts[:, 0] * sa + pts[:, 1] * ca
        ax.plot(rot_x, rot_y, color=color, lw=2.3, solid_capstyle="round", zorder=5)


def draw_panel_a(fig, c):
    _panel_tag(fig, 0.010, 0.985, "a")
    ax = fig.add_axes([0.018, 0.788, 0.305, 0.188])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Top labels
    b1 = FancyBboxPatch((0.05, 0.855), 0.36, 0.10, boxstyle="round,pad=0.012,rounding_size=0.025",
                        facecolor="#FFFFFF", edgecolor="#222222", lw=0.9)
    b2 = FancyBboxPatch((0.50, 0.855), 0.36, 0.10, boxstyle="round,pad=0.012,rounding_size=0.025",
                        facecolor="#E0E0DC", edgecolor="#222222", lw=0.9)
    ax.add_patch(b1)
    ax.add_patch(b2)
    ax.text(0.23, 0.905, "基线状态", fontsize=8.2, ha="center", va="center", color="#111111")
    ax.text(0.68, 0.905, "增强状态", fontsize=8.2, ha="center", va="center", color="#111111")

    # Two abstract state containers
    for cx, is_pos in [(0.23, False), (0.68, True)]:
        outer = Ellipse((cx, 0.675), 0.25, 0.30, facecolor=c["sch_shell"], edgecolor="#222222", lw=1.1, zorder=2)
        inner = Ellipse((cx + 0.008, 0.675), 0.18, 0.22, facecolor=c["sch_core"], edgecolor="#222222", lw=0.85, zorder=3)
        ax.add_patch(outer)
        ax.add_patch(inner)

        # Paired cross glyphs
        _draw_x_cluster(ax, cx - 0.032, 0.71, scale=0.034, angle=18, color="#1D5C96")
        _draw_x_cluster(ax, cx + 0.022, 0.70, scale=0.032, angle=-22, color="#1D5C96")
        _draw_x_cluster(ax, cx - 0.025, 0.635, scale=0.032, angle=-10, color="#1D5C96")
        _draw_x_cluster(ax, cx + 0.026, 0.630, scale=0.032, angle=26, color="#1D5C96")

        if is_pos:
            ring_pos = [
                (cx - 0.055, 0.745), (cx + 0.055, 0.745), (cx + 0.002, 0.752),
                (cx - 0.062, 0.665), (cx + 0.065, 0.655), (cx - 0.010, 0.665),
                (cx - 0.052, 0.595), (cx + 0.050, 0.598), (cx + 0.005, 0.612),
            ]
            for rx, ry in ring_pos:
                ax.add_patch(Circle((rx, ry), 0.014, facecolor=c["sch_ring"], edgecolor="#222222", lw=0.55, zorder=6))
                ax.add_patch(Circle((rx, ry), 0.0055, facecolor="#FFFFFF", edgecolor="none", zorder=7))

    # Dashed zoom lines
    ax.plot([0.23, 0.08], [0.585, 0.405], color="#222222", ls="--", lw=1.0, zorder=1)
    ax.plot([0.65, 0.73], [0.585, 0.405], color="#222222", ls="--", lw=1.0, zorder=1)

    # Bottom schematic: parallel track with central bubble
    x_l = np.linspace(0.03, 0.24, 40)
    x_r = np.linspace(0.58, 0.79, 40)
    x_b = np.linspace(0.24, 0.58, 80)
    bump = 0.072 * np.sin(np.pi * (x_b - 0.24) / 0.34) ** 1.15

    y_mid = 0.335
    gap = 0.022
    # Rail ticks
    for xs in (np.linspace(0.04, 0.23, 14), np.linspace(0.59, 0.78, 14)):
        for xt in xs:
            ax.plot([xt, xt], [y_mid - gap, y_mid + gap], color="#3A2563", lw=0.85, zorder=2)

    # Rails
    ax.plot(x_l, np.full_like(x_l, y_mid + gap), color=c["wgs"], lw=2.2, zorder=3)
    ax.plot(x_l, np.full_like(x_l, y_mid - gap), color=c["wgs"], lw=2.2, zorder=3)
    ax.plot(x_r, np.full_like(x_r, y_mid + gap), color=c["wgs"], lw=2.2, zorder=3)
    ax.plot(x_r, np.full_like(x_r, y_mid - gap), color=c["wgs"], lw=2.2, zorder=3)

    # Bubble arcs (orange)
    ax.plot(x_b, y_mid + gap + bump, color=c["kas"], lw=2.3, zorder=3)
    ax.plot(x_b, y_mid - gap - bump, color=c["kas"], lw=2.3, zorder=3)
    for xt, bt in zip(x_b[6:-6:6], bump[6:-6:6]):
        ax.plot([xt, xt], [y_mid + gap + bt, y_mid + gap + bt - 0.015], color=c["kas"], lw=0.9, zorder=2)
        ax.plot([xt, xt], [y_mid - gap - bt, y_mid - gap - bt + 0.015], color=c["kas"], lw=0.9, zorder=2)

    # Central hub (ellipse)
    hub = Ellipse((0.41, 0.315), 0.195, 0.135, facecolor=c["sch_hub"], edgecolor="#222222", lw=0.9, zorder=4)
    ax.add_patch(hub)
    ax.text(0.41, 0.318, "核心引擎", fontsize=7.6, fontweight="bold", ha="center", va="center", color="#222222", zorder=5)

    # Nascent output curve (green)
    x_g = np.linspace(0.18, 0.32, 40)
    y_g = 0.255 + 0.055 * (x_g - 0.18) / 0.14 - 0.028 * np.sin(np.pi * (x_g - 0.18) / 0.14)
    ax.plot(x_g, y_g, color=c["gro"], lw=2.4, solid_capstyle="round", zorder=6)

    # Coupling wedge (magenta)
    wedge = Polygon([[0.465, 0.252], [0.515, 0.278], [0.548, 0.215]],
                    closed=True, facecolor=c["sch_hybrid"], edgecolor="#222222", lw=0.65, zorder=5)
    ax.add_patch(wedge)

    # Accumulated wavy ribbons (crimson)
    xw = np.linspace(0.51, 0.77, 60)
    for dy in (0.145, 0.105, 0.065):
        yw = dy + 0.012 * np.sin((xw - 0.51) * 28.0)
        ax.plot(xw, yw, color=c["ribo"], lw=2.6, solid_capstyle="round", zorder=4)

    # Labels
    ax.text(0.41, 0.530, "开环区段", fontsize=7.5, ha="center", va="center", color="#111111")
    ax.text(0.41, 0.474, "开环谱", fontsize=7.6, fontweight="bold", ha="center", va="center", color=c["kas"])

    ax.text(0.905, 0.355, "主干结构", fontsize=7.4, ha="center", va="center", color="#111111")
    ax.text(0.905, 0.300, "总通量", fontsize=7.5, fontweight="bold", ha="center", va="center", color=c["wgs"])

    ax.text(0.185, 0.188, "瞬态输出", fontsize=7.4, ha="center", va="center", color="#111111")
    ax.text(0.185, 0.132, "瞬态谱", fontsize=7.5, fontweight="bold", ha="center", va="center", color=c["gro"])

    ax.text(0.618, 0.205, "耦合区段", fontsize=7.0, ha="center", va="center", color="#111111")

    ax.text(0.37, 0.095, "累积输出", fontsize=7.5, ha="center", va="center", color="#111111")
    ax.text(0.37, 0.040, "累积谱", fontsize=7.6, fontweight="bold", ha="center", va="center", color=c["ribo"])


def _draw_bracket(ax, x, y1, y2, w, label, fontsize=8.0):
    ax.plot([x, x + w, x + w, x], [y1, y1, y2, y2], color="#222222", lw=0.85, clip_on=False)
    ax.text(x + w + 0.03 * (ax.get_xlim()[1] - ax.get_xlim()[0]), 0.5 * (y1 + y2),
            label, fontsize=fontsize, ha="left", va="center", color="#111111", clip_on=False)


def draw_panel_b(fig, c):
    _panel_tag(fig, 0.348, 0.985, "b")

    # Left bar chart: WGS / GRO / Ribo
    ax1 = fig.add_axes([0.398, 0.835, 0.292, 0.138])
    cats = ["累积谱", "瞬态谱", "总通量"]
    y_pos = np.array([0.0, 1.05, 2.10])
    bh = 0.38

    val_a = np.array([14.1, 15.8, 15.6])
    val_b = np.array([12.3, 14.0, 15.0])
    folds = ["3.5×", "3.7×", "1.5×"]
    dots_a = [[14.0, 14.2], [15.72, 15.88], [15.54, 15.66]]
    dots_b = [[12.2, 12.4], [13.9, 14.1], [14.95, 15.06]]

    for i in range(3):
        ya = y_pos[i] + bh * 0.52
        yb = y_pos[i] - bh * 0.52
        ax1.barh(ya, val_a[i], height=bh, color=c["cond_a"], edgecolor="#1A1A1A", lw=0.75, zorder=3)
        ax1.barh(yb, val_b[i], height=bh, color=c["cond_b"], edgecolor="#1A1A1A", lw=0.75, zorder=3)
        ax1.scatter(dots_a[i], [ya - 0.04, ya + 0.04], s=9, color="#111111", zorder=5)
        ax1.scatter(dots_b[i], [yb - 0.04, yb + 0.04], s=9, color="#111111", zorder=5)
        bx = max(val_a[i], val_b[i]) + 0.55
        _draw_bracket(ax1, bx, yb, ya, 0.45, folds[i], fontsize=7.8)

    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(cats, fontsize=8.4)
    ax1.set_xlim(0, 16.5)
    ax1.set_xticks([0, 5, 10, 15])
    ax1.set_ylim(-0.55, 2.65)
    ax1.tick_params(axis="x", labelsize=8.0, length=3.0)
    ax1.tick_params(axis="y", length=0, pad=4)
    ax1.set_xlabel(r"$\log_2$ [区段归一强度]", fontsize=8.4, labelpad=4)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_linewidth(0.85)
    ax1.spines["bottom"].set_linewidth(0.85)

    # Legend above right bar chart
    leg_ax = fig.add_axes([0.758, 0.922, 0.215, 0.052])
    leg_ax.axis("off")
    handles = [
        patches.Patch(facecolor=c["cond_a"], edgecolor="none", label="工况A（游离态）"),
        patches.Patch(facecolor=c["cond_b"], edgecolor="none", label="工况B（固着态）"),
    ]
    leg_ax.legend(handles=handles, loc="center left", frameon=False, fontsize=8.0,
                  handlelength=1.1, handleheight=1.0, labelspacing=0.45)

    # Right bar chart: KAS-seq
    ax2 = fig.add_axes([0.752, 0.852, 0.195, 0.068])
    ya, yb = 0.22, -0.22
    va, vb = 0.93, 0.68
    ax2.barh(ya, va, height=0.40, color=c["cond_a"], edgecolor="#1A1A1A", lw=0.75, zorder=3)
    ax2.barh(yb, vb, height=0.40, color=c["cond_b"], edgecolor="#1A1A1A", lw=0.75, zorder=3)
    ax2.scatter([0.92, 0.95], [ya - 0.05, ya + 0.05], s=9, color="#111111", zorder=5)
    ax2.scatter([0.66, 0.71], [yb - 0.05, yb + 0.05], s=9, color="#111111", zorder=5)
    _draw_bracket(ax2, 0.96, yb, ya, 0.032, "1.4×", fontsize=7.8)

    ax2.set_yticks([0.0])
    ax2.set_yticklabels(["开环谱"], fontsize=8.4)
    ax2.set_xlim(0, 0.98)
    ax2.set_xticks([0, 0.25, 0.5, 0.75])
    ax2.set_xticklabels(["0", "0.25", "0.5", "0.75"], fontsize=7.8)
    ax2.set_ylim(-0.52, 0.52)
    ax2.tick_params(axis="x", length=3.0)
    ax2.tick_params(axis="y", length=0, pad=4)
    ax2.set_xlabel("开环谱 (归一/输入)", fontsize=8.4, labelpad=4)
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.spines["left"].set_linewidth(0.85)
    ax2.spines["bottom"].set_linewidth(0.85)


def _gen_track_signals(n, kind, is_a, rng):
    x = np.linspace(0, 1, n)
    if kind == "reg1":
        # Region 1 (narrow): strong peak near right side (0.65-0.96)
        env_p = np.exp(-((x - 0.88) / 0.06) ** 2) * 0.95 + np.exp(-((x - 0.76) / 0.04) ** 2) * 0.35
        env_n = np.exp(-((x - 0.68) / 0.05) ** 2) * 0.85 + np.exp(-((x - 0.48) / 0.04) ** 2) * 0.25
        scale = 1.0 if is_a else 0.55

        gro_p = np.clip((env_p * 5.2 + rng.exponential(0.24, n)) * scale, 0, 6.6)
        gro_n = np.clip((env_n * 3.8 + rng.exponential(0.16, n)) * scale, 0, 5.5)
        gro_p[x < 0.35] *= 0.22
        gro_n[x < 0.30] *= 0.16

        ribo_p = np.clip((np.exp(-((x - 0.92) / 0.03) ** 2) * 5.5 + np.exp(-((x - 0.85) / 0.025) ** 2) * 3.1 + rng.exponential(0.10, n)) * scale, 0, 6.4)
        ribo_n = np.clip((np.exp(-((x - 0.62) / 0.04) ** 2) * 3.6 + np.exp(-((x - 0.45) / 0.03) ** 2) * 1.8 + rng.exponential(0.06, n)) * scale, 0, 5.0)

        h3k = np.clip((np.exp(-((x - 0.83) / 0.08) ** 2) * 3.5 + rng.uniform(0, 1.5, n) * (x > 0.65)) * (1.0 if is_a else 0.68), 0, 5.2)
        h3k[x < 0.58] *= 0.08

        kas = np.clip((np.exp(-((x - 0.86) / 0.02) ** 2) * 5.2 + np.exp(-((x - 0.72) / 0.015) ** 2) * 3.0 + rng.exponential(0.42, n)) * (1.0 if is_a else 0.68), 0, 11.2)
        kas_in = np.clip(1.05 + rng.normal(0.20, 0.34, n), 0.15, 3.6) * (1.0 if is_a else 0.82)

        wgs = np.clip(4.0 + 0.65 * rng.normal(0, 1, n), 1.2, 6.8) * (1.0 if is_a else 0.88)
        wgs[x < 0.04] = 0.0
    else:
        # Region 2 (wide): huge active block on right (0.72-0.98) + scattered spikes
        env_p = (
            np.exp(-((x - 0.82) / 0.08) ** 2) * 0.9
            + np.exp(-((x - 0.90) / 0.06) ** 2) * 0.8
            + np.exp(-((x - 0.22) / 0.03) ** 2) * 0.35
            + np.exp(-((x - 0.38) / 0.025) ** 2) * 0.25
        )
        env_n = (
            np.exp(-((x - 0.38) / 0.018) ** 2) * 0.92
            + np.exp(-((x - 0.56) / 0.03) ** 2) * 0.22
            + np.exp(-((x - 0.62) / 0.03) ** 2) * 0.28
        )
        scale = 1.0 if is_a else 0.52

        gro_p = np.clip((env_p * 4.5 + rng.exponential(0.38, n) * (x > 0.72) + rng.exponential(0.22, n)) * scale, 0, 6.6)
        gro_p[(x > 0.72) & (x < 0.96)] += rng.uniform(1.1, 2.7, int(np.sum((x > 0.72) & (x < 0.96)))) * scale
        gro_p = np.clip(gro_p, 0, 6.6)
        gro_n = np.clip((env_n * 4.1 + rng.exponential(0.18, n) * (0.3 < x) * (x < 0.68) + rng.exponential(0.09, n)) * scale, 0, 5.5)

        ribo_p = np.clip((np.exp(-((x - 0.72) / 0.008) ** 2) * 5.8
                          + np.exp(-((x - 0.81) / 0.03) ** 2) * 3.0
                          + np.exp(-((x - 0.90) / 0.035) ** 2) * 1.8
                          + rng.exponential(0.08, n)) * (1.0 if is_a else 0.72), 0, 6.3)
        ribo_n = np.clip((np.exp(-((x - 0.38) / 0.012) ** 2) * 5.3
                          + rng.exponential(0.05, n)) * (1.0 if is_a else 0.45), 0, 5.8)

        h3k = np.zeros(n)
        if is_a:
            m = (x > 0.78) & (x < 0.97)
            h3k[m] = np.clip(rng.uniform(0.7, 4.3, np.sum(m)) * np.sin(np.pi * (x[m] - 0.78) / 0.19) ** 0.45, 0, 5.0)
            h3k[(x > 0.72) & (x <= 0.78)] = rng.exponential(0.45, np.sum((x > 0.72) & (x <= 0.78)))
        else:
            m = (x > 0.78) & (x < 0.84)
            h3k[m] = np.clip(rng.uniform(0.8, 3.8, np.sum(m)), 0, 4.2)
            m2 = (x > 0.92) & (x < 0.96)
            h3k[m2] = rng.uniform(0.25, 1.6, np.sum(m2))

        kas = rng.exponential(0.40, n)
        kas += np.exp(-((x - 0.72) / 0.008) ** 2) * (6.8 if is_a else 7.8)
        kas += np.exp(-((x - 0.22) / 0.005) ** 2) * (4.4 if is_a else 2.5)
        kas += np.exp(-((x - 0.80) / 0.04) ** 2) * (3.1 if is_a else 0.95)
        kas = np.clip(kas * (1.0 if is_a else 0.68), 0, 11.4)
        kas_in = np.clip((1.35 if is_a else 1.00) + rng.normal(0.0, 0.40, n), 0.15, 3.8)

        if is_a:
            wgs = np.clip(5.6 + rng.normal(0, 0.72, n), 2.0, 7.8)
            wgs[(x > 0.56) & (x < 0.64)] *= 0.74
            wgs[x > 0.78] *= 0.82
        else:
            wgs = np.clip(3.0 + rng.normal(0, 0.52, n), 0.8, 5.2)
            wgs[(x > 0.45) & (x < 0.68)] = np.clip(4.8 + rng.normal(0, 0.58, np.sum((x > 0.45) & (x < 0.68))), 1.8, 6.4)
            wgs[(x > 0.78) & (x < 0.83)] = 0.8
            wgs[x > 0.83] = np.clip(5.8 + rng.normal(0, 0.58, np.sum(x > 0.83)), 3.0, 7.6)

    return gro_p, gro_n, ribo_p, ribo_n, h3k, kas, kas_in, wgs


def _draw_segment_glyph(ax, y, x0, x1, color, n_blocks=6, label=None, label_side="left", arrow_dir="right"):
    ax.plot([x0, x1], [y, y], color=color, lw=0.95, zorder=2)
    bx = np.linspace(x0, x1, n_blocks)
    bw = (x1 - x0) / (n_blocks * 4.2)
    for k, xi in enumerate(bx):
        hh = 0.19 if (k == 0 or k == n_blocks - 1 or k % 2 == 0) else 0.13
        ax.add_patch(patches.Rectangle((xi - bw * 0.5, y - hh), bw, 2 * hh,
                                       facecolor=color, edgecolor="none", zorder=3))
    # Tiny directional chevrons
    for xm in np.linspace(x0 + (x1 - x0) * 0.18, x1 - (x1 - x0) * 0.18, 3):
        dx = 0.008 if arrow_dir == "right" else -0.008
        ax.plot([xm - dx, xm, xm - dx], [y + 0.07, y, y - 0.07], color=color, lw=0.65, zorder=3)
    if label:
        if label_side == "left":
            ax.text(x0 - 0.018, y, label, fontsize=6.6, fontstyle="italic", ha="right", va="center", color="#111111")
        else:
            ax.text(x1 + 0.018, y, label, fontsize=6.6, fontstyle="italic", ha="left", va="center", color="#111111")


def draw_panel_c(fig, c):
    _panel_tag(fig, 0.010, 0.778, "c")

    # Column specifications: (left, width, region_kind, is_a, title, frame_color)
    cols = [
        (0.120, 0.114, "reg1", True,  "工况A", c["cond_a"]),
        (0.240, 0.114, "reg1", False, "工况B", c["cond_b"]),
        (0.376, 0.294, "reg2", True,  "工况A", c["cond_a"]),
        (0.678, 0.294, "reg2", False, "工况B", c["cond_b"]),
    ]
    y_bot, y_h = 0.374, 0.382

    # Vertical sub-track definitions inside [0, 1] of column height
    tracks = [
        ("gro",    0.818, 0.172, 0.38),  # (name, bottom, height, zero_frac)
        ("ribo",   0.642, 0.168, 0.36),
        ("h3k",    0.502, 0.128, 0.00),
        ("kas",    0.374, 0.118, 0.00),
        ("kas_in", 0.246, 0.118, 0.00),
        ("wgs",    0.118, 0.118, 0.00),
        ("seg",    0.008, 0.104, 0.00),
    ]

    rng_base = np.random.default_rng(2026)

    for ci, (cx, cw, kind, is_a, title, fcol) in enumerate(cols):
        fig.text(cx + cw * 0.5, y_bot + y_h + 0.008, title, fontsize=8.8, ha="center", va="bottom", color="#111111")

        # Frame around column
        frame = patches.Rectangle((cx, y_bot), cw, y_h, fill=False, edgecolor=fcol, lw=1.45, zorder=20)
        fig.patches.append(frame)

        n_pts = 180 if kind == "reg1" else 420
        x = np.linspace(0, 1, n_pts)
        dx = x[1] - x[0]
        gro_p, gro_n, ribo_p, ribo_n, h3k, kas, kas_in, wgs = _gen_track_signals(n_pts, kind, is_a, rng_base)

        for t_idx, (tname, tb, th, zf) in enumerate(tracks):
            ax = fig.add_axes([cx + 0.001, y_bot + tb * y_h, cw - 0.002, th * y_h])
            ax.set_xlim(0, 1)
            for sp in ("top", "right", "bottom"):
                ax.spines[sp].set_visible(False)
            ax.spines["left"].set_visible(ci == 0 and tname != "seg")
            if ci == 0 and tname != "seg":
                ax.spines["left"].set_color("#222222")
                ax.spines["left"].set_linewidth(0.65)
            ax.set_xticks([])

            if tname == "gro":
                ax.set_ylim(-4.6, 7.2)
                ax.bar(x, gro_p, width=dx * 1.15, color=c["gro"], edgecolor="none", linewidth=0)
                ax.bar(x, -gro_n, width=dx * 1.15, color=c["gro_neg"], edgecolor="none", linewidth=0)
                ax.axhline(0, color="#111111", lw=0.75)
                if ci == 0:
                    ax.set_yticks([0])
                    ax.set_yticklabels(["0"], fontsize=7.2)
                    ax.text(-0.18, 0.82, r"$\ln(x+1)$", transform=ax.transAxes,
                            fontsize=7.1, ha="right", va="center", color="#111111")
                    ax.text(-0.34, 0.38, "瞬态谱", transform=ax.transAxes,
                            fontsize=8.2, ha="right", va="center", color="#111111")
                    ax.tick_params(axis="y", length=2.5, width=0.65, pad=2)
                else:
                    ax.set_yticks([])

            elif tname == "ribo":
                ax.set_ylim(-4.4, 7.2)
                ax.bar(x, ribo_p, width=dx * 1.15, color=c["ribo"], edgecolor="none", linewidth=0)
                ax.bar(x, -ribo_n, width=dx * 1.15, color=c["ribo_neg"], edgecolor="none", linewidth=0)
                ax.axhline(0, color="#111111", lw=0.75)
                if ci == 0:
                    ax.set_yticks([0, 5])
                    ax.set_yticklabels(["0", "5"], fontsize=7.2)
                    ax.text(-0.18, 0.81, r"$\ln(x+1)$", transform=ax.transAxes,
                            fontsize=7.1, ha="right", va="center", color="#111111")
                    ax.text(-0.34, 0.36, "累积谱", transform=ax.transAxes,
                            fontsize=8.2, ha="right", va="center", color="#111111")
                    ax.tick_params(axis="y", length=2.5, width=0.65, pad=2)
                else:
                    ax.set_yticks([])

            elif tname == "h3k":
                ax.set_ylim(0, 5.5)
                ax.bar(x, h3k, width=dx * 1.15, color=c["h3k"], edgecolor="none", linewidth=0)
                ax.axhline(0, color="#111111", lw=0.75)
                if ci == 0:
                    ax.set_yticks([0, 3, 5])
                    ax.set_yticklabels(["0", "3", "5"], fontsize=7.2)
                    ax.text(-0.34, 0.48, "调制谱", transform=ax.transAxes,
                            fontsize=8.2, ha="right", va="center", color="#111111")
                    ax.tick_params(axis="y", length=2.5, width=0.65, pad=2)
                else:
                    ax.set_yticks([])

            elif tname == "kas":
                ax.set_ylim(0, 12.2)
                ax.bar(x, kas, width=dx * 1.15, color=c["kas"], edgecolor="none", linewidth=0)
                ax.axhline(0, color="#111111", lw=0.75)
                if ci == 0:
                    ax.set_yticks([0, 10])
                    ax.set_yticklabels(["0", "10"], fontsize=7.2)
                    ax.text(-0.34, 0.48, "开环谱", transform=ax.transAxes,
                            fontsize=8.2, ha="right", va="center", color="#111111")
                    ax.tick_params(axis="y", length=2.5, width=0.65, pad=2)
                else:
                    ax.set_yticks([])

            elif tname == "kas_in":
                ax.set_ylim(0, 6.2)
                ax.bar(x, kas_in, width=dx * 1.15, color=c["kas"], edgecolor="none", linewidth=0)
                ax.axhline(0, color="#111111", lw=0.75)
                if ci == 0:
                    ax.set_yticks([0, 5])
                    ax.set_yticklabels(["0", "5"], fontsize=7.2)
                    ax.text(-0.34, 0.48, "输入\n基线", transform=ax.transAxes,
                            fontsize=7.8, ha="right", va="center", color="#111111", linespacing=1.15)
                    ax.tick_params(axis="y", length=2.5, width=0.65, pad=2)
                else:
                    ax.set_yticks([])

            elif tname == "wgs":
                ax.set_ylim(0, 12.2)
                ax.bar(x, wgs, width=dx * 1.15, color=c["wgs"], edgecolor="none", linewidth=0)
                ax.axhline(0, color="#111111", lw=0.75)
                if ci == 0:
                    ax.set_yticks([0, 10])
                    ax.set_yticklabels(["0", "10"], fontsize=7.2)
                    ax.text(-0.34, 0.48, "总通量", transform=ax.transAxes,
                            fontsize=8.2, ha="right", va="center", color="#111111")
                    ax.tick_params(axis="y", length=2.5, width=0.65, pad=2)
                else:
                    ax.set_yticks([])

            elif tname == "seg":
                ax.set_ylim(0, 1.0)
                ax.set_yticks([])
                ax.axis("off")
                if kind == "reg1":
                    _draw_segment_glyph(ax, 0.60, 0.42, 0.78, c["seg_p"], n_blocks=7, label="段M1", label_side="left", arrow_dir="right")
                    ax.add_patch(patches.Rectangle((0.44, 0.25), 0.032, 0.16, facecolor=c["seg_g"], edgecolor="none"))
                    ax.plot([0.43, 0.49], [0.33, 0.33], color=c["seg_g"], lw=0.9)
                else:
                    _draw_segment_glyph(ax, 0.66, 0.61, 0.73, c["seg_p"], n_blocks=3, label="段M2", label_side="left", arrow_dir="right")
                    _draw_segment_glyph(ax, 0.34, 0.02, 0.63, c["seg_g"], n_blocks=14, label=None, arrow_dir="right")
                    _draw_segment_glyph(ax, 0.22, 0.72, 0.99, c["seg_g"], n_blocks=10, label="段M3", label_side="left", arrow_dir="right")

    # Region labels & scale bars
    fig.text(0.228, 0.354, "区段1: 250–390 k", fontsize=7.9, ha="center", va="center", color="#111111")
    sb1_x0, sb1_x1, sb1_y = 0.305, 0.354, 0.363
    fig.lines.append(matplotlib.lines.Line2D([sb1_x0, sb1_x1], [sb1_y, sb1_y], color="#111111", lw=1.0, transform=fig.transFigure))
    fig.lines.append(matplotlib.lines.Line2D([sb1_x0, sb1_x0], [sb1_y - 0.004, sb1_y + 0.004], color="#111111", lw=1.0, transform=fig.transFigure))
    fig.lines.append(matplotlib.lines.Line2D([sb1_x1, sb1_x1], [sb1_y - 0.004, sb1_y + 0.004], color="#111111", lw=1.0, transform=fig.transFigure))
    fig.text(0.5 * (sb1_x0 + sb1_x1), 0.352, "50 单位", fontsize=7.3, ha="center", va="center", color="#111111")

    fig.text(0.665, 0.354, "区段2: 127.02–128.02 M", fontsize=7.9, ha="center", va="center", color="#111111")
    sb2_x0, sb2_x1, sb2_y = 0.912, 0.972, 0.363
    fig.lines.append(matplotlib.lines.Line2D([sb2_x0, sb2_x1], [sb2_y, sb2_y], color="#111111", lw=1.0, transform=fig.transFigure))
    fig.lines.append(matplotlib.lines.Line2D([sb2_x0, sb2_x0], [sb2_y - 0.004, sb2_y + 0.004], color="#111111", lw=1.0, transform=fig.transFigure))
    fig.lines.append(matplotlib.lines.Line2D([sb2_x1, sb2_x1], [sb2_y - 0.004, sb2_y + 0.004], color="#111111", lw=1.0, transform=fig.transFigure))
    fig.text(0.5 * (sb2_x0 + sb2_x1), 0.352, "200 单位", fontsize=7.3, ha="center", va="center", color="#111111")


def draw_panel_d(fig, c, cmap):
    _panel_tag(fig, 0.010, 0.334, "d")

    fig.text(0.016, 0.166, "游离区间内瞬态识别子区", fontsize=8.0, rotation=90,
             ha="center", va="center", color="#111111")

    rng = np.random.default_rng(77)
    n_rows, n_cols = 88, 28

    # Synthetic sorted heatmap patterns mimicking Nature RdYlBu aesthetic
    row_prof = np.linspace(1.0, 0.0, n_rows) ** 3.0
    center_w = np.exp(-((np.linspace(-1, 1, n_cols) - 0.05) / 0.32) ** 2)

    gro_a = np.clip(0.35 + row_prof[:, None] * (2.6 + 9.2 * center_w[None, :]) + rng.normal(0, 0.90, (n_rows, n_cols)), 0, 13.5)
    gro_a[:10, :] = np.clip(gro_a[:10, :] + rng.uniform(2.5, 6.0, (10, n_cols)), 0, 13.5)
    gro_b = np.clip(0.25 + row_prof[:, None] * (2.0 + 6.2 * center_w[None, :]) + rng.normal(0, 0.75, (n_rows, n_cols)), 0, 13.5)
    gro_b[:9, :] = np.clip(gro_b[:9, :] + rng.uniform(1.5, 4.4, (9, n_cols)), 0, 13.5)

    ribo_a = np.clip(0.1 + rng.exponential(0.16, (n_rows, n_cols)), 0, 3.8)
    for rr in [2, 3, 5, 9, 10, 11, 18, 22, 31, 44, 58, 72]:
        ribo_a[rr, :] = np.clip(rng.uniform(2.2, 3.8, n_cols) * (0.6 + 0.4 * center_w), 0, 3.8)
    ribo_b = np.clip(0.08 + rng.exponential(0.12, (n_rows, n_cols)), 0, 3.8)
    for rr in [1, 2, 4, 8, 12, 19, 28]:
        ribo_b[rr, :] = np.clip(rng.uniform(1.6, 3.4, n_cols) * (0.5 + 0.5 * center_w), 0, 3.8)

    kas_a = rng.normal(-0.08, 0.32, (n_rows, n_cols))
    kas_a += np.sin(np.linspace(0, 18, n_cols))[None, :] * 0.14
    kas_a[:8, :] += 0.65
    kas_a = np.clip(kas_a, -1.05, 0.92)
    kas_b = rng.normal(-0.10, 0.30, (n_rows, n_cols))
    kas_b += np.cos(np.linspace(0, 16, n_cols))[None, :] * 0.12
    kas_b[:6, :] += 0.58
    kas_b = np.clip(kas_b, -1.05, 0.92)

    groups = [
        ("瞬态谱", c["gro"], 0.036, gro_a, gro_b, (0, 13.5), [0, 2, 4, 6, 8, 10, 12],
         ["0", "2", "4", "6", "8", "10", "12"], True, False),
        ("累积谱", c["ribo"], 0.188, ribo_a, ribo_b, (0, 3.8), [0, 1, 2, 3],
         ["0", "1", "2", "3"], False, False),
        (r"$\log_2$(开环/输入)", c["kas"], 0.336, kas_a, kas_b, (-1.05, 0.92), [-1.0, -0.5, 0.0, 0.5],
         ["-1.0", "-0.5", "0", "0.5"], False, True),
    ]

    yb, yh = 0.032, 0.264
    hw = 0.054
    gap = 0.004

    for title, top_col, x0, mat_a, mat_b, (vmin, vmax), cticks, clabels, is_first, is_last in groups:
        # Group title & horizontal accent bar
        mid = x0 + hw + gap * 0.5
        fig.text(mid, yb + yh + 0.025, title, fontsize=8.4, ha="center", va="bottom", color="#111111")
        fig.lines.append(matplotlib.lines.Line2D([x0, x0 + 2 * hw + gap], [yb + yh + 0.020, yb + yh + 0.020],
                                                 color=top_col, lw=1.6, transform=fig.transFigure))

        fig.text(x0 + hw * 0.5, yb + yh + 0.006, "A型", fontsize=7.6, ha="center", va="bottom", color="#111111")
        fig.text(x0 + hw + gap + hw * 0.5, yb + yh + 0.006, "B型", fontsize=7.6, ha="center", va="bottom", color="#111111")

        # Sub-axes A and B
        for k, (xa, mat, hcol) in enumerate([(x0, mat_a, c["cond_a"]), (x0 + hw + gap, mat_b, c["cond_b"])]):
            fig.lines.append(matplotlib.lines.Line2D([xa, xa + hw], [yb + yh + 0.003, yb + yh + 0.003],
                                                     color=hcol, lw=1.35, transform=fig.transFigure))
            ax = fig.add_axes([xa, yb, hw, yh])
            ax.imshow(mat, aspect="auto", cmap=cmap, vmin=vmin, vmax=vmax, interpolation="nearest")
            ax.set_yticks([])
            if is_first and k == 0:
                ax.set_xticks([0, n_cols * 0.5])
                ax.set_xticklabels(["-1.0", "锚点"], fontsize=6.9)
            elif is_last and k == 1:
                ax.set_xticks([n_cols * 0.25, n_cols - 1])
                ax.set_xticklabels(["锚点", "4.0"], fontsize=6.9)
            else:
                ax.set_xticks([n_cols * 0.5])
                ax.set_xticklabels(["锚点"], fontsize=6.9)
            ax.tick_params(axis="x", length=2.2, pad=2, labelsize=6.9)
            for sp in ax.spines.values():
                sp.set_linewidth(0.65)
                sp.set_color("#222222")

        # Vertical colorbar
        cax = fig.add_axes([x0 + 2 * hw + gap + 0.004, yb, 0.0075, yh])
        sm = ScalarMappable(norm=Normalize(vmin=vmin, vmax=vmax), cmap=cmap)
        cb = fig.colorbar(sm, cax=cax)
        cb.set_ticks(cticks)
        cb.set_ticklabels(clabels)
        cb.ax.tick_params(labelsize=6.6, length=2.0, pad=1.8, width=0.6)
        cb.outline.set_linewidth(0.6)


def draw_panel_e(fig, c):
    _panel_tag(fig, 0.494, 0.334, "e")

    x = np.linspace(-500, 1000, 160)
    rng = np.random.default_rng(108)

    # Smooth profile A
    gro_a = (
        2.5
        + 11.4 * np.exp(-((x - 135) / 115) ** 2)
        + 3.6 * np.exp(-((x - 405) / 90) ** 2)
        + 1.9 * np.exp(-((x + 360) / 140) ** 2)
        + rng.normal(0, 0.26, len(x))
    )
    gro_a = np.convolve(gro_a, np.ones(3) / 3, mode="same")
    h3k_a = (
        -0.25
        - 0.28 * np.exp(-((x + 40) / 320) ** 2)
        + 0.06 * (x / 1000.0)
        + rng.normal(0, 0.008, len(x))
    )
    h3k_a = np.convolve(h3k_a, np.ones(3) / 3, mode="same")

    # Smooth profile B
    gro_b = (
        2.1
        + 6.2 * np.exp(-((x - 165) / 150) ** 2)
        + 1.8 * np.exp(-((x - 460) / 110) ** 2)
        + rng.normal(0, 0.22, len(x))
    )
    gro_b = np.convolve(gro_b, np.ones(3) / 3, mode="same")
    h3k_b = (
        -0.26
        - 0.24 * np.exp(-((x + 15) / 300) ** 2)
        + 0.05 * (x / 1000.0)
        + rng.normal(0, 0.007, len(x))
    )
    h3k_b = np.convolve(h3k_b, np.ones(3) / 3, mode="same")

    configs = [
        ([0.532, 0.208, 0.155, 0.102], "工况A", gro_a, h3k_a),
        ([0.784, 0.208, 0.155, 0.102], "工况B", gro_b, h3k_b),
    ]

    for rect, title, yg, yh in configs:
        ax = fig.add_axes(rect)
        ax_r = ax.twinx()

        ax.plot(x, yg, color=c["gro"], lw=1.9, zorder=3)
        ax_r.plot(x, yh, color=c["h3k"], lw=1.9, zorder=2)

        ax.set_title(title, fontsize=8.8, pad=4, color="#111111")
        ax.set_xlim(-500, 1000)
        ax.set_xticks([0, 1000])
        ax.set_xticklabels(["0", "1,000"], fontsize=7.6)
        ax.set_xlabel("相对位置 (单位)", fontsize=7.9, labelpad=2)

        ax.set_ylim(1.0, 15.2)
        ax.set_yticks([2, 4, 6, 8, 10, 12, 14])
        ax.tick_params(axis="y", labelsize=7.2, length=2.5, pad=2)
        ax.set_ylabel("瞬态谱", fontsize=7.9, labelpad=2, color="#111111")
        # Colored short legend marker beside y-labels
        ax.text(-0.205, 0.20, "—", transform=ax.transAxes, color=c["gro"],
                fontsize=8.5, fontweight="bold", rotation=90, ha="center", va="center")

        ax_r.set_ylim(-0.56, -0.19)
        ax_r.set_yticks([-0.55, -0.50, -0.45, -0.40, -0.35, -0.30, -0.25, -0.20])
        ax_r.set_yticklabels(["-0.55", "-0.50", "-0.45", "-0.40", "-0.35", "-0.30", "-0.25", "-0.20"], fontsize=6.6)
        ax_r.tick_params(axis="y", length=2.2, pad=1.8)
        ax_r.set_ylabel(r"$\log_2$(调制/输入)", fontsize=7.4, labelpad=2, color="#111111")
        ax_r.text(1.33, 0.14, "—", transform=ax.transAxes, color=c["h3k"],
                  fontsize=8.5, fontweight="bold", rotation=90, ha="center", va="center")

        ax.spines["top"].set_visible(False)
        ax_r.spines["top"].set_visible(False)
        ax.spines["left"].set_linewidth(0.8)
        ax.spines["bottom"].set_linewidth(0.8)
        ax_r.spines["right"].set_linewidth(0.8)


def draw_panel_f(fig, c):
    _panel_tag(fig, 0.494, 0.174, "f")

    ax = fig.add_axes([0.560, 0.032, 0.412, 0.118])

    # Group A: 28 ascending stacked bars; Group B: 12 ascending stacked bars
    rng = np.random.default_rng(55)
    na, nb = 30, 12

    tot_a = np.concatenate([
        np.linspace(300, 3200, 18),
        np.array([3400, 3700, 3900, 4600, 5800, 7200, 8800, 11800, 18800, 21800, 26500, 32200]),
    ])
    tot_b = np.array([600, 1400, 2200, 2600, 3200, 3900, 5400, 6200, 9200, 11600, 16800, 30800], dtype=float)

    def split_stack(totals, idx_kind):
        n = len(totals)
        c1 = np.zeros(n)  # deep blue
        c2 = np.zeros(n)  # light blue
        c3 = np.zeros(n)  # red
        c4 = np.zeros(n)  # grey
        for i, t in enumerate(totals):
            r = rng.random(4)
            if idx_kind == "A":
                if i == n - 1:
                    c1[i], c2[i], c3[i], c4[i] = t * 0.90, t * 0.04, t * 0.02, t * 0.04
                elif i == n - 2:
                    c1[i], c2[i], c3[i], c4[i] = t * 0.08, t * 0.05, t * 0.80, t * 0.07
                elif i == n - 3:
                    c1[i], c2[i], c3[i], c4[i] = t * 0.12, t * 0.10, t * 0.72, t * 0.06
                elif i % 4 == 0:
                    c1[i], c2[i], c3[i], c4[i] = t * 0.10, t * 0.12, t * 0.08, t * 0.70
                elif i % 3 == 0:
                    c1[i], c2[i], c3[i], c4[i] = t * 0.05, t * 0.65, t * 0.05, t * 0.25
                else:
                    w = r * np.array([0.15, 0.35, 0.25, 0.45])
                    w /= w.sum()
                    c1[i], c2[i], c3[i], c4[i] = t * w
            else:
                if i == n - 1:
                    c1[i], c2[i], c3[i], c4[i] = t * 0.85, t * 0.06, t * 0.03, t * 0.06
                elif i % 3 == 0:
                    c1[i], c2[i], c3[i], c4[i] = t * 0.45, t * 0.30, t * 0.08, t * 0.17
                else:
                    w = r * np.array([0.20, 0.45, 0.25, 0.30])
                    w /= w.sum()
                    c1[i], c2[i], c3[i], c4[i] = t * w
        return c4, c3, c2, c1

    xa = np.arange(na)
    xb = np.arange(na + 1.4, na + 1.4 + nb)

    for xs, totals, kind in [(xa, tot_a, "A"), (xb, tot_b, "B")]:
        c4, c3, c2, c1 = split_stack(totals, kind)
        ax.bar(xs, c4, width=0.88, color=c["f_c4"], edgecolor="none")
        ax.bar(xs, c3, bottom=c4, width=0.88, color=c["f_c3"], edgecolor="none")
        ax.bar(xs, c2, bottom=c4 + c3, width=0.88, color=c["f_c2"], edgecolor="none")
        ax.bar(xs, c1, bottom=c4 + c3 + c2, width=0.88, color=c["f_c1"], edgecolor="none")

    ax.set_xlim(-0.8, xb[-1] + 0.8)
    ax.set_ylim(0, 34500)
    ax.set_yticks([0, 10000, 20000, 30000])
    ax.set_yticklabels(["0", "10,000", "20,000", "30,000"], fontsize=7.6)
    ax.set_xticks([])
    ax.set_ylabel("区段长度 (单位)", fontsize=8.0, labelpad=3)
    ax.set_xlabel("开环峰值区段（游离区间内）", fontsize=8.0, labelpad=4)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.8)
    ax.spines["bottom"].set_linewidth(0.8)

    # Top colored group headers
    ax.plot([xa[0] - 0.3, xa[-1] + 0.3], [35200, 35200], color=c["cond_a"], lw=1.6, clip_on=False)
    ax.text(np.mean(xa), 36200, "工况A", fontsize=8.2, ha="center", va="bottom", color="#111111", clip_on=False)
    ax.plot([xb[0] - 0.3, xb[-1] + 0.3], [35200, 35200], color=c["cond_b"], lw=1.6, clip_on=False)
    ax.text(np.mean(xb), 36200, "工况B", fontsize=8.2, ha="center", va="bottom", color="#111111", clip_on=False)

    # Legend in upper-left blank area
    leg_handles = [
        patches.Patch(facecolor=c["f_c1"], edgecolor="none", label="长程非编码信号"),
        patches.Patch(facecolor=c["f_c2"], edgecolor="none", label="核心编码信号"),
        patches.Patch(facecolor=c["f_c3"], edgecolor="none", label="未标注响应区"),
        patches.Patch(facecolor=c["f_c4"], edgecolor="none", label="静默未激活区"),
    ]
    ax.legend(handles=leg_handles, loc="upper left", bbox_to_anchor=(0.01, 0.99),
              frameon=False, fontsize=7.4, handlelength=0.95, handleheight=0.95, labelspacing=0.28)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    c = _resolve_colors()
    cmap = _resolve_cmap()

    fig = plt.figure(figsize=(10.0, 12.65), facecolor="#FFFFFF")

    # Invisible border anchor to lock exact aspect ratio under bbox_inches="tight"
    fig.patches.append(patches.Rectangle(
        (0.002, 0.002), 0.996, 0.996,
        transform=fig.transFigure, fill=False, edgecolor="#FFFFFF", lw=0.2, zorder=0
    ))

    draw_panel_a(fig, c)
    draw_panel_b(fig, c)
    draw_panel_c(fig, c)
    draw_panel_d(fig, c, cmap)
    draw_panel_e(fig, c)
    draw_panel_f(fig, c)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.04, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
