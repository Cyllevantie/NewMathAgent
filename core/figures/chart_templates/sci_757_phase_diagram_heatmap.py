# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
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


def _build_cmap_and_stars():
    """Return diverging colormap and 4 marker colors, honoring recolor env vars."""
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()

    default_cmap = LinearSegmentedColormap.from_list(
        "phase_div",
        ["#6395EC", "#FFFFFF", "#F0807F"],
        N=256,
    )
    default_stars = ["#F59100", "#138515", "#2F6CE9", "#21176E"]

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        if env_pal or env_custom:
            pal = list(get_palette("auto"))
            stars = [pal[(i + 2) % len(pal)] for i in range(4)]
        else:
            stars = [cmap(0.15), cmap(0.35), cmap(0.75), cmap(0.95)]
        return cmap, stars

    if env_pal or env_custom:
        pal = list(get_palette("auto"))
        if len(pal) >= 2:
            cmap = LinearSegmentedColormap.from_list(
                "phase_div_recolor",
                [pal[0], "#FFFFFF", pal[1]],
                N=256,
            )
            stars = [pal[(i + 2) % len(pal)] for i in range(4)]
            return cmap, stars

    return default_cmap, default_stars


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    cmap, star_colors = _build_cmap_and_stars()

    # 12 rows (bottom R01 -> top R12) x 7 columns (left -> right)
    # 0.0 = blue (#6395EC), 0.5 = white (#FFFFFF), 1.0 = coral red (#F0807F)
    matrices = [
        # Panel b: -1σ
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R01
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R02
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R03
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R04
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R05
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R06 (star at col 4)
            [0.12, 0.17, 0.11, 0.20, 0.58, 0.21, 0.66],  # R07
            [0.74, 0.72, 0.73, 0.80, 0.81, 0.86, 0.82],  # R08
            [0.91, 0.89, 0.84, 0.89, 0.89, 0.89, 0.89],  # R09
            [0.99, 1.00, 1.00, 0.95, 0.96, 0.95, 0.95],  # R10
            [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R11
            [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R12
        ]),
        # Panel c: 0σ
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R01
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R02
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R03
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R04
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R05
            [0.00, 0.00, 0.00, 0.63, 0.64, 0.65, 0.65],  # R06 (star at col 4)
            [0.14, 0.61, 0.59, 0.71, 0.71, 0.71, 0.71],  # R07
            [0.77, 0.75, 0.85, 0.87, 0.84, 0.86, 0.87],  # R08
            [0.86, 0.95, 0.91, 0.96, 0.95, 0.89, 0.89],  # R09
            [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R10
            [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R11
            [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R12
        ]),
        # Panel d: +1σ
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R01
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R02
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R03
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R04
            [0.00, 0.00, 0.00, 0.62, 0.60, 0.50, 0.61],  # R05
            [0.00, 0.00, 0.79, 0.70, 0.76, 0.72, 0.71],  # R06 (star at col 4)
            [0.64, 0.68, 1.00, 1.00, 1.00, 1.00, 1.00],  # R07
            [0.76, 0.90, 1.00, 1.00, 1.00, 1.00, 1.00],  # R08
            [0.93, 0.95, 1.00, 1.00, 1.00, 1.00, 1.00],  # R09
            [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R10
            [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R11
            [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R12
        ]),
        # Panel e: +2σ
        np.array([
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R01
            [0.00, 0.00, 0.00, 0.00, 0.00, 0.00, 0.00],  # R02
            [0.00, 0.00, 0.07, 0.07, 0.08, 0.09, 0.14],  # R03
            [0.00, 0.09, 0.14, 0.96, 0.97, 0.98, 0.98],  # R04
            [0.00, 0.28, 0.95, 1.00, 1.00, 1.00, 1.00],  # R05
            [0.03, 0.97, 1.00, 1.00, 1.00, 1.00, 1.00],  # R06 (star at col 4)
            [0.77, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R07
            [0.90, 0.96, 1.00, 1.00, 1.00, 1.00, 1.00],  # R08
            [0.91, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R09
            [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R10
            [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R11
            [1.00, 1.00, 1.00, 1.00, 1.00, 1.00, 1.00],  # R12
        ]),
    ]

    panel_labels = ["b", "c", "d", "e"]
    panel_titles = ["−1$\\sigma$", "0$\\sigma$", "+1$\\sigma$", "+2$\\sigma$"]
    # Horizontal black dashed threshold lines (in row coords where rows are 0..11)
    h_dashed_y = [8.52, 7.55, 6.80, 6.29]
    # Vertical gray dashed reference lines (in col coords where cols are 0..6)
    v_dashed_x = [4.13, 4.83]

    x_ticks = np.arange(7)
    x_tick_labels = ["1e-3", "1.8e-3", "7.3e-3", "7.3e-2", "7.3e-1", "7.3e0", "7.3e1"]

    # Precompute white dot coordinates (7 x 12)
    gx, gy = np.meshgrid(np.arange(7), np.arange(12))

    # Exact figure aspect ratio matching 1214 x 540 (AR = 2.248)
    fig = plt.figure(figsize=(9.105, 4.05), facecolor="#FFFFFF")

    # Invisible full-canvas white anchor so bbox_inches='tight' locks aspect ratio
    fig.patches.append(
        Rectangle(
            (0.0, 0.0),
            1.0,
            1.0,
            transform=fig.transFigure,
            fill=False,
            edgecolor="#FFFFFF",
            linewidth=0.2,
        )
    )

    # Exact normalized panel positions derived from reference geometry
    panel_rects = [
        [0.0461, 0.3519, 0.2158, 0.4852],
        [0.2776, 0.3519, 0.2158, 0.4852],
        [0.5082, 0.3519, 0.2166, 0.4852],
        [0.7397, 0.3519, 0.2166, 0.4852],
    ]

    for i, rect in enumerate(panel_rects):
        ax = fig.add_axes(rect)
        mat = matrices[i]

        # Heatmap cells
        ax.imshow(
            mat,
            origin="lower",
            aspect="auto",
            extent=[-0.5, 6.5, -0.5, 11.5],
            cmap=cmap,
            vmin=0.0,
            vmax=1.0,
            interpolation="nearest",
            zorder=1,
        )

        # Subtle cell grid lines matching subtle matrix block separation
        ax.set_xticks(np.arange(-0.5, 7.0, 1.0), minor=True)
        ax.set_yticks(np.arange(-0.5, 12.0, 1.0), minor=True)
        ax.grid(which="minor", color="#8A8A8A", linestyle="-", linewidth=0.22, alpha=0.22, zorder=2)
        ax.tick_params(which="minor", length=0)

        # White sampling dots at every grid node
        ax.scatter(
            gx.ravel(),
            gy.ravel(),
            s=9.0,
            c="#FFFFFF",
            edgecolors="none",
            alpha=0.95,
            zorder=3,
        )

        # Two vertical gray dashed reference lines
        for vx in v_dashed_x:
            ax.axvline(
                vx,
                color="#73767A",
                linestyle=(0, (3.2, 2.2)),
                linewidth=1.15,
                zorder=4,
            )

        # Horizontal black dashed threshold line
        ax.axhline(
            h_dashed_y[i],
            color="#111111",
            linestyle=(0, (3.0, 2.2)),
            linewidth=1.25,
            zorder=5,
        )

        # Star marker at col 4 (7.3e-1), row R06 (y = 5.0)
        ax.scatter(
            [4.0],
            [5.0],
            marker="*",
            s=235,
            c=[star_colors[i]],
            edgecolors=star_colors[i],
            linewidths=0.4,
            zorder=6,
        )

        ax.set_xlim(-0.5, 6.5)
        ax.set_ylim(-0.5, 11.5)

        # Ticks
        ax.set_xticks(x_ticks)
        ax.set_xticklabels(x_tick_labels, rotation=90, fontsize=11.0, color="#141414")
        ax.tick_params(axis="x", which="major", direction="out", length=4.5, width=0.9, pad=5, color="#242E28")
        ax.set_yticks([])

        # Clean dark spines on all 4 sides
        for sp in ax.spines.values():
            sp.set_visible(True)
            sp.set_color("#242E28")
            sp.set_linewidth(0.95)

        # Panel letter (bold, top-left above frame)
        ax.text(
            -0.015,
            1.022,
            panel_labels[i],
            transform=ax.transAxes,
            fontsize=18.5,
            fontweight="bold",
            color="#000000",
            ha="left",
            va="bottom",
        )

        # Panel title (centered above frame)
        ax.text(
            0.50,
            1.032,
            panel_titles[i],
            transform=ax.transAxes,
            fontsize=14.8,
            color="#141414",
            ha="center",
            va="bottom",
        )

    # Shared x-axis label centered beneath the 4 panels
    fig.text(
        0.50,
        0.105,
        "系统温升速率（K/百年）",
        ha="center",
        va="center",
        fontsize=14.0,
        color="#141414",
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
