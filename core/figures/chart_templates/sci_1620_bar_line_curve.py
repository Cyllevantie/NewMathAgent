# -*- coding: utf-8 -*-
"""1:1 replication of d09175 (Bar plot with overlaid scatter points & theoretical curve)."""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

_HERE = Path(__file__).resolve()
for _cand in (([_HERE.parents[3]] if len(_HERE.parents) >= 4 else []) + [_HERE.parents[2] / "nma_runtime"]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = [
    "Microsoft YaHei", "SimHei", "PingFang SC",
    "Noto Sans CJK SC", "WenQuanYi Micro Hei", "DejaVu Sans",
]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _hex_to_rgb(hex_color: str) -> np.ndarray:
    h = hex_color.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=float)


def _blend_with_white(hex_color: str, factor: float) -> tuple[float, float, float]:
    rgb = _hex_to_rgb(hex_color)
    return tuple((1.0 - factor) * 1.0 + factor * rgb)


def _resolve_colors() -> dict:
    has_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        dot_c = cmap(0.82)
        text_c = cmap(0.82)
        curve_c = cmap(0.18)
        bar_c = cmap(0.45)
        edge_c = "#2A2728"
        return {
            "bar": bar_c,
            "bar_edge": edge_c,
            "dot": dot_c,
            "label_red": text_c,
            "curve": curve_c,
            "formula": curve_c,
            "err": "#231F20",
            "text": "#1E1B1C",
        }

    if has_palette:
        pal = get_palette("auto")
        c0 = pal[0 % len(pal)]
        c1 = pal[1 % len(pal)]
        c2 = pal[2 % len(pal)]
        return {
            "bar": _blend_with_white(c2, 0.55),
            "bar_edge": "#2A2728",
            "dot": c0,
            "label_red": c0,
            "curve": c1,
            "formula": c1,
            "err": "#231F20",
            "text": "#1E1B1C",
        }

    # Default exact reference palette
    return {
        "bar": "#D1D1D3",
        "bar_edge": "#2B2829",
        "dot": "#E17464",
        "label_red": "#DC5A53",
        "curve": "#3D63AC",
        "formula": "#3D63AC",
        "err": "#231F20",
        "text": "#1C1A1B",
    }


def _build_data():
    rounds = np.array([2, 3, 4, 5, 6, 7, 8, 9], dtype=float)
    means = np.array([259, 233, 201, 155, 127, 103, 68, 41], dtype=float)
    # Error bar half-heights matching the original figure's lower/upper caps
    err_low = np.array([127, 97, 65, 37, 38, 51, 35, 21], dtype=float)
    err_high = np.array([127, 97, 66, 37, 39, 51, 35, 21], dtype=float)

    # Individual experimental observation points digitized to match exact visual scatter
    points = {
        2: [
            (-0.08, 152), (-0.01, 146), (-0.01, 241), (-0.01, 258),
        ],
        3: [
            (-0.15, 120), (0.00, 118), (0.03, 138), (-0.14, 171),
            (0.01, 168), (0.00, 240), (-0.01, 252), (-0.15, 279),
            (0.02, 279), (0.01, 344), (0.02, 354),
        ],
        4: [
            (0.00, 125), (-0.03, 132), (-0.01, 137), (0.01, 152),
            (0.00, 162), (0.01, 168), (-0.02, 173), (-0.05, 198),
            (0.01, 202), (0.02, 204), (0.07, 207), (0.00, 224),
            (0.00, 270), (0.01, 365),
        ],
        5: [
            (0.02, 94), (-0.14, 119), (0.02, 119), (-0.01, 141),
            (-0.14, 149), (0.02, 147), (0.08, 154), (0.02, 167),
            (-0.14, 187), (-0.01, 184), (0.02, 249),
        ],
        6: [
            (0.01, 68), (0.01, 83), (0.03, 100), (-0.03, 105),
            (0.02, 110), (-0.10, 113), (0.02, 116), (0.04, 121),
            (0.00, 128), (0.00, 135), (0.04, 142), (-0.12, 166),
            (-0.02, 167), (0.07, 164), (0.02, 216),
        ],
        7: [
            (-0.12, 60), (0.00, 60), (0.14, 61), (-0.09, 75),
            (0.02, 94), (-0.14, 100), (0.02, 98), (0.01, 105),
            (-0.09, 119), (-0.01, 116), (0.02, 130), (0.00, 152),
            (0.01, 251),
        ],
        8: [
            (-0.20, 46), (-0.10, 41), (0.00, 43), (0.12, 45),
            (-0.04, 52), (-0.02, 58), (-0.06, 63), (0.01, 71),
            (0.00, 79), (0.04, 86), (-0.02, 94), (0.01, 98),
            (0.00, 167),
        ],
        9: [
            (-0.12, 25), (0.02, 23), (0.13, 27), (-0.06, 31),
            (0.03, 33), (-0.04, 37), (0.02, 41), (-0.12, 43),
            (-0.01, 51), (0.02, 57),
        ],
    }
    return rounds, means, err_low, err_high, points


def make_figure() -> plt.Figure:
    colors = _resolve_colors()
    rounds, means, err_low, err_high, points = _build_data()

    fig = plt.figure(figsize=(5.60, 5.75), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.270, 0.195, 0.655, 0.635], facecolor="#FFFFFF")

    # Bars (touching edge-to-edge, width=1.0)
    ax.bar(
        rounds,
        means,
        width=1.0,
        color=colors["bar"],
        edgecolor=colors["bar_edge"],
        linewidth=1.05,
        zorder=2,
        align="center",
    )

    # Error bars
    ax.errorbar(
        rounds,
        means,
        yerr=np.vstack([err_low, err_high]),
        fmt="none",
        ecolor=colors["err"],
        elinewidth=1.05,
        capsize=6.5,
        capthick=1.05,
        zorder=3,
    )

    # Theoretical inverse scaling curve: v = (L / T0) * (1 / (0.019 n))
    x_fit = np.linspace(1.80, 9.48, 300)
    y_fit = 720.0 / x_fit
    ax.plot(
        x_fit,
        y_fit,
        color=colors["curve"],
        linewidth=5.8,
        linestyle=(0, (4.8, 1.85)),
        solid_capstyle="butt",
        dash_capstyle="butt",
        zorder=4,
    )

    # Scatter observation points overlaid
    sx, sy = [], []
    for r in rounds:
        for dx, yv in points[int(r)]:
            sx.append(r + dx)
            sy.append(yv)
    ax.scatter(
        sx,
        sy,
        s=22,
        color=colors["dot"],
        edgecolors="none",
        alpha=0.95,
        zorder=5,
    )

    # Integer value labels above each upper error bar cap
    for r, m, eh in zip(rounds, means, err_high):
        y_txt = m + eh + 9.5
        if int(r) == 2:
            y_txt = m + eh + 9.0
        elif int(r) == 9:
            y_txt = m + eh + 24.0
        ax.text(
            r,
            y_txt,
            f"{int(m)}",
            ha="center",
            va="bottom",
            fontsize=12.8,
            fontweight="bold",
            color=colors["text"],
            zorder=7,
            clip_on=False,
        )

    # Top-right annotations: data label + formula
    ax.text(
        6.80,
        412,
        "实验观测数据",
        ha="center",
        va="bottom",
        fontsize=15.8,
        fontweight="normal",
        color=colors["label_red"],
        zorder=7,
        clip_on=False,
    )
    ax.text(
        6.18,
        373,
        r"$v = \dfrac{L}{T_0}\ \dfrac{1}{0.019n}$",
        ha="center",
        va="center",
        fontsize=16.0,
        color=colors["formula"],
        zorder=7,
        clip_on=False,
    )

    # Axes limits, ticks, spines
    ax.set_xlim(1.0, 9.5)
    ax.set_ylim(0, 400)

    ax.set_xticks(rounds)
    ax.set_xticklabels([f"{int(r)}" for r in rounds], fontsize=15.5, color=colors["text"])
    ax.set_yticks([0, 100, 200, 300, 400])
    ax.set_yticklabels(["0", "100", "200", "300", "400"], fontsize=15.5, color=colors["text"])

    ax.tick_params(axis="both", which="major", direction="out", length=9.5, width=1.1, pad=7, color="#2B2829")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#2B2829")
    ax.spines["left"].set_linewidth(1.1)
    ax.spines["bottom"].set_color("#2B2829")
    ax.spines["bottom"].set_linewidth(1.1)

    # Axis labels
    ax.set_xlabel("迭代轮次", fontsize=16.5, color=colors["text"], labelpad=10)
    ax.set_ylabel(r"相波传播速度 ($\mu\mathrm{m\ min}^{-1}$)", fontsize=16.5, color=colors["text"], labelpad=12)

    # Panel label 'd' in figure coordinates
    fig.text(0.088, 0.878, "d", fontsize=26.0, fontweight="bold", color=colors["text"], ha="left", va="bottom")

    return fig


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = make_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF", pad_inches=0.22)
    plt.close(fig)


if __name__ == "__main__":
    main()
