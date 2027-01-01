# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyArrowPatch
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


def _lighten_hex(hex_color, factor=0.28):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r = int(round(r + (255 - r) * factor))
    g = int(round(g + (255 - g) * factor))
    b = int(round(b + (255 - b) * factor))
    return f"#{r:02X}{g:02X}{b:02X}"


def _darken_hex(hex_color, factor=0.22):
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    r = int(round(r * (1.0 - factor)))
    g = int(round(g * (1.0 - factor)))
    b = int(round(b * (1.0 - factor)))
    return f"#{r:02X}{g:02X}{b:02X}"


def _rgba_to_hex(rgba):
    r, g, b = [int(round(max(0.0, min(1.0, c)) * 255)) for c in rgba[:3]]
    return f"#{r:02X}{g:02X}{b:02X}"


def _resolve_colors():
    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 8:
            pal = (pal * ((8 // len(pal)) + 1))[:8]
        row_colors = [pal[i % len(pal)] for i in range(8)]
        dose_colors = {
            "a1": pal[0],
            "a2": pal[1 % len(pal)],
            "a3": pal[2 % len(pal)],
            "ctrl": "#8E8E8E",
            "g1": pal[3 % len(pal)],
        }
        e_colors = (pal[0], _lighten_hex(pal[1 % len(pal)], 0.18))
        recolored = True
    elif cmap_name:
        cmap = plt.get_cmap(cmap_name)
        row_colors = [_rgba_to_hex(cmap(v)) for v in np.linspace(0.10, 0.90, 8)]
        dose_colors = {
            "a1": _rgba_to_hex(cmap(0.28)),
            "a2": _rgba_to_hex(cmap(0.52)),
            "a3": _rgba_to_hex(cmap(0.76)),
            "ctrl": "#8E8E8E",
            "g1": _rgba_to_hex(cmap(0.08)),
        }
        e_colors = (_rgba_to_hex(cmap(0.22)), _rgba_to_hex(cmap(0.72)))
        recolored = True
    else:
        # Original Nature Biotechnology figure colors (index 0=bottom Untreated -> 7=top G1/VSVG)
        row_colors = [
            "#2CA2A4",  # 0: 未处理组 (teal)
            "#9B5A94",  # 1: 标准载体 (purple/plum)
            "#D6B1AC",  # 2: A:B (1:3) (dusty mauve-beige)
            "#7FA376",  # 3: A:B (1:1) (olive green)
            "#9FC888",  # 4: A:B (3:1) (light sage green)
            "#F5B276",  # 5: 通道 B (soft orange)
            "#6DC2E5",  # 6: 通道 A (sky blue)
            "#EC7C78",  # 7: 工况 G1 (coral salmon)
        ]
        dose_colors = {
            "a1": "#7C6DA6",  # purple-slate
            "a2": "#2166AC",  # medium blue
            "a3": "#007F8B",  # deep teal
            "ctrl": "#9A9A9A",  # gray
            "g1": "#1A1A1A",  # black
        }
        e_colors = ("#8E3E7F", "#A684AD")  # S1 dark plum, S2 soft lavender
        recolored = False

    return row_colors, dose_colors, e_colors, recolored


def _make_flow_curve(x, kind, seed):
    rng = np.random.default_rng(seed)
    if kind == "single":
        y = np.exp(-0.5 * ((x - 0.225) / 0.036) ** 2)
        y += 0.14 * np.exp(-0.5 * ((x - 0.255) / 0.055) ** 2)
        y += 0.06 * np.exp(-0.5 * ((x - 0.175) / 0.025) ** 2)
    elif kind == "bimodal_31":
        y = 0.28 * np.exp(-0.5 * ((x - 0.230) / 0.036) ** 2)
        y += 0.90 * np.exp(-0.5 * ((x - 0.745) / 0.062) ** 2)
        y += 0.28 * np.exp(-0.5 * ((x - 0.655) / 0.055) ** 2)
        y += 0.05 * np.exp(-0.5 * ((x - 0.450) / 0.095) ** 2)
    elif kind == "bimodal_11":
        y = 0.40 * np.exp(-0.5 * ((x - 0.228) / 0.034) ** 2)
        y += 0.86 * np.exp(-0.5 * ((x - 0.728) / 0.058) ** 2)
        y += 0.24 * np.exp(-0.5 * ((x - 0.635) / 0.050) ** 2)
        y += 0.06 * np.exp(-0.5 * ((x - 0.450) / 0.105) ** 2)
    elif kind == "bimodal_13":
        y = 0.46 * np.exp(-0.5 * ((x - 0.226) / 0.034) ** 2)
        y += 0.78 * np.exp(-0.5 * ((x - 0.715) / 0.058) ** 2)
        y += 0.22 * np.exp(-0.5 * ((x - 0.620) / 0.048) ** 2)
        y += 0.08 * np.exp(-0.5 * ((x - 0.440) / 0.115) ** 2)
    elif kind == "bimodal_bead":
        y = 0.24 * np.exp(-0.5 * ((x - 0.225) / 0.032) ** 2)
        y += 0.84 * np.exp(-0.5 * ((x - 0.735) / 0.060) ** 2)
        y += 0.18 * np.exp(-0.5 * ((x - 0.625) / 0.048) ** 2)
        y += 0.06 * np.exp(-0.5 * ((x - 0.450) / 0.110) ** 2)
    else:
        y = np.exp(-0.5 * ((x - 0.225) / 0.035) ** 2)

    # Add subtle organic roughness mimicking real histogram bins
    noise = rng.normal(0.0, 0.018, size=x.size)
    kernel = np.array([0.15, 0.25, 0.20, 0.25, 0.15])
    noise = np.convolve(noise, kernel, mode="same")
    y = np.clip(y + noise * np.sqrt(np.clip(y, 0.0, 1.0)), 0.0, None)
    y[x < 0.09] *= np.clip((x[x < 0.09] - 0.04) / 0.05, 0.0, 1.0)
    y[x > 0.90] *= np.clip((0.96 - x[x > 0.90]) / 0.06, 0.0, 1.0)
    if y.max() > 0:
        y = y / y.max() * 0.88
    return y


def _draw_grouped_hbar_panel(ax, ctrl_pts, targ_pts, row_colors, single_rows=(0, 1),
                             xlim=(0, 95), xticks=(0, 20, 40, 60, 80), xlabel="",
                             show_legend=True, recolored=False):
    ax.set_xlim(*xlim)
    ax.set_ylim(-0.70, 8.60)

    for spine in ("top", "right", "bottom", "left"):
        ax.spines[spine].set_visible(True)
        ax.spines[spine].set_linewidth(0.75)
        ax.spines[spine].set_color("#2C2C2C")

    ax.set_yticks([])
    ax.set_xticks(xticks)
    ax.tick_params(axis="x", labelsize=9.2, colors="#1F1F1F", length=3.2, width=0.75, pad=4)
    ax.set_xlabel(xlabel, fontsize=10.5, color="#1F1F1F", labelpad=6)

    bar_h_pair = 0.295
    bar_h_single = 0.30
    dy_pair = 0.165

    for i in range(8):
        base_c = row_colors[i]
        ctrl_c = _lighten_hex(base_c, 0.25 if not recolored else 0.18)
        targ_c = _lighten_hex(base_c, 0.06 if not recolored else 0.0)
        edge_open = _darken_hex(base_c, 0.22)

        if i in single_rows:
            vals = np.asarray(ctrl_pts[i], dtype=float)
            m = float(np.mean(vals))
            sd = float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0
            ax.barh(i, m, height=bar_h_single, color=base_c, alpha=0.80, edgecolor="none", zorder=2)
            if sd > 0.005 * (xlim[1] - xlim[0]):
                ax.errorbar(m, i, xerr=sd, fmt="none", ecolor="#262626", elinewidth=0.75,
                            capsize=2.4, capthick=0.75, zorder=3)
            ax.scatter(vals, np.full_like(vals, i), s=28, facecolors="none",
                       edgecolors=edge_open, linewidths=1.05, zorder=4)
        else:
            vc = np.asarray(ctrl_pts[i], dtype=float)
            vt = np.asarray(targ_pts[i], dtype=float)
            mc, sdc = float(np.mean(vc)), float(np.std(vc, ddof=1)) if len(vc) > 1 else 0.0
            mt, sdt = float(np.mean(vt)), float(np.std(vt, ddof=1)) if len(vt) > 1 else 0.0

            yc = i + dy_pair
            yt = i - dy_pair

            ax.barh(yc, mc, height=bar_h_pair, color=ctrl_c, edgecolor="none", zorder=2)
            ax.barh(yt, mt, height=bar_h_pair, color=targ_c, edgecolor="none", zorder=2)

            if sdc > 0.006 * (xlim[1] - xlim[0]):
                ax.errorbar(mc, yc, xerr=sdc, fmt="none", ecolor="#4A4A4A", elinewidth=0.7,
                            capsize=2.0, capthick=0.7, zorder=3)
            if sdt > 0.006 * (xlim[1] - xlim[0]):
                ax.errorbar(mt, yt, xerr=sdt, fmt="none", ecolor="#222222", elinewidth=0.7,
                            capsize=2.0, capthick=0.7, zorder=3)

            ax.scatter(vc, np.full_like(vc, yc), s=26, facecolors="#FFFFFF",
                       edgecolors="#9A9A9A", linewidths=0.95, zorder=4)
            ax.scatter(vt, np.full_like(vt, yt), s=24, facecolors="#1D1D1D",
                       edgecolors="#1D1D1D", linewidths=0.5, zorder=5)

    if show_legend:
        handles = [
            Line2D([0], [0], marker="o", linestyle="None", markersize=5.2,
                   markerfacecolor="#FFFFFF", markeredgecolor="#8E8E8E", markeredgewidth=0.95,
                   label="对照方案"),
            Line2D([0], [0], marker="o", linestyle="None", markersize=4.8,
                   markerfacecolor="#1D1D1D", markeredgecolor="#1D1D1D",
                   label="目标方案"),
        ]
        ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.01, 0.99),
                  frameon=False, handletextpad=0.35, labelspacing=0.22,
                  borderaxespad=0.2, fontsize=9.0)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    row_colors, dose_colors, e_colors, recolored = _resolve_colors()

    # Exact reference aspect ratio: 1589 / 1245 = 1.2763
    fig = plt.figure(figsize=(10.6, 8.305), facecolor="#FFFFFF")

    # Invisible corner anchors to guarantee exact aspect ratio under bbox_inches="tight"
    ax_anchor = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ax_anchor.set_xticks([])
    ax_anchor.set_yticks([])
    ax_anchor.set_xlim(0, 1)
    ax_anchor.set_ylim(0, 1)
    ax_anchor.plot([0.002, 0.998], [0.002, 0.998], color="#FFFFFF", alpha=0.01, lw=0.1)

    # Row labels (bottom=0 to top=7)
    row_labels = [
        "未处理组",
        "标准载体",
        "A:B (1:3)",
        "A:B (1:1)",
        "A:B (3:1)",
        "通道 B",
        "通道 A",
        "工况 G1",
    ]

    # Top row axes geometry
    top_y0 = 0.498
    top_h = 0.416
    ax_hist = fig.add_axes([0.145, top_y0, 0.152, top_h])
    ax_a = fig.add_axes([0.307, top_y0, 0.214, top_h])
    ax_b = fig.add_axes([0.534, top_y0, 0.214, top_h])
    ax_c = fig.add_axes([0.761, top_y0, 0.214, top_h])

    # Top panel headers & horizontal underline rules
    hdr_y = 0.950
    rule_y = 0.930
    fig.text(0.333, hdr_y, "系统响应激活（指标 S1）", ha="center", va="center",
             fontsize=11.0, color="#1D1D1D")
    fig.text(0.641, hdr_y, "增量扩增倍数", ha="center", va="center",
             fontsize=11.0, color="#1D1D1D")
    fig.text(0.868, hdr_y, "状态修正比例", ha="center", va="center",
             fontsize=11.0, color="#1D1D1D")

    ax_anchor.plot([0.145, 0.521], [rule_y, rule_y], color="#2B2B2B", lw=0.95)
    ax_anchor.plot([0.534, 0.748], [rule_y, rule_y], color="#2B2B2B", lw=0.95)
    ax_anchor.plot([0.761, 0.975], [rule_y, rule_y], color="#2B2B2B", lw=0.95)

    # Panel letters a, b, c
    fig.text(0.015, 0.958, "a", fontsize=14.0, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.530, 0.958, "b", fontsize=14.0, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.757, 0.958, "c", fontsize=14.0, fontweight="bold", ha="left", va="center", color="#111111")

    # Panel a-left: stacked ridge/flow histograms
    ax_hist.set_xlim(0.0, 1.0)
    ax_hist.set_ylim(-0.70, 8.60)
    for spine in ("top", "right", "bottom", "left"):
        ax_hist.spines[spine].set_visible(True)
        ax_hist.spines[spine].set_linewidth(0.75)
        ax_hist.spines[spine].set_color("#2C2C2C")

    x_grid = np.linspace(0.02, 0.98, 260)
    kinds = ["single", "bimodal_bead", "bimodal_13", "bimodal_11",
             "bimodal_31", "single", "single", "single"]
    for i in range(8):
        y_base = i - 0.30
        curve = _make_flow_curve(x_grid, kinds[i], seed=100 + i)
        # Keep slight height boost matching Nature style
        y_vals = y_base + curve * 1.12
        fc = row_colors[i]
        ec = _darken_hex(fc, 0.25)
        ax_hist.fill_between(x_grid, y_base, y_vals, color=fc, alpha=0.72, zorder=2 + (7 - i) * 0.1)
        ax_hist.plot(x_grid, y_vals, color=ec, lw=0.85, alpha=0.90, zorder=2.05 + (7 - i) * 0.1)
        ax_hist.plot([0.0, 1.0], [y_base, y_base], color=_lighten_hex(fc, 0.35), lw=0.65, zorder=1.9)

    ax_hist.set_yticks(np.arange(8))
    ax_hist.set_yticklabels(row_labels, fontsize=9.8, color="#1F1F1F")
    ax_hist.tick_params(axis="y", length=0, pad=7)

    # Biexponential-style pseudo-log ticks on x-axis
    ax_hist.set_xticks([0.225, 0.675, 0.845])
    ax_hist.set_xticklabels(["0", r"$10^4$", r"$10^5$"], fontsize=9.0, color="#1F1F1F")
    ax_hist.set_xticks([0.06, 0.14, 0.39, 0.56, 0.76, 0.93], minor=True)
    ax_hist.tick_params(axis="x", which="major", length=3.5, width=0.8, pad=4)
    ax_hist.tick_params(axis="x", which="minor", length=2.0, width=0.65)

    # Custom x-axis label with sleek directional arrow
    fig.text(0.194, 0.436, "信号 S1 强度", ha="center", va="center", fontsize=10.2, color="#1F1F1F")
    arr = FancyArrowPatch((0.236, 0.436), (0.296, 0.436),
                          transform=fig.transFigure, arrowstyle="-|>",
                          mutation_scale=9.5, lw=1.1, color="#3A4A5C")
    fig.add_artist(arr)

    # Data for Panels a-right, b, c (index 0=未处理组 .. 7=工况 G1)
    a_ctrl = [
        [0.12, 0.18, 0.22],       # 0: 未处理组 (single)
        [74.2, 80.6, 88.5],       # 1: 标准载体 (single)
        [69.8, 71.5, 73.2],       # 2: A:B (1:3)
        [74.5, 76.2, 78.6],       # 3: A:B (1:1)
        [70.8, 72.1, 73.4],       # 4: A:B (3:1)
        [0.15, 0.20, 0.28],       # 5: 通道 B
        [1.1, 1.7, 2.5],          # 6: 通道 A
        [0.14, 0.20, 0.26],       # 7: 工况 G1
    ]
    a_targ = [
        [0.12, 0.18, 0.22],       # unused (single)
        [74.2, 80.6, 88.5],       # unused (single)
        [63.2, 64.7, 66.0],       # 2: A:B (1:3)
        [68.6, 70.6, 72.3],       # 3: A:B (1:1)
        [74.6, 76.0, 81.0],       # 4: A:B (3:1)
        [0.12, 0.19, 0.25],       # 5: 通道 B
        [0.65, 1.05, 1.45],       # 6: 通道 A
        [0.12, 0.19, 0.24],       # 7: 工况 G1
    ]

    b_ctrl = [
        [0.95, 1.00, 1.04],       # 0: 未处理组 (single)
        [2.20, 2.68, 2.96],       # 1: 标准载体 (single)
        [1.82, 1.91, 2.04],       # 2: A:B (1:3)
        [1.62, 1.84, 2.18],       # 3: A:B (1:1)
        [1.78, 2.00, 2.48],       # 4: A:B (3:1)
        [0.86, 0.90, 0.96],       # 5: 通道 B
        [0.86, 0.91, 0.98],       # 6: 通道 A
        [1.24, 1.36, 1.48],       # 7: 工况 G1
    ]
    b_targ = [
        [0.95, 1.00, 1.04],
        [2.20, 2.68, 2.96],
        [1.52, 1.96, 2.25],       # 2: A:B (1:3)
        [1.48, 1.92, 2.71],       # 3: A:B (1:1)
        [1.36, 2.26, 2.47],       # 4: A:B (3:1)
        [1.04, 1.10, 1.13],       # 5: 通道 B
        [0.86, 0.90, 1.02],       # 6: 通道 A
        [1.51, 1.54, 1.88],       # 7: 工况 G1
    ]

    c_ctrl = [
        [0.12, 0.18, 0.22],       # 0: 未处理组 (single)
        [0.12, 0.18, 0.22],       # 1: 标准载体 (single)
        [0.14, 0.19, 0.24],       # 2: A:B (1:3)
        [0.14, 0.19, 0.24],       # 3: A:B (1:1)
        [0.14, 0.19, 0.24],       # 4: A:B (3:1)
        [0.14, 0.19, 0.24],       # 5: 通道 B
        [0.14, 0.19, 0.24],       # 6: 通道 A
        [0.14, 0.19, 0.24],       # 7: 工况 G1
    ]
    c_targ = [
        [0.12, 0.18, 0.22],
        [0.12, 0.18, 0.22],
        [9.25, 9.50, 9.72],       # 2: A:B (1:3)
        [15.6, 16.4, 16.8],       # 3: A:B (1:1)
        [16.3, 16.9, 17.3],       # 4: A:B (3:1)
        [10.4, 11.0, 11.7],       # 5: 通道 B
        [4.9, 6.4, 7.6],          # 6: 通道 A
        [31.1, 34.0, 37.5],       # 7: 工况 G1
    ]

    _draw_grouped_hbar_panel(ax_a, a_ctrl, a_targ, row_colors, single_rows=(0, 1),
                             xlim=(0, 95), xticks=(0, 20, 40, 60, 80),
                             xlabel="高响应占比 (%)", show_legend=True, recolored=recolored)
    _draw_grouped_hbar_panel(ax_b, b_ctrl, b_targ, row_colors, single_rows=(0, 1),
                             xlim=(0, 4.05), xticks=(0, 1, 2, 3),
                             xlabel="扩增倍数", show_legend=True, recolored=recolored)
    _draw_grouped_hbar_panel(ax_c, c_ctrl, c_targ, row_colors, single_rows=(0, 1),
                             xlim=(0, 40.5), xticks=(0, 10, 20, 30, 40),
                             xlabel="修正比例 (%)", show_legend=True, recolored=recolored)

    # Bottom row panel letters d, e
    fig.text(0.015, 0.398, "d", fontsize=14.0, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.415, 0.398, "e", fontsize=14.0, fontweight="bold", ha="left", va="center", color="#111111")

    # Panel d: dose-response curve
    ax_d = fig.add_axes([0.075, 0.145, 0.172, 0.235])
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.85)
    ax_d.spines["bottom"].set_linewidth(0.85)
    ax_d.spines["left"].set_color("#2C2C2C")
    ax_d.spines["bottom"].set_color("#2C2C2C")

    doses = np.array([0.0, 0.5, 1.8, 6.25, 25.0, 100.0])
    d_fine = np.linspace(0.0, 100.0, 300)

    y_g1 = np.array([20.2, 49.5, 68.5, 71.5, 71.7, 71.2])
    y_a3_pts = np.array([0.3, 0.3, 0.3, 0.3, 1.3, 58.6])
    y_a1_pts = np.array([0.3, 0.3, 0.3, 0.3, 1.4, 24.4])
    y_a2_pts = np.array([0.3, 0.3, 0.3, 0.3, 0.3, 0.3])
    y_ct_pts = np.array([0.3, 0.3, 0.3, 0.3, 0.3, 0.3])

    # Smooth power-law fits matching the concave-up curves in panel d
    y_a3_curve = 0.3 + 58.3 * ((d_fine / 100.0) ** 2.95)
    y_a1_curve = 0.3 + 24.1 * ((d_fine / 100.0) ** 2.25)

    ax_d.plot(doses, y_g1, color=dose_colors["g1"], lw=1.2, zorder=4)
    ax_d.scatter(doses, y_g1, s=26, color=dose_colors["g1"], marker="o", zorder=5)

    ax_d.plot(d_fine, y_a3_curve, color=dose_colors["a3"], lw=1.2, zorder=3)
    ax_d.scatter(doses, y_a3_pts, s=34, color=dose_colors["a3"], marker="^", zorder=5)

    ax_d.plot(d_fine, y_a1_curve, color=dose_colors["a1"], lw=1.2, zorder=3)
    ax_d.scatter(doses, y_a1_pts, s=30, facecolors=_darken_hex(dose_colors["a1"], 0.38),
                 edgecolors=dose_colors["a1"], linewidths=1.35, marker="o", zorder=6)

    ax_d.plot(doses, y_ct_pts, color=dose_colors["ctrl"], lw=1.0, zorder=2)
    ax_d.scatter(doses, y_ct_pts, s=24, color=dose_colors["ctrl"], marker="D", zorder=4)

    ax_d.plot(doses, y_a2_pts, color=dose_colors["a2"], lw=1.0, zorder=2)
    ax_d.scatter(doses, y_a2_pts, s=26, color=dose_colors["a2"], marker="s", zorder=5)

    ax_d.set_xlim(-6, 108)
    ax_d.set_ylim(-4, 103)
    ax_d.set_xticks([0, 25, 50, 75, 100])
    ax_d.set_yticks([0, 20, 40, 60, 80, 100])
    ax_d.tick_params(labelsize=9.2, colors="#1F1F1F", length=3.2, width=0.8, pad=4)
    ax_d.set_xlabel("输入剂量 (μL)", fontsize=10.3, color="#1F1F1F", labelpad=6)
    ax_d.set_ylabel("目标状态占比 (%)", fontsize=10.3, color="#1F1F1F", labelpad=6)

    d_handles = [
        Line2D([0], [0], color=dose_colors["a1"], lw=1.2, marker="o", markersize=5.6,
               markerfacecolor=_darken_hex(dose_colors["a1"], 0.38),
               markeredgecolor=dose_colors["a1"], markeredgewidth=1.35, label="通道 A-1"),
        Line2D([0], [0], color=dose_colors["a2"], lw=1.2, marker="s", markersize=5.6,
               markerfacecolor=dose_colors["a2"], markeredgecolor=dose_colors["a2"], label="通道 A-2"),
        Line2D([0], [0], color=dose_colors["a3"], lw=1.2, marker="^", markersize=6.2,
               markerfacecolor=dose_colors["a3"], markeredgecolor=dose_colors["a3"], label="通道 A-3"),
        Line2D([0], [0], color=dose_colors["ctrl"], lw=1.1, marker="D", markersize=4.8,
               markerfacecolor=dose_colors["ctrl"], markeredgecolor=dose_colors["ctrl"], label="对照通道"),
        Line2D([0], [0], color=dose_colors["g1"], lw=1.2, marker="o", markersize=5.5,
               markerfacecolor=dose_colors["g1"], markeredgecolor=dose_colors["g1"], label="工况 G1"),
    ]
    ax_d.legend(handles=d_handles, loc="center left", bbox_to_anchor=(1.04, 0.56),
                frameon=False, handlelength=1.9, handletextpad=0.55,
                labelspacing=0.42, fontsize=9.8)

    # Panel e: grouped vertical bar chart with individual triangle points
    ax_e = fig.add_axes([0.472, 0.145, 0.506, 0.235])
    ax_e.spines["top"].set_visible(False)
    ax_e.spines["right"].set_visible(False)
    ax_e.spines["left"].set_linewidth(0.85)
    ax_e.spines["bottom"].set_linewidth(0.85)
    ax_e.spines["left"].set_color("#2C2C2C")
    ax_e.spines["bottom"].set_color("#2C2C2C")

    e_labels = [
        "工况 G1",
        "通道 A",
        "通道 C",
        "通道 B",
        "A+C 组合",
        "A+对照",
        "C+对照",
        "对照通道",
        "未处理",
    ]
    s1_pts = np.array([
        [24.5, 25.0, 26.8],
        [2.8, 3.3, 3.5],
        [1.0, 1.1, 1.3],
        [0.3, 0.4, 0.6],
        [27.5, 27.9, 28.3],
        [5.1, 5.2, 5.6],
        [0.9, 1.3, 2.2],
        [0.3, 0.4, 0.5],
        [0.8, 1.1, 1.3],
    ])
    s2_pts = np.array([
        [16.1, 16.5, 18.4],
        [1.8, 2.0, 2.3],
        [0.2, 0.3, 0.3],
        [0.2, 0.3, 0.4],
        [1.1, 1.2, 1.3],
        [3.3, 3.6, 3.8],
        [0.7, 1.3, 1.7],
        [0.2, 0.3, 0.4],
        [0.6, 0.8, 0.9],
    ])

    x_pos = np.arange(len(e_labels))
    bar_w = 0.36
    gap = 0.03
    jit = np.array([-0.085, 0.0, 0.085])

    s1_m, s1_sd = s1_pts.mean(axis=1), s1_pts.std(axis=1, ddof=1)
    s2_m, s2_sd = s2_pts.mean(axis=1), s2_pts.std(axis=1, ddof=1)

    c_s1, c_s2 = e_colors
    ax_e.bar(x_pos - bar_w / 2 - gap / 2, s1_m, width=bar_w, color=c_s1,
             edgecolor=_darken_hex(c_s1, 0.35), linewidth=0.55, zorder=2)
    ax_e.bar(x_pos + bar_w / 2 + gap / 2, s2_m, width=bar_w, color=c_s2,
             edgecolor=_darken_hex(c_s2, 0.35), linewidth=0.55, zorder=2)

    for i in range(len(e_labels)):
        xl = x_pos[i] - bar_w / 2 - gap / 2
        xr = x_pos[i] + bar_w / 2 + gap / 2
        ax_e.errorbar(xl, s1_m[i], yerr=s1_sd[i], fmt="none", ecolor="#262626",
                      elinewidth=0.7, capsize=2.2, capthick=0.7, zorder=3)
        ax_e.errorbar(xr, s2_m[i], yerr=s2_sd[i], fmt="none", ecolor="#262626",
                      elinewidth=0.7, capsize=2.2, capthick=0.7, zorder=3)
        ax_e.scatter(xl + jit, s1_pts[i], s=20, marker="^", color=c_s1,
                     edgecolors="#262626", linewidths=0.45, zorder=4)
        ax_e.scatter(xr + jit, s2_pts[i], s=20, marker="v", color=c_s2,
                     edgecolors="#262626", linewidths=0.45, zorder=4)

    ax_e.set_xlim(-0.62, len(e_labels) - 0.38)
    ax_e.set_ylim(0, 31.5)
    ax_e.set_yticks([0, 10, 20, 30])
    ax_e.set_xticks(x_pos)
    ax_e.set_xticklabels(e_labels, rotation=45, ha="right", rotation_mode="anchor",
                         fontsize=9.0, color="#1F1F1F")
    ax_e.tick_params(axis="y", labelsize=9.2, colors="#1F1F1F", length=3.2, width=0.8, pad=4)
    ax_e.tick_params(axis="x", length=3.0, width=0.8, pad=3)
    ax_e.set_ylabel("目标状态占比 (%)", fontsize=10.3, color="#1F1F1F", labelpad=6)

    e_handles = [
        Line2D([0], [0], linestyle="None", marker="^", markersize=5.8,
               markerfacecolor=c_s1, markeredgecolor="#262626", markeredgewidth=0.45,
               label="子群 S1"),
        Line2D([0], [0], linestyle="None", marker="v", markersize=5.8,
               markerfacecolor=c_s2, markeredgecolor="#262626", markeredgewidth=0.45,
               label="子群 S2"),
    ]
    ax_e.legend(handles=e_handles, loc="upper right", bbox_to_anchor=(0.98, 0.99),
                frameon=False, handletextpad=0.35, labelspacing=0.35, fontsize=9.8)

    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
