import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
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


def resolve_colors():
    has_override = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_override:
        pal = get_palette("auto")
        if len(pal) >= 2:
            return pal[0], pal[1]
    return "#F4736B", "#02AEB3"


def build_figure():
    c_high, c_low = resolve_colors()

    panels = [
        {
            "title": "核心层响应",
            "high": np.array([1083.0, 1173.0, 1192.0]),
            "low": np.array([1000.0, 1008.0, 1010.0, 1012.0, 1034.0, 1045.0]),
            "jx_high": np.array([0.82, 0.94, 1.13]),
            "jx_low": np.array([2.09, 1.88, 2.02, 2.00, 1.86, 2.09]),
            "yticks": [1000, 1100, 1200],
            "ylim": (988.0, 1296.0),
            "bracket_y": 1246.0,
            "bracket_drop": 7.5,
        },
        {
            "title": "内部层响应",
            "high": np.array([1076.0, 1227.0, 1250.0]),
            "low": np.array([990.0, 1006.0, 1012.0, 1018.0, 1046.0, 1054.0]),
            "jx_high": np.array([1.18, 1.05, 1.03]),
            "jx_low": np.array([1.99, 1.98, 2.01, 1.99, 2.00, 2.18]),
            "yticks": [1000, 1100, 1200, 1300],
            "ylim": (972.0, 1330.0),
            "bracket_y": 1272.0,
            "bracket_drop": 8.5,
        },
        {
            "title": "界面层响应",
            "high": np.array([1147.0, 1167.0, 1175.0]),
            "low": np.array([1031.0, 1042.0, 1049.0, 1066.0, 1078.0, 1122.0]),
            "jx_high": np.array([1.13, 0.91, 0.99]),
            "jx_low": np.array([1.84, 2.03, 2.07, 2.04, 1.98, 1.85]),
            "yticks": [1050, 1100, 1150, 1200],
            "ylim": (1022.0, 1240.0),
            "bracket_y": 1205.0,
            "bracket_drop": 5.5,
        },
        {
            "title": "输出层响应",
            "high": np.array([816.0, 880.0, 1165.0]),
            "low": np.array([719.0, 731.0, 742.0, 746.0, 764.0, 862.0]),
            "jx_high": np.array([1.14, 1.10, 0.99]),
            "jx_low": np.array([2.10, 2.18, 2.02, 1.93, 1.96, 2.10]),
            "yticks": [700, 800, 900, 1000, 1100, 1200],
            "ylim": (694.0, 1272.0),
            "bracket_y": 1196.0,
            "bracket_drop": 14.0,
        },
    ]

    fig, axes = plt.subplots(
        1, 4, figsize=(10.2, 3.82), facecolor="#FFFFFF"
    )
    fig.subplots_adjust(left=0.118, right=0.972, bottom=0.162, top=0.778, wspace=0.335)

    for i, (ax, p) in enumerate(zip(axes, panels)):
        ax.set_facecolor("#FFFFFF")
        bp = ax.boxplot(
            [p["high"], p["low"]],
            positions=[1.0, 2.0],
            widths=0.65,
            patch_artist=True,
            showcaps=False,
            showfliers=False,
            whis=1.5,
            medianprops={"color": "#000000", "linewidth": 3.4, "solid_capstyle": "butt"},
            whiskerprops={"color": "#000000", "linewidth": 1.6, "solid_capstyle": "butt"},
            boxprops={"edgecolor": "#000000", "linewidth": 1.6},
            zorder=2,
        )
        for patch, color in zip(bp["boxes"], (c_high, c_low)):
            patch.set_facecolor(color)

        ax.scatter(
            p["jx_high"],
            p["high"],
            s=74,
            facecolor=c_high,
            edgecolor="#000000",
            linewidth=1.25,
            zorder=4,
            clip_on=False,
        )
        ax.scatter(
            p["jx_low"],
            p["low"],
            s=74,
            facecolor=c_low,
            edgecolor="#000000",
            linewidth=1.25,
            zorder=4,
            clip_on=False,
        )

        # Significance bracket and asterisk
        by = p["bracket_y"]
        bd = p["bracket_drop"]
        ax.plot(
            [1.0, 1.0, 2.0, 2.0],
            [by - bd, by, by, by - bd],
            color="#000000",
            linewidth=1.15,
            solid_capstyle="butt",
            zorder=3,
        )
        ax.text(
            1.5,
            by + (p["ylim"][1] - p["ylim"][0]) * 0.055,
            "*",
            ha="center",
            va="center",
            fontsize=20.5,
            fontweight="bold",
            fontfamily="DejaVu Sans",
            color="#000000",
        )

        ax.set_xlim(0.40, 2.60)
        ax.set_ylim(*p["ylim"])
        ax.set_xticks([])
        ax.set_yticks(p["yticks"])
        ax.tick_params(
            axis="y",
            direction="out",
            length=4.5,
            width=1.2,
            color="#000000",
            labelsize=12.5,
            pad=4.5,
        )
        ax.set_title(p["title"], fontsize=14.0, fontweight="medium", pad=11.0, color="#000000")

        for spine in ax.spines.values():
            spine.set_visible(True)
            spine.set_color("#000000")
            spine.set_linewidth(1.35)

        if i == 0:
            ax.set_ylabel(
                "分位数归一化信号强度\n（峰值阶段）",
                fontsize=13.5,
                color="#000000",
                labelpad=10.0,
                linespacing=1.28,
            )

    fig.text(0.022, 0.935, "C", fontsize=17.5, fontweight="bold", ha="left", va="top", color="#000000")

    legend_handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="none",
            markerfacecolor=c_high,
            markeredgecolor="none",
            markersize=9.5,
            label="高响应组",
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="none",
            markerfacecolor=c_low,
            markeredgecolor="none",
            markersize=9.5,
            label="低响应组",
        ),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.545, 0.032),
        ncol=2,
        frameon=False,
        fontsize=13.0,
        handletextpad=0.32,
        columnspacing=0.95,
    )

    return fig


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig = build_figure()
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.12, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
