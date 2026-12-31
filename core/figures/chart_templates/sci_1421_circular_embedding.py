import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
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
    default_colors = [
        "#D2D2D2",  # 初始稳态簇
        "#EFC37D",  # 早期激活簇
        "#C9ABCE",  # 前段转换簇
        "#050505",  # 后段转换簇
        "#0D62AC",  # 记忆留存簇
        "#B5342B",  # 终端输出簇
    ]
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return [cmap(v) for v in np.linspace(0.12, 0.88, 6)]
    if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip():
        pal = list(get_palette("auto"))
        if not pal:
            return default_colors
        return [pal[i % len(pal)] for i in range(6)]
    return default_colors


def main():
    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()

    labels = [
        "初始稳态簇",
        "早期激活簇",
        "前段转换簇",
        "后段转换簇",
        "记忆留存簇",
        "终端输出簇",
    ]

    # Order matches clockwise starting at 12 o'clock:
    # [初始稳态簇(gray), 早期激活簇(gold), 前段转换簇(lavender),
    #  后段转换簇(black), 记忆留存簇(blue), 终端输出簇(red)]
    # When plotting clockwise from 90 deg, we pass the 5 colored slices first,
    # followed by the large gray slice last so the colored block spans 12->3 o'clock.
    plot_order = [1, 2, 3, 4, 5, 0]
    ordered_colors = [colors[i] for i in plot_order]

    groups = [
        {
            "title": "基准组区域",
            "n_text": "$n =$\n5,336",
            # [gray, gold, lavender, black, blue, red]
            "pcts": [81.11, 5.33, 3.19, 3.19, 5.22, 1.94],
        },
        {
            "title": "扰动组区域",
            "n_text": "$n =$\n5,102",
            "pcts": [82.20, 4.30, 3.10, 2.50, 5.90, 2.00],
        },
        {
            "title": "目标聚集区",
            "n_text": "$n =$\n2,416",
            "pcts": [68.70, 2.50, 6.00, 1.80, 13.00, 8.00],
        },
    ]

    # Match reference aspect ratio 1185 x 466 (AR = 2.543)
    fig_w, fig_h = 10.17, 4.00
    fig = plt.figure(figsize=(fig_w, fig_h), facecolor="#FFFFFF")

    # Full-canvas transparent axes for panel label, comparison bars, and legend
    ax_ov = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax_ov.set_xlim(0.0, 1.0)
    ax_ov.set_ylim(0.0, 1.0)
    ax_ov.axis("off")

    # Subtle white corner anchors to preserve exact canvas bounding box & AR
    ax_ov.plot([0.005, 0.995], [0.005, 0.995], color="#FFFFFF", lw=0.1, alpha=0.01)

    # Panel label 'a' at top-left
    ax_ov.text(
        0.038,
        0.928,
        "a",
        fontsize=22,
        fontweight="bold",
        color="#000000",
        ha="left",
        va="top",
        fontfamily="DejaVu Sans",
    )

    # Donut geometry: equal square axes in physical inches
    donut_diam_in = 2.14
    donut_w = donut_diam_in / fig_w
    donut_h = donut_diam_in / fig_h
    cy = 0.460
    y0 = cy - donut_h / 2.0
    centers_x = [0.148, 0.376, 0.604]

    for cx, grp in zip(centers_x, groups):
        ax = fig.add_axes([cx - donut_w / 2.0, y0, donut_w, donut_h])
        ax.set_aspect("equal")
        vals = [grp["pcts"][i] for i in plot_order]
        ax.pie(
            vals,
            colors=ordered_colors,
            startangle=90,
            counterclock=False,
            radius=1.0,
            wedgeprops=dict(width=0.55, edgecolor="#FFFFFF", linewidth=1.7, antialiased=True),
        )
        ax.set_xlim(-1.04, 1.04)
        ax.set_ylim(-1.04, 1.04)
        ax.axis("off")

        # Center sample size label
        ax.text(
            0.0,
            0.0,
            grp["n_text"],
            ha="center",
            va="center",
            fontsize=13.5,
            color="#111111",
            linespacing=1.18,
        )

        # Group title above donut (placed in overlay axes for clean spacing)
        ax_ov.text(
            cx,
            y0 + donut_h + 0.032,
            grp["title"],
            ha="center",
            va="bottom",
            fontsize=14.8,
            color="#111111",
        )

    # Significance comparison bars below donuts
    line_color = "#1A1A1A"
    line_lw = 1.10

    # Short bar: group 0 vs group 1
    x0_l, x1_l = 0.214, 0.310
    y_short = 0.165
    ax_ov.plot([x0_l, x1_l], [y_short, y_short], color=line_color, lw=line_lw, solid_capstyle="butt")
    ax_ov.text(
        (x0_l + x1_l) / 2.0,
        y_short + 0.014,
        "$P = 0.22$",
        ha="center",
        va="bottom",
        fontsize=13.5,
        color="#111111",
    )

    # Short bar: group 1 vs group 2
    x0_r, x1_r = 0.442, 0.538
    ax_ov.plot([x0_r, x1_r], [y_short, y_short], color=line_color, lw=line_lw, solid_capstyle="butt")
    ax_ov.text(
        (x0_r + x1_r) / 2.0,
        y_short + 0.014,
        "$P < 0.001$",
        ha="center",
        va="bottom",
        fontsize=13.5,
        color="#111111",
    )

    # Long bar: group 0 vs group 2
    y_long = 0.088
    ax_ov.plot([x0_l, x1_r], [y_long, y_long], color=line_color, lw=line_lw, solid_capstyle="butt")
    ax_ov.text(
        (x0_l + x1_r) / 2.0,
        y_long + 0.014,
        "$P < 0.001$",
        ha="center",
        va="bottom",
        fontsize=13.5,
        color="#111111",
    )

    # Right-side shared legend with crisp square swatches
    swatch_x = 0.766
    swatch_size_in = 0.225
    sw_w = swatch_size_in / fig_w
    sw_h = swatch_size_in / fig_h
    pitch_y = 0.082
    top_center_y = cy + 2.5 * pitch_y

    for idx, (col, lbl) in enumerate(zip(colors, labels)):
        yc = top_center_y - idx * pitch_y
        rect = Rectangle(
            (swatch_x, yc - sw_h / 2.0),
            sw_w,
            sw_h,
            facecolor=col,
            edgecolor="none",
            transform=ax_ov.transData,
        )
        ax_ov.add_patch(rect)
        ax_ov.text(
            swatch_x + sw_w + 0.014,
            yc,
            lbl,
            ha="left",
            va="center",
            fontsize=14.5,
            color="#111111",
        )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.02, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
