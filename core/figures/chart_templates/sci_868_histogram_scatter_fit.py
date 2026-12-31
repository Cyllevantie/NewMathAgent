# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE", "").strip()) or bool(
        os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if has_pal:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            return pal[0], pal[1]
        return pal[0], "#D7494B"
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.22), cmap(0.80)
    return "#4589BA", "#D7494B"


def _adjust_above_ratio(x, y, target_above, rng, low_clip=0.17, high_clip=0.97):
    """Adjust marginal points near diagonal so exact count(y > x) == target_above."""
    y = np.clip(y.copy(), low_clip, high_clip)
    cur = int(np.sum(y > x))
    if cur == target_above:
        return y
    diff = y - x
    if cur > target_above:
        # Move smallest positive diffs slightly below diagonal
        idx = np.where(diff > 0)[0]
        order = idx[np.argsort(diff[idx])]
        for i in order[: cur - target_above]:
            y[i] = np.clip(x[i] - rng.uniform(0.012, 0.045), low_clip, high_clip)
    else:
        # Move largest negative diffs slightly above diagonal
        idx = np.where(diff <= 0)[0]
        order = idx[np.argsort(-diff[idx])]
        for i in order[: target_above - cur]:
            y[i] = np.clip(x[i] + rng.uniform(0.012, 0.045), low_clip, high_clip)
    return y


def _generate_data():
    rng = np.random.default_rng(20260868)
    # 9 equal-width bins spanning [0.21, 0.98], total N = 211
    # Matches top marginal histogram shape; 63/211 = 29.86%, 81/211 = 38.39%
    x_edges = np.linspace(0.21, 0.98, 10)
    x_counts = [7, 9, 20, 13, 11, 22, 13, 38, 78]
    x_parts = []
    for i, cnt in enumerate(x_counts):
        lo, hi = x_edges[i], x_edges[i + 1]
        if i == 8:
            # Concentrated near 0.90-0.96 with a few at 0.96-0.98
            pts = np.clip(rng.normal(0.930, 0.020, size=cnt), lo + 0.001, hi - 0.002)
        elif i == 7:
            pts = np.clip(rng.normal(0.865, 0.022, size=cnt), lo + 0.002, hi - 0.001)
        else:
            pts = rng.uniform(lo + 0.004, hi - 0.004, size=cnt)
        x_parts.append(pts)
    x = np.concatenate(x_parts)
    rng.shuffle(x)

    # ---- Left panel (Method A): target 63/211 = 29.86% above y = x ----
    y_left = np.empty_like(x)
    for i, xi in enumerate(x):
        if xi < 0.30:
            r = rng.random()
            if r < 0.25:
                y_left[i] = rng.uniform(0.75, 0.87)
            else:
                y_left[i] = np.clip(xi + rng.normal(0.02, 0.06), 0.20, 0.50)
        elif xi < 0.50:
            r = rng.random()
            if r < 0.20:
                y_left[i] = rng.uniform(0.62, 0.94)
            elif r < 0.42:
                y_left[i] = rng.uniform(0.21, 0.39)
            else:
                y_left[i] = np.clip(xi + rng.normal(-0.02, 0.09), 0.25, 0.68)
        elif xi < 0.72:
            r = rng.random()
            if r < 0.26:
                y_left[i] = rng.uniform(0.66, 0.89)
            elif r < 0.50:
                y_left[i] = rng.uniform(0.28, 0.48)
            else:
                y_left[i] = np.clip(xi + rng.normal(-0.06, 0.11), 0.35, 0.76)
        elif xi < 0.84:
            r = rng.random()
            if r < 0.20:
                y_left[i] = rng.uniform(0.84, 0.94)
            elif r < 0.38:
                y_left[i] = rng.uniform(0.27, 0.53)
            else:
                y_left[i] = np.clip(xi + rng.normal(-0.14, 0.13), 0.45, 0.86)
        else:
            # High-x vertical band spanning 0.36-0.95 with peaks around 0.45-0.52 and 0.87-0.94
            r = rng.random()
            if r < 0.38:
                y_left[i] = rng.normal(0.895, 0.036)
            elif r < 0.60:
                y_left[i] = rng.normal(0.73, 0.055)
            elif r < 0.88:
                y_left[i] = rng.normal(0.495, 0.042)
            else:
                y_left[i] = rng.uniform(0.32, 0.42)

    # Inject a few distinctive outliers mirroring reference distribution
    low_x_idx = np.argsort(x)
    y_left[low_x_idx[4]] = 0.86
    y_left[low_x_idx[8]] = 0.86
    y_left[low_x_idx[10]] = 0.78
    y_left[low_x_idx[14]] = 0.82
    y_left[low_x_idx[19]] = 0.94
    y_left[low_x_idx[21]] = 0.21
    y_left[low_x_idx[90]] = 0.17

    y_left = _adjust_above_ratio(x, y_left, target_above=63, rng=rng, low_clip=0.17, high_clip=0.96)

    # ---- Right panel (Method B): target 81/211 = 38.39% above y = x ----
    y_right = np.empty_like(x)
    for i, xi in enumerate(x):
        if xi < 0.30:
            r = rng.random()
            if r < 0.16:
                y_right[i] = rng.uniform(0.42, 0.49)
            else:
                y_right[i] = np.clip(xi + rng.normal(0.01, 0.045), 0.22, 0.45)
        elif xi < 0.50:
            r = rng.random()
            if r < 0.14:
                y_right[i] = rng.uniform(0.58, 0.87)
            elif r < 0.34:
                y_right[i] = rng.uniform(0.23, 0.38)
            else:
                y_right[i] = np.clip(xi + rng.normal(0.00, 0.085), 0.29, 0.64)
        elif xi < 0.72:
            r = rng.random()
            if r < 0.24:
                y_right[i] = rng.uniform(0.68, 0.92)
            elif r < 0.42:
                y_right[i] = rng.uniform(0.28, 0.48)
            else:
                y_right[i] = np.clip(xi + rng.normal(-0.02, 0.09), 0.40, 0.76)
        elif xi < 0.84:
            r = rng.random()
            if r < 0.24:
                y_right[i] = rng.uniform(0.75, 0.96)
            elif r < 0.44:
                y_right[i] = rng.uniform(0.26, 0.56)
            else:
                y_right[i] = np.clip(xi + rng.normal(-0.06, 0.11), 0.48, 0.86)
        else:
            # Dense cluster near top-right (0.85-0.96) + scattered tail down to 0.32
            r = rng.random()
            if r < 0.52:
                y_right[i] = rng.normal(0.90, 0.042)
            elif r < 0.76:
                y_right[i] = rng.normal(0.73, 0.070)
            elif r < 0.90:
                y_right[i] = rng.normal(0.55, 0.065)
            else:
                y_right[i] = rng.uniform(0.32, 0.46)

    y_right[low_x_idx[12]] = 0.87
    y_right[low_x_idx[33]] = 0.87
    y_right[low_x_idx[22]] = 0.23
    y_right[low_x_idx[95]] = 0.25

    y_right = _adjust_above_ratio(x, y_right, target_above=81, rng=rng, low_clip=0.22, high_clip=0.97)

    return x, y_left, y_right


def _style_scatter_axes(ax, ylabel, xlabel, ticks):
    ax.set_xlim(0.085, 1.06)
    ax.set_ylim(0.085, 1.06)
    ax.set_xticks(ticks)
    ax.set_yticks(ticks)
    ax.set_xticklabels([f"{t:.1f}" for t in ticks], fontsize=13.2, color="#1A1A1A")
    ax.set_yticklabels([f"{t:.1f}" for t in ticks], fontsize=13.2, color="#1A1A1A")
    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.9, pad=5, color="#1A1A1A")
    ax.set_xlabel(xlabel, fontsize=14.2, labelpad=7, color="#1A1A1A")
    ax.set_ylabel(ylabel, fontsize=14.2, labelpad=7, color="#1A1A1A")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["bottom"].set_color("#1A1A1A")


def _style_top_hist(ax, data, bins, color, xlim):
    counts, edges = np.histogram(data, bins=bins)
    ax.bar(
        edges[:-1],
        counts,
        width=np.diff(edges),
        align="edge",
        color=color,
        alpha=0.93,
        edgecolor="#222222",
        linewidth=0.75,
        zorder=3,
    )
    ax.set_xlim(xlim)
    ax.set_ylim(0, counts.max() * 1.08)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ("top", "right", "left"):
        ax.spines[sp].set_visible(False)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["bottom"].set_color("#1A1A1A")


def _style_right_hist(ax, data, bins, color, ylim, ticks):
    counts, edges = np.histogram(data, bins=bins)
    ax.barh(
        edges[:-1],
        counts,
        height=np.diff(edges),
        align="edge",
        color=color,
        alpha=0.93,
        edgecolor="#222222",
        linewidth=0.75,
        zorder=3,
    )
    ax.set_ylim(ylim)
    ax.set_xlim(0, counts.max() * 1.08)
    ax.set_xticks([])
    ax.set_yticks(ticks)
    ax.set_yticklabels([])
    ax.tick_params(axis="y", which="major", direction="out", length=4.0, width=0.9, color="#1A1A1A")
    for sp in ("top", "right", "bottom"):
        ax.spines[sp].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["left"].set_color("#1A1A1A")


def build_figure():
    c_left, c_right = _resolve_colors()
    x, y_left, y_right = _generate_data()

    pct_left = 100.0 * float(np.mean(y_left > x))
    pct_right = 100.0 * float(np.mean(y_right > x))

    # Match exact reference aspect ratio 1132 / 649 = 1.7442
    fig = plt.figure(figsize=(9.593, 5.500), facecolor="#FFFFFF")

    # Invisible tiny corner anchors to preserve exact canvas AR under bbox_inches="tight"
    fig.add_artist(Rectangle((0.0, 0.0), 0.002, 0.002, transform=fig.transFigure,
                             facecolor="#FFFFFF", edgecolor="none", alpha=0.01))
    fig.add_artist(Rectangle((0.998, 0.998), 0.002, 0.002, transform=fig.transFigure,
                             facecolor="#FFFFFF", edgecolor="none", alpha=0.01))

    # Panel tag (matches bold 'd' in upper-left)
    fig.text(0.036, 0.935, "d", fontsize=22, fontweight="bold", color="#000000",
             va="top", ha="left")

    ticks = [0.2, 0.4, 0.6, 0.8, 1.0]
    x_bins = np.linspace(0.21, 0.98, 10)
    y_bins_left = np.linspace(0.17, 0.96, 10)

    # Axes geometry tuned to reference layout
    w_sc = 0.318
    h_sc = 0.570
    b_sc = 0.195
    h_top = 0.088
    b_top = 0.808
    w_right = 0.056

    l1 = 0.128
    l_hy1 = l1 + w_sc + 0.023
    l2 = 0.642

    ax_sc1 = fig.add_axes([l1, b_sc, w_sc, h_sc])
    ax_hx1 = fig.add_axes([l1, b_top, w_sc, h_top])
    ax_hy1 = fig.add_axes([l_hy1, b_sc, w_right, h_sc])

    ax_sc2 = fig.add_axes([l2, b_sc, w_sc, h_sc])
    ax_hx2 = fig.add_axes([l2, b_top, w_sc, h_top])

    # Left scatter
    ax_sc1.plot([0.13, 1.01], [0.13, 1.01], linestyle=(0, (5.5, 4.0)),
                linewidth=1.35, color="#333333", zorder=1)
    ax_sc1.scatter(x, y_left, s=62, color=c_left, alpha=0.84,
                   edgecolors="none", zorder=2, rasterized=False)
    _style_scatter_axes(ax_sc1, "方案 A 评分", "基准测试评分", ticks)
    ax_sc1.text(0.05, 0.96, f"{pct_left:.2f}%", transform=ax_sc1.transAxes,
                fontsize=13.2, color="#111111", va="top", ha="left")

    _style_top_hist(ax_hx1, x, x_bins, c_left, ax_sc1.get_xlim())
    _style_right_hist(ax_hy1, y_left, y_bins_left, c_left, ax_sc1.get_ylim(), ticks)

    # Right scatter
    ax_sc2.plot([0.17, 1.01], [0.17, 1.01], linestyle=(0, (5.5, 4.0)),
                linewidth=1.35, color="#333333", zorder=1)
    ax_sc2.scatter(x, y_right, s=62, color=c_right, alpha=0.84,
                   edgecolors="none", zorder=2, rasterized=False)
    _style_scatter_axes(ax_sc2, "方案 B 评分", "基准测试评分", ticks)
    ax_sc2.text(0.05, 0.96, f"{pct_right:.2f}%", transform=ax_sc2.transAxes,
                fontsize=13.2, color="#111111", va="top", ha="left")

    _style_top_hist(ax_hx2, x, x_bins, c_right, ax_sc2.get_xlim())

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
