import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.gridspec import GridSpec
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _darken(hex_color: str, factor: float = 0.68) -> tuple:
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _lighten(hex_color: str, mix_white: float = 0.42) -> tuple:
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple(np.clip(rgb * (1.0 - mix_white) + mix_white, 0.0, 1.0))


def _resolve_colors():
    default_lines = [
        "#68248E",  # purple
        "#1D3587",  # royal/navy blue
        "#388332",  # forest green
        "#F25C19",  # orange-red
        "#7D4D1C",  # dark brown
        "#CC1126",  # crimson red
    ]
    default_fills = [
        "#CAB4D0",  # lavender
        "#97AED6",  # periwinkle blue
        "#D5E6C5",  # sage green
        "#FED175",  # golden yellow
        "#C3A371",  # warm khaki/tan
        "#F49A92",  # coral/salmon
    ]

    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()

    if pal_env or cust_env:
        pal = get_palette("auto")
        if len(pal) < 6:
            pal = list(pal) + list(pal)
        lines = [_darken(pal[i], 0.65) for i in range(6)]
        fills = [_lighten(pal[i], 0.35) for i in range(6)]
        return lines, fills
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        xs = np.linspace(0.12, 0.88, 6)
        lines = [_darken(mcolors.to_hex(cmap(x)), 0.72) for x in xs]
        fills = [_lighten(mcolors.to_hex(cmap(x)), 0.35) for x in xs]
        return lines, fills
    return default_lines, default_fills


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    line_colors, fill_colors = _resolve_colors()

    x_pos = np.arange(5, dtype=float)
    x_labels = ["0", "6", "12", "24", "36"]

    # Six universal desensitized system-pathway time series (% relative to t=0 baseline = 100)
    # Heights match the exact reference vertical proportions (uniform ~43 px per 100 units).
    panels = [
        {
            "label": "循环调控",
            "y": np.array([100.0, 134.0, 146.0, 232.0, 300.0]),
            "err": np.array([1.5, 2.5, 3.0, 4.5, 5.5]),
            "ylim": (0.0, 344.0),
        },
        {
            "label": "渐进衰减",
            "y": np.array([100.0, 77.0, 75.0, 148.0, 314.0]),
            "err": np.array([1.5, 2.5, 3.0, 5.0, 13.0]),
            "ylim": (0.0, 342.0),
        },
        {
            "label": "跃迁释放",
            "y": np.array([100.0, 72.0, 68.0, 134.0, 180.0]),
            "err": np.array([1.5, 2.5, 3.0, 3.5, 4.0]),
            "ylim": (0.0, 200.0),
        },
        {
            "label": "失稳耗散",
            "y": np.array([100.0, 100.0, 128.0, 114.0, 106.0]),
            "err": np.array([1.5, 2.0, 5.0, 3.0, 2.5]),
            "ylim": (0.0, 172.0),
        },
        {
            "label": "阈值漂移",
            "y": np.array([100.0, 112.0, 128.0, 125.0, 124.0]),
            "err": np.array([6.0, 3.0, 7.0, 3.0, 3.0]),
            "ylim": (0.0, 177.0),
        },
        {
            "label": "累积响应",
            "y": np.array([100.0, 118.0, 121.0, 95.0, 100.0]),
            "err": np.array([5.5, 3.0, 14.0, 3.5, 5.0]),
            "ylim": (0.0, 165.0),
        },
    ]

    height_ratios = [p["ylim"][1] for p in panels]

    fig = plt.figure(figsize=(5.62, 7.16), facecolor="#FFFFFF")
    gs = GridSpec(
        nrows=len(panels),
        ncols=1,
        height_ratios=height_ratios,
        hspace=0.0,
        left=0.265,
        right=0.692,
        top=0.942,
        bottom=0.103,
    )

    outer_border = "#BEBEBE"
    inner_border = "#848286"
    dash_color = "#636363"

    axes = []
    for i, p in enumerate(panels):
        ax = fig.add_subplot(gs[i, 0])
        axes.append(ax)
        ax.set_facecolor("#FFFFFF")

        y = p["y"]
        err = p["err"]
        lc = line_colors[i]
        fc = fill_colors[i]

        # Filled area under curve down to y=0
        ax.fill_between(
            x_pos,
            0.0,
            y,
            color=fc,
            alpha=0.96,
            linewidth=0.0,
            zorder=1,
        )

        # Horizontal dashed baseline at 100%
        ax.axhline(
            100.0,
            color=dash_color,
            linestyle=(0, (4.2, 3.6)),
            linewidth=1.35,
            zorder=2,
        )

        # Connecting line
        ax.plot(
            x_pos,
            y,
            color=lc,
            linewidth=1.65,
            zorder=3,
        )

        # Error bars + hollow white-filled circle markers
        ax.errorbar(
            x_pos,
            y,
            yerr=err,
            fmt="o",
            color=lc,
            ecolor=lc,
            elinewidth=1.0,
            capsize=2.2,
            capthick=0.9,
            markersize=4.4,
            markerfacecolor="#FFFFFF",
            markeredgecolor=lc,
            markeredgewidth=1.45,
            zorder=4,
        )

        # Axis limits and ticks
        ax.set_xlim(-0.44, 4.38)
        ax.set_ylim(p["ylim"])
        ax.set_yticks([100.0])
        ax.set_yticklabels(["100"], fontsize=11.0, color="#1A1A1A")
        ax.tick_params(
            axis="y",
            which="major",
            length=4.0,
            width=1.0,
            color="#3A3A3A",
            pad=5.0,
            direction="out",
        )

        if i < len(panels) - 1:
            ax.set_xticks([])
            ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)
        else:
            ax.set_xticks(x_pos)
            ax.set_xticklabels(x_labels, fontsize=11.5, color="#1A1A1A")
            ax.tick_params(
                axis="x",
                which="major",
                length=0,
                pad=8.5,
            )

        # Spines: light gray outer frame, darker gray internal horizontal dividers
        ax.spines["left"].set_color(outer_border)
        ax.spines["left"].set_linewidth(1.3)
        ax.spines["right"].set_color(outer_border)
        ax.spines["right"].set_linewidth(1.3)

        if i == 0:
            ax.spines["top"].set_color(outer_border)
            ax.spines["top"].set_linewidth(1.3)
        else:
            ax.spines["top"].set_color(inner_border)
            ax.spines["top"].set_linewidth(1.3)

        if i == len(panels) - 1:
            ax.spines["bottom"].set_color(outer_border)
            ax.spines["bottom"].set_linewidth(1.3)
        else:
            ax.spines["bottom"].set_color(inner_border)
            ax.spines["bottom"].set_linewidth(1.3)

        # Ensure borders render cleanly over filled areas
        for sp in ax.spines.values():
            sp.set_zorder(10)

        # Right-side pathway label
        ax.text(
            1.065,
            0.50,
            p["label"],
            transform=ax.transAxes,
            ha="left",
            va="center",
            fontsize=12.5,
            color="#1A1A1A",
        )

    # Panel identifier 'a' (bold lowercase, top-left matching reference)
    fig.text(
        0.072,
        0.922,
        "a",
        ha="left",
        va="center",
        fontsize=24,
        fontweight="bold",
        color="#1A1A1A",
    )

    # Shared vertical y-axis title centered along the 6-panel stack
    fig.text(
        0.152,
        0.522,
        "稳态系统相对响应强度 (%)",
        ha="center",
        va="center",
        rotation=90,
        fontsize=12.2,
        color="#1A1A1A",
    )

    # Invisible padding anchor points so bbox_inches='tight' preserves native reference margins & aspect ratio
    fig.text(0.01, 0.985, " ", fontsize=1)
    fig.text(0.99, 0.015, " ", fontsize=1)

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.05, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
