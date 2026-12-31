# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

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


def _lighten(color, amount=0.45):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(rgb + (1.0 - rgb) * amount)


def _resolve_colors():
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))

    if has_pal:
        pal = list(get_palette("auto"))
        while len(pal) < 4:
            pal.extend(pal)
        c1 = pal[0]
        c2 = pal[1]
        c3 = pal[2]
        c4 = pal[3]
        return {
            "p1_bar_left": _lighten(c1, 0.48),
            "p1_bar_right": _lighten(c2, 0.45),
            "p1_dot_left": c1,
            "p1_dot_right": c2,
            "p2_left": c3,
            "p2_right": c4,
            "p3_dot": c2,
            "p3_line": c3,
            "rule": c3,
        }
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        c1 = mcolors.to_hex(cmap(0.18))
        c2 = mcolors.to_hex(cmap(0.82))
        c3 = mcolors.to_hex(cmap(0.32))
        c4 = mcolors.to_hex(cmap(0.72))
        return {
            "p1_bar_left": _lighten(c1, 0.48),
            "p1_bar_right": _lighten(c2, 0.45),
            "p1_dot_left": c1,
            "p1_dot_right": c2,
            "p2_left": c3,
            "p2_right": c4,
            "p3_dot": c2,
            "p3_line": c3,
            "rule": c3,
        }

    # Exact colors extracted from the reference figure
    return {
        "p1_bar_left": "#A7DCEA",
        "p1_bar_right": "#EBA49B",
        "p1_dot_left": "#4DBBD5",
        "p1_dot_right": "#E64B35",
        "p2_left": "#2D5599",
        "p2_right": "#B49B6F",
        "p3_dot": "#E64B35",
        "p3_line": "#111111",
        "rule": "#111111",
    }


def _style_classic_axes(ax, lw=1.6):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(lw)
    ax.spines["bottom"].set_linewidth(lw)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")
    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        width=lw,
        length=5.5,
        color="#111111",
        labelsize=13.5,
        pad=4,
    )
    ax.set_facecolor("none")


def _draw_sig_bracket(ax, x1, x2, y1_bot, y2_bot, y_top, text="****", lw=1.5, text_offset=0.25):
    ax.plot([x1, x1, x2, x2], [y1_bot, y_top, y_top, y2_bot], color="#111111", lw=lw, clip_on=False)
    ax.text(
        0.5 * (x1 + x2),
        y_top + text_offset,
        text,
        ha="center",
        va="bottom",
        fontsize=15.5,
        fontweight="bold",
        color="#111111",
        clip_on=False,
    )


def main():
    colors = _resolve_colors()

    # Exact aspect ratio 1512 / 775 = 1.951
    fig = plt.figure(figsize=(9.5, 4.87), facecolor="#FFFFFF")

    # Tiny invisible corner anchors so bbox_inches="tight" locks exact figure AR
    fig.patches.extend([
        mpatches.Rectangle((0.0, 0.0), 0.002, 0.002, facecolor="#FFFFFF", edgecolor="none", transform=fig.transFigure),
        mpatches.Rectangle((0.998, 0.998), 0.002, 0.002, facecolor="#FFFFFF", edgecolor="none", transform=fig.transFigure),
    ])

    # Top panel label, title, and horizontal rule
    fig.text(0.039, 0.896, "L", fontsize=27, fontweight="bold", ha="left", va="center", color="#111111")
    fig.text(0.551, 0.906, "多工况系统实测样本", fontsize=18.5, fontweight="bold", ha="center", va="center", color="#111111")
    fig.lines.append(
        matplotlib.lines.Line2D(
            [0.146, 0.956],
            [0.866, 0.866],
            color=colors["rule"],
            lw=2.1,
            transform=fig.transFigure,
        )
    )

    # -------------------------------------------------------------------------
    # Panel 1: Bar plot + jittered scatter + SEM error bars
    # -------------------------------------------------------------------------
    ax1 = fig.add_axes([0.1235, 0.236, 0.142, 0.416])
    _style_classic_axes(ax1, lw=1.6)

    g1_y = np.array([15.8, 13.7, 13.1, 12.7, 12.6, 11.2, 10.6, 10.4, 9.8, 9.4, 9.1, 8.4, 7.9, 10.1])
    g1_j = np.array([0.00, 0.10, 0.22, -0.02, -0.18, 0.04, -0.13, 0.16, 0.23, -0.06, -0.22, 0.08, -0.11, -0.20])

    g2_y = np.array([12.6, 9.5, 5.4, 4.7, 4.5, 4.4, 4.1, 3.6, 3.4, 3.1, 2.7, 2.6, 2.5, 1.9])
    g2_j = np.array([0.02, 0.00, -0.02, 0.13, -0.13, 0.02, -0.19, 0.12, -0.06, 0.19, -0.14, 0.04, -0.21, 0.20])

    means = [float(np.mean(g1_y)), float(np.mean(g2_y))]
    sems = [float(stats.sem(g1_y)), float(stats.sem(g2_y))]

    bar_w = 0.62
    ax1.bar(
        [0, 1],
        means,
        width=bar_w,
        color=[colors["p1_bar_left"], colors["p1_bar_right"]],
        edgecolor="#111111",
        linewidth=1.0,
        zorder=2,
    )
    ax1.errorbar(
        [0, 1],
        means,
        yerr=sems,
        fmt="none",
        ecolor="#111111",
        elinewidth=1.1,
        capsize=5.0,
        capthick=1.1,
        zorder=3,
    )
    ax1.scatter(
        g1_j,
        g1_y,
        s=38,
        marker="o",
        facecolor=colors["p1_dot_left"],
        edgecolor="#111111",
        linewidths=0.85,
        zorder=4,
    )
    ax1.scatter(
        1.0 + g2_j,
        g2_y,
        s=32,
        marker="s",
        facecolor=colors["p1_dot_right"],
        edgecolor="#111111",
        linewidths=0.85,
        zorder=4,
    )

    _draw_sig_bracket(ax1, 0.0, 1.0, 16.5, 13.7, 18.0, text="****", lw=1.6, text_offset=0.25)

    ax1.set_xlim(-0.62, 1.62)
    ax1.set_ylim(0, 20)
    ax1.set_yticks([0, 5, 10, 15, 20])
    ax1.set_xticks([0, 1])
    ax1.set_xticklabels(["基线组", "响应组"], rotation=42, ha="right", rotation_mode="anchor", fontsize=13.5)
    ax1.set_ylabel("特征集合占比 (%)", fontsize=14.5, labelpad=6, color="#111111")
    ax1.set_title("核心响应簇", fontsize=15.5, fontweight="bold", pad=23, color="#111111")

    # -------------------------------------------------------------------------
    # Panel 2: Paired dot-and-line plot
    # -------------------------------------------------------------------------
    ax2 = fig.add_axes([0.385, 0.240, 0.146, 0.427])
    _style_classic_axes(ax2, lw=1.6)

    p2_left = np.array([18.6, 15.1, 14.8, 14.5, 13.3, 12.6, 11.3, 10.9, 10.4, 9.9, 9.5, 9.2, 8.9])
    p2_right = np.array([23.6, 22.6, 19.9, 10.5, 19.6, 17.5, 21.0, 16.5, 20.1, 21.3, 18.5, 14.1, 22.2])

    for y1, y2 in zip(p2_left, p2_right):
        ax2.plot([0, 1], [y1, y2], color="#111111", lw=0.95, zorder=2)

    ax2.scatter(
        np.zeros_like(p2_left),
        p2_left,
        s=52,
        marker="o",
        facecolor=colors["p2_left"],
        edgecolor="#111111",
        linewidths=1.45,
        zorder=4,
    )
    ax2.scatter(
        np.ones_like(p2_right),
        p2_right,
        s=52,
        marker="o",
        facecolor=colors["p2_right"],
        edgecolor="#111111",
        linewidths=1.45,
        zorder=4,
    )

    _draw_sig_bracket(ax2, 0.0, 1.0, 19.8, 24.7, 25.3, text="****", lw=1.25, text_offset=0.25)

    ax2.set_xlim(-0.52, 1.52)
    ax2.set_ylim(0, 25)
    ax2.set_yticks([0, 5, 10, 15, 20, 25])
    ax2.set_xticks([0, 1])
    ax2.set_xticklabels(["基线组", "响应组"], rotation=42, ha="right", rotation_mode="anchor", fontsize=13.5)
    ax2.set_ylabel("指标幅值\n(a.u./单位)", fontsize=14.5, labelpad=5, color="#111111")
    ax2.set_title("介质耦合\n响应强度", fontsize=15.5, fontweight="bold", pad=32, linespacing=1.18, color="#111111")

    # -------------------------------------------------------------------------
    # Panel 3: Scatter + linear regression line + Spearman annotation
    # -------------------------------------------------------------------------
    ax3 = fig.add_axes([0.674, 0.266, 0.262, 0.419])
    _style_classic_axes(ax3, lw=1.6)

    p3_x = np.array([14.3, 16.5, 16.7, 16.9, 17.5, 18.6, 19.7, 19.9, 20.9, 21.0, 21.3, 23.6])
    p3_y = np.array([5.4, 3.1, 12.6, 4.5, 4.5, 2.6, 3.0, 2.6, 4.4, 3.4, 2.5, 1.8])

    slope, intercept = np.polyfit(p3_x, p3_y, 1)
    x_fit = np.array([p3_x.min(), p3_x.max()])
    y_fit = slope * x_fit + intercept

    ax3.plot(x_fit, y_fit, color=colors["p3_line"], lw=2.6, zorder=2)
    ax3.scatter(
        p3_x,
        p3_y,
        s=56,
        marker="o",
        facecolor=colors["p3_dot"],
        edgecolor="#111111",
        linewidths=0.95,
        zorder=4,
    )

    rho, pval = stats.spearmanr(p3_x, p3_y)
    ax3.text(
        24.2,
        14.3,
        f"Spearman 相关性\nr = {rho:.1f}\np = {pval:.2f}",
        ha="center",
        va="top",
        fontsize=13.0,
        color="#111111",
        linespacing=1.42,
    )

    ax3.set_xlim(10, 30)
    ax3.set_ylim(0, 15)
    ax3.set_xticks([10, 20, 30])
    ax3.set_yticks([0, 5, 10, 15])
    ax3.set_xlabel("响应强度\n(a.u./单位)", fontsize=14.5, labelpad=8, color="#111111")
    ax3.set_ylabel("响应态特征簇\n(占总集合 %)", fontsize=14.5, labelpad=6, color="#111111")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
