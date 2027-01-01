import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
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


def _is_recolor_mode() -> bool:
    return any(
        os.environ.get(k, "").strip()
        for k in ("NMA_FIG_PALETTE", "NMA_FIG_CUSTOM_COLORS", "NMA_FIG_CMAP")
    )


def _resolve_colors():
    default = {
        "dark": "#231F20",
        "gray_dot": "#A8A9AD",
        "teal_dot": "#659D9E",
        "pink_dot": "#D89094",
        "wedge": "#E49A99",
        "gray_text": "#9EA2A3",
        "teal_text": "#65A1A1",
        "pink_text": "#D89094",
        "bar_faces": ["#FFFFFF"] * 5,
        "bar_edges": ["#231F20"] * 5,
        "recolor": False,
    }
    if not _is_recolor_mode():
        return default

    pal = list(get_palette("auto"))
    if len(pal) < 4:
        pal = (pal * 4)[:4]
    c_ctrl = pal[2]
    c_base = pal[0]
    c_mod = pal[1]
    return {
        "dark": "#1F242B",
        "gray_dot": c_ctrl,
        "teal_dot": c_base,
        "pink_dot": c_mod,
        "wedge": c_mod,
        "gray_text": c_ctrl,
        "teal_text": c_base,
        "pink_text": c_mod,
        "bar_faces": [c_ctrl, c_base, c_mod, c_mod, c_mod],
        "bar_edges": [c_ctrl, c_base, c_mod, c_mod, c_mod],
        "recolor": True,
    }


def _hex_with_alpha(hex_color: str, alpha: float):
    rgb = matplotlib.colors.to_rgb(hex_color)
    return (*rgb, alpha)


def build_figure() -> plt.Figure:
    colors = _resolve_colors()
    dark = colors["dark"]
    recolor = colors["recolor"]

    # 3 panels, 5 groups each, 3 replicate observations per group
    # Horizontal offsets match natural cluster placement in the reference figure
    panels = [
        {
            "title": "指标 P1",
            "ylim": (0, 1500),
            "yticks": [0, 500, 1000, 1500],
            "values": [
                [92, 104, 104],
                [425, 760, 1010],
                [108, 186, 128],
                [265, 456, 428],
                [590, 655, 850],
            ],
            "offsets": [
                [-0.13, 0.01, 0.14],
                [0.0, 0.0, 0.0],
                [-0.15, 0.02, 0.15],
                [0.03, -0.14, 0.15],
                [-0.16, 0.15, 0.0],
            ],
        },
        {
            "title": "指标 K2",
            "ylim": (0, 1500),
            "yticks": [0, 500, 1000, 1500],
            "values": [
                [93, 104, 103],
                [530, 840, 1170],
                [72, 195, 115],
                [275, 536, 524],
                [660, 820, 980],
            ],
            "offsets": [
                [-0.14, 0.02, 0.13],
                [0.0, 0.0, 0.0],
                [-0.16, 0.01, 0.16],
                [0.02, -0.14, 0.14],
                [0.0, 0.0, 0.0],
            ],
        },
        {
            "title": "指标 T3",
            "ylim": (0, 2000),
            "yticks": [0, 500, 1000, 1500, 2000],
            "values": [
                [48, 154, 98],
                [605, 1135, 1630],
                [46, 115, 76],
                [465, 630, 770],
                [990, 1075, 1330],
            ],
            "offsets": [
                [-0.16, 0.01, 0.14],
                [0.0, 0.0, 0.0],
                [-0.15, 0.02, 0.15],
                [0.01, 0.0, 0.01],
                [-0.15, 0.16, 0.0],
            ],
        },
    ]

    dot_colors = [
        colors["gray_dot"],
        colors["teal_dot"],
        colors["pink_dot"],
        colors["pink_dot"],
        colors["pink_dot"],
    ]

    # Reference dimensions: 1512 x 789 (AR = 1.9163)
    fig = plt.figure(figsize=(9.58, 5.0), facecolor="#FFFFFF")

    # Manual axes placement to match exact proportions & clean whitespace
    bottom = 0.218
    height = 0.590
    width = 0.208
    lefts = [0.172, 0.458, 0.744]

    # Panel letter & cohort subtitle
    fig.text(
        0.036,
        0.916,
        "F",
        fontsize=21,
        fontweight="bold",
        color=dark,
        va="top",
        ha="left",
    )
    fig.text(
        0.128,
        0.908,
        "单元 C2",
        fontsize=16.0,
        fontweight="bold",
        color=dark,
        va="top",
        ha="left",
    )

    x_pos = np.arange(5, dtype=float)
    bar_width = 0.72

    for idx, pdata in enumerate(panels):
        ax = fig.add_axes([lefts[idx], bottom, width, height])
        ax.set_facecolor("#FFFFFF")

        vals_arr = [np.asarray(v, dtype=float) for v in pdata["values"]]
        means = np.array([v.mean() for v in vals_arr])
        sems = np.array([v.std(ddof=1) / np.sqrt(len(v)) for v in vals_arr])

        ymax = pdata["ylim"][1]

        # Bars
        for i in range(5):
            if recolor:
                fcolor = _hex_with_alpha(colors["bar_faces"][i], 0.34)
                ecolor = colors["bar_edges"][i]
            else:
                fcolor = "#FFFFFF"
                ecolor = dark
            ax.bar(
                x_pos[i],
                means[i],
                width=bar_width,
                facecolor=fcolor,
                edgecolor=ecolor,
                linewidth=2.0,
                zorder=2,
            )

        # Upper SEM error bars (drawn behind dots to match reference)
        for i in range(5):
            if sems[i] > ymax * 0.012:
                err_color = colors["bar_edges"][i] if recolor else dark
                ax.plot(
                    [x_pos[i], x_pos[i]],
                    [means[i], means[i] + sems[i]],
                    color=err_color,
                    linewidth=2.0,
                    solid_capstyle="butt",
                    zorder=2.5,
                )
                ax.plot(
                    [x_pos[i] - 0.145, x_pos[i] + 0.145],
                    [means[i] + sems[i], means[i] + sems[i]],
                    color=err_color,
                    linewidth=2.0,
                    solid_capstyle="butt",
                    zorder=2.5,
                )

        # Individual replicate scatter points
        for i in range(5):
            offs = np.asarray(pdata["offsets"][i], dtype=float)
            xs = x_pos[i] + offs
            ys = vals_arr[i]
            ax.scatter(
                xs,
                ys,
                s=168,
                facecolor=dot_colors[i],
                edgecolor=dark,
                linewidth=1.9,
                zorder=4,
                clip_on=False,
            )

        # Axes limits, ticks, spines
        ax.set_xlim(-0.62, 4.62)
        ax.set_ylim(pdata["ylim"])
        ax.set_yticks(pdata["yticks"])
        ax.set_yticklabels(
            [str(t) for t in pdata["yticks"]],
            fontsize=12.5,
            fontweight="bold",
            color=dark,
        )
        ax.set_xticks([])

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_color(dark)
        ax.spines["left"].set_linewidth(2.0)
        ax.spines["bottom"].set_color(dark)
        ax.spines["bottom"].set_linewidth(2.0)

        ax.tick_params(
            axis="y",
            which="major",
            direction="out",
            length=6.0,
            width=2.0,
            color=dark,
            pad=5,
        )
        ax.tick_params(axis="x", which="both", bottom=False, top=False, labelbottom=False)

        # Panel title
        ax.set_title(
            pdata["title"],
            fontsize=16.5,
            fontweight="bold",
            color=dark,
            pad=10,
        )

        # Y-axis label on first panel only
        if idx == 0:
            ax.set_ylabel(
                "相对响应 (%)",
                fontsize=16.5,
                fontweight="bold",
                color=dark,
                labelpad=8,
            )

        # Under-axis group labels (in axes x-data / y-axes transform)
        trans = ax.get_xaxis_transform()

        ax.text(
            0.30,
            -0.046,
            "对照",
            transform=trans,
            fontsize=12.8,
            fontweight="bold",
            color=colors["gray_text"],
            rotation=32,
            ha="right",
            va="top",
            rotation_mode="anchor",
            clip_on=False,
        )
        ax.text(
            1.30,
            -0.046,
            "激励",
            transform=trans,
            fontsize=12.8,
            fontweight="bold",
            color=colors["teal_text"],
            rotation=32,
            ha="right",
            va="top",
            rotation_mode="anchor",
            clip_on=False,
        )

        # Decreasing gradient wedge under the three modulated bars (x=2, 3, 4)
        wedge = Polygon(
            [(1.58, -0.104), (4.42, -0.104), (1.58, -0.038)],
            closed=True,
            transform=trans,
            facecolor=colors["wedge"],
            edgecolor="none",
            clip_on=False,
            zorder=3,
        )
        ax.add_patch(wedge)

        # Split-color label below wedge with clean gap to avoid bbox overlap
        ax.text(
            2.95,
            -0.136,
            "激励+",
            transform=trans,
            fontsize=12.8,
            fontweight="bold",
            color=dark,
            ha="right",
            va="top",
            clip_on=False,
        )
        ax.text(
            3.05,
            -0.136,
            r"调节$\mathbf{\Delta}$",
            transform=trans,
            fontsize=12.8,
            fontweight="bold",
            color=colors["pink_text"],
            ha="left",
            va="top",
            clip_on=False,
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
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
