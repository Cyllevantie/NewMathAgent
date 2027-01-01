"""Standalone 1:1 matplotlib replication of d09140 (density distribution with threshold lines)."""

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.interpolate import PchipInterpolator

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


def _resolve_colors():
    """Return exact reference palette by default, or recolor cleanly under env overrides."""
    has_pal = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    has_cmap = bool(os.environ.get("NMA_FIG_CMAP"))
    if has_pal:
        pal = get_palette("auto")
        return {
            "line": pal[0],
            "fill": pal[0],
            "fill_alpha": 0.42,
            "thresh": pal[1] if len(pal) > 1 else pal[0],
            "ref": pal[2] if len(pal) > 2 else pal[0],
            "recolor": True,
        }
    if has_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return {
            "line": cmap(0.78),
            "fill": cmap(0.62),
            "fill_alpha": 0.45,
            "thresh": cmap(0.22),
            "ref": cmap(0.45),
            "recolor": True,
        }
    return {
        "line": "#1F77B4",
        "fill": "#C6DCEB",
        "fill_alpha": 1.0,
        "thresh": "#008000",
        "ref": "#7E8382",
        "recolor": False,
    }


def _build_density_curve():
    """Construct smooth probability density curve matching reference distribution profile."""
    # Anchor points in (x / 10000, relative density height)
    anchors = np.array(
        [
            [0.0000, 0.340],
            [0.0024, 0.959],
            [0.0068, 0.960],
            [0.0115, 0.770],
            [0.0169, 0.458],
            [0.0218, 0.407],
            [0.0266, 0.383],
            [0.0363, 0.390],
            [0.0460, 0.393],
            [0.0557, 0.403],
            [0.0620, 0.403],
            [0.0751, 0.397],
            [0.0896, 0.383],
            [0.1041, 0.363],
            [0.1186, 0.336],
            [0.1380, 0.298],
            [0.1600, 0.254],
            [0.1820, 0.217],
            [0.2060, 0.180],
            [0.2280, 0.149],
            [0.2490, 0.125],
            [0.2740, 0.105],
            [0.2950, 0.088],
            [0.3170, 0.075],
            [0.3410, 0.064],
            [0.3630, 0.054],
            [0.3850, 0.047],
            [0.4096, 0.041],
            [0.4310, 0.037],
            [0.4530, 0.034],
            [0.4770, 0.031],
            [0.4990, 0.027],
            [0.5210, 0.024],
            [0.5450, 0.024],
            [0.5670, 0.020],
            [0.6130, 0.017],
            [0.6560, 0.014],
            [0.7240, 0.014],
            [0.7700, 0.010],
            [0.8192, 0.007],
            [0.8650, 0.0045],
            [0.9200, 0.0018],
            [0.9750, 0.0002],
            [1.0000, 0.0000],
        ],
        dtype=float,
    )

    x_grid = np.linspace(0.0, 10000.0, 1200)
    interp = PchipInterpolator(anchors[:, 0] * 10000.0, anchors[:, 1])
    y_rel = np.clip(interp(x_grid), 0.0, None)

    # Normalize to a valid probability density function
    area = float(np.sum(0.5 * (y_rel[1:] + y_rel[:-1]) * np.diff(x_grid)))
    y_pdf = y_rel / area
    return x_grid, y_pdf


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    x_grid, y_pdf = _build_density_curve()

    # Exact aspect ratio matching 531 x 566 (AR=0.938)
    fig = plt.figure(figsize=(5.31, 5.66), facecolor="#FFFFFF")
    ax = fig.add_axes([0.155, 0.265, 0.755, 0.515], facecolor="#FFFFFF")

    # Filled density area and outline curve
    ax.fill_between(
        x_grid,
        0.0,
        y_pdf,
        color=colors["fill"],
        alpha=colors["fill_alpha"],
        linewidth=0.0,
        zorder=2,
    )
    ax.plot(
        x_grid,
        y_pdf,
        color=colors["line"],
        linewidth=1.1,
        zorder=3,
    )

    # Reference and primary threshold vertical dashed lines
    ref_lw = 1.6 if colors["recolor"] else 1.2
    thresh_lw = 1.9 if colors["recolor"] else 1.3
    for xv in (1024, 2048, 8192):
        ax.axvline(
            xv,
            color=colors["ref"],
            linestyle=(0, (3.2, 1.8)),
            linewidth=ref_lw,
            zorder=4,
        )
    ax.axvline(
        4096,
        color=colors["thresh"],
        linestyle=(0, (2.2, 1.3)),
        linewidth=thresh_lw,
        zorder=4.5,
    )

    # Axes limits and spines
    y_max = float(np.max(y_pdf)) / 0.960
    ax.set_xlim(0.0, 10000.0)
    ax.set_ylim(0.0, y_max)
    for side in ("top", "right", "bottom", "left"):
        ax.spines[side].set_visible(True)
        ax.spines[side].set_color("#2B2B2B")
        ax.spines[side].set_linewidth(0.95)

    # Ticks matching original (no y ticks, rotated x ticks without protruding marks or AABB overlap)
    ax.set_yticks([])
    xticks = [0, 1024, 2048, 4096, 8192]
    xlabels = ["0", "1,024", "2,048", "4,096", "8,192"]
    ax.set_xticks(xticks)
    ax.set_xticklabels(
        xlabels,
        rotation=64,
        ha="center",
        va="top",
        rotation_mode="default",
        fontsize=9.2,
        fontfamily="DejaVu Sans",
        color="#111111",
    )
    ax.tick_params(axis="x", length=0, pad=4)

    # Boxed threshold coverage annotation (opaque white background masks line behind it)
    anno_text = "(93% 的样本可被\n输入长度 4,096\n完整覆盖)"
    ax.text(
        0.625,
        0.752,
        anno_text,
        transform=ax.transAxes,
        ha="center",
        va="center",
        fontsize=12.0,
        linespacing=1.45,
        color="#111111",
        bbox=dict(
            boxstyle="square,pad=0.68",
            facecolor="#FFFFFF",
            edgecolor="#141414",
            linewidth=1.25,
        ),
        zorder=6,
    )

    # Titles and axis labels (Chinese-localized & domain-desensitized)
    ax.set_title(
        "单样本检出特征数\n（基准语料库-104M）",
        fontsize=14.5,
        linespacing=1.25,
        pad=10,
        color="#111111",
    )
    ax.set_ylabel("密度", fontsize=14.5, labelpad=8, color="#111111")
    ax.set_xlabel("单样本检出特征数", fontsize=14.5, labelpad=11, color="#111111")

    # Panel label 'd' in upper-left corner matching original layout
    fig.text(
        0.075,
        0.922,
        "d",
        fontsize=23,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
    )

    # Preserve exact 531x566 figure geometry with clean white padding
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.25, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
