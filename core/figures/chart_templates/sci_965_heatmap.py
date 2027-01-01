# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, Rectangle, FancyArrowPatch
import numpy as np
from scipy.ndimage import gaussian_filter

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


def _resolve_colors_and_cmaps():
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolor = bool(pal_env or custom_env)

    # Exact colors extracted from source figure
    c_cyan = "#1BC4CE"
    c_cyan_soft = "#7EE1E6"
    c_teal = "#2A848A"
    c_teal_edge = "#1A5F64"
    c_navy = "#211E5E"
    c_navy_soft = "#8A88AA"
    c_bar_gray = "#8B8AA8"
    c_red = "#E01A22"
    c_magenta = "#E21B6D"
    c_amber = "#F2A622"
    c_amber_soft = "#FCE8BC"
    c_green = "#8CC287"
    c_gray_fill = "#A9A9A9"
    c_gray_dark = "#5C6066"
    c_gray_light = "#B7BCC0"

    if recolor:
        p = list(get_palette("auto"))
        if len(p) < 6:
            p = (p * 3)[:6]
        c_cyan = p[0]
        c_cyan_soft = mcolors.to_hex(mcolors.to_rgba(p[0], 0.5))
        c_navy = p[1]
        c_navy_soft = mcolors.to_hex(mcolors.to_rgba(p[1], 0.45))
        c_teal = p[2]
        c_teal_edge = p[2]
        c_bar_gray = p[1]
        c_red = p[3]
        c_magenta = p[3]
        c_amber = p[4]
        c_amber_soft = mcolors.to_hex(mcolors.to_rgba(p[4], 0.35))
        c_green = p[5]

    if cmap_env:
        hic_cmap = plt.get_cmap(cmap_env)
        flow_cmap = plt.get_cmap(cmap_env)
    elif recolor:
        hic_cmap = mcolors.LinearSegmentedColormap.from_list(
            "recolor_hic", ["#F8F9FA", c_amber_soft, c_cyan, c_navy]
        )
        flow_cmap = mcolors.LinearSegmentedColormap.from_list(
            "recolor_flow", ["#D8E8F0", c_cyan, c_amber, c_red]
        )
    else:
        hic_cmap = mcolors.LinearSegmentedColormap.from_list(
            "orig_hic",
            [
                (0.00, "#FAF8F0"),
                (0.18, "#FBE7BC"),
                (0.42, "#F7C47D"),
                (0.68, "#F28C49"),
                (0.88, "#BB2C32"),
                (1.00, "#6E0B14"),
            ],
        )
        flow_cmap = mcolors.LinearSegmentedColormap.from_list(
            "orig_flow",
            [
                (0.00, "#5C9AD2"),
                (0.32, "#2B80C5"),
                (0.58, "#4BB8D4"),
                (0.78, "#F7DE6A"),
                (0.92, "#F07B3F"),
                (1.00, "#C92A2A"),
            ],
        )

    return dict(
        cyan=c_cyan,
        cyan_soft=c_cyan_soft,
        teal=c_teal,
        teal_edge=c_teal_edge,
        navy=c_navy,
        navy_soft=c_navy_soft,
        bar_gray=c_bar_gray,
        red=c_red,
        magenta=c_magenta,
        amber=c_amber,
        amber_soft=c_amber_soft,
        green=c_green,
        gray_fill=c_gray_fill,
        gray_dark=c_gray_dark,
        gray_light=c_gray_light,
        hic_cmap=hic_cmap,
        flow_cmap=flow_cmap,
    )


def _draw_bent_arrow(ax, x, y, dx=0.05, dy=0.05, color="#111111", lw=0.9):
    ax.plot([x, x, x + dx], [y, y + dy, y + dy], color=color, lw=lw, solid_capstyle="butt")
    ax.annotate(
        "",
        xy=(x + dx + 0.018, y + dy),
        xytext=(x + dx - 0.005, y + dy),
        arrowprops=dict(arrowstyle="-|>,head_length=0.22,head_width=0.14", color=color, lw=lw),
        annotation_clip=False,
    )


def _draw_panel_a(fig, pal):
    # Panel letter A
    fig.text(0.015, 0.968, "A", fontsize=12, fontweight="bold", ha="left", va="top", color="#111111")

    # 1. Left schematic axis
    ax_s = fig.add_axes([0.025, 0.685, 0.178, 0.255])
    ax_s.set_xlim(0, 1)
    ax_s.set_ylim(0, 1)
    ax_s.axis("off")

    ax_s.text(0.50, 0.975, "系统剔除构型", ha="center", va="top", fontsize=8.0, fontweight="bold", color="#111111")
    ax_s.text(-0.02, 0.45, "样本组", ha="center", va="center", fontsize=8.0, color="#111111", rotation=90)

    # 4 horizontal tracks
    ys = [0.76, 0.56, 0.30, 0.10]
    labels = [
        r"$\Delta A$::通道G",
        r"$\Delta A$::通道R",
        r"$\Delta C\_A$::通道G",
        r"$\Delta C\_A$::通道R",
    ]
    box_colors = [pal["green"], pal["magenta"], pal["green"], pal["magenta"]]

    # Divider line between ΔA and ΔC_A groups
    ax_s.plot([0.06, 0.98], [0.44, 0.44], color="#222222", lw=0.75)

    for i, (yy, lbl, bcol) in enumerate(zip(ys, labels, box_colors)):
        ax_s.plot([0.06, 0.98], [yy, yy], color="#222222", lw=0.85, zorder=1)
        ax_s.text(0.06, yy + 0.032, lbl, ha="left", va="bottom", fontsize=5.8, color="#111111", fontstyle="italic")
        # Small triangle marker left of box
        tri = Polygon(
            [[0.80, yy + 0.024], [0.80, yy - 0.024], [0.84, yy]],
            closed=True,
            facecolor="#8F9499",
            edgecolor="#333333",
            lw=0.45,
            zorder=3,
        )
        ax_s.add_patch(tri)
        # Colored reporter box
        rect = Rectangle(
            (0.845, yy - 0.058), 0.088, 0.116,
            facecolor=bcol, edgecolor="#222222", lw=0.65, zorder=3
        )
        ax_s.add_patch(rect)
        # Tiny bent arrow above box
        ax_s.plot([0.889, 0.889, 0.935], [yy + 0.058, yy + 0.088, yy + 0.088], color="#111111", lw=0.6)
        ax_s.annotate(
            "", xy=(0.955, yy + 0.088), xytext=(0.930, yy + 0.088),
            arrowprops=dict(arrowstyle="-|>,head_length=0.18,head_width=0.11", color="#111111", lw=0.6),
        )

    # Vertical "或" bracket in each group
    for y_top, y_bot, filled in [(0.76, 0.56, True), (0.30, 0.10, False)]:
        ym = 0.5 * (y_top + y_bot)
        # Bracket box connecting lines
        ax_s.plot([0.64, 0.72, 0.72, 0.64], [y_top - 0.01, y_top - 0.01, y_bot + 0.01, y_bot + 0.01], color="#666666", lw=0.6)
        ax_s.plot([0.72, 0.78], [ym, ym], color="#666666", lw=0.6)
        ax_s.text(0.665, ym, "或", ha="center", va="center", fontsize=5.6, color="#333333",
                  bbox=dict(boxstyle="square,pad=0.06", facecolor="white", edgecolor="none"))
        if filled:
            tri_c = Polygon(
                [[0.585, ym + 0.032], [0.585, ym - 0.032], [0.630, ym]],
                closed=True, facecolor="#6E7378", edgecolor="#222222", lw=0.5, zorder=4
            )
            ax_s.add_patch(tri_c)
        else:
            tri_c = Polygon(
                [[0.585, ym + 0.032], [0.585, ym - 0.032], [0.630, ym]],
                closed=True, facecolor="#FFFFFF", edgecolor="#222222", lw=0.5, zorder=4
            )
            ax_s.add_patch(tri_c)

    # Bold right arrow between schematic and scatter
    fig.patches.append(
        FancyArrowPatch(
            (0.207, 0.815), (0.227, 0.815),
            transform=fig.transFigure,
            arrowstyle="-|>,head_length=5,head_width=4",
            lw=2.0, color="#111111", mutation_scale=1.0,
        )
    )

    # 2. Flow cytometry scatter plot
    ax_f = fig.add_axes([0.268, 0.730, 0.125, 0.188])
    rng = np.random.default_rng(42)

    # 3 clusters in display coordinates [0, 100] x [0, 100]
    # Double positive diagonal cluster (upper-right)
    n_dp = 4500
    t_dp = rng.normal(62, 9.5, n_dp)
    x_dp = t_dp + rng.normal(0, 4.2, n_dp)
    y_dp = t_dp * 0.92 + 5 + rng.normal(0, 4.2, n_dp)
    # Add tighter hot core
    t_c = rng.normal(64, 5.2, 1800)
    x_dp = np.concatenate([x_dp, t_c + rng.normal(0, 2.0, 1800)])
    y_dp = np.concatenate([y_dp, t_c * 0.95 + 4 + rng.normal(0, 2.0, 1800)])

    # G negative (upper-left)
    n_gn = 2200
    x_gn = rng.normal(23, 5.8, n_gn)
    y_gn = rng.normal(54, 11.0, n_gn)

    # R negative (lower-right, cyan gated)
    n_rn = 2800
    x_rn = rng.normal(65, 8.2, n_rn)
    y_rn = rng.normal(22.5, 5.2, n_rn)

    # Small sparse double negative
    x_dn = rng.normal(22, 5.0, 240)
    y_dn = rng.normal(16, 4.8, 240)

    xs = np.concatenate([x_dp, x_gn, x_rn, x_dn])
    ys_pt = np.concatenate([y_dp, y_gn, y_rn, y_dn])
    mask = (xs > 2) & (xs < 98) & (ys_pt > 2) & (ys_pt < 98)
    xs, ys_pt = xs[mask], ys_pt[mask]

    # Compute smooth 2D density for point coloring
    H, xe, ye = np.histogram2d(xs, ys_pt, bins=72, range=[[0, 100], [0, 100]])
    H = gaussian_filter(H, sigma=1.6)
    ix = np.clip(np.searchsorted(xe, xs) - 1, 0, 71)
    iy = np.clip(np.searchsorted(ye, ys_pt) - 1, 0, 71)
    dens = H[ix, iy]
    order = np.argsort(dens)
    xs, ys_pt, dens = xs[order], ys_pt[order], dens[order]

    ax_f.scatter(
        xs, ys_pt, c=dens, s=1.1, cmap=pal["flow_cmap"],
        alpha=0.82, edgecolors="none", rasterized=True
    )

    # Gate boxes
    rect_gn = Rectangle((8, 36), 31, 56, fill=False, edgecolor="#888888", lw=0.85, zorder=5)
    rect_dp = Rectangle((41, 36), 53, 56, fill=False, edgecolor="#888888", lw=0.85, zorder=5)
    rect_rn = Rectangle((41, 3), 53, 30, fill=False, edgecolor=pal["cyan"], lw=1.25, zorder=6)
    ax_f.add_patch(rect_gn)
    ax_f.add_patch(rect_dp)
    ax_f.add_patch(rect_rn)

    ax_f.text(23.5, 95, "G 阴性", ha="center", va="bottom", fontsize=6.1, color="#555555")
    ax_f.text(67.5, 95, "双阳性", ha="center", va="bottom", fontsize=6.1, color="#555555")
    ax_f.text(67.5, 3.8, "R 阴性", ha="center", va="bottom", fontsize=6.0, color=pal["cyan"],
              bbox=dict(boxstyle="round,pad=0.09", facecolor="white", edgecolor="none", alpha=0.92))

    ax_f.set_xlim(0, 100)
    ax_f.set_ylim(0, 100)
    ticks = [16, 41, 63, 85]
    tlabels = ["0", r"$10^3$", r"$10^4$", r"$10^5$"]
    ax_f.set_xticks(ticks)
    ax_f.set_xticklabels(tlabels, fontsize=6.0)
    ax_f.set_yticks(ticks)
    ax_f.set_yticklabels(tlabels, fontsize=6.0)
    ax_f.tick_params(length=2.2, width=0.65, pad=1.5)
    ax_f.set_xlabel("通道 G 信号", fontsize=7.6, labelpad=2.0)
    ax_f.set_ylabel("通道 R 信号", fontsize=7.6, labelpad=1.5)
    for sp in ("top", "right"):
        ax_f.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax_f.spines[sp].set_linewidth(0.75)

    # 3. Three mini histograms to the right of flow scatter
    h_specs = [
        (0.896, "基准对照", pal["gray_fill"], "#555555", 0.24, 0.045, False),
        (0.804, r"$\Delta A$::通道G", pal["gray_fill"], "#555555", 0.22, 0.052, False),
        (0.710, r"$\Delta C\_A$::通道R", pal["cyan_soft"], pal["cyan"], 0.66, 0.068, True),
    ]
    x_h = np.linspace(0, 1, 200)
    # Subtle gray trapezoid connectors in figure coords
    conns = [
        [(0.386, 0.893), (0.417, 0.946), (0.417, 0.896), (0.386, 0.840)],
        [(0.386, 0.840), (0.417, 0.854), (0.417, 0.804), (0.386, 0.790)],
        [(0.386, 0.792), (0.417, 0.760), (0.417, 0.710), (0.386, 0.735)],
    ]
    for pts in conns:
        poly = Polygon(pts, closed=True, transform=fig.transFigure, facecolor="#E1E4E7", edgecolor="none", alpha=0.8, zorder=0)
        fig.patches.append(poly)

    for yb, title, fc, ec, mu, sig, draw_shift in h_specs:
        ax_h = fig.add_axes([0.418, yb, 0.058, 0.050])
        y_h = np.exp(-0.5 * ((x_h - mu) / sig) ** 2)
        if draw_shift:
            y_h = y_h + 0.14 * np.exp(-0.5 * ((x_h - 0.22) / 0.04) ** 2)
            ax_h.annotate(
                "", xy=(0.56, 0.34), xytext=(0.14, 0.34),
                arrowprops=dict(arrowstyle="-|>,head_length=0.22,head_width=0.14", color="#333333", lw=0.75, ls="--"),
            )
        ax_h.fill_between(x_h, 0, y_h, color=fc, alpha=0.82, linewidth=0)
        ax_h.plot(x_h, y_h, color=ec, lw=0.8)
        ax_h.set_xlim(0, 1)
        ax_h.set_ylim(0, 1.18)
        ax_h.set_xticks([])
        ax_h.set_yticks([])
        ax_h.text(0.50, 1.08, title, ha="center", va="bottom", fontsize=5.6, color="#111111", fontstyle="italic")
        for sp in ("top", "right"):
            ax_h.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax_h.spines[sp].set_linewidth(0.6)
        ax_h.set_xlabel("指标 Z", fontsize=5.5, labelpad=1.0)


def _draw_panel_b(fig, pal):
    fig.text(0.015, 0.655, "B", fontsize=12, fontweight="bold", ha="left", va="top", color="#111111")

    x = np.linspace(0, 1, 320)

    def gauss(mu, sig, amp=1.0):
        return amp * np.exp(-0.5 * ((x - mu) / sig) ** 2)

    facets = [
        {
            "title": "位点 -161 k",
            "top": gauss(0.24, 0.025, 0.42) + gauss(0.32, 0.055, 0.25) + gauss(0.45, 0.12, 0.09),
            "mid": gauss(0.24, 0.012, 0.42) + gauss(0.42, 0.095, 0.23) + gauss(0.56, 0.08, 0.07),
            "bot": gauss(0.24, 0.022, 0.92),
        },
        {
            "title": "位点 -116 k",
            "top": gauss(0.24, 0.019, 0.72) + gauss(0.42, 0.14, 0.28) + gauss(0.67, 0.055, 0.85),
            "mid": gauss(0.24, 0.017, 0.42) + gauss(0.40, 0.032, 0.22) + gauss(0.68, 0.048, 0.98),
            "bot": gauss(0.38, 0.072, 0.88),
        },
        {
            "title": "位点 -39 k",
            "top": gauss(0.24, 0.014, 0.06) + gauss(0.50, 0.065, 0.18) + gauss(0.71, 0.062, 1.18),
            "mid": gauss(0.24, 0.018, 0.25) + gauss(0.54, 0.055, 0.12) + gauss(0.67, 0.068, 1.05),
            "bot": gauss(0.54, 0.068, 0.96),
        },
    ]

    left0 = 0.145
    w_fac = 0.094
    gap = 0.008
    y0 = 0.415
    h_fac = 0.205
    offsets = [2.25, 1.12, 0.0]

    for idx, fac in enumerate(facets):
        ax = fig.add_axes([left0 + idx * (w_fac + gap), y0, w_fac, h_fac])
        # Baseline horizontal guides
        for off in offsets:
            ax.axhline(off, color="#D5D8DC", lw=0.6, zorder=1)

        curves = [
            (offsets[0], fac["top"], pal["teal"], pal["teal_edge"], 0.72),
            (offsets[1], fac["mid"], pal["cyan"], pal["cyan"], 0.58),
            (offsets[2], fac["bot"], pal["gray_fill"], "#666666", 0.72),
        ]
        for off, y_vals, fc, ec, alp in curves:
            ax.fill_between(x, off, off + y_vals * 0.95, color=fc, alpha=alp, linewidth=0, zorder=2)
            ax.plot(x, off + y_vals * 0.95, color=ec, lw=0.85, zorder=3)

        ax.set_xlim(0.0, 1.0)
        ax.set_ylim(-0.08, 3.62)
        ax.set_yticks([])
        ticks = [0.10, 0.26, 0.44, 0.62, 0.80]
        tlabels = [r"$-10^3$", "0", r"$10^3$", r"$10^4$", r"$10^5$"]
        ax.set_xticks(ticks)
        ax.set_xticklabels(tlabels, fontsize=5.6)
        ax.tick_params(length=2.0, width=0.6, pad=1.5)
        for sp in ("top", "right", "left", "bottom"):
            ax.spines[sp].set_linewidth(0.7)
            ax.spines[sp].set_color("#222222")

        # Gray strip title header
        ax_t = fig.add_axes([left0 + idx * (w_fac + gap), y0 + h_fac, w_fac, 0.029])
        ax_t.set_xlim(0, 1)
        ax_t.set_ylim(0, 1)
        ax_t.add_patch(Rectangle((0, 0), 1, 1, facecolor="#E2E2E2", edgecolor="#222222", lw=0.7))
        ax_t.text(0.5, 0.5, fac["title"], ha="center", va="center", fontsize=6.7, color="#111111")
        ax_t.axis("off")

        if idx == 0:
            row_labels = [r"$\Delta A$::通道R", r"$\Delta C\_A$::通道R", "基准对照"]
            for off, rlbl in zip(offsets, row_labels):
                ax.text(-0.08, off + 0.14, rlbl, ha="right", va="center", fontsize=6.6, color="#111111", transform=ax.get_yaxis_transform())

    fig.text(
        left0 + 1.5 * w_fac + gap,
        y0 - 0.043,
        "指示信号强度 (指标 Z)",
        ha="center", va="top", fontsize=7.8, color="#111111",
    )


def _draw_panel_c(fig, pal):
    fig.text(0.495, 0.968, "C", fontsize=12, fontweight="bold", ha="left", va="top", color="#111111")

    ax = fig.add_axes([0.558, 0.518, 0.415, 0.412])
    rng = np.random.default_rng(101)

    x = np.linspace(34.58, 34.825, 420)

    def bump(x0, sig, amp):
        return amp * np.exp(-0.5 * ((x - x0) / sig) ** 2)

    # Negative (cyan) curve: sharp plateau between 34.635 and 34.775
    plat = (1.0 / (1.0 + np.exp(-(x - 34.630) / 0.004))) * (1.0 / (1.0 + np.exp((x - 34.773) / 0.005)))
    noise_n = gaussian_filter(rng.normal(0, 2600, len(x)), sigma=2.2)
    y_neg = (
        400
        + bump(34.608, 0.0045, 5800)
        + bump(34.622, 0.005, 4200)
        + plat * (25500 + bump(34.645, 0.011, 3500) + bump(34.668, 0.013, 3000) - bump(34.715, 0.018, 3200) + bump(34.756, 0.012, 3000))
        + noise_n * (0.3 + 0.7 * plat)
    )
    y_neg = np.clip(y_neg, 0, 32500)
    # Create narrow dips matching reference around 34.649-34.653 and 34.785-34.79
    y_neg_err = 1800 + plat * 2600 + np.abs(gaussian_filter(rng.normal(0, 1200, len(x)), sigma=3.0))
    # Small gaps right around red vertical lines and right tail
    gap_neg = (x > 34.648) & (x < 34.653) | (x > 34.780) & (x < 34.796) | (x > 34.810) & (x < 34.814)
    y_neg_plot = np.where(gap_neg, np.nan, y_neg)
    # Narrow spikes at right edge like original
    spike_mask = (x > 34.797) & (x < 34.803)
    y_neg_plot = y_neg_plot.copy()
    y_neg_plot[spike_mask] = 3200 + 800 * np.sin(np.linspace(0, 3, spike_mask.sum()))

    # Positive (navy) curve: low baseline, peak at 34.65 and 34.758
    noise_p = gaussian_filter(rng.normal(0, 900, len(x)), sigma=2.2)
    y_pos = (
        450
        + bump(34.651, 0.0042, 8200)
        + bump(34.668, 0.0055, 3600)
        + bump(34.698, 0.0055, 3200)
        + bump(34.745, 0.009, 4400)
        + bump(34.759, 0.0055, 9400)
        + bump(34.773, 0.006, 2000)
        + noise_p
    )
    y_pos = np.clip(y_pos, 100, 12500)
    y_pos_err = 550 + 0.16 * y_pos + np.abs(gaussian_filter(rng.normal(0, 350, len(x)), sigma=3.5))
    gap_pos = (x > 34.614) & (x < 34.624) | (x > 34.795)
    y_pos_plot = np.where(gap_pos, np.nan, y_pos)

    # Shaded amber SCR band behind curves
    ax.axvspan(34.752, 34.766, color=pal["amber_soft"], alpha=0.85, zorder=0)
    ax.axvline(34.752, color=pal["amber"], lw=1.05, zorder=1)
    ax.axvline(34.766, color=pal["amber"], lw=1.05, zorder=1)

    # Gray LP -161kb line
    ax.axvline(34.600, color="#95989A", lw=1.0, zorder=1)

    # Double red lines at 34.65
    ax.axvline(34.6495, color=pal["red"], lw=1.0, zorder=4)
    ax.axvline(34.6520, color=pal["red"], lw=1.0, zorder=4)

    # Ribbons and lines
    ax.fill_between(x, np.maximum(0, y_neg_plot - y_neg_err), np.minimum(34000, y_neg_plot + y_neg_err),
                    color=pal["cyan_soft"], alpha=0.58, linewidth=0, zorder=2)
    ax.plot(x, y_neg_plot, color=pal["cyan"], lw=1.1, label="阴性", zorder=3)

    # Extra narrow bars matching original at 34.638 and 34.79 and 34.815
    ax.add_patch(Rectangle((34.635, 100), 0.004, 9600, facecolor=pal["navy_soft"], alpha=0.7, edgecolor="none", zorder=2))
    ax.add_patch(Rectangle((34.787, 3000), 0.004, 6500, facecolor=pal["navy_soft"], alpha=0.7, edgecolor="none", zorder=2))
    ax.add_patch(Rectangle((34.813, 100), 0.005, 23200, facecolor=pal["cyan_soft"], alpha=0.58, edgecolor="none", zorder=2))

    ax.fill_between(x, np.maximum(0, y_pos_plot - y_pos_err), np.minimum(15000, y_pos_plot + y_pos_err),
                    color=pal["navy_soft"], alpha=0.52, linewidth=0, zorder=3)
    ax.plot(x, y_pos_plot, color=pal["navy"], lw=1.05, label="阳性", zorder=4)

    # Directional anchor triangles at y=35100
    tri_pos = [
        (34.602, ">"), (34.639, "<"), (34.644, "<"), (34.660, ">"), (34.696, "<"),
        (34.756, ">"), (34.765, "<"), (34.777, "<"), (34.811, ">"), (34.825, "<"),
    ]
    for tx, direc in tri_pos:
        marker = ">" if direc == ">" else "<"
        tcol = "#222222" if tx > 34.80 else "#777777"
        ax.plot(tx, 35200, marker=marker, markersize=4.6, color=tcol, markeredgewidth=0, clip_on=False, zorder=6)

    # Top labels above plot
    ax.text(34.600, 36000, "位点 -161 k", ha="left", va="bottom", fontsize=7.0, color="#666666")
    ax.text(34.651, 36000, r"区段 $A$ / $\Delta C\_A$", ha="left", va="bottom", fontsize=7.0, color=pal["red"], fontstyle="italic")
    ax.text(34.759, 36000, "区段 B", ha="center", va="bottom", fontsize=7.0, color=pal["amber"], fontweight="bold")

    ax.set_xlim(34.582, 34.828)
    ax.set_ylim(0, 35200)
    ax.set_xticks([34.60, 34.65, 34.70, 34.75, 34.80])
    ax.set_xticklabels(["34.60", "34.65", "34.70", "34.75", "34.80"], fontsize=6.8)
    ax.set_yticks(np.arange(0, 35001, 5000))
    ax.set_yticklabels([f"{v}" for v in np.arange(0, 35001, 5000)], fontsize=6.8)
    ax.tick_params(length=2.5, width=0.7, pad=2.0)
    ax.set_xlabel("系统坐标 (单元)", fontsize=8.0, labelpad=2.5)
    ax.set_ylabel("响应评分", fontsize=8.2, labelpad=3.0)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.8)

    # Inline legend below X label
    leg_y = 0.448
    fig.text(0.675, leg_y, "通道 R 状态：", ha="right", va="center", fontsize=7.3, color="#111111")
    for lx, c_line, c_fill, txt in [
        (0.686, pal["navy"], pal["navy_soft"], "阳性"),
        (0.750, pal["cyan"], pal["cyan_soft"], "阴性"),
    ]:
        fig.patches.append(Rectangle((lx, leg_y - 0.011), 0.014, 0.022, transform=fig.transFigure, facecolor=c_fill, edgecolor="none", alpha=0.7))
        fig.lines.append(matplotlib.lines.Line2D([lx, lx + 0.014], [leg_y, leg_y], transform=fig.transFigure, color=c_line, lw=1.2))
        fig.text(lx + 0.019, leg_y, txt, ha="left", va="center", fontsize=7.3, color="#111111")


def _build_hic_matrix(n=120, is_branch1=True, seed=7):
    rng = np.random.default_rng(seed)
    idx = np.arange(n)
    dist = np.abs(idx[:, None] - idx[None, :])
    # Base log2 decay
    M = -4.2 - 1.55 * np.log2(dist + 1.0)

    # Map coordinates [34.56, 34.82] -> [0, n-1]
    def c2i(c):
        return int(np.clip(round((c - 34.56) / (34.82 - 34.56) * (n - 1)), 0, n - 1))

    i_lp = c2i(34.60)
    i_a = c2i(34.652)
    i_b = c2i(34.760)
    i_end = c2i(34.805)

    # Upper-right triangle: baseline intact state (two TADs separated near i_a)
    tad1 = (idx[:, None] < i_a) & (idx[None, :] < i_a)
    tad2 = (idx[:, None] >= i_a) & (idx[None, :] >= i_a) & (idx[:, None] <= i_end) & (idx[None, :] <= i_end)
    M_up = M.copy()
    M_up[tad1] += 1.05
    M_up[tad2] += 1.25
    # Corner loop between A and B
    M_up += 1.45 * np.exp(-((idx[:, None] - i_a) ** 2 + (idx[None, :] - i_b) ** 2) / (2 * 2.6 ** 2))
    M_up += 1.45 * np.exp(-((idx[:, None] - i_b) ** 2 + (idx[None, :] - i_a) ** 2) / (2 * 2.6 ** 2))
    # Subtle stripe from B
    M_up += 0.55 * np.exp(-((idx[None, :] - i_b) ** 2) / (2 * 2.2 ** 2)) * (idx[:, None] >= i_a - 6) * (idx[:, None] <= i_b)
    M_up += 0.55 * np.exp(-((idx[:, None] - i_b) ** 2) / (2 * 2.2 ** 2)) * (idx[None, :] >= i_a - 6) * (idx[None, :] <= i_b)

    # Lower-left triangle: ΔC_A::通道R (enhanced contact reaching LP -161k on branch 1)
    M_lo = M_up.copy()
    if is_branch1:
        # Enhanced band between LP -161k and B
        ext = (idx[:, None] >= i_lp - 4) & (idx[None, :] >= i_lp - 4) & (idx[:, None] <= i_b + 4) & (idx[None, :] <= i_b + 4)
        M_lo[ext] += 0.55
        # Strong hotspot between LP -161k and B
        M_lo += 1.35 * np.exp(-((idx[:, None] - i_b) ** 2 + (idx[None, :] - i_lp) ** 2) / (2 * 2.8 ** 2))
        M_lo += 0.65 * np.exp(-((idx[:, None] - i_b) ** 2) / (2 * 2.4 ** 2)) * (idx[None, :] >= i_lp - 3) * (idx[None, :] <= i_b)

    # Combine triangles
    mat = np.where(idx[:, None] < idx[None, :], M_up, M_lo)
    mat += rng.normal(0, 0.52, (n, n))
    mat = np.clip(mat, -12.6, -4.4)

    # Missing-data white cross stripes matching original (at 34.60 and 34.652)
    mask = np.zeros((n, n), dtype=bool)
    for ci, w in [(i_lp, 1), (i_a, 1), (i_a + 4, 1)]:
        mask[max(0, ci - w + 1):ci + 1, :] = True
        mask[:, max(0, ci - w + 1):ci + 1] = True
    mat = np.ma.array(mat, mask=mask)
    return mat, i_lp, i_a, i_b


def _draw_panel_d(fig, pal):
    fig.text(0.015, 0.355, "D", fontsize=12, fontweight="bold", ha="left", va="top", color="#111111")
    fig.text(0.228, 0.350, "位点 -161 k", ha="center", va="top", fontsize=9.2, color="#111111")

    cmap = pal["hic_cmap"].copy()
    cmap.set_bad(color="#FFFFFF")

    specs = [
        (0.056, "分支 1 (通道 R)", True, 11),
        (0.256, "分支 2 (通道 G)", False, 23),
    ]
    y0, h, w = 0.105, 0.205, 0.145
    extent = [34.56, 34.82, 34.82, 34.56]

    last_im = None
    for left, subtitle, is_b1, sd in specs:
        ax = fig.add_axes([left, y0, w, h])
        mat, _, _, _ = _build_hic_matrix(n=120, is_branch1=is_b1, seed=sd)
        last_im = ax.imshow(
            mat, extent=extent, cmap=cmap, vmin=-12.5, vmax=-4.5,
            aspect="auto", interpolation="nearest"
        )
        # Subtle diagonal guide
        ax.plot([34.56, 34.82], [34.56, 34.82], color="#222222", lw=0.35, alpha=0.4)

        ax.text(34.815, 34.572, "基准状态", ha="right", va="top", fontsize=5.8, fontstyle="italic", color="#111111")
        if is_b1:
            ax.annotate(
                "", xy=(34.60, 34.772), xytext=(34.60, 34.816),
                arrowprops=dict(arrowstyle="-|>,head_length=0.32,head_width=0.22", color=pal["cyan"], lw=1.6),
            )
            ax.text(34.614, 34.812, r"$\Delta C\_A$::通道R 状态", ha="left", va="bottom", fontsize=5.5, fontstyle="italic", color="#111111",
                    bbox=dict(boxstyle="square,pad=0.05", facecolor="white", edgecolor="none", alpha=0.72))
        else:
            ax.text(34.566, 34.812, r"$\Delta C\_A$::通道R 状态", ha="left", va="bottom", fontsize=5.5, fontstyle="italic", color="#111111",
                    bbox=dict(boxstyle="square,pad=0.05", facecolor="white", edgecolor="none", alpha=0.72))

        ax.set_xlim(34.56, 34.82)
        ax.set_ylim(34.82, 34.56)
        ax.set_xticks([34.60, 34.65, 34.70, 34.75, 34.80])
        ax.set_xticklabels(["34.6", "34.65", "34.7", "34.75", "34.8"], fontsize=5.8)
        ax.set_yticks([])
        ax.tick_params(length=2.0, width=0.6, pad=1.5)
        ax.set_title(subtitle, fontsize=7.6, pad=3.5, color="#111111")
        for sp in ("top", "right", "left", "bottom"):
            ax.spines[sp].set_linewidth(0.75)

        # Bottom schematic track
        ax_bt = fig.add_axes([left, y0 - 0.050, w, 0.025])
        ax_bt.set_xlim(34.56, 34.82)
        ax_bt.set_ylim(0, 1)
        ax_bt.plot([34.56, 34.82], [0.45, 0.45], color="#333333", lw=0.7)
        if is_b1:
            ax_bt.add_patch(Rectangle((34.588, 0.12), 0.024, 0.66, facecolor=pal["cyan"], edgecolor="#222222", lw=0.6))
            ax_bt.add_patch(Rectangle((34.650, 0.12), 0.012, 0.66, facecolor="#FFFFFF", edgecolor="#222222", lw=0.6))
        else:
            ax_bt.add_patch(Rectangle((34.644, 0.12), 0.022, 0.66, facecolor=pal["green"], edgecolor="#222222", lw=0.6))
        ax_bt.add_patch(Rectangle((34.748, 0.12), 0.024, 0.66, facecolor=pal["amber"], edgecolor="#222222", lw=0.6))
        ax_bt.axis("off")

        # Right schematic vertical track
        ax_rt = fig.add_axes([left + w + 0.004, y0, 0.022, h])
        ax_rt.set_xlim(0, 1)
        ax_rt.set_ylim(34.82, 34.56)
        ax_rt.plot([0.55, 0.55], [34.56, 34.82], color="#333333", lw=0.7)
        if is_b1:
            ax_rt.add_patch(Rectangle((0.22, 34.588), 0.66, 0.024, facecolor=pal["cyan"], edgecolor="#222222", lw=0.6))
            ax_rt.add_patch(Rectangle((0.22, 34.644), 0.66, 0.022, facecolor=pal["magenta"], edgecolor="#222222", lw=0.6))
        else:
            ax_rt.add_patch(Rectangle((0.22, 34.644), 0.66, 0.022, facecolor=pal["green"], edgecolor="#222222", lw=0.6))
        ax_rt.add_patch(Rectangle((0.22, 34.748), 0.66, 0.024, facecolor=pal["amber"], edgecolor="#222222", lw=0.6))
        ax_rt.axis("off")

    # Shared colorbar on the left
    cax = fig.add_axes([0.032, y0 + 0.042, 0.009, 0.125])
    cb = fig.colorbar(last_im, cax=cax)
    cb.set_ticks([-6, -8, -10, -12])
    cb.ax.yaxis.set_ticks_position("left")
    cb.ax.yaxis.set_label_position("left")
    cb.ax.tick_params(labelsize=6.0, length=2.0, width=0.6, pad=1.5)
    cb.outline.set_linewidth(0.6)
    cb.set_label(r"$\log_2$(归一化关联)", fontsize=6.8, labelpad=2.5)


def _draw_panel_e(fig, pal):
    fig.text(0.455, 0.355, "E", fontsize=12, fontweight="bold", ha="left", va="top", color="#111111")

    ax = fig.add_axes([0.486, 0.108, 0.094, 0.184])
    means = [33.5, 119.5]
    rep1 = [34.2, 102.0]
    rep2 = [32.8, 137.0]
    xs = [0, 1]
    colors = [pal["bar_gray"], pal["cyan_soft"]]
    edges = ["#5A5A75", pal["teal_edge"]]

    ax.bar(xs, means, width=0.68, color=colors, edgecolor=edges, linewidth=0.7, zorder=2)
    ax.scatter(xs, rep1, marker="o", s=16, color="#111111", zorder=4, label="重复 1")
    ax.scatter(xs, rep2, marker="^", s=18, color="#111111", zorder=4, label="重复 2")

    ax.set_xlim(-0.62, 1.62)
    ax.set_ylim(0, 185)
    ax.set_yticks([0, 50, 100, 150])
    ax.set_yticklabels(["0", "50", "100", "150"], fontsize=6.6)
    ax.set_xticks(xs)
    ax.set_xticklabels([r"$A$::通道R", r"$\Delta C\_A$::通道R"], fontsize=6.2, rotation=32, ha="right", rotation_mode="anchor")
    ax.tick_params(length=2.2, width=0.65, pad=2.0)
    ax.set_ylabel(r"归一化关联 ($10^{-5}$)", fontsize=7.0, labelpad=2.0)
    ax.set_title("区段 B 与位点\n-161 k 关联度", fontsize=7.2, pad=4.0, color="#111111", linespacing=1.15)
    ax.legend(frameon=False, loc="upper left", fontsize=6.0, handletextpad=0.25, borderaxespad=0.2)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.75)


def _draw_panel_f(fig, pal):
    fig.text(0.592, 0.355, "F", fontsize=12, fontweight="bold", ha="left", va="top", color="#111111")

    ax = fig.add_axes([0.642, 0.095, 0.335, 0.222])
    rng = np.random.default_rng(77)

    x = np.linspace(34.45, 34.93, 280)

    def pk(x0, sig, amp):
        return amp * np.exp(-0.5 * ((x - x0) / sig) ** 2)

    # Vertical reference bands
    ax.axvline(34.600, color="#95989A", lw=0.95, zorder=1)
    ax.axvline(34.652, color=pal["red"], lw=0.55, alpha=0.55, zorder=1)
    ax.add_patch(Rectangle((34.649, 0), 0.005, 5000, facecolor=pal["red"], edgecolor="none", zorder=5))
    ax.axvline(34.750, color=pal["amber"], lw=0.85, alpha=0.85, zorder=1)
    ax.axvline(34.764, color=pal["amber"], lw=0.85, alpha=0.85, zorder=1)

    # Construct 4 virtual-4C profiles matching original shape
    base = 1200 + pk(34.66, 0.032, 16000) + pk(34.72, 0.025, 11000)
    n1 = gaussian_filter(rng.normal(0, 3200, len(x)), sigma=1.4)
    n2 = gaussian_filter(rng.normal(0, 3400, len(x)), sigma=1.4)
    n3 = gaussian_filter(rng.normal(0, 2900, len(x)), sigma=1.4)
    n4 = gaussian_filter(rng.normal(0, 3100, len(x)), sigma=1.4)

    y_b1_intact = base + pk(34.653, 0.0062, 92000) + pk(34.756, 0.0095, 93000) + n1
    y_b1_del = base + pk(34.600, 0.0065, 12000) + pk(34.658, 0.012, 48000) + pk(34.692, 0.016, 22000) + pk(34.755, 0.0095, 86000) + n2
    y_b2_intact = base + pk(34.653, 0.0062, 86000) + pk(34.756, 0.0090, 90000) + n3
    y_b2_del = base + pk(34.655, 0.009, 64000) + pk(34.756, 0.0090, 84000) + n4

    for yv in (y_b1_intact, y_b1_del, y_b2_intact, y_b2_del):
        yv[:] = np.clip(yv, 200, 109000)

    ax.plot(x, y_b2_del, color=pal["gray_light"], lw=0.95, zorder=2, label="分支 2: ΔC_A")
    ax.plot(x, y_b2_intact, color=pal["gray_dark"], lw=0.95, zorder=3, label="分支 2: A 完整")
    ax.plot(x, y_b1_del, color=pal["cyan"], lw=1.15, zorder=4, label="分支 1: ΔC_A")
    ax.plot(x, y_b1_intact, color=pal["navy"], lw=1.15, zorder=5, label="分支 1: A 完整")

    ax.text(34.600, 113500, "位点 -161 k", ha="right", va="bottom", fontsize=6.4, color="#666666")
    ax.text(34.652, 113500, "区段 A", ha="left", va="bottom", fontsize=6.4, color=pal["red"], fontstyle="italic")
    ax.text(34.757, 113500, "参考-B", ha="center", va="bottom", fontsize=6.4, color=pal["amber"], fontweight="bold")

    ax.set_xlim(34.45, 34.93)
    ax.set_ylim(0, 112000)
    ax.set_xticks([34.5, 34.6, 34.7, 34.8, 34.9])
    ax.set_xticklabels(["34.5", "34.6", "34.7", "34.8", "34.9"], fontsize=6.8)
    ax.set_yticks([0, 25000, 50000, 75000, 100000])
    ax.set_yticklabels(["0", "25000", "50000", "75000", "100000"], fontsize=6.4)
    ax.tick_params(length=2.2, width=0.7, pad=2.0)
    ax.set_xlabel("系统坐标 (单元)", fontsize=7.8, labelpad=2.5)
    ax.set_ylabel("与区段 B 关联度", fontsize=7.6, labelpad=2.5)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_linewidth(0.8)

    # Custom compact grouped legend on the right matching original
    leg_x = 0.785
    ax.text(leg_x, 0.96, "分支 1", transform=ax.transAxes, fontsize=6.5, fontweight="bold", va="top", color="#111111")
    for yy, col, txt in [(0.86, pal["navy"], r"$A$ 完整"), (0.75, pal["cyan"], r"$\Delta C\_A$::通道R")]:
        ax.plot([leg_x, leg_x + 0.032], [yy, yy], transform=ax.transAxes, color=col, lw=1.2)
        ax.text(leg_x + 0.042, yy, txt, transform=ax.transAxes, fontsize=6.2, va="center", color="#111111")
    ax.text(leg_x, 0.61, "分支 2", transform=ax.transAxes, fontsize=6.5, fontweight="bold", va="top", color="#111111")
    for yy, col, txt in [(0.51, pal["gray_dark"], r"$A$ 完整"), (0.40, pal["gray_light"], r"$\Delta C\_A$::通道R")]:
        ax.plot([leg_x, leg_x + 0.032], [yy, yy], transform=ax.transAxes, color=col, lw=1.1)
        ax.text(leg_x + 0.042, yy, txt, transform=ax.transAxes, fontsize=6.2, va="center", color="#111111")


def main():
    pal = _resolve_colors_and_cmaps()
    # Exact target aspect ratio 800/570 = 1.4035
    fig = plt.figure(figsize=(10.5, 7.48), facecolor="#FFFFFF")

    # Tiny invisible corner anchors to lock aspect ratio under bbox_inches="tight"
    fig.text(0.001, 0.001, ".", fontsize=1, color="#FFFFFF", alpha=0.01)
    fig.text(0.999, 0.999, ".", fontsize=1, color="#FFFFFF", alpha=0.01)

    _draw_panel_a(fig, pal)
    _draw_panel_b(fig, pal)
    _draw_panel_c(fig, pal)
    _draw_panel_d(fig, pal)
    _draw_panel_e(fig, pal)
    _draw_panel_f(fig, pal)

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
