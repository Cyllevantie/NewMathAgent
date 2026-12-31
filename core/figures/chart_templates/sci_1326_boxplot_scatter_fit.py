import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.patches import FancyArrowPatch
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
    """Return 8 discrete series colors, switching cleanly in theme-recolor mode."""
    orig = [
        "#8DBFE4",  # 1: light blue
        "#4874A5",  # 2: dark blue
        "#F8B87E",  # 3: light orange
        "#E97E28",  # 4: dark orange
        "#D2A1C7",  # 5: light lavender-pink
        "#A66695",  # 6: dark mauve-purple
        "#82C36C",  # 7: light green
        "#559245",  # 8: dark green
    ]
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if pal:
            return [pal[i % len(pal)] for i in range(8)]
    return orig


def _tint_rgb(hex_color, mix_white=0.48):
    rgb = np.array(mcolors.to_rgb(hex_color))
    return tuple(rgb * (1.0 - mix_white) + mix_white)


# Synthesized 8-group distributions matching reference panel quantiles & scatter points
DATA = {
    "簇群 A": [
        [0.370, 0.390, 0.508, 0.598, 0.618, 0.635, 0.648, 0.672, 0.702, 0.728, 0.782],
        [0.562, 0.580, 0.608, 0.648, 0.680, 0.700, 0.722, 0.742, 0.762, 0.804],
        [0.318, 0.352, 0.402, 0.448, 0.502, 0.598, 0.688, 0.718, 0.730, 0.752, 0.782, 0.818],
        [0.470, 0.492, 0.632, 0.652, 0.668, 0.682, 0.702, 0.722, 0.748, 0.836, 0.860],
        [0.002, 0.052, 0.398, 0.432, 0.462, 0.490, 0.538, 0.578, 0.728, 0.840],
        [0.002, 0.488, 0.504, 0.538, 0.560, 0.602, 0.640, 0.698, 0.800],
        [0.032, 0.670, 0.680, 0.690, 0.702, 0.730, 0.750, 0.772],
        [0.438, 0.732, 0.742, 0.762, 0.780, 0.798, 0.812, 0.830],
    ],
    "簇群 B": [
        [0.020, 0.042, 0.072, 0.118, 0.178, 0.200, 0.222, 0.252, 0.272, 0.300],
        [0.020, 0.058, 0.070, 0.082, 0.098, 0.118, 0.142, 0.178, 0.218, 0.240],
        [0.005, 0.012, 0.020, 0.032, 0.062, 0.100, 0.132, 0.178, 0.232, 0.390, 0.578],
        [0.030, 0.042, 0.052, 0.082, 0.118, 0.150, 0.182, 0.242, 0.292, 0.382, 0.518],
        [0.010, 0.022, 0.042, 0.060, 0.082, 0.100, 0.402, 0.502, 0.822],
        [0.002, 0.020, 0.030, 0.052, 0.092, 0.150, 0.362, 0.468],
        [0.002, 0.112, 0.122, 0.140, 0.150, 0.180, 0.202, 0.252],
        [0.020, 0.040, 0.068, 0.082, 0.108, 0.142, 0.170, 0.222],
    ],
    "簇群 C": [
        [0.000, 0.005, 0.010, 0.019, 0.024, 0.029, 0.034, 0.039, 0.045, 0.055, 0.114, 0.140],
        [0.015, 0.021, 0.026, 0.030, 0.034, 0.036, 0.038, 0.041, 0.045, 0.059, 0.122],
        [0.005, 0.010, 0.015, 0.020, 0.026, 0.031, 0.036, 0.043, 0.055, 0.085],
        [0.005, 0.010, 0.015, 0.020, 0.026, 0.033, 0.045, 0.060, 0.070, 0.084, 0.094],
        [0.000, 0.002, 0.008, 0.012, 0.015, 0.020, 0.026, 0.094, 0.157, 0.236],
        [0.000, 0.004, 0.010, 0.018, 0.027, 0.036, 0.044, 0.050, 0.178],
        [0.000, 0.008, 0.012, 0.015, 0.020, 0.025, 0.032, 0.042],
        [0.010, 0.030, 0.035, 0.045, 0.055, 0.070, 0.078, 0.294],
    ],
    "簇群 D": [
        [0.020, 0.050, 0.070, 0.092, 0.112, 0.130, 0.152, 0.180, 0.200, 0.282, 0.368, 0.470],
        [0.050, 0.062, 0.082, 0.102, 0.148, 0.170, 0.192, 0.212, 0.240, 0.280],
        [0.012, 0.032, 0.052, 0.072, 0.102, 0.132, 0.172, 0.212, 0.282, 0.378, 0.528, 0.568, 0.610],
        [0.002, 0.020, 0.030, 0.050, 0.070, 0.090, 0.120, 0.152, 0.258],
        [0.020, 0.032, 0.052, 0.082, 0.122, 0.152, 0.352, 0.442, 0.472, 0.492],
        [0.010, 0.015, 0.022, 0.042, 0.062, 0.142, 0.348, 0.422, 1.000],
        [0.060, 0.064, 0.070, 0.075, 0.082, 0.102, 0.142, 0.170, 0.962],
        [0.010, 0.030, 0.040, 0.052, 0.060, 0.075, 0.092, 0.102, 0.240],
    ],
}

BOXES = [
    [(0.51,.61,.64,.70,.78),(.56,.59,.69,.73,.81),(.32,.45,.68,.72,.82),
     (.63,.64,.67,.71,.76),(.40,.41,.47,.55,.73),(.49,.50,.56,.67,.80),
     (.67,.67,.69,.75,.77),(.73,.73,.78,.80,.82)],
    [(.01,.06,.19,.26,.29),(.01,.06,.10,.16,.24),(.01,.02,.10,.22,.39),
     (.03,.05,.15,.29,.52),(.01,.04,.07,.50,.82),(.00,.02,.09,.31,.47),
     (.11,.11,.14,.18,.25),(.02,.06,.10,.15,.22)],
    [(0,.017,.033,.043,.055),(.015,.029,.035,.041,.059),(.005,.016,.03,.044,.085),
     (.005,.016,.032,.066,.094),(0,.013,.018,.093,.157),(0,.009,.026,.046,.05),
     (0,.012,.021,.031,.042),(.01,.031,.052,.076,.078)],
    [(.02,.066,.12,.20,.37),(.05,.067,.19,.21,.28),(.01,.071,.13,.29,.61),
     (0,.03,.08,.13,.26),(.02,.025,.12,.44,.49),(.01,.012,.065,.34,.42),
     (.06,.065,.088,.15,.17),(.01,.03,.06,.09,.10)]
]

PANEL_SPECS = [
    ("簇群 A", [0.0, 0.5, 1.0], (-0.06, 1.0), (6, 7, 0.935, 0.028, "0.1;", "0.4")),
    ("簇群 B", [0.0, 0.3, 0.6, 0.9], (-0.06, 0.95), None),
    ("簇群 C", [0.0, 0.1, 0.2, 0.3], (-0.02, 0.32), (6, 7, 0.305, 0.009, "0.1;", "0.4")),
    ("簇群 D", [0.0, 0.5, 1.0], (-0.06, 1.095), (2, 3, 0.74, 0.030, "0.099;", "0.4")),
]


def main():
    colors = _resolve_colors()
    is_recolor = bool(os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"))
    sig_color = "#C4161C" if not is_recolor else colors[3]

    # Exact aspect ratio 1297 / 849 = 1.5277
    fig = plt.figure(figsize=(9.17, 6.0), facecolor="#FFFFFF")

    # Panel positions matching reference layout (left, bottom, width, height)
    rects = [
        [0.18, 0.52, 0.337, 0.385],  # Top-left
        [0.609, 0.52, 0.35, 0.385],  # Top-right
        [0.183, 0.071, 0.351, 0.362],  # Bottom-left
        [0.609, 0.071, 0.35, 0.362],  # Bottom-right
    ]

    for idx, ((title, yticks, ylim, annot), rect) in enumerate(zip(PANEL_SPECS, rects)):
        ax = fig.add_axes(rect)
        ax.set_facecolor("#FFFFFF")
        groups = DATA[title]
        positions = np.arange(len(groups))

        # Box and whisker locations estimated separately from visible points.
        stats = [dict(zip(("whislo", "q1", "med", "q3", "whishi"), row))
                 for row in BOXES[idx]]
        bp = ax.bxp(stats, positions=positions, widths=0.70, patch_artist=True,
                    showfliers=False, showcaps=False, zorder=2)

        for i in range(len(groups)):
            c = colors[i]
            fc = _tint_rgb(c, mix_white=0.50 if not is_recolor else 0.30)

            bp["boxes"][i].set_facecolor(fc)
            bp["boxes"][i].set_edgecolor(c)
            bp["boxes"][i].set_linewidth(2.3)

            bp["medians"][i].set_color(c)
            bp["medians"][i].set_linewidth(2.3)

            for w_idx in (2 * i, 2 * i + 1):
                bp["whiskers"][w_idx].set_color(c)
                bp["whiskers"][w_idx].set_linewidth(2.1)

            # Overlaid centered scatter dots (including outliers)
            ys = np.asarray(groups[i], dtype=float)
            xs = np.full_like(ys, i, dtype=float)
            ax.scatter(
                xs,
                ys,
                s=63,
                color=c,
                alpha=0.92,
                edgecolors="none",
                zorder=3,
                clip_on=False,
            )

        # Panel title (centered cleanly inside top area, matching reference)
        ax.set_title(
            title,
            fontsize=17,
            fontweight="normal",
            color="#111111",
            pad=-3,
            loc="center",
        )

        # Axes styling
        ax.set_xlim(-0.62, 7.62)
        ax.set_ylim(*ylim)
        ax.set_xticks(positions)
        ax.set_xticklabels([])
        ax.set_yticks(yticks)
        ax.set_yticklabels([f"{y:.1f}" for y in yticks], fontsize=19, color="#111111")

        ax.tick_params(axis="x", which="major", direction="out", length=5.0, width=2.1, colors="#111111", pad=3)
        ax.tick_params(axis="y", which="major", direction="out", length=5.0, width=2.1, colors="#111111", pad=4)

        if idx == 0:
            ax.set_yticks([0.25, 0.75], minor=True)
            ax.tick_params(axis="y", which="minor", length=4, width=2.1)
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.spines["left"].set_linewidth(2.2)
        ax.spines["bottom"].set_linewidth(2.2)
        ax.spines["left"].set_color("#111111")
        ax.spines["bottom"].set_color("#111111")

        # Y-axis label on left column only
        if idx in (0, 2):
            ax.set_ylabel("占比", fontsize=17, color="#111111", labelpad=8)

        # Statistical bracket & dual-color p-value text
        if annot is not None:
            x1, x2, y_bar, h_tick, txt_black, txt_red = annot
            ax.plot(
                [x1, x1, x2, x2],
                [y_bar, y_bar + h_tick, y_bar + h_tick, y_bar],
                color="#111111",
                linewidth=2.0,
                clip_on=False,
                zorder=4,
            )
            x_mid = 0.5 * (x1 + x2)
            y_txt = y_bar + h_tick + (ylim[1] - ylim[0]) * 0.005
            ax.text(
                x_mid - 0.06,
                y_txt,
                txt_black,
                ha="right",
                va="bottom",
                fontsize=18,
                color="#111111",
                clip_on=False,
            )
            ax.text(
                x_mid + 0.06,
                y_txt,
                txt_red,
                ha="left",
                va="bottom",
                fontsize=18,
                fontweight="medium",
                color=sig_color,
                clip_on=False,
            )

    # Top-left bold panel letter C
    fig.text(
        0.048,
        0.945,
        "C",
        fontsize=32,
        fontweight="bold",
        color="#0A0A0A",
        ha="left",
        va="top",
    )

    # Subtle bottom-left directional arrow drawn geometrically (zero glyph dependency)
    arrow = FancyArrowPatch(
        (0.036, 0.145),
        (0.088, 0.145),
        transform=fig.transFigure,
        arrowstyle="-|>,head_length=5.5,head_width=3.8",
        linewidth=1.9,
        color="#111111",
        mutation_scale=1.2,
    )
    fig.add_artist(arrow)

    # Ensure outer canvas keeps exact AR=1.528 even under bbox_inches="tight"
    # Invisible corner anchors lock figure bounds accurately
    fig.add_artist(plt.Line2D([0.002, 0.998], [0.002, 0.002], transform=fig.transFigure, alpha=0.0))
    fig.add_artist(plt.Line2D([0.002, 0.998], [0.998, 0.998], transform=fig.transFigure, alpha=0.0))

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
