# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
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
    default_headers = ["#45973A", "#8A56A6", "#D16BA0", "#7B4646"]
    default_groups = ["#ACA7CC", "#583018", "#4D4C4A", "#C86737", "#E698A0"]

    has_discrete = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) < 5:
            pal = (pal * 5)[:5]
        headers = [pal[i % len(pal)] for i in range(4)]
        groups = [pal[(i + 1) % len(pal)] for i in range(5)]
        return headers, groups
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        headers = [cmap(v) for v in np.linspace(0.18, 0.85, 4)]
        groups = [cmap(v) for v in np.linspace(0.12, 0.88, 5)]
        return headers, groups
    return default_headers, default_groups


def _draw_panel(fig, rect, header_h, letter, title, header_color, group_colors,
                data_groups, y_ticks, y_lim, pvals, bracket_y0, bracket_step,
                tick_drop, text_pad, jitter_seed):
    left, bottom, width, height = rect
    ax = fig.add_axes([left, bottom, width, height])

    # Header strip flush on top of axes
    hax = fig.add_axes([left, bottom + height, width, header_h])
    hax.set_xlim(0, 1)
    hax.set_ylim(0, 1)
    hax.set_xticks([])
    hax.set_yticks([])
    hax.set_facecolor(header_color)
    for sp in ("top", "left", "right", "bottom"):
        hax.spines[sp].set_linewidth(2.3)
        hax.spines[sp].set_color("#111111")
    hax.text(0.5, 0.48, title, ha="center", va="center",
             color="#FFFFFF", fontsize=11.8, fontweight="bold")

    # Panel letter placed above header left corner
    fig.text(left - 0.002, bottom + height + header_h + 0.012, letter,
             ha="left", va="bottom", fontsize=24, fontweight="bold",
             color="#000000")

    # Boxplots (no caps, thick black outlines)
    positions = np.arange(5)
    bp = ax.boxplot(
        data_groups,
        positions=positions,
        widths=0.63,
        patch_artist=True,
        showfliers=False,
        whis=(0, 100),
        showcaps=False,
        zorder=2,
        boxprops=dict(linewidth=2.3, edgecolor="#111111"),
        medianprops=dict(linewidth=2.4, color="#111111"),
        whiskerprops=dict(linewidth=2.3, color="#111111"),
    )
    for patch, color in zip(bp["boxes"], group_colors):
        patch.set_facecolor(color)

    # Overlaid jittered points
    rng = np.random.default_rng(jitter_seed)
    for i, vals in enumerate(data_groups):
        arr = np.asarray(vals, dtype=float)
        if len(arr) > 1:
            offsets = rng.uniform(-0.14, 0.14, size=len(arr))
            # Make extreme outliers sit cleanly on the whisker line
            if np.max(arr) > np.median(arr) + 2.5 * (np.percentile(arr, 75) - np.percentile(arr, 25) + 1e-6):
                offsets[np.argmax(arr)] = 0.0
            # Keep compact clusters slightly separated horizontally
            if len(arr) >= 5 and (np.max(arr) - np.min(arr)) < 0.05 * (y_lim[1] - y_lim[0]):
                offsets = np.linspace(-0.11, 0.11, len(arr))
        else:
            offsets = np.zeros_like(arr)
        ax.scatter(
            i + offsets, arr,
            s=74, facecolor=group_colors[i], edgecolor="#111111",
            linewidths=1.4, zorder=4
        )

    # 10 pairwise significance brackets in exact reference order
    pairs = [
        (0, 1), (0, 2), (0, 3), (0, 4),
        (1, 2), (1, 3), (1, 4),
        (2, 3), (2, 4), (3, 4),
    ]
    for idx, ((x1, x2), label) in enumerate(zip(pairs, pvals)):
        y = bracket_y0 + idx * bracket_step
        ax.plot([x1, x1, x2, x2], [y - tick_drop, y, y, y - tick_drop],
                color="#111111", linewidth=1.15, solid_capstyle="butt", zorder=3)
        ax.text((x1 + x2) * 0.5, y + text_pad, label,
                ha="center", va="bottom", fontsize=8.3, color="#111111",
                fontweight="normal")

    # Axes styling
    labels_zh = ["外围区", "近端区", "远端区", "基准态", "异常态"]
    ax.set_xlim(-0.56, 4.56)
    ax.set_ylim(y_lim)
    ax.set_xticks(positions)
    ax.set_xticklabels(labels_zh, rotation=36, ha="right", rotation_mode="anchor",
                       fontsize=10.2, color="#111111", fontweight="normal")
    ax.set_yticks(y_ticks)
    ax.set_yticklabels([str(t) for t in y_ticks], fontsize=10.2, color="#111111", fontweight="bold")
    ax.tick_params(axis="both", which="major", direction="out",
                   length=5.0, width=2.1, colors="#111111", pad=3.5)

    for sp in ("top", "right", "bottom", "left"):
        ax.spines[sp].set_linewidth(2.3)
        ax.spines[sp].set_color("#111111")

    ax.set_facecolor("#FFFFFF")
    return ax


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    # Exact aspect ratio matching reference image 1719 x 925 (AR = 1.8584)
    fig_w, fig_h = 11.46, 6.167
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    header_colors, group_colors = _resolve_colors()

    # Exact invisible corner anchors to lock bounding box aspect ratio under bbox_inches="tight"
    fig.text(0.002, 0.002, ".", fontsize=0.5, color="#FFFFFF", alpha=0.01)
    fig.text(0.998, 0.998, ".", fontsize=0.5, color="#FFFFFF", alpha=0.01)

    panel_specs = [
        {
            "letter": "K",
            "title": "核心簇群",
            "data": [
                [1.0, 1.4, 1.8, 2.2, 2.6],
                [0.2, 0.5, 0.9, 1.3, 2.8],
                [0.4, 0.8, 1.2, 1.8, 57.0],
                [6.6, 7.3, 8.0, 9.2, 11.5],
                [15.8, 19.8, 22.5, 50.5, 71.5],
            ],
            "y_ticks": [0, 50, 100, 150],
            "y_lim": (-8, 165),
            "pvals": ["0.065", "0.84", "0.0079", "0.0079", "0.62",
                      "0.0016", "0.0016", "0.15", "0.095", "0.0079"],
            "bracket_y0": 68.0,
            "bracket_step": 9.4,
            "tick_drop": 1.6,
            "text_pad": 0.45,
            "seed": 11,
        },
        {
            "letter": "L",
            "title": "响应簇群",
            "data": [
                [0.0, 0.0, 0.04, 0.08, 0.12],
                [0.0, 0.04, 0.10, 0.16, 0.25],
                [0.02, 0.12, 0.30, 0.52, 0.80],
                [0.06, 2.15, 2.90, 3.65, 11.4],
                [0.25, 0.65, 1.55, 2.85, 4.70],
            ],
            "y_ticks": [0, 5, 10, 15, 20, 25],
            "y_lim": (-1.3, 26.8),
            "pvals": ["0.17", "0.095", "0.016", "0.0079", "0.52",
                      "0.019", "0.0062", "0.056", "0.22", "0.55"],
            "bracket_y0": 12.2,
            "bracket_step": 1.32,
            "tick_drop": 0.24,
            "text_pad": 0.06,
            "seed": 22,
        },
        {
            "letter": "M",
            "title": "支撑簇群",
            "data": [
                [0.05, 0.12, 0.20, 0.30, 0.42],
                [0.20, 0.40, 0.85, 1.35, 5.5, 19.1],
                [0.32, 0.48, 0.65, 0.82, 23.5],
                [4.6, 6.4, 7.8, 12.6, 23.4],
                [2.3, 3.6, 4.2, 5.1, 8.5],
            ],
            "y_ticks": [0, 10, 20, 30, 40, 50],
            "y_lim": (-2.5, 53.5),
            "pvals": ["0.44", "0.0079", "0.0079", "0.0079", "0.13",
                      "0.03", "0.13", "0.15", "0.15", "0.095"],
            "bracket_y0": 24.6,
            "bracket_step": 2.65,
            "tick_drop": 0.48,
            "text_pad": 0.12,
            "seed": 33,
        },
        {
            "letter": "N",
            "title": "周期簇群",
            "data": [
                [0.55, 0.62, 0.70, 0.82, 1.02],
                [1.22, 2.02, 2.65, 3.55, 4.05, 4.28, 8.65],
                [0.72, 1.18, 1.50, 1.80, 2.02],
                [0.45, 0.60, 0.74, 0.85, 1.02],
                [0.72, 0.92, 1.80, 2.42, 2.85],
            ],
            "y_ticks": [0, 5, 10, 15],
            "y_lim": (-0.85, 18.9),
            "pvals": ["0.0016", "0.016", "1", "0.095", "0.065",
                      "0.0016", "0.13", "0.016", "0.55", "0.15"],
            "bracket_y0": 9.3,
            "bracket_step": 0.92,
            "tick_drop": 0.17,
            "text_pad": 0.04,
            "seed": 44,
        },
    ]

    # Layout matching reference margins and panel widths precisely
    x_starts = [0.068, 0.299, 0.530, 0.761]
    panel_w = 0.194
    panel_bottom = 0.145
    panel_h = 0.678
    header_h = 0.045

    for i, spec in enumerate(panel_specs):
        _draw_panel(
            fig=fig,
            rect=(x_starts[i], panel_bottom, panel_w, panel_h),
            header_h=header_h,
            letter=spec["letter"],
            title=spec["title"],
            header_color=header_colors[i],
            group_colors=group_colors,
            data_groups=spec["data"],
            y_ticks=spec["y_ticks"],
            y_lim=spec["y_lim"],
            pvals=spec["pvals"],
            bracket_y0=spec["bracket_y0"],
            bracket_step=spec["bracket_step"],
            tick_drop=spec["tick_drop"],
            text_pad=spec["text_pad"],
            jitter_seed=spec["seed"],
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
