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
    recolor = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if recolor:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        return {
            "bar_left": pal[0],
            "bar_right": pal[1],
            "err": pal[2],
            "edge": "#1F2428",
            "zero": pal[1],
            "spine": "#1F2428",
            "text": "#1F2428",
            "pval": pal[1],
        }
    return {
        "bar_left": "#DCEAF0",
        "bar_right": "#394649",
        "err": "#898989",
        "edge": "#111111",
        "zero": "#111111",
        "spine": "#111111",
        "text": "#000000",
        "pval": "#111111",
    }


def build_figure():
    colors = _resolve_colors()

    panels = [
        {
            "title": "核心区",
            "means": np.array([0.127, -0.068]),
            "errs": np.array([0.008, 0.007]),
            "xlabels": ["特征项\n(n=1,033)", "其他项\n(n=1,544)"],
            "pval": "p = 5.8e-62",
            "pval_y": 0.155,
        },
        {
            "title": "聚合区",
            "means": np.array([0.174, -0.004]),
            "errs": np.array([0.015, 0.005]),
            "xlabels": ["特征项\n(n=253)", "其他项\n(n=2,250)"],
            "pval": "p = 1.8e-22",
            "pval_y": 0.200,
        },
        {
            "title": "外围区",
            "means": np.array([0.062, -0.089]),
            "errs": np.array([0.010, 0.005]),
            "xlabels": ["特征项\n(n=364)", "其他项\n(n=1,696)"],
            "pval": "p = 2.3e-30",
            "pval_y": 0.095,
        },
    ]

    fig, axes = plt.subplots(1, 3, figsize=(5.48, 6.0), sharey=True)
    fig.patch.set_facecolor("#FFFFFF")
    fig.subplots_adjust(left=0.235, right=0.955, bottom=0.315, top=0.675, wspace=0.30)

    x_pos = np.array([0.0, 1.0])
    bar_width = 0.78
    yticks = [-0.1, 0.0, 0.1, 0.2]

    for idx, (ax, pdata) in enumerate(zip(axes, panels)):
        ax.set_facecolor("#FFFFFF")

        ax.bar(
            x_pos[0],
            pdata["means"][0],
            width=bar_width,
            color=colors["bar_left"],
            edgecolor=colors["edge"],
            linewidth=1.1,
            zorder=3,
        )
        ax.bar(
            x_pos[1],
            pdata["means"][1],
            width=bar_width,
            color=colors["bar_right"],
            edgecolor=colors["edge"],
            linewidth=1.1,
            zorder=3,
        )

        # Horizontal zero baseline across full panel width
        ax.axhline(0.0, color=colors["zero"], linewidth=2.2, zorder=4)

        # Error bars on top
        ax.errorbar(
            x_pos,
            pdata["means"],
            yerr=pdata["errs"],
            fmt="none",
            ecolor=colors["err"],
            elinewidth=2.6,
            capsize=8.0,
            capthick=2.5,
            zorder=5,
        )

        # Significance annotation
        ax.text(
            0.5,
            pdata["pval_y"],
            pdata["pval"],
            ha="center",
            va="bottom",
            fontsize=10.5,
            color=colors["pval"],
            clip_on=False,
            zorder=6,
        )

        # Panel title placed well above p-value line
        ax.set_title(
            pdata["title"],
            fontsize=16.5,
            fontweight="normal",
            color=colors["text"],
            pad=20,
        )

        ax.set_xlim(-0.56, 1.56)
        ax.set_ylim(-0.112, 0.205)
        ax.set_yticks(yticks)
        ax.set_xticks(x_pos)
        ax.set_xticklabels(
            pdata["xlabels"],
            rotation=90,
            ha="center",
            va="top",
            fontsize=11.5,
            color=colors["text"],
            linespacing=1.22,
        )

        ax.tick_params(
            axis="x",
            direction="out",
            length=6.5,
            width=1.7,
            color=colors["spine"],
            pad=6,
        )
        ax.tick_params(
            axis="y",
            direction="out",
            length=7.0,
            width=1.7,
            color=colors["spine"],
            pad=5,
            labelsize=11.5,
            labelcolor=colors["text"],
        )

        if idx > 0:
            ax.tick_params(axis="y", labelleft=False)

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(1.7)
        ax.spines["left"].set_color(colors["spine"])
        ax.spines["left"].set_bounds(-0.112, 0.202)
        ax.spines["bottom"].set_linewidth(1.7)
        ax.spines["bottom"].set_color(colors["spine"])

    # Shared y-axis label
    fig.text(
        0.075,
        0.495,
        "平均对数变化幅度",
        rotation=90,
        ha="center",
        va="center",
        fontsize=15.0,
        color=colors["text"],
    )

    # Shared x-axis label
    fig.text(
        0.595,
        0.068,
        "指标类别（参考基准定义）",
        ha="center",
        va="center",
        fontsize=15.0,
        color=colors["text"],
    )

    # Two-line main title
    fig.text(
        0.525,
        0.835,
        "综合评估模型\n预测响应均值",
        ha="center",
        va="center",
        fontsize=18.0,
        fontweight="bold",
        color=colors["text"],
        linespacing=1.22,
    )

    # Top-left panel tag
    fig.text(
        0.055,
        0.945,
        "B",
        ha="left",
        va="top",
        fontsize=24.0,
        fontweight="bold",
        color=colors["text"],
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
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.2, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
