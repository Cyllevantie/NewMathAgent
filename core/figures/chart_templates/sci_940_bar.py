# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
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


# ── Palette & recolor hook ────────────────────────────────────────────────────
# Upper stack order: bottom (y=0) -> top: M8, M7, M6, M5, M4, M3, M2, M1
# Legend order: top -> bottom: M1, M2, M3, M4, M5, M6, M7, M8
UPPER_LABELS = [
    "模块 M1",
    "模块 M2",
    "模块 M3",
    "模块 M4",
    "模块 M5",
    "模块 M6",
    "模块 M7",
    "模块 M8",
]
UPPER_COLORS_DEFAULT = [
    "#FA9D9E",  # M1 salmon pink (top)
    "#F38328",  # M2 bright orange
    "#AE7695",  # M3 dusty mauve
    "#1B357A",  # M4 deep navy
    "#5A1E6A",  # M5 deep purple
    "#7884BC",  # M6 slate periwinkle
    "#9B610D",  # M7 warm ochre brown
    "#DEB346",  # M8 golden yellow (bottom, touching y=0)
]

# Lower stack order: top (y=0) -> bottom: B1, B2, B3, B4, B5, B6, B7
LOWER_LABELS = [
    "组分 B1",
    "组分 B2",
    "组分 B3",
    "组分 B4",
    "组分 B5",
    "组分 B6",
    "组分 B7",
]
LOWER_COLORS_DEFAULT = [
    "#211515",  # B1 very dark espresso (touching y=0)
    "#6E8D86",  # B2 muted sage slate
    "#A83E3E",  # B3 brick red
    "#752533",  # B4 dark burgundy
    "#87E885",  # B5 bright mint green
    "#29512A",  # B6 dark forest green
    "#5A9B32",  # B7 moss olive green (bottom)
]


def _resolve_colors():
    use_palette = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        all_cols = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.05, 0.95, 15)]
        return all_cols[:8], all_cols[8:]
    if use_palette:
        pal = list(get_palette("auto"))
        if len(pal) >= 15:
            return pal[:8], pal[8:15]
        # Smoothly blend/cycle palette to 15 distinguishable colors
        base_rgb = np.array([matplotlib.colors.to_rgb(c) for c in pal])
        t_src = np.linspace(0.0, 1.0, len(base_rgb))
        t_dst = np.linspace(0.0, 1.0, 15)
        interp = np.column_stack([np.interp(t_dst, t_src, base_rgb[:, ch]) for ch in range(3)])
        all_cols = [matplotlib.colors.to_hex(rgb) for rgb in interp]
        return all_cols[:8], all_cols[8:]
    return list(UPPER_COLORS_DEFAULT), list(LOWER_COLORS_DEFAULT)


# ── Digitized approximate compositions (upper 8: M1..M8, lower 7: B1..B7) ─────
# Every sample is normalized so sum(upper) + sum(lower) == 1.0.
def _build_data():
    # Group A (17 samples)
    a_ids = [
        "A06", "A02", "A04", "A05", "A01", "A15", "A14", "A17", "A16",
        "A11", "A08", "A10", "A12", "A13", "A03", "A07", "A09",
    ]
    # M1(pink), M2(orange), M3(mauve), M4(navy), M5(purple), M6(slate), M7(brown), M8(gold)
    a_upper = np.array([
        [0.045, 0.145, 0.060, 0.015, 0.055, 0.030, 0.075, 0.025],  # A06 (0.450)
        [0.055, 0.175, 0.060, 0.025, 0.035, 0.020, 0.070, 0.015],  # A02 (0.455)
        [0.060, 0.175, 0.055, 0.010, 0.030, 0.030, 0.080, 0.020],  # A04 (0.460)
        [0.065, 0.135, 0.115, 0.020, 0.020, 0.015, 0.065, 0.040],  # A05 (0.475)
        [0.075, 0.115, 0.155, 0.015, 0.015, 0.010, 0.095, 0.020],  # A01 (0.500)
        [0.075, 0.170, 0.080, 0.035, 0.015, 0.050, 0.075, 0.050],  # A15 (0.550)
        [0.060, 0.170, 0.110, 0.045, 0.025, 0.015, 0.095, 0.040],  # A14 (0.560)
        [0.035, 0.140, 0.075, 0.070, 0.030, 0.050, 0.135, 0.025],  # A17 (0.560)
        [0.030, 0.135, 0.155, 0.045, 0.030, 0.030, 0.095, 0.040],  # A16 (0.560)
        [0.090, 0.165, 0.095, 0.050, 0.020, 0.030, 0.125, 0.010],  # A11 (0.585)
        [0.105, 0.090, 0.165, 0.035, 0.020, 0.040, 0.115, 0.015],  # A08 (0.585)
        [0.090, 0.180, 0.115, 0.030, 0.025, 0.025, 0.060, 0.060],  # A10 (0.585)
        [0.100, 0.130, 0.110, 0.065, 0.020, 0.040, 0.090, 0.065],  # A12 (0.620)
        [0.105, 0.140, 0.120, 0.040, 0.015, 0.040, 0.070, 0.095],  # A13 (0.625)
        [0.115, 0.175, 0.065, 0.055, 0.015, 0.040, 0.135, 0.025],  # A03 (0.625)
        [0.085, 0.210, 0.075, 0.045, 0.015, 0.035, 0.215, 0.020],  # A07 (0.700)
        [0.050, 0.135, 0.080, 0.040, 0.040, 0.065, 0.285, 0.075],  # A09 (0.770)
    ], dtype=float)
    # B1(black), B2(sage), B3(brick), B4(maroon), B5(mint), B6(forest), B7(moss)
    a_lower = np.array([
        [0.295, 0.095, 0.030, 0.035, 0.025, 0.040, 0.030],  # A06
        [0.285, 0.115, 0.025, 0.025, 0.020, 0.040, 0.035],  # A02
        [0.230, 0.170, 0.020, 0.015, 0.020, 0.055, 0.030],  # A04
        [0.235, 0.185, 0.025, 0.020, 0.015, 0.025, 0.020],  # A05
        [0.145, 0.185, 0.065, 0.020, 0.025, 0.030, 0.030],  # A01
        [0.180, 0.125, 0.035, 0.015, 0.035, 0.030, 0.030],  # A15
        [0.130, 0.165, 0.030, 0.020, 0.030, 0.035, 0.030],  # A14
        [0.155, 0.140, 0.045, 0.015, 0.025, 0.035, 0.025],  # A17
        [0.105, 0.145, 0.030, 0.020, 0.045, 0.055, 0.040],  # A16
        [0.095, 0.135, 0.040, 0.020, 0.035, 0.050, 0.040],  # A11
        [0.060, 0.145, 0.065, 0.025, 0.030, 0.050, 0.040],  # A08
        [0.120, 0.120, 0.040, 0.020, 0.035, 0.045, 0.035],  # A10
        [0.080, 0.095, 0.065, 0.030, 0.035, 0.040, 0.035],  # A12
        [0.065, 0.135, 0.045, 0.020, 0.035, 0.040, 0.035],  # A13
        [0.065, 0.125, 0.065, 0.025, 0.030, 0.040, 0.025],  # A03
        [0.045, 0.105, 0.040, 0.015, 0.030, 0.035, 0.030],  # A07
        [0.025, 0.030, 0.060, 0.045, 0.025, 0.025, 0.020],  # A09
    ], dtype=float)

    # Group B (6 samples)
    b_ids = ["B05", "B08", "B06", "B02", "B03", "B01"]
    b_upper = np.array([
        [0.105, 0.185, 0.075, 0.030, 0.035, 0.030, 0.030, 0.015],  # B05 (0.505)
        [0.120, 0.145, 0.070, 0.050, 0.050, 0.050, 0.030, 0.025],  # B08 (0.540)
        [0.085, 0.140, 0.090, 0.065, 0.060, 0.045, 0.075, 0.030],  # B06 (0.590)
        [0.065, 0.175, 0.060, 0.095, 0.060, 0.030, 0.075, 0.035],  # B02 (0.595)
        [0.130, 0.160, 0.085, 0.045, 0.045, 0.035, 0.100, 0.045],  # B03 (0.645)
        [0.120, 0.145, 0.075, 0.040, 0.030, 0.035, 0.195, 0.015],  # B01 (0.655)
    ], dtype=float)
    b_lower = np.array([
        [0.215, 0.075, 0.055, 0.035, 0.035, 0.040, 0.040],  # B05
        [0.165, 0.085, 0.065, 0.030, 0.035, 0.045, 0.035],  # B08
        [0.120, 0.135, 0.045, 0.020, 0.025, 0.035, 0.030],  # B06
        [0.065, 0.120, 0.080, 0.040, 0.030, 0.035, 0.035],  # B02
        [0.075, 0.085, 0.075, 0.035, 0.025, 0.030, 0.030],  # B03
        [0.045, 0.090, 0.095, 0.045, 0.025, 0.025, 0.020],  # B01
    ], dtype=float)

    # Group C (26 samples)
    c_ids = [
        "C09", "C12", "C25", "C08", "C01", "C11", "C22", "C21", "C15",
        "C17", "C10", "C24", "C14", "C03", "C26", "C04", "C23", "C19",
        "C06", "C18", "C16", "C20", "C05", "C13", "C07", "C02",
    ]
    c_upper = np.array([
        [0.020, 0.065, 0.035, 0.030, 0.030, 0.010, 0.055, 0.005],  # C09 (0.250)
        [0.020, 0.105, 0.065, 0.010, 0.010, 0.005, 0.050, 0.005],  # C12 (0.270)
        [0.030, 0.115, 0.085, 0.010, 0.010, 0.005, 0.045, 0.010],  # C25 (0.310)
        [0.095, 0.135, 0.050, 0.010, 0.010, 0.005, 0.025, 0.010],  # C08 (0.340)
        [0.105, 0.110, 0.025, 0.040, 0.025, 0.010, 0.080, 0.015],  # C01 (0.410)
        [0.080, 0.120, 0.045, 0.030, 0.025, 0.010, 0.115, 0.020],  # C11 (0.445)
        [0.060, 0.125, 0.055, 0.030, 0.030, 0.025, 0.130, 0.015],  # C22 (0.470)
        [0.035, 0.155, 0.075, 0.035, 0.015, 0.020, 0.135, 0.010],  # C21 (0.480)
        [0.040, 0.120, 0.065, 0.045, 0.015, 0.015, 0.180, 0.010],  # C15 (0.490)
        [0.050, 0.110, 0.055, 0.075, 0.015, 0.020, 0.155, 0.010],  # C17 (0.490)
        [0.060, 0.100, 0.035, 0.040, 0.015, 0.015, 0.220, 0.015],  # C10 (0.500)
        [0.085, 0.070, 0.055, 0.020, 0.020, 0.030, 0.215, 0.015],  # C24 (0.510)
        [0.080, 0.090, 0.065, 0.035, 0.015, 0.020, 0.160, 0.055],  # C14 (0.520)
        [0.075, 0.120, 0.080, 0.015, 0.015, 0.020, 0.195, 0.015],  # C03 (0.535)
        [0.085, 0.110, 0.090, 0.015, 0.020, 0.015, 0.205, 0.010],  # C26 (0.550)
        [0.105, 0.130, 0.080, 0.035, 0.020, 0.025, 0.150, 0.015],  # C04 (0.560)
        [0.095, 0.125, 0.075, 0.025, 0.025, 0.025, 0.185, 0.015],  # C23 (0.570)
        [0.115, 0.110, 0.065, 0.030, 0.025, 0.020, 0.230, 0.015],  # C19 (0.610)
        [0.105, 0.105, 0.075, 0.025, 0.025, 0.020, 0.250, 0.015],  # C06 (0.620)
        [0.110, 0.080, 0.070, 0.050, 0.030, 0.025, 0.230, 0.035],  # C18 (0.630)
        [0.085, 0.065, 0.105, 0.065, 0.035, 0.035, 0.240, 0.020],  # C16 (0.650)
        [0.125, 0.095, 0.055, 0.045, 0.025, 0.035, 0.255, 0.015],  # C20 (0.650)
        [0.115, 0.085, 0.040, 0.060, 0.025, 0.030, 0.335, 0.010],  # C05 (0.700)
        [0.095, 0.090, 0.035, 0.080, 0.030, 0.025, 0.330, 0.015],  # C13 (0.700)
        [0.145, 0.105, 0.030, 0.035, 0.020, 0.045, 0.320, 0.020],  # C07 (0.720)
        [0.125, 0.130, 0.040, 0.020, 0.020, 0.045, 0.335, 0.015],  # C02 (0.730)
    ], dtype=float)
    c_lower = np.array([
        [0.390, 0.175, 0.045, 0.035, 0.040, 0.035, 0.030],  # C09
        [0.340, 0.185, 0.065, 0.035, 0.035, 0.035, 0.035],  # C12
        [0.240, 0.285, 0.055, 0.025, 0.030, 0.030, 0.025],  # C25
        [0.255, 0.255, 0.055, 0.020, 0.025, 0.025, 0.025],  # C08
        [0.335, 0.155, 0.025, 0.015, 0.020, 0.020, 0.020],  # C01
        [0.215, 0.195, 0.055, 0.020, 0.025, 0.025, 0.020],  # C11
        [0.195, 0.175, 0.060, 0.020, 0.030, 0.025, 0.025],  # C22
        [0.190, 0.170, 0.055, 0.020, 0.030, 0.030, 0.025],  # C21
        [0.185, 0.155, 0.050, 0.025, 0.040, 0.030, 0.025],  # C15
        [0.165, 0.160, 0.060, 0.025, 0.045, 0.030, 0.025],  # C17
        [0.155, 0.145, 0.055, 0.025, 0.050, 0.035, 0.035],  # C10
        [0.140, 0.145, 0.055, 0.030, 0.055, 0.035, 0.030],  # C24
        [0.125, 0.125, 0.065, 0.035, 0.060, 0.035, 0.035],  # C14
        [0.110, 0.115, 0.070, 0.035, 0.065, 0.040, 0.030],  # C03
        [0.095, 0.115, 0.075, 0.035, 0.065, 0.035, 0.030],  # C26
        [0.085, 0.105, 0.080, 0.035, 0.065, 0.040, 0.030],  # C04
        [0.075, 0.095, 0.085, 0.040, 0.065, 0.040, 0.030],  # C23
        [0.065, 0.085, 0.085, 0.040, 0.055, 0.035, 0.025],  # C19
        [0.055, 0.075, 0.085, 0.045, 0.055, 0.035, 0.030],  # C06
        [0.045, 0.075, 0.080, 0.045, 0.055, 0.040, 0.030],  # C18
        [0.045, 0.065, 0.075, 0.045, 0.055, 0.035, 0.030],  # C16
        [0.045, 0.065, 0.075, 0.045, 0.055, 0.035, 0.030],  # C20
        [0.040, 0.060, 0.065, 0.040, 0.045, 0.030, 0.020],  # C05
        [0.035, 0.055, 0.065, 0.045, 0.050, 0.030, 0.020],  # C13
        [0.035, 0.055, 0.055, 0.040, 0.045, 0.030, 0.020],  # C07
        [0.030, 0.050, 0.055, 0.040, 0.045, 0.030, 0.020],  # C02
    ], dtype=float)

    def _norm(u, l):
        tot = u.sum(axis=1, keepdims=True) + l.sum(axis=1, keepdims=True)
        return u / tot, l / tot

    a_upper, a_lower = _norm(a_upper, a_lower)
    b_upper, b_lower = _norm(b_upper, b_lower)
    c_upper, c_lower = _norm(c_upper, c_lower)

    return [
        ("组别 A", a_ids, a_upper, a_lower),
        ("组别 B", b_ids, b_upper, b_lower),
        ("组别 C", c_ids, c_upper, c_lower),
    ]


def main():
    upper_colors, lower_colors = _resolve_colors()
    groups = _build_data()

    # Exact aspect ratio matching source image 1424x957 (AR=1.488)
    fig_w, fig_h = 10.0, 6.72
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Coordinate frame matching source layout
    plot_left = 0.130
    plot_right = 0.798
    plot_bottom = 0.195
    plot_top = 0.796
    strip_h = 0.066
    gap = 0.014

    counts = [len(g[1]) for g in groups]
    total_n = sum(counts)
    usable_w = (plot_right - plot_left) - gap * (len(groups) - 1)
    bar_w = 0.82

    cur_x = plot_left
    axes_list = []
    for idx, (g_title, s_ids, u_mat, l_mat) in enumerate(groups):
        n = len(s_ids)
        ax_w = usable_w * (n / total_n)
        ax = fig.add_axes([cur_x, plot_bottom, ax_w, plot_top - plot_bottom])
        axes_list.append(ax)

        x = np.arange(n)
        # Upper stack: plot bottom -> top (M8 at y=0, M1 at top)
        cum_up = np.zeros(n)
        for j in range(7, -1, -1):
            vals = u_mat[:, j]
            ax.bar(
                x, vals, width=bar_w, bottom=cum_up,
                color=upper_colors[j], edgecolor="none", linewidth=0, zorder=2
            )
            cum_up += vals

        # Lower stack: plot top (y=0) -> bottom (B1 at y=0, B7 at bottom)
        cum_dn = np.zeros(n)
        for j in range(7):
            vals = l_mat[:, j]
            ax.bar(
                x, -vals, width=bar_w, bottom=cum_dn,
                color=lower_colors[j], edgecolor="none", linewidth=0, zorder=2
            )
            cum_dn -= vals

        # Horizontal zero divider inside panel
        ax.axhline(0.0, color="#000000", linewidth=2.4, zorder=4)

        # Limits & padding
        ax.set_xlim(-0.62, n - 0.38)
        ax.set_ylim(-0.85, 0.85)

        # X ticks & labels (vertical 90 deg keeps every ID crisp with zero bbox overlap)
        ax.set_xticks(x)
        ax.set_xticklabels(
            s_ids, rotation=90, ha="center", va="top",
            fontsize=5.8, color="#2D2D2D"
        )
        ax.tick_params(axis="x", which="both", length=0, pad=3.5)

        # Y ticks only on leftmost facet
        if idx == 0:
            ax.set_yticks([-0.8, -0.4, 0.0, 0.4, 0.8])
            ax.set_yticklabels(
                ["0.8", "0.4", "0.0", "0.4", "0.8"],
                fontsize=15.5, color="#4A4A4A"
            )
            ax.tick_params(axis="y", which="both", length=0, pad=6)
        else:
            ax.set_yticks([])

        # Clean thick black box border matching source
        for sp in ("top", "right", "bottom", "left"):
            ax.spines[sp].set_visible(True)
            ax.spines[sp].set_color("#000000")
            ax.spines[sp].set_linewidth(2.2 if sp != "top" else 3.4)

        # Header strip above panel
        strip_ax = fig.add_axes([cur_x, plot_top, ax_w, strip_h])
        strip_ax.set_facecolor("#EAEAEA")
        strip_ax.set_xticks([])
        strip_ax.set_yticks([])
        strip_ax.set_xlim(0, 1)
        strip_ax.set_ylim(0, 1)
        strip_ax.text(
            0.5, 0.48, g_title,
            ha="center", va="center",
            fontsize=15.5, color="#1A1A1A", fontweight="normal"
        )
        for sp in ("top", "right", "left"):
            strip_ax.spines[sp].set_visible(True)
            strip_ax.spines[sp].set_color("#000000")
            strip_ax.spines[sp].set_linewidth(2.2)
        strip_ax.spines["bottom"].set_visible(True)
        strip_ax.spines["bottom"].set_color("#000000")
        strip_ax.spines["bottom"].set_linewidth(3.4)

        cur_x += ax_w + gap

    # Global Y label, X label, and panel tag D
    fig.text(
        0.044, (plot_bottom + plot_top) / 2.0, "相对状态占比",
        ha="center", va="center", rotation=90,
        fontsize=20.5, color="#000000"
    )
    fig.text(
        (plot_left + plot_right) / 2.0, 0.080, "样本编号",
        ha="center", va="center",
        fontsize=20.5, color="#000000"
    )
    fig.text(
        0.040, 0.908, "D",
        ha="left", va="center",
        fontsize=30.0, fontweight="bold", color="#000000"
    )

    # Right-side dual legends matching exact source layout
    leg_x = 0.818
    # Upper legend: 主导模块 (with bold title)
    fig.text(
        leg_x, 0.816, "主导模块",
        ha="left", va="center",
        fontsize=15.0, fontweight="bold", color="#000000"
    )
    sw_w = 0.030
    sw_h = 0.037
    row_step = 0.042
    y0_up = 0.770
    for i, (lab, col) in enumerate(zip(UPPER_LABELS, UPPER_COLORS_DEFAULT)):
        yy = y0_up - i * row_step
        rect = mpatches.Rectangle(
            (leg_x, yy - sw_h / 2.0), sw_w, sw_h,
            facecolor=upper_colors[i], edgecolor="none",
            transform=fig.transFigure, clip_on=False
        )
        fig.add_artist(rect)
        fig.text(
            leg_x + sw_w + 0.008, yy, lab,
            ha="left", va="center",
            fontsize=12.8, color="#1A1A1A"
        )

    # Lower legend: 组分 B1..B7 (no title, subtle vertical separation)
    y0_dn = y0_up - 8 * row_step - 0.030
    for i, (lab, col) in enumerate(zip(LOWER_LABELS, LOWER_COLORS_DEFAULT)):
        yy = y0_dn - i * row_step
        rect = mpatches.Rectangle(
            (leg_x, yy - sw_h / 2.0), sw_w, sw_h,
            facecolor=lower_colors[i], edgecolor="none",
            transform=fig.transFigure, clip_on=False
        )
        fig.add_artist(rect)
        fig.text(
            leg_x + sw_w + 0.008, yy, lab,
            ha="left", va="center",
            fontsize=12.8, color="#1A1A1A"
        )

    # Invisible corner anchors to lock output canvas aspect ratio with bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
