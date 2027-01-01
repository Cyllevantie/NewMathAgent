"""
1:1 Chinese-localized & domain-desensitized replication of d08943
(基因组分布轨道箱线与曲线面板 | 高密复合数据面板 | Science)
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import (
    Circle,
    Ellipse,
    FancyArrowPatch,
    FancyBboxPatch,
    Polygon,
    Rectangle,
)
from matplotlib.ticker import FormatStrFormatter, MultipleLocator
import numpy as np

# Standard portable path setup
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
plt.rcParams["font.size"] = 8.0


def _build_colors() -> dict:
    """Return exact reference palette by default, or theme palette when overridden."""
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    has_cmap = bool(cmap_name)

    if not has_pal and not has_cmap:
        return {
            # Panel A schematic
            "a_vessel": "#6A818E",
            "a_vessel_fill": "#DDE6EB",
            "a_fluid": "#F3B6C6",
            "a_fluid_dark": "#E896AC",
            "a_particle_bg": "#F7D9D2",
            "a_particle_edge": "#CF9E96",
            "a_unit": "#3A3F7A",
            "a_unit_light": "#6B72B0",
            "a_layer": "#8EC0CF",
            "a_layer_edge": "#4A7888",
            "a_membrane": "#B8C1C6",
            # Panel B
            "b_bar": "#6A7179",
            # Panel C
            "c_neg": "#394753",
            "c_green": "#00A854",
            "c_blue": "#1F78C8",
            "c_orange": "#E0822E",
            # Panel D
            "d_bars": ["#7C1D2A", "#E3A12B", "#394753"],
            # Panel E
            "e_bar1": "#F0B9BD",
            "e_bar2": "#B83B40",
            # Panel F
            "f_cols": ["#E05A47", "#485E9C", "#F6B84E"],
            # Panel G (6 samples)
            "g_cols": ["#8BC48A", "#5BA85B", "#E6BE6C", "#B8A9D4", "#3E5FC4", "#D15386"],
            # Panel H (CNV)
            "h_del": "#286B26",
            "h_neu": "#2040DC",
            "h_gain": "#6E1D15",
            "h_amp": "#CC3B2B",
            # Panel I (Violin)
            "i_vio": "#8EB6E6",
            "i_rand": "#7386EC",
            "i_obs": "#D63322",
            # Panel J (12 curves: 6 low + 6 high)
            "j_low": ["#A8D19A", "#86BC76", "#649E5A", "#487F42", "#2D5F30", "#C04878"],
            "j_high": ["#B2CBE3", "#8EB1D6", "#6A94C4", "#4676AE", "#2C558B", "#8F3242"],
            # General
            "ink": "#1E242B",
            "muted": "#6A7179",
            "grid": "#E6E8EA",
        }

    # Theme recolor mode
    if has_cmap:
        cm = plt.get_cmap(cmap_name)
        pal = [matplotlib.colors.to_hex(cm(v)) for v in np.linspace(0.08, 0.92, 12)]
    else:
        raw = list(get_palette("auto"))
        if len(raw) < 12:
            raw = (raw * ((12 // len(raw)) + 1))[:12]
        pal = [matplotlib.colors.to_hex(c) for c in raw[:12]]

    return {
        "a_vessel": pal[0],
        "a_vessel_fill": pal[1],
        "a_fluid": pal[2],
        "a_fluid_dark": pal[3],
        "a_particle_bg": pal[4],
        "a_particle_edge": pal[5],
        "a_unit": pal[0],
        "a_unit_light": pal[1],
        "a_layer": pal[3],
        "a_layer_edge": pal[0],
        "a_membrane": pal[6],
        "b_bar": pal[0],
        "c_neg": pal[6],
        "c_green": pal[1],
        "c_blue": pal[0],
        "c_orange": pal[2],
        "d_bars": [pal[2], pal[3], pal[0]],
        "e_bar1": pal[2],
        "e_bar2": pal[4],
        "f_cols": [pal[2], pal[0], pal[3]],
        "g_cols": [pal[0], pal[1], pal[2], pal[3], pal[4], pal[5]],
        "h_del": pal[1],
        "h_neu": pal[0],
        "h_gain": pal[3],
        "h_amp": pal[2],
        "i_vio": pal[0],
        "i_rand": pal[1],
        "i_obs": pal[2],
        "j_low": [pal[0], pal[1], pal[2], pal[3], pal[4], pal[5]],
        "j_high": [pal[6], pal[7], pal[8], pal[9], pal[10], pal[11]],
        "ink": "#1E242B",
        "muted": "#6A7179",
        "grid": "#E6E8EA",
    }


def _style_clean_ax(ax, left=True, bottom=True, tick_pad=2.5, tick_len=2.8):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(left)
    ax.spines["bottom"].set_visible(bottom)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#2B3036")
        ax.spines[sp].set_linewidth(0.75)
    ax.tick_params(
        axis="both",
        which="major",
        labelsize=6.6,
        length=tick_len,
        width=0.7,
        pad=tick_pad,
        colors="#1E242B",
    )


def _add_bracket(ax, x1, x2, y, h, label, fs=9.5, lw=0.75, text_pad=0.0):
    ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y], color="#222222", lw=lw, clip_on=False)
    if label == "n.s.":
        ax.text(
            0.5 * (x1 + x2),
            y + h + text_pad,
            label,
            ha="center",
            va="bottom",
            fontsize=6.8,
            color="#1E242B",
            clip_on=False,
        )
    else:
        ax.text(
            0.5 * (x1 + x2),
            y + h + text_pad,
            label,
            ha="center",
            va="bottom",
            fontsize=fs,
            fontweight="bold",
            color="#1E242B",
            clip_on=False,
        )


def _panel_tag(fig, x, y, text):
    fig.text(
        x, y, text,
        fontsize=10.5,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
    )


def draw_panel_a(fig, C, rng):
    ax = fig.add_axes([0.025, 0.840, 0.275, 0.135])
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 6.4)
    ax.axis("off")

    # Outer well cup
    outer_pts = [(1.1, 5.4), (1.45, 0.9), (5.35, 0.9), (5.7, 5.4)]
    ax.add_patch(Polygon(outer_pts, closed=True, facecolor="#F5F7F9", edgecolor=C["a_vessel"], lw=1.6, zorder=1))
    # Outer top flange
    ax.add_patch(FancyBboxPatch((0.85, 5.32), 5.1, 0.22, boxstyle="round,pad=0.02,rounding_size=0.06",
                                facecolor=C["a_vessel_fill"], edgecolor=C["a_vessel"], lw=1.1, zorder=4))

    # Pink fluid inside well
    fluid_pts = [(1.25, 3.85), (1.50, 0.98), (5.30, 0.98), (5.55, 3.85)]
    ax.add_patch(Polygon(fluid_pts, closed=True, facecolor=C["a_fluid"], edgecolor="none", alpha=0.82, zorder=2))
    # Fluid meniscus
    ax.add_patch(Ellipse((3.4, 3.85), 4.30, 0.22, facecolor=C["a_fluid_dark"], edgecolor="none", alpha=0.55, zorder=2))

    # Bottom carrier particles (below membrane)
    for _ in range(72):
        px = rng.uniform(1.65, 5.15)
        py = rng.uniform(1.12, 2.02)
        ang = rng.uniform(0, 180)
        ax.add_patch(Ellipse((px, py), rng.uniform(0.24, 0.34), rng.uniform(0.14, 0.22),
                             angle=ang, facecolor=C["a_particle_bg"], edgecolor=C["a_particle_edge"], lw=0.45, zorder=3))

    # Inner insert hanging in well
    ins_pts = [(1.75, 5.48), (1.92, 2.15), (4.88, 2.15), (5.05, 5.48)]
    ax.add_patch(Polygon(ins_pts, closed=True, facecolor="#FFFFFF", edgecolor=C["a_vessel"], lw=1.25, alpha=0.55, zorder=4))
    ax.add_patch(Polygon([(1.81, 3.82), (1.94, 2.20), (4.86, 2.20), (4.99, 3.82)],
                         closed=True, facecolor=C["a_fluid"], edgecolor="none", alpha=0.55, zorder=4))
    # Insert rim flanges
    ax.add_patch(Rectangle((1.55, 5.44), 0.32, 0.20, facecolor=C["a_vessel_fill"], edgecolor=C["a_vessel"], lw=1.0, zorder=5))
    ax.add_patch(Rectangle((4.93, 5.44), 0.32, 0.20, facecolor=C["a_vessel_fill"], edgecolor=C["a_vessel"], lw=1.0, zorder=5))
    # Insert sidewalls thick
    ax.plot([1.75, 1.92], [5.48, 2.15], color=C["a_vessel"], lw=1.5, zorder=5)
    ax.plot([5.05, 4.88], [5.48, 2.15], color=C["a_vessel"], lw=1.5, zorder=5)

    # Porous membrane line at bottom of insert
    ax.plot([1.92, 4.88], [2.15, 2.15], color=C["a_vessel"], lw=1.8, zorder=5)
    for xm in np.linspace(2.05, 4.75, 15):
        ax.plot([xm, xm], [2.04, 2.24], color="#FFFFFF", lw=1.1, zorder=6)

    # Source unit clusters resting on membrane inside insert
    cluster_x = [2.15, 2.40, 2.62, 2.85, 3.12, 3.38, 3.60, 3.85, 4.10, 4.35, 4.62, 2.28, 2.72, 3.25, 3.98, 4.48]
    for i, cx in enumerate(cluster_x):
        cy = 2.34 if i < 11 else 2.52
        r = rng.uniform(0.11, 0.17)
        ax.add_patch(Circle((cx, cy), r, facecolor=C["a_unit"], edgecolor="#202348", lw=0.4, alpha=0.85, zorder=6))
        ax.add_patch(Circle((cx - 0.03, cy + 0.03), r * 0.35, facecolor=C["a_unit_light"], edgecolor="none", alpha=0.75, zorder=7))

    # Zoom box rectangle on membrane
    zoom_rect = Rectangle((3.10, 1.80), 0.72, 0.62, facecolor="none", edgecolor="#5E6872", lw=0.9, ls="--", zorder=8)
    ax.add_patch(zoom_rect)

    # Callout trapezoid lines to magnified inset
    ax.plot([3.82, 4.25], [2.42, 4.65], color="#7A848E", lw=0.8, zorder=7)
    ax.plot([3.82, 4.25], [1.80, 2.82], color="#7A848E", lw=0.8, zorder=7)

    # Magnified inset panel
    ix, iy, iw, ih = 4.25, 2.82, 3.15, 1.83
    ax.add_patch(Rectangle((ix, iy), iw, ih, facecolor="#F8D6E0", edgecolor="#5E6872", lw=1.0, zorder=8))
    # Layered blocks inside inset
    for bi in range(4):
        bx = ix + 0.10 + bi * 0.74
        pts = [
            (bx, iy + 0.88),
            (bx + 0.12, iy + 1.24 + rng.uniform(-0.04, 0.05)),
            (bx + 0.60, iy + 1.26 + rng.uniform(-0.04, 0.05)),
            (bx + 0.72, iy + 0.88),
        ]
        ax.add_patch(Polygon(pts, closed=True, facecolor=C["a_layer"], edgecolor=C["a_layer_edge"], lw=0.65, zorder=9))
        # Nucleus oval
        ax.add_patch(Ellipse((bx + 0.36, iy + 1.07), 0.32, 0.18, facecolor=C["a_unit"], edgecolor="none", alpha=0.8, zorder=10))
    # Thick porous membrane in inset
    ax.add_patch(Rectangle((ix + 0.02, iy + 0.66), iw - 0.04, 0.22, facecolor=C["a_membrane"], edgecolor="#6A737B", lw=0.6, zorder=9))
    for px in np.linspace(ix + 0.25, ix + iw - 0.25, 7):
        ax.add_patch(Rectangle((px - 0.06, iy + 0.65), 0.12, 0.24, facecolor="#F4D4DD", edgecolor="none", zorder=10))
    # Small carrier particles below inset membrane
    for _ in range(18):
        px = rng.uniform(ix + 0.20, ix + iw - 0.20)
        py = rng.uniform(iy + 0.14, iy + 0.56)
        ax.add_patch(Ellipse((px, py), 0.24, 0.14, angle=rng.uniform(0, 180),
                             facecolor=C["a_particle_bg"], edgecolor=C["a_particle_edge"], lw=0.45, zorder=10))

    # Labels with clean leader lines (zero overlap)
    ax.annotate("内腔套筒", xy=(5.12, 5.48), xytext=(6.25, 5.82),
                fontsize=7.2, color=C["ink"], va="center",
                arrowprops=dict(arrowstyle="-", color="#333333", lw=0.75))

    ax.text(7.60, 4.95, "源端单元群:", fontsize=6.8, fontweight="bold", color=C["ink"], ha="left", va="center")
    ax.text(7.60, 4.35, "U1", fontsize=6.7, color=C["ink"], ha="left", va="center")
    ax.text(7.60, 3.82, "U2", fontsize=6.7, color=C["ink"], ha="left", va="center")
    ax.text(7.60, 3.29, "U3", fontsize=6.7, color=C["ink"], ha="left", va="center")
    ax.text(7.60, 2.76, "U4", fontsize=6.7, color=C["ink"], ha="left", va="center")
    # Small connector bracket to inset
    ax.plot([7.42, 7.53, 7.53, 7.42], [2.76, 2.76, 4.35, 4.35], color="#555555", lw=0.65)

    ax.annotate("1.0 $\\mu$m 孔径", xy=(4.78, 2.09), xytext=(5.75, 1.38),
                fontsize=6.9, color=C["ink"], va="center",
                arrowprops=dict(arrowstyle="-", color="#333333", lw=0.75))

    ax.annotate("基线载体微粒", xy=(3.05, 1.02), xytext=(0.45, 0.25),
                fontsize=7.0, color=C["ink"], va="center",
                arrowprops=dict(arrowstyle="-", color="#333333", lw=0.75))


def draw_panel_b(fig, C):
    specs = [
        ("信号 M1", ["-U1", "+U1"], [0.0, 3.9], [0.0, 3.55], 16, 4,
         [0, 0, 0, 0, 0], [0.3, 1.2, 2.0, 2.6, 5.9, 11.4], "*"),
        ("信号 M2", ["-U2", "+U2"], [0.0, 92.0], [0.0, 82.0], 200, 40,
         [0, 0, 0, 0, 0], [10, 18, 26, 112, 148, 188], None),
        ("信号 M3", ["-U3", "+U3"], [0.0, 1.32], [0.0, 0.72], 4.0, 1.0,
         [0, 0, 0, 0, 0], [0.2, 0.65, 1.05, 1.25, 1.50, 1.72, 1.98, 2.25], "*"),
        ("信号 M4", ["-U4", "+U4"], [0.0, 226.0], [0.0, 168.0], 500, 100,
         [0, 0, 0, 0, 0], [45, 92, 130, 362, 438], None),
    ]
    xs = [0.390, 0.548, 0.706, 0.864]
    w, h, bot = 0.098, 0.118, 0.850

    for idx, (title, xlabels, means, errs, ymax, ystep, d0, d1, sig) in enumerate(specs):
        ax = fig.add_axes([xs[idx], bot, w, h])
        _style_clean_ax(ax)
        ax.bar([0, 1], means, width=0.66, color=C["b_bar"], edgecolor="#3A4046", lw=0.6, zorder=2)
        ax.errorbar(
            [1], [means[1]], yerr=[errs[1]], fmt="none", ecolor="#222222",
            elinewidth=0.75, capsize=3.5, capthick=0.75, zorder=3,
        )
        # Jitter-free aligned dots matching reference
        ax.scatter(np.linspace(-0.22, 0.22, len(d0)), d0, s=7.0, color="#111111", zorder=4, clip_on=False)
        ax.scatter(np.full(len(d1), 1.0), d1, s=7.0, color="#111111", zorder=4)

        ax.set_title(title, fontsize=7.6, fontweight="bold", color=C["ink"], pad=7)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(xlabels, fontsize=6.8)
        ax.set_xlim(-0.55, 1.55)
        ax.set_ylim(0, ymax)
        ax.set_yticks(np.arange(0, ymax + 0.001, ystep))
        ax.set_ylabel("信号计数 / 单元", fontsize=6.9, labelpad=2.0)

        if sig is not None:
            _add_bracket(ax, 0.0, 1.0, ymax * 0.88, ymax * 0.035, sig, fs=9.5, text_pad=ymax * 0.005)


def draw_panel_c(fig, C, rng):
    specs = [
        (0.720, "基线载体微粒", False),
        (0.614, "基线载体微粒 + U2 单元", True),
    ]
    for bot, title, has_pos in specs:
        ax = fig.add_axes([0.058, bot, 0.296, 0.074])
        ax.set_facecolor("#FAFAFA")
        ax.grid(True, color=C["grid"], lw=0.55, zorder=0)
        for sp in ("top", "right"):
            ax.spines[sp].set_color("#BDBDBD")
            ax.spines[sp].set_linewidth(0.6)
        ax.spines["left"].set_color(C["c_blue"])
        ax.spines["left"].set_linewidth(1.1)
        ax.spines["bottom"].set_color(C["c_green"])
        ax.spines["bottom"].set_linewidth(1.1)

        # Negative cluster
        xn = rng.normal(1320, 120, 320)
        yn = rng.normal(1250, 95, 320)
        ax.scatter(xn, yn, s=1.4, color=C["c_neg"], alpha=0.55, linewidths=0, zorder=2)

        # Channel B positive (green)
        xg = rng.normal(4350, 260, 260)
        yg = rng.normal(1320, 90, 260)
        ax.scatter(xg, yg, s=1.4, color=C["c_green"], alpha=0.65, linewidths=0, zorder=3)

        if has_pos:
            # Channel A positive (blue)
            xb = rng.normal(1340, 85, 85)
            yb = rng.normal(5650, 380, 85)
            ax.scatter(xb, yb, s=2.2, color=C["c_blue"], alpha=0.80, linewidths=0, zorder=4)
            # Double-positive diagonal rain (orange)
            t = rng.uniform(0.0, 1.0, 52)
            xo = 2500 + t * 1400 + rng.normal(0, 130, 52)
            yo = 4000 - t * 1750 + rng.normal(0, 220, 52)
            ax.scatter(xo, yo, s=2.1, color=C["c_orange"], alpha=0.78, linewidths=0, zorder=4)

        ax.set_xlim(0, 7200)
        ax.set_ylim(0, 8200)
        ax.set_xticks([0, 1000, 2000, 3000, 4000, 5000, 6000, 7000])
        ax.set_yticks([0, 1000, 2000, 3000, 4000, 5000, 6000, 7000, 8000])
        ax.tick_params(axis="both", labelsize=5.7, length=2.0, pad=1.8, colors="#333333")
        ax.set_title(title, fontsize=7.0, loc="left", pad=2.5, color=C["ink"])

    # Shared axis arrows & labels on outer edges of panel C
    ax_ov = fig.add_axes([0.006, 0.586, 0.358, 0.222])
    ax_ov.set_xlim(0, 1)
    ax_ov.set_ylim(0, 1)
    ax_ov.axis("off")
    # Blue vertical arrow on left (well clear of y-tick labels)
    ax_ov.add_patch(FancyArrowPatch((0.058, 0.12), (0.058, 0.96), arrowstyle="-|>", mutation_scale=9,
                                    color=C["c_blue"], lw=1.2))
    ax_ov.text(0.018, 0.54, "通道 A 目标信号", rotation=90, fontsize=7.3, fontweight="bold",
               color=C["c_blue"], ha="center", va="center")
    # Green horizontal arrow on bottom
    ax_ov.add_patch(FancyArrowPatch((0.145, 0.048), (0.972, 0.048), arrowstyle="-|>", mutation_scale=9,
                                    color=C["c_green"], lw=1.2))
    ax_ov.text(0.558, 0.002, "通道 B 基准信号", fontsize=7.3, fontweight="bold",
               color=C["c_green"], ha="center", va="bottom")


def draw_panel_d(fig, C):
    ax = fig.add_axes([0.432, 0.624, 0.128, 0.168])
    _style_clean_ax(ax)

    means = [3.6, 9.6, 68.5]
    errs = [3.2, 6.2, 12.2]
    ax.bar([0, 1, 2], means, width=0.72, color=C["d_bars"], edgecolor="#2A2E33", lw=0.65, zorder=2)
    ax.errorbar([0, 1, 2], means, yerr=errs, fmt="none", ecolor="#222222",
                elinewidth=0.75, capsize=3.5, capthick=0.75, zorder=3)

    # Individual dots
    ax.scatter([0, 0], [1.2, 6.8], s=7.0, color="#111111", zorder=4)
    ax.scatter([1, 1, 1], [1.5, 9.0, 18.2], s=7.0, color="#111111", zorder=4)
    ax.scatter([2, 2, 2, 2], [54.0, 66.5, 72.5, 82.5], s=7.0, color="#111111", zorder=4)

    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["组 R", "组 M", "组 P"], fontsize=7.0)
    ax.set_xlim(-0.6, 2.6)
    ax.set_ylim(0, 100)
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_ylabel("M2 信号密度 / 单元", fontsize=7.1, labelpad=2.5)

    _add_bracket(ax, 1.0, 2.0, 83.0, 2.5, "*", fs=9.5, text_pad=0.3)
    _add_bracket(ax, 0.0, 2.0, 92.5, 2.5, "*", fs=9.5, text_pad=0.3)


def draw_panel_e(fig, C):
    # E1: S1
    ax1 = fig.add_axes([0.665, 0.624, 0.112, 0.168])
    _style_clean_ax(ax1)
    d1_a = [1.5, 16.0, 17.5, 18.8, 19.5, 20.5, 21.8, 22.4, 24.5, 39.0, 60.5, 65.0, 86.0, 114.5]
    d1_b = [0.0, 0.1, 0.2, 0.4, 0.6, 0.8, 1.2, 1.6, 2.2, 3.0]
    m1 = [50.8, 1.1]
    e1 = [43.0, 1.2]
    ax1.bar([0, 1], m1, width=0.68, color=[C["e_bar1"], C["e_bar2"]], edgecolor="#3A3032", lw=0.6, zorder=2)
    ax1.errorbar([0, 1], m1, yerr=e1, fmt="none", ecolor="#222222", elinewidth=0.75, capsize=3.5, capthick=0.75, zorder=3)
    # Spread dots neatly inside bar width
    ax1.scatter(np.linspace(-0.22, 0.22, len(d1_a)) * np.array([0.8, 1.1, 0.6, 0.9, 1.0, 0.3, 1.2, 0.5, 0.8, 0.4, 0.2, 0.1, 0.05, 0.05]),
                d1_a, s=6.5, color="#111111", zorder=4)
    ax1.scatter(1.0 + np.linspace(-0.22, 0.22, len(d1_b)), d1_b, s=6.5, color="#111111", zorder=4)
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels(["-处理", "+处理"], fontsize=6.7)
    ax1.set_xlim(-0.58, 1.58)
    ax1.set_ylim(0, 150)
    ax1.set_yticks([0, 50, 100, 150])
    ax1.set_title("游离序列 S1", fontsize=7.5, fontweight="bold", pad=6, color=C["ink"])
    ax1.set_ylabel("M4 信号密度 / 单元", fontsize=7.0, labelpad=2.0)
    _add_bracket(ax1, 0.0, 1.0, 132.0, 4.0, "**", fs=9.5, text_pad=0.8)

    # E2: S2
    ax2 = fig.add_axes([0.848, 0.624, 0.112, 0.168])
    _style_clean_ax(ax2)
    d2_a = [0.22, 0.35, 0.72, 1.35, 1.80, 2.25, 2.55, 2.95, 3.85, 5.55, 6.95, 8.20]
    d2_b = [0.18, 0.45, 0.85, 1.05, 1.42, 1.75, 2.02, 2.48, 3.12, 4.05, 4.35, 5.85]
    m2 = [2.85, 2.20]
    e2 = [2.62, 1.65]
    ax2.bar([0, 1], m2, width=0.68, color=[C["e_bar1"], C["e_bar2"]], edgecolor="#3A3032", lw=0.6, zorder=2)
    ax2.errorbar([0, 1], m2, yerr=e2, fmt="none", ecolor="#222222", elinewidth=0.75, capsize=3.5, capthick=0.75, zorder=3)
    ax2.scatter(np.array([-0.15, 0.16, -0.06, 0.10, -0.18, 0.02, 0.18, -0.10, 0.0, 0.02, -0.01, 0.01]),
                d2_a, s=6.5, color="#111111", zorder=4)
    ax2.scatter(1.0 + np.array([-0.18, 0.15, -0.08, 0.08, -0.12, 0.03, 0.17, -0.05, 0.11, -0.02, 0.04, 0.0]),
                d2_b, s=6.5, color="#111111", zorder=4)
    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(["-处理", "+处理"], fontsize=6.7)
    ax2.set_xlim(-0.58, 1.58)
    ax2.set_ylim(0, 10)
    ax2.set_yticks([0, 2, 4, 6, 8, 10])
    ax2.set_title("载体序列 S2", fontsize=7.5, fontweight="bold", pad=6, color=C["ink"])
    ax2.set_ylabel("M4 信号密度 / 单元", fontsize=7.0, labelpad=2.0)
    _add_bracket(ax2, 0.0, 1.0, 9.0, 0.28, "n.s.", text_pad=0.12)


def draw_panel_f(fig, C):
    labels = ["S1", "长 S2", "短 S2"]
    cols = C["f_cols"]

    # F1: Main channel (%)
    d_nuc = [
        [70.12, 70.16, 70.22, 70.28],
        [72.4, 86.2, 87.8, 91.0, 95.8, 98.4, 99.6, 102.0],
        [70.8, 71.9, 73.1, 74.2, 75.1, 75.6],
    ]
    # F2: Secondary channel (%)
    d_mit = [
        [14.92, 14.96, 15.02, 15.06],
        [0.45, 2.5, 6.2, 8.8, 10.2, 11.4, 13.8, 14.3, 14.8],
        [13.8, 14.4, 14.7, 14.9, 15.0, 15.1],
    ]

    for idx, (bot, left, data, ylabel, ylim, yticks) in enumerate([
        (0.452, 0.068, d_nuc, "主通道占比 (%)", (69.0, 104.0), [70, 80, 90, 100]),
        (0.452, 0.258, d_mit, "次通道占比 (%)", (-0.5, 16.0), [0, 5, 10, 15]),
    ]):
        ax = fig.add_axes([left, bot, 0.128, 0.120])
        _style_clean_ax(ax)
        ax.grid(axis="y", color="#EAECEF", lw=0.6, zorder=0)
        bp = ax.boxplot(
            data,
            positions=[0, 1, 2],
            widths=0.58,
            patch_artist=True,
            showfliers=False,
            medianprops=dict(lw=1.1),
            whiskerprops=dict(lw=0.85),
            capprops=dict(lw=0.0),
        )
        for i, patch in enumerate(bp["boxes"]):
            patch.set_facecolor("#FFFFFF")
            patch.set_edgecolor(cols[i])
            patch.set_linewidth(0.95)
            bp["medians"][i].set_color(cols[i])
            bp["whiskers"][2 * i].set_color(cols[i])
            bp["whiskers"][2 * i + 1].set_color(cols[i])
            ax.scatter(np.full(len(data[i]), i), data[i], s=5.0, color=cols[i], zorder=4)

        ax.set_xticks([0, 1, 2])
        ax.set_xticklabels(labels, fontsize=6.7)
        ax.set_xlim(-0.55, 2.55)
        ax.set_ylim(*ylim)
        ax.set_yticks(yticks)
        ax.set_ylabel(ylabel, fontsize=7.0, labelpad=2.0)

        if idx == 1:
            # Custom boxplot-icon legend on right
            lax = fig.add_axes([0.398, 0.478, 0.088, 0.078])
            lax.set_xlim(0, 1)
            lax.set_ylim(0, 3)
            lax.axis("off")
            for k, (lab, col) in enumerate(zip(labels, cols)):
                yy = 2.4 - k * 0.92
                lax.plot([0.12, 0.12], [yy - 0.25, yy + 0.25], color=col, lw=0.9)
                lax.add_patch(Rectangle((0.04, yy - 0.15), 0.16, 0.30, facecolor="#FFFFFF", edgecolor=col, lw=0.9))
                lax.plot([0.04, 0.20], [yy, yy], color=col, lw=1.0)
                lax.text(0.28, yy, lab, fontsize=6.8, color=C["ink"], va="center", ha="left")


def _gen_frag_curves(x, is_spdna, rng):
    """Generate 6 smooth fragment size distribution curves with 10-bp ripple & di-nucleosomal bump."""
    curves = []
    # Reference peak heights & centers
    if not is_spdna:
        amps = [0.0215, 0.0255, 0.0315, 0.0240, 0.0230, 0.0265]
        centers = [165.0, 166.5, 166.0, 167.0, 168.5, 164.0]
        di_amps = [0.00110, 0.00090, 0.00080, 0.00082, 0.00080, 0.00072]
        di_centers = [322.0, 326.0, 315.0, 328.0, 330.0, 305.0]
    else:
        amps = [0.0225, 0.0280, 0.0325, 0.0238, 0.0242, 0.0258]
        centers = [164.0, 166.0, 166.5, 165.5, 167.5, 162.5]
        di_amps = [0.00150, 0.00105, 0.00125, 0.00095, 0.00165, 0.00180]
        di_centers = [322.0, 332.0, 318.0, 334.0, 320.0, 312.0]

    for i in range(6):
        c1 = centers[i]
        # Asymmetric mono-peak (slightly wider left shoulder with 10-bp periodicity)
        left_w = 18.0 + i * 0.8
        right_w = 14.5 + i * 0.5
        sig = np.where(x < c1, left_w, right_w)
        y = amps[i] * np.exp(-0.5 * ((x - c1) / sig) ** 2)
        # Left tail with gentle exponential shoulder
        shoulder = amps[i] * 0.28 * np.exp(-0.5 * ((x - (c1 - 30.0)) / 24.0) ** 2)
        y += shoulder
        # Signature 10-bp sub-nucleosomal periodicity on left flank
        ripple_env = np.exp(-0.5 * ((x - 130.0) / 30.0) ** 2)
        y *= (1.0 + 0.14 * ripple_env * np.sin(2.0 * np.pi * (x - 122.0) / 10.5))
        # Subtle right tail into 200-270
        y += amps[i] * 0.07 * np.exp(-0.5 * ((x - 210.0) / 32.0) ** 2)
        # Di-nucleosomal bump
        y += di_amps[i] * np.exp(-0.5 * ((x - di_centers[i]) / (29.0 + i * 1.4)) ** 2)
        # Tiny smooth baseline
        y += 0.00004
        y = np.maximum(y, 0.0)
        curves.append(y)
    return curves


def draw_panel_g(fig, C, rng):
    x = np.linspace(40, 455, 420)
    cols = C["g_cols"]
    specs = [
        (0.510, "S1", False, ["S1-1", "S1-2", "S1-3", "S1-4", "S1-5", "S1-6"]),
        (0.420, "短 S2", True, ["短S2-1", "短S2-2", "短S2-3", "短S2-4", "短S2-5", "短S2-6"]),
    ]

    for bot, title, is_sp, leg_labels in specs:
        ax = fig.add_axes([0.558, bot, 0.305, 0.072])
        _style_clean_ax(ax, left=True, bottom=True)
        ax.grid(True, color="#ECEDEF", lw=0.5, zorder=0)
        curves = _gen_frag_curves(x, is_sp, rng)
        for i, y in enumerate(curves):
            ax.plot(x, y, color=cols[i], lw=0.95, alpha=0.92, zorder=2 + i * 0.1)

        ax.set_xlim(40, 455)
        ax.set_ylim(-0.0005, 0.034)
        ax.set_xticks([100, 200, 300, 400])
        ax.set_yticks([0.00, 0.01, 0.02, 0.03])
        ax.set_ylabel("分布频率", fontsize=6.9, labelpad=2.0)
        ax.set_title(title, fontsize=7.5, fontweight="bold", loc="left", pad=2.5, color=C["ink"])
        if is_sp:
            ax.set_xlabel("片段尺度 (u)", fontsize=7.0, labelpad=2.0)

        # Inset zoomed di-nucleosomal region
        iax = fig.add_axes([0.713, bot + 0.025, 0.143, 0.044])
        iax.set_facecolor("#FFFFFF")
        iax.grid(True, color="#ECEDEF", lw=0.45, zorder=0)
        for sp in iax.spines.values():
            sp.set_color("#9DA4AB")
            sp.set_linewidth(0.55)
        mask = (x >= 250) & (x <= 450)
        for i, y in enumerate(curves):
            iax.plot(x[mask], y[mask], color=cols[i], lw=0.80, alpha=0.92)
        iax.set_xlim(250, 450)
        iax.set_ylim(0, 0.0022)
        iax.set_xticks([250, 300, 350, 400, 450])
        iax.set_yticks([0.0000, 0.0005, 0.0010, 0.0015, 0.0020])
        iax.yaxis.set_major_formatter(FormatStrFormatter("%.4f"))
        iax.tick_params(axis="both", labelsize=4.8, length=1.8, pad=1.0, colors="#333333")
        if not is_sp:
            iax.set_xticklabels([])
        iax.set_title("双峰区", fontsize=5.8, pad=1.5, color=C["ink"])

        # Right-side sample legend
        lax = fig.add_axes([0.878, bot + 0.003, 0.095, 0.070])
        lax.set_xlim(0, 1)
        lax.set_ylim(0, 7.2)
        lax.axis("off")
        lax.text(0.0, 6.65, "样本", fontsize=6.8, fontweight="bold", color=C["ink"], va="center")
        for i, (ll, col) in enumerate(zip(leg_labels, cols)):
            yy = 5.55 - i * 0.94
            lax.plot([0.02, 0.22], [yy, yy], color=col, lw=1.2)
            lax.text(0.28, yy, ll, fontsize=6.2, color=C["ink"], va="center")


def draw_panel_h(fig, C, rng):
    # Relative segment lengths for 1..22, X (modeled after chromosome lengths)
    seg_lens = np.array([
        249, 242, 198, 190, 182, 171, 159, 145, 138, 134,
        135, 133, 114, 107, 102, 90, 83, 80, 59, 64, 47, 51, 156,
    ], dtype=float)
    seg_names = [str(i) for i in range(1, 23)] + ["X"]
    edges = np.concatenate([[0.0], np.cumsum(seg_lens)])
    centers = 0.5 * (edges[:-1] + edges[1:])
    total = edges[-1]

    # Top legend strip for panel H
    leg_ax = fig.add_axes([0.048, 0.376, 0.49, 0.020])
    leg_ax.set_xlim(0, 1)
    leg_ax.set_ylim(0, 1)
    leg_ax.axis("off")
    leg_items = [
        (C["h_del"], "半幅缺失"),
        (C["h_neu"], "基准中性"),
        (C["h_gain"], "轻度增益"),
        (C["h_amp"], "显著扩增"),
    ]
    lx = 0.0
    for col, txt in leg_items:
        leg_ax.add_patch(Rectangle((lx, 0.22), 0.024, 0.56, facecolor=col, edgecolor="#333333", lw=0.4))
        leg_ax.text(lx + 0.032, 0.50, txt, fontsize=6.8, color=C["ink"], va="center", ha="left")
        lx += 0.21

    for tidx, (bot, title, noise_sd) in enumerate([
        (0.305, "P/008 (样本 6) S1", 0.115),
        (0.220, "P/008 (样本 6) 短 S2", 0.095),
    ]):
        ax = fig.add_axes([0.048, bot, 0.498, 0.054])
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["bottom"].set_visible(False)
        ax.spines["left"].set_color("#333333")
        ax.spines["left"].set_linewidth(0.7)

        # Segment dividers
        for e in edges:
            ax.axvline(e, color="#D6D9DC", lw=0.55, zorder=0)
        ax.axhline(0.0, color="#C8CDD2", lw=0.45, ls=":", zorder=0)

        xs_all, ys_all, cs_all = [], [], []
        for s_i, sl in enumerate(seg_lens):
            n_pts = max(60, int(sl * 1.9))
            sx = np.linspace(edges[s_i] + 2, edges[s_i + 1] - 2, n_pts)
            sy = rng.normal(0.0, noise_sd, n_pts)
            sc = np.full(n_pts, C["h_neu"], dtype=object)

            # Characteristic copy number profile matching reference
            rel = (sx - edges[s_i]) / sl
            if s_i == 1:  # seg 2 gain in left/mid
                m = (rel > 0.02) & (rel < 0.72)
                sy[m] = rng.normal(0.22, noise_sd * 0.85, m.sum())
                sc[m] = C["h_gain"]
                m_sub = (rel > 0.12) & (rel < 0.24)
                sy[m_sub] = rng.normal(0.32, noise_sd * 0.7, m_sub.sum())
                sc[m_sub] = C["h_gain"]
            elif s_i == 5:  # seg 6 strong amp left, del right
                m_amp = rel < 0.36
                sy[m_amp] = rng.normal(0.46 if tidx == 0 else 0.43, noise_sd * 0.75, m_amp.sum())
                sc[m_amp] = C["h_amp"]
                m_del = rel > 0.42
                sy[m_del] = rng.normal(-0.62 if tidx == 0 else -0.40, noise_sd * 0.8, m_del.sum())
                sc[m_del] = C["h_del"]
            elif s_i == 6:  # seg 7 amp left-mid, del right
                m_amp = rel < 0.44
                sy[m_amp] = rng.normal(0.48 if tidx == 0 else 0.44, noise_sd * 0.75, m_amp.sum())
                sc[m_amp] = C["h_amp"]
                m_del = (rel > 0.56) & (rel < 0.90)
                sy[m_del] = rng.normal(-0.56 if tidx == 0 else -0.42, noise_sd * 0.8, m_del.sum())
                sc[m_del] = C["h_del"]
            elif s_i == 22:  # X deletion
                sy = rng.normal(-0.42 if tidx == 0 else -0.46, noise_sd * 0.85, n_pts)
                sc[:] = C["h_del"]
            elif s_i in (15, 16) and tidx == 0:
                m_d = (rel > 0.15) & (rel < 0.30)
                sy[m_d] = rng.normal(-0.35, noise_sd * 0.8, m_d.sum())
                sc[m_d] = C["h_del"]

            # Add sparse vertical noise streaks for realism (stronger in S1)
            if tidx == 0 and s_i in (1, 7, 13, 16, 18, 20):
                st_idx = rng.choice(n_pts, size=min(10, n_pts), replace=False)
                sy[st_idx] += rng.uniform(-0.8, 1.3, len(st_idx))

            xs_all.append(sx)
            ys_all.append(sy)
            cs_all.append(sc)

        xs_cat = np.concatenate(xs_all)
        ys_cat = np.clip(np.concatenate(ys_all), -1.85, 1.85)
        cs_cat = np.concatenate(cs_all)
        # Plot per color for fast crisp rendering
        for col in (C["h_neu"], C["h_del"], C["h_gain"], C["h_amp"]):
            m = cs_cat == col
            if m.any():
                ax.scatter(xs_cat[m], ys_cat[m], s=1.20, color=col, alpha=0.84, linewidths=0, rasterized=False)

        ax.set_xlim(0, total)
        ax.set_ylim(-2.0, 2.0)
        ax.set_yticks([-2, -1, 0, 1, 2])
        ax.set_xticks(centers)
        ax.set_xticklabels(seg_names, fontsize=5.3)
        ax.tick_params(axis="x", length=0, pad=1.5)
        ax.tick_params(axis="y", labelsize=6.0, length=2.2, pad=1.8)
        ax.set_ylabel("相对幅值 (log$_2$ 比值)", fontsize=6.2, labelpad=2.0)
        ax.set_title(title, fontsize=7.2, fontweight="bold", loc="left", pad=3.0, color=C["ink"])
        if tidx == 1:
            ax.set_xlabel("分区编号", fontsize=6.9, labelpad=2.0)


def draw_panel_i(fig, C, rng):
    ax = fig.add_axes([0.625, 0.228, 0.315, 0.130])
    _style_clean_ax(ax)
    ax.grid(axis="y", color="#EAECEF", lw=0.6, zorder=0)

    # Synthetic violin distributions matching reference shapes
    v_specs = [
        (0, 1.48e-4, 0.38e-4, 150, 3.80e-4, 0.42),
        (1, 1.56e-4, 0.44e-4, 150, 3.80e-4, 0.43),
        (2, 1.62e-4, 0.41e-4, 150, 3.00e-4, 0.42),
    ]
    from scipy.stats import gaussian_kde

    for pos, mu, sd, n, obs_y, max_half in v_specs:
        # Skewed right tail distribution to mimic the narrow top spire
        vals = rng.normal(mu, sd, n)
        tail_idx = rng.choice(n, 22, replace=False)
        vals[tail_idx] = rng.uniform(mu + 0.5 * sd, mu + 3.4 * sd, 22)
        vals = np.clip(vals, 0.62e-4, 3.25e-4)

        kde = gaussian_kde(vals, bw_method=0.38)
        yg = np.linspace(vals.min() - 0.12e-4, vals.max() + 0.15e-4, 140)
        dens = kde(yg)
        hw = dens / dens.max() * max_half

        ax.fill_betweenx(yg, pos - hw, pos + hw, facecolor="#FFFFFF", edgecolor=C["i_vio"], lw=0.95, alpha=0.85, zorder=2)

        # Jittered blue dots constrained inside the violin envelope
        dy = vals
        dh = kde(dy) / dens.max() * max_half * 0.78
        dx = pos + rng.uniform(-1.0, 1.0, len(dy)) * dh
        ax.scatter(dx, dy, s=2.2, color=C["i_rand"], alpha=0.82, linewidths=0, zorder=3)

        # Prominent red dot at top (observed reference anomaly)
        ax.scatter([pos], [obs_y], s=14.0, color=C["i_obs"], edgecolor="#8A1E15", lw=0.3, zorder=5)

    # Legend inside upper right of axes
    h_obs = ax.scatter([], [], s=18, color=C["i_obs"], label="实测参考异常")
    h_rnd = ax.scatter([], [], s=14, color=C["i_rand"], label="随机基线异常")
    leg = ax.legend(
        handles=[h_obs, h_rnd], loc="upper right", bbox_to_anchor=(0.995, 1.07),
        frameon=True, facecolor="#FFFFFF", edgecolor="#C8CDD2", framealpha=0.95,
        fontsize=6.3, handletextpad=0.3, borderpad=0.35, labelspacing=0.35,
    )
    leg.get_frame().set_linewidth(0.6)

    ax.set_xticks([0, 1, 2])
    ax.set_xticklabels(["S1", "短 S2", "长 S2"], fontsize=7.0)
    ax.set_xlim(-0.55, 2.55)
    ax.set_ylim(0.2e-4, 4.15e-4)
    ax.set_yticks([1e-4, 2e-4, 3e-4, 4e-4])
    ax.set_yticklabels(["1e-04", "2e-04", "3e-04", "4e-04"], fontsize=6.4)
    ax.set_ylabel("检出率", fontsize=7.1, labelpad=2.5)
    ax.set_title("组 C012 (样本 7)", fontsize=7.4, fontweight="bold", loc="left", pad=11, color=C["ink"])


def _gen_tss_curve(x, is_spdna, is_high, idx, rng):
    """Realistic mono-nucleosome phasing curve relative to anchor point (TSS-like)."""
    # Periodic nucleosome phasing ripples (period ~190)
    phase = np.cos(2.0 * np.pi * (x - 135.0) / 188.0)
    ripple_amp = (0.085 if not is_spdna else 0.052) * np.exp(-np.abs(x) / 950.0)
    base_ripple = ripple_amp * phase

    if not is_spdna:
        # S1: flat ~1.0 baseline, sharp dip at -60, strong peak at +125
        y = 1.00 + base_ripple * 0.72
        if is_high:
            dip = (0.58 - idx * 0.015) * np.exp(-0.5 * ((x + 55.0) / 118.0) ** 2)
            peak1 = (0.20 + idx * 0.010) * np.exp(-0.5 * ((x - 125.0) / 68.0) ** 2)
            # Gentle slope down toward center
            slope = 0.14 * (np.abs(x) / 1000.0) ** 1.4 - 0.08
            y = y + slope - dip + peak1
        else:
            dip = (0.20 + idx * 0.025) * np.exp(-0.5 * ((x + 50.0) / 110.0) ** 2)
            peak1 = (0.16 + idx * 0.022) * np.exp(-0.5 * ((x - 120.0) / 72.0) ** 2)
            y = y - dip + peak1 + (idx - 2.5) * 0.014
        # Extra high magenta/red curve variation for sample 6
        if idx == 5:
            y += 0.05 * np.exp(-0.5 * ((x - 125.0) / 95.0) ** 2) - 0.02
    else:
        # 短 S2: deep broad V-shaped valley centered at -40, distinct bump at +115
        v_shape = (np.abs(x + 25.0) / 980.0) ** 1.15
        if is_high:
            y = 0.44 + 0.84 * v_shape + base_ripple * 0.65
            bump = 0.24 * np.exp(-0.5 * ((x - 120.0) / 68.0) ** 2)
            dip = 0.14 * np.exp(-0.5 * ((x + 48.0) / 110.0) ** 2)
            y = y + bump - dip + (idx - 2.5) * 0.018
        else:
            y = 0.62 + 0.60 * v_shape + base_ripple * 0.55
            bump = 0.18 * np.exp(-0.5 * ((x - 115.0) / 72.0) ** 2)
            dip = 0.08 * np.exp(-0.5 * ((x + 40.0) / 120.0) ** 2)
            y = y + bump - dip + (2.5 - idx) * 0.012
        if idx == 5:
            y += 0.06 * np.exp(-0.5 * ((x - 115.0) / 70.0) ** 2) - 0.08 * (np.abs(x) / 1000.0)

    # Slight smooth individual variation
    y += rng.normal(0, 0.008, len(x))
    y = np.convolve(y, np.ones(5) / 5.0, mode="same")
    # Vertical edge artifact matching original figure ends
    y[:2] = 0.45 if not is_spdna else 0.90
    y[-2:] = 0.45 if not is_spdna else 0.90
    return y


def draw_panel_j(fig, C, rng):
    x = np.linspace(-1000, 1000, 260)
    specs = [
        (0.056, 0.305, "S1 (单核特征读段)", False, "S1", (0.35, 1.38), [0.4, 0.6, 0.8, 1.0, 1.2]),
        (0.556, 0.305, "短 S2 (单核特征读段)", True, "短S2", (0.35, 1.46), [0.4, 0.6, 0.8, 1.0, 1.2, 1.4]),
    ]

    for left, w, title, is_sp, pref, ylim, yticks in specs:
        ax = fig.add_axes([left, 0.044, w, 0.122])
        _style_clean_ax(ax)
        ax.grid(True, color="#EAECEF", lw=0.5, zorder=0)

        handles = []
        labels = []
        # Low group (6)
        for i in range(6):
            y = _gen_tss_curve(x, is_sp, False, i, rng)
            lw = 1.05 if i == 5 else 0.85
            ln, = ax.plot(x, y, color=C["j_low"][i], lw=lw, alpha=0.92, zorder=2 + i * 0.1)
            handles.append(ln)
            labels.append(f"{pref}-{i + 1} / 低")
        # High group (6)
        for i in range(6):
            y = _gen_tss_curve(x, is_sp, True, i, rng)
            lw = 1.05 if i == 5 else 0.85
            ln, = ax.plot(x, y, color=C["j_high"][i], lw=lw, alpha=0.92, zorder=3 + i * 0.1)
            handles.append(ln)
            labels.append(f"{pref}-{i + 1} / 高")

        ax.set_xlim(-1040, 1040)
        ax.set_ylim(*ylim)
        ax.set_xticks([-1000, -500, 0, 500, 1000])
        ax.set_yticks(yticks)
        ax.set_xlabel("相对锚点位置", fontsize=7.0, labelpad=2.0)
        ax.set_ylabel("归一化深度 (中位数基准)", fontsize=6.9, labelpad=2.0)
        ax.set_title(title, fontsize=7.3, fontweight="bold", loc="left", pad=3.5, color=C["ink"])

        # Right-side 12-item legend
        lax = fig.add_axes([left + w + 0.008, 0.036, 0.122, 0.132])
        lax.set_xlim(0, 1)
        lax.set_ylim(0, 13.5)
        lax.axis("off")
        lax.text(0.0, 12.9, "样本 / 活性状态", fontsize=6.3, fontweight="bold", color=C["ink"], va="center")
        all_cols = C["j_low"] + C["j_high"]
        for k, (lab, col) in enumerate(zip(labels, all_cols)):
            yy = 11.75 - k * 1.01
            lax.plot([0.02, 0.16], [yy, yy], color=col, lw=1.15)
            lax.text(0.21, yy, lab, fontsize=5.8, color=C["ink"], va="center")


def main():
    rng = np.random.default_rng(20261226)
    C = _build_colors()

    # Exact aspect ratio 800/1097 = 0.72926 -> figsize=(10.0, 13.71)
    fig = plt.figure(figsize=(10.0, 13.71), facecolor="#FFFFFF")

    # Draw all 10 panels
    draw_panel_a(fig, C, rng)
    draw_panel_b(fig, C)
    draw_panel_c(fig, C, rng)
    draw_panel_d(fig, C)
    draw_panel_e(fig, C)
    draw_panel_f(fig, C)
    draw_panel_g(fig, C, rng)
    draw_panel_h(fig, C, rng)
    draw_panel_i(fig, C, rng)
    draw_panel_j(fig, C, rng)

    # Panel letters A-J at exact reference positions
    _panel_tag(fig, 0.008, 0.990, "A")
    _panel_tag(fig, 0.312, 0.990, "B")
    _panel_tag(fig, 0.008, 0.818, "C")
    _panel_tag(fig, 0.382, 0.818, "D")
    _panel_tag(fig, 0.600, 0.818, "E")
    _panel_tag(fig, 0.008, 0.594, "F")
    _panel_tag(fig, 0.495, 0.594, "G")
    _panel_tag(fig, 0.008, 0.410, "H")
    _panel_tag(fig, 0.562, 0.402, "I")
    _panel_tag(fig, 0.008, 0.184, "J")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.06, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
