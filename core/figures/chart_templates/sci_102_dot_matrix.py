# -*- coding: utf-8 -*-
"""1:1 replication of Nat Cell Biol bubble matrix difference chart (d00102).
Desensitized to generic two-parameter discrete grid differential bubble matrix.
Supports real-time NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP switching.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize

# NewMathAgent plot_utils compatible import
_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)

try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:  # pragma: no cover
    def get_palette(name: str = "auto"):
        return ["#E4585D", "#49AE68", "#80BC96", "#C2B3B2", "#949190", "#747171"]

    def get_colormap(name: str | None = None):
        return plt.get_cmap(name or "RdYlGn_r")


plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _resolve_colors_and_cmap():
    """Return (cmap, low_text_color, high_text_color, ink_color)."""
    env_pal = os.environ.get("NMA_FIG_PALETTE")
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS")
    env_cmap = os.environ.get("NMA_FIG_CMAP")

    ink = "#1E1E1E"

    if env_cmap:
        try:
            cmap = plt.get_cmap(env_cmap)
        except Exception:
            cmap = get_colormap()
        low_col = mpl.colors.to_hex(cmap(0.12))
        high_col = mpl.colors.to_hex(cmap(0.88))
        return cmap, low_col, high_col, ink

    if env_pal or env_custom:
        pal = get_palette("auto")
        c_high = pal[0]
        c_low = pal[1] if len(pal) > 1 else "#2A9D8F"
        cmap = LinearSegmentedColormap.from_list(
            "nma_div_bubble",
            [c_low, "#C8C8C8", c_high],
            N=256,
        )
        return cmap, c_low, c_high, ink

    # Exact original figure colors (emerald green -> warm taupe-grey -> coral red)
    cmap = LinearSegmentedColormap.from_list(
        "orig_nat_cell_biol",
        [
            (0.00, "#1E9C4B"),
            (0.18, "#49AE68"),
            (0.36, "#80BC96"),
            (0.49, "#CBC6C5"),
            (0.54, "#C7C0BF"),
            (0.70, "#DF8B8D"),
            (0.86, "#E4585D"),
            (1.00, "#F0323E"),
        ],
        N=256,
    )
    return cmap, "#0B8A40", "#E82D3B", ink


def _build_grid_data():
    """Synthesize discrete two-parameter grid differential bubbles matching original density & shape.
    Columns: (k1, k2, log2fc, marker_area, edge_alpha, z_order)
    """
    return [
        # (14, 0)
        (14, 0.0, 0.35, 32, 0.0, 3),
        # (16, 0) giant baseline bubble + (16, 1) small bubble
        (16, 0.0, 0.30, 1220, 0.0, 2),
        (16, 1.0, 0.78, 34, 0.0, 3),
        # (18, 0) large baseline bubble
        (18, 0.0, 0.30, 740, 0.0, 2),
        # (18, 1) overlapping pair: muted green outer + light grey inner
        (18, 1.0, -1.65, 118, 0.0, 3),
        (18, 1.0, 0.08, 48, 0.0, 4),
        # (18, 2) overlapping pair: emerald outer + neutral grey inner
        (18, 2.0, -2.55, 128, 0.0, 3),
        (18, 2.0, 0.14, 44, 0.0, 4),
        # (18, 3) small emerald
        (18, 3.0, -3.45, 34, 0.0, 3),
        # (20, *) vertical column
        (20, 0.0, 0.42, 42, 0.0, 3),
        (20, 1.0, 0.95, 30, 0.0, 3),
        (20, 2.0, 1.75, 30, 0.0, 3),
        (20, 3.0, -3.20, 26, 0.0, 3),
        (20, 4.0, -4.25, 232, 0.0, 4),  # highlighted 20:4
        (20, 5.0, 0.38, 28, 0.0, 3),
        # (22, *) vertical column
        (22, 0.0, 0.42, 34, 0.0, 3),
        (22, 4.0, -4.15, 62, 0.0, 4),   # highlighted 22:4
        (22, 5.0, -0.58, 28, 0.0, 3),
        (22, 6.0, 1.45, 34, 0.0, 3),
        # (24, *) vertical column
        (24, 0.0, 0.42, 28, 0.0, 3),
        (24, 1.0, 0.32, 28, 0.0, 3),
    ]


def main():
    cmap, low_col, high_col, ink = _resolve_colors_and_cmap()
    norm = Normalize(vmin=-4.6, vmax=4.6)

    fig = plt.figure(figsize=(7.99, 5.26), facecolor="#FFFFFF")

    # Main bubble matrix axes positioned 1:1 with original
    ax = fig.add_axes([0.155, 0.242, 0.548, 0.528])
    ax.set_facecolor("#FFFFFF")

    # Plot bubbles cleanly (background large muted dots first, foreground accent dots on top)
    records = _build_grid_data()
    for k1, k2, fc, size, _, zord in records:
        color = cmap(norm(fc))
        ax.scatter(
            [k1], [k2],
            s=size,
            color=[color],
            edgecolors="none",
            alpha=0.95,
            zorder=zord,
        )

    # Highlighted grid-coordinate annotations matching original positions
    ax.text(18.62, 3.92, "20:4", color=low_col, fontsize=13.5, ha="center", va="center", fontweight="normal")
    ax.text(23.38, 3.92, "22:4", color=low_col, fontsize=13.5, ha="center", va="center", fontweight="normal")

    # Upper-left concise subtitle inside axes area
    ax.text(
        16.5, 6.65,
        "主导子集分布\n(A / B / C / D 组)",
        color=ink,
        fontsize=13.5,
        ha="center",
        va="center",
        linespacing=1.35,
    )

    # Axis limits, ticks, and open L-spines
    ax.set_xlim(13.0, 25.0)
    ax.set_ylim(-1.6, 8.0)

    ax.set_xticks(np.arange(13, 26, 1))
    ax.set_yticks([0, 2, 4, 6, 8])

    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.95, colors=ink, labelsize=13.2, pad=5)

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_linewidth(0.95)
    ax.spines["left"].set_color(ink)
    ax.spines["bottom"].set_color(ink)

    ax.set_xlabel("主参数阶数", fontsize=15.0, color=ink, labelpad=8)
    ax.set_ylabel("次参数阶数", fontsize=15.0, color=ink, labelpad=10)

    # Panel label 'j' at top-left matching original
    fig.text(0.064, 0.875, "j", fontsize=22, fontweight="bold", color=ink, ha="left", va="center")

    # Right vertical diverging colorbar with inward double-sided ticks
    cax = fig.add_axes([0.798, 0.242, 0.049, 0.528])
    sm = mpl.cm.ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cb = fig.colorbar(sm, cax=cax, orientation="vertical")
    cb.set_ticks([-4, -2, 0, 2, 4])
    cb.ax.tick_params(
        axis="y",
        which="major",
        direction="in",
        left=True,
        right=True,
        labelright=True,
        labelleft=False,
        length=4.5,
        width=0.9,
        colors=ink,
        labelsize=13.0,
        pad=6,
    )
    cb.outline.set_linewidth(0.95)
    cb.outline.set_edgecolor(ink)
    cb.set_label(r"$\log_2\mathrm{FC}$", fontsize=15.0, color=ink, rotation=270, labelpad=19)

    # Top and bottom bipolar captions around colorbar
    fig.text(0.8225, 0.842, "基准组\n偏高", color=high_col, fontsize=13.8, ha="center", va="center", linespacing=1.2)
    fig.text(0.8225, 0.158, "实验组\n偏高", color=low_col, fontsize=13.8, ha="center", va="center", linespacing=1.2)

    out_path = os.environ.get("NMA_FIG_OUT_PNG") or (sys.argv[1] if len(sys.argv) > 1 else "out.png")
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=240, bbox_inches="tight", pad_inches=0.28, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
