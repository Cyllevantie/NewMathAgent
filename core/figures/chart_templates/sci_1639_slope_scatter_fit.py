import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors as mcolors
import matplotlib.pyplot as plt
import numpy as np
from scipy import stats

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


def _darken(color, factor=0.84):
    rgb = np.array(mcolors.to_rgb(color), dtype=float)
    return tuple(np.clip(rgb * factor, 0.0, 1.0))


def _resolve_colors():
    use_palette = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    use_cmap = bool(os.environ.get("NMA_FIG_CMAP", "").strip())
    if use_palette:
        pal = get_palette("auto")
        c_pre = pal[0]
        c_post = pal[1] if len(pal) > 1 else pal[0]
    elif use_cmap:
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        c_pre = cmap(0.2)
        c_post = cmap(0.8)
    else:
        c_pre = "#3E79C6"
        c_post = "#E60D09"
    return c_pre, c_post


def main():
    # Paired before/after scores matching the visual distribution, upper gap [181..219],
    # crossing slopes, and strong statistical shift (P < 0.0001).
    pairs = [
        # Top isolated flat pair
        (270, 274),
        # Upper-mid pre points sloping down into lower-mid post cluster
        (225, 174),
        (215, 144),
        # Rising pairs into upper post cluster (220..305)
        (178, 304),
        (164, 300),
        (140, 298),
        (150, 286),
        (124, 282),
        (116, 272),
        (132, 260),
        (108, 250),
        (96, 240),
        (86, 232),
        (68, 224),
        (54, 220),
        # Pairs connecting to lower post cluster (44..180)
        (190, 114),
        (184, 134),
        (170, 152),
        (158, 166),
        (146, 178),
        (128, 168),
        (110, 158),
        (100, 142),
        (90, 130),
        (74, 120),
        (112, 96),
        (62, 108),
        (48, 96),
        (40, 84),
        (34, 72),
        (28, 60),
        (24, 52),
        (44, 44),
        (52, 50),
        (36, 112),
        (58, 176),
    ]
    pre = np.array([p[0] for p in pairs], dtype=float)
    post = np.array([p[1] for p in pairs], dtype=float)

    _, p_val = stats.ttest_rel(post, pre)
    p_label = r"$P < 0.0001$" if p_val < 0.0001 else rf"$P = {p_val:.4f}$"

    c_pre, c_post = _resolve_colors()
    c_line = "#A7A7AB"
    c_ink = "#111111"

    fig, ax = plt.subplots(figsize=(4.65, 4.90), facecolor="#FFFFFF")
    fig.subplots_adjust(left=0.31, right=0.95, bottom=0.115, top=0.86)
    ax.set_facecolor("#FFFFFF")

    # Connecting gray lines behind scatter points
    for y0, y1 in zip(pre, post):
        ax.plot(
            [0.0, 1.0],
            [y0, y1],
            color=c_line,
            linewidth=1.30,
            solid_capstyle="round",
            zorder=1,
        )

    # Filled circular markers for Pre and Post
    ax.scatter(
        np.zeros_like(pre),
        pre,
        s=140,
        facecolor=c_pre,
        edgecolor=_darken(c_pre, 0.86),
        linewidth=0.55,
        zorder=3,
        clip_on=False,
    )
    ax.scatter(
        np.ones_like(post),
        post,
        s=140,
        facecolor=c_post,
        edgecolor=_darken(c_post, 0.86),
        linewidth=0.55,
        zorder=3,
        clip_on=False,
    )

    # Significance bracket and P-value annotation
    y_bot, y_top = 340.0, 355.0
    ax.plot(
        [0.0, 0.0, 1.0, 1.0],
        [y_bot, y_top, y_top, y_bot],
        color=c_ink,
        linewidth=1.45,
        solid_capstyle="butt",
        solid_joinstyle="miter",
        zorder=4,
    )
    ax.text(
        0.5,
        365.0,
        p_label,
        ha="center",
        va="bottom",
        fontsize=15.0,
        color=c_ink,
        zorder=5,
    )

    # Axes limits, ticks, and labels (Chinese-localized & domain-desensitized)
    ax.set_xlim(-0.52, 1.54)
    ax.set_ylim(0, 400)
    ax.set_xticks([0.0, 1.0])
    ax.set_xticklabels(["处理前", "处理后"], fontsize=17.5, color=c_ink)
    ax.set_yticks([0, 100, 200, 300, 400])
    ax.tick_params(axis="y", which="major", labelsize=17.5, colors=c_ink, width=1.45, length=6.0, pad=6)
    ax.tick_params(axis="x", which="major", width=1.45, length=6.0, pad=7, colors=c_ink)

    ax.set_ylabel("指标综合评分", fontsize=17.5, color=c_ink, labelpad=11)
    ax.set_title("实验队列 2", fontsize=19.0, color=c_ink, pad=16)

    # Spines: bottom and left only
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color(c_ink)
    ax.spines["left"].set_linewidth(1.45)
    ax.spines["bottom"].set_color(c_ink)
    ax.spines["bottom"].set_linewidth(1.45)

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.22, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
