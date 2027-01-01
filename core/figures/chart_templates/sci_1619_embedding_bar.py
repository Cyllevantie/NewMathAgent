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


def _resolve_colors():
    default_colors = ["#8F4E12", "#F39000", "#337EC1", "#9D77B0"]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    pal_name = os.environ.get("NMA_FIG_PALETTE", "").strip()
    custom_colors = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    if pal_name or custom_colors:
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return pal[:4]
        return (pal * 4)[:4]
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [cmap(v) for v in (0.18, 0.42, 0.66, 0.88)]
    return default_colors


def main():
    categories = [
        "对照",
        "A1",
        "B4",
        "B5",
        "C1",
        "D2",
        "E2",
        "F1",
        "G9",
    ]

    panels = [
        {
            "title": "亚群 A（初态）",
            "values": [7.5, 6.4, 11.2, 8.0, 2.0, 12.4, 9.1, 31.2, 4.0],
            "baseline": 7.8,
            "ylim": (0, 40),
            "yticks": [0, 10, 20, 30, 40],
        },
        {
            "title": "亚群 B（终态）",
            "values": [22.9, 10.0, 22.2, 8.0, 34.4, 23.6, 22.0, 11.2, 8.6],
            "baseline": 22.9,
            "ylim": (0, 40),
            "yticks": [0, 10, 20, 30, 40],
        },
        {
            "title": "亚群 C（过渡/效能/活跃态）",
            "values": [18.9, 20.6, 13.7, 24.4, 18.4, 13.9, 18.8, 12.0, 25.0],
            "baseline": 18.9,
            "ylim": (0, 30),
            "yticks": [0, 10, 20, 30],
        },
        {
            "title": "亚群 D（滞留态）",
            "values": [13.5, 28.2, 42.2, 9.4, 10.2, 33.0, 7.5, 19.5, 15.0],
            "baseline": 13.5,
            "ylim": (0, 60),
            "yticks": [0, 20, 40, 60],
        },
    ]

    colors = _resolve_colors()
    x = np.arange(len(categories))

    fig, axes = plt.subplots(2, 2, figsize=(10.0, 8.30), facecolor="#FFFFFF")
    fig.subplots_adjust(
        left=0.175,
        right=0.975,
        bottom=0.115,
        top=0.925,
        wspace=0.255,
        hspace=0.45,
    )

    for ax, spec, color in zip(axes.flat, panels, colors):
        ax.set_facecolor("#FFFFFF")
        ax.bar(
            x,
            spec["values"],
            width=0.56,
            color=color,
            edgecolor="#1A1A1A",
            linewidth=1.75,
            zorder=3,
        )
        ax.axhline(
            spec["baseline"],
            color="#1A1A1A",
            linestyle=(0, (3.2, 2.8)),
            linewidth=1.75,
            zorder=4,
        )

        ax.set_xlim(-0.72, len(categories) - 0.28)
        ax.set_ylim(*spec["ylim"])
        ax.set_yticks(spec["yticks"])
        ax.set_xticks(x)
        ax.set_xticklabels(
            categories,
            rotation=45,
            ha="right",
            va="top",
            rotation_mode="anchor",
            fontsize=11.5,
            color="#111111",
        )

        ax.tick_params(
            axis="y",
            which="major",
            direction="out",
            length=8.0,
            width=1.9,
            labelsize=16.5,
            colors="#111111",
            pad=6,
        )
        ax.tick_params(
            axis="x",
            which="major",
            direction="out",
            length=8.0,
            width=1.9,
            colors="#111111",
            pad=4,
        )

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(1.95)
        ax.spines["left"].set_color("#111111")
        ax.spines["bottom"].set_linewidth(1.95)
        ax.spines["bottom"].set_color("#111111")

        ax.text(
            0.055,
            0.975,
            spec["title"],
            transform=ax.transAxes,
            ha="left",
            va="top",
            fontsize=15.5,
            color="#111111",
            zorder=5,
        )

    fig.text(
        0.032,
        0.955,
        "F",
        fontsize=34,
        fontweight="bold",
        color="#111111",
        ha="left",
        va="top",
    )
    fig.text(
        0.072,
        0.525,
        "长周期工况中各亚群占比 (%)",
        rotation=90,
        ha="center",
        va="center",
        fontsize=18.5,
        color="#111111",
    )

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.18, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
