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


def _resolve_colors(n_pairs: int = 4):
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or custom_env:
        pal = list(get_palette("auto"))
        if len(pal) < 2:
            pal = (pal * 4) if pal else ["#1F77B4", "#D62728", "#2CA02C", "#9467BD"]
        pair_colors = [pal[i % len(pal)] for i in range(n_pairs)]
        return {
            "recolor": True,
            "pairs": pair_colors,
            "accent": pal[0],
            "label": pal[1 % len(pal)],
            "spine": pal[0],
            "sig": pal[1 % len(pal)],
            "text": pal[0],
        }
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        pair_colors = [cmap(v) for v in np.linspace(0.20, 0.85, n_pairs)]
        return {
            "recolor": True,
            "pairs": pair_colors,
            "accent": cmap(0.22),
            "label": cmap(0.75),
            "spine": cmap(0.30),
            "sig": cmap(0.80),
            "text": cmap(0.25),
        }
    ink = "#111111"
    return {
        "recolor": False,
        "pairs": [ink] * n_pairs,
        "accent": ink,
        "label": ink,
        "spine": ink,
        "sig": ink,
        "text": ink,
    }


def _draw_slope_panel(
    ax,
    pairs,
    xticklabels,
    ylabel,
    ylim,
    sig_y,
    star_y,
    colors,
    line_lw=1.20,
    marker_sz=4.3,
):
    x_pos = np.array([0.0, 1.0])

    for i, (y0, y1) in enumerate(pairs):
        c = colors["pairs"][i]
        ax.plot(
            x_pos,
            [y0, y1],
            color=c,
            linewidth=line_lw,
            linestyle="-",
            solid_capstyle="round",
            zorder=2 + i * 0.01,
        )
        ax.scatter(
            x_pos,
            [y0, y1],
            s=marker_sz ** 2,
            color=c,
            edgecolors=c,
            linewidths=0.25,
            zorder=3 + i * 0.01,
        )

    # Significance bracket and asterisks
    ax.plot(
        [0.0, 1.0],
        [sig_y, sig_y],
        color=colors["sig"],
        linewidth=line_lw,
        solid_capstyle="butt",
        zorder=4,
    )
    ax.text(
        0.5,
        star_y,
        "**",
        color=colors["sig"],
        fontsize=15.0,
        fontweight="bold",
        ha="center",
        va="center",
        zorder=5,
    )

    ax.set_xlim(-0.52, 1.52)
    ax.set_ylim(ylim[0], ylim[1])
    ax.set_xticks(x_pos)
    ax.set_xticklabels(
        xticklabels,
        fontsize=12.5,
        color=colors["text"],
        rotation=38,
        ha="right",
        rotation_mode="anchor",
    )
    ax.set_yticks([0, 1, 2])
    ax.set_yticklabels(["0", "1", "2"], fontsize=13.5, color=colors["text"])

    ax.set_ylabel(
        ylabel,
        fontsize=12.8,
        color=colors["text"],
        labelpad=7.0,
        linespacing=1.22,
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    for sp_name in ("left", "bottom"):
        ax.spines[sp_name].set_color(colors["spine"])
        ax.spines[sp_name].set_linewidth(1.25)

    ax.tick_params(
        axis="both",
        which="major",
        direction="out",
        length=4.5,
        width=1.2,
        color=colors["spine"],
        pad=4.0,
    )
    ax.tick_params(axis="x", which="major", pad=3.5)


def build_figure():
    colors = _resolve_colors(n_pairs=4)

    # Panel O: Paired signal amplitude change (Persistent -> Added)
    pairs_o = [
        (1.41, 2.02),
        (1.01, 1.39),
        (0.61, 0.92),
        (0.50, 0.82),
    ]
    # Panel P: Paired local unit count within 5 um radius (Persistent -> Eliminated)
    pairs_p = [
        (1.63, 1.00),
        (1.30, 0.81),
        (1.28, 0.24),
        (1.00, 0.50),
    ]

    fig = plt.figure(figsize=(5.06, 4.22), facecolor="#FFFFFF")

    # Left panel (O) and right panel (P) positions matching reference geometry
    ax_o = fig.add_axes([0.275, 0.270, 0.215, 0.475])
    ax_p = fig.add_axes([0.700, 0.270, 0.215, 0.475])

    _draw_slope_panel(
        ax=ax_o,
        pairs=pairs_o,
        xticklabels=["持续态", "新增态"],
        ylabel="分支节点处各单元\n信号变化量 $\\Delta S/S$",
        ylim=(0.0, 2.46),
        sig_y=2.26,
        star_y=2.36,
        colors=colors,
    )

    _draw_slope_panel(
        ax=ax_p,
        pairs=pairs_p,
        xticklabels=["持续态", "消退态"],
        ylabel="半径 $5\\,\\mu\\mathrm{m}$ 内\n特征单元数量",
        ylim=(0.0, 2.00),
        sig_y=1.82,
        star_y=1.90,
        colors=colors,
    )

    # Bold panel letters O and P aligned with the reference layout
    fig.text(
        0.095,
        0.850,
        "O",
        fontsize=20.0,
        fontweight="bold",
        color=colors["label"],
        ha="left",
        va="center",
    )
    fig.text(
        0.525,
        0.850,
        "P",
        fontsize=20.0,
        fontweight="bold",
        color=colors["label"],
        ha="left",
        va="center",
    )

    return fig


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.30, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
