import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.colors as mcolors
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


def _blend_with_white(color, alpha):
    rgb = np.array(mcolors.to_rgb(color))
    return tuple(rgb * alpha + (1.0 - alpha))


def _build_group_data():
    # Quantized unit step matching original 1/6-unit discrete resolution
    unit = 1.0 / 6.0

    groups = [
        ("主控", 19, [1] * 4 + [2] * 8 + [3] * 3 + [4] * 2 + [6, 7]),
        ("传感", 31, [1] * 6 + [2] * 10 + [3] * 7 + [4] * 3 + [5] * 3 + [6, 6]),
        ("滤波", 38, [1] * 6 + [2] * 13 + [3] * 5 + [4] * 4 + [5] * 3 + [6, 6, 7, 8, 9, 10, 30]),
        ("驱动", 25, [1] * 5 + [2] * 5 + [3] * 5 + [4] * 3 + [5, 5, 6, 7, 8, 10, 15]),
        ("解码", 26, [1] * 4 + [2] * 2 + [3] * 4 + [4] * 4 + [5] * 3 + [6, 6, 7, 8, 10, 12, 15, 16, 312]),
        ("交换", 36, [1] * 3 + [2] * 3 + [3] * 5 + [4] * 8 + [5] * 5 + [6] * 5 + [7, 7, 8, 8, 9, 10, 10]),
        ("网关", 27, [1] * 3 + [2] * 5 + [3] * 4 + [4] * 4 + [5] * 2 + [6, 6, 7, 8, 10, 11, 14, 15, 40]),
        ("存储", 57, [1] * 2 + [2] * 5 + [3] * 7 + [4] * 9 + [5] * 10 + [6] * 6 + [7, 7, 8, 8, 9, 9, 10, 11, 11, 12, 12, 13, 14, 14, 15, 16, 17, 17]),
        ("采集", 46, [1] * 2 + [2] * 4 + [3] * 7 + [4] * 8 + [5] * 7 + [6] * 4 + [7, 7, 8, 8, 9, 9, 10, 11, 12, 12, 13, 14, 14, 55]),
        ("T链", 20, [1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 8, 8, 9, 10, 11, 12, 12]),
        ("校验", 28, [1, 1, 2, 3, 3, 4, 4, 4, 5, 5, 5, 6, 6, 6, 6, 7, 7, 8, 8, 9, 10, 10, 11, 12, 13, 13, 71, 75]),
        ("中继", 7, [3, 4, 5, 6, 7, 10, 20]),
        ("B链", 28, [1, 1, 2, 6, 6, 6, 8, 9, 10, 11, 11, 12, 12, 13, 13, 14, 15, 16, 17, 18, 19, 21, 22, 24, 25, 27, 28, 252]),
        (
            "总线",
            62,
            [1, 4, 4, 5, 6, 7, 8, 9, 11, 13, 16, 27, 58, 63, 68, 73, 78, 84, 90, 96, 102, 109, 115, 122, 129, 135, 142, 149, 155, 162, 165, 171, 190, 215, 245, 270, 290, 305, 318, 330, 342, 355, 368, 380, 392, 405, 420, 440, 460, 480, 505, 530, 560, 590, 615, 640, 665, 690, 710, 725, 740, 755],
        ),
    ]

    result = []
    for label, count, vals in groups:
        arr = np.sort(np.array(vals, dtype=float) * unit)
        assert len(arr) == count, f"count mismatch for {label}: {len(arr)} != {count}"
        result.append((label, count, arr))
    return result


def _resolve_colors():
    has_palette = bool(os.environ.get("NMA_FIG_PALETTE", "").strip())
    has_custom = bool(os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip())
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        pal = [mcolors.to_hex(cmap(v)) for v in np.linspace(0.15, 0.85, 6)]
        band_odd = _blend_with_white(pal[1], 0.42)
        band_even = _blend_with_white(pal[4], 0.16)
        dot_colors = [pal[i % len(pal)] for i in range(14)]
        median_color = pal[5]
        return band_odd, band_even, dot_colors, median_color, True

    if has_palette or has_custom:
        pal = get_palette("auto")
        if len(pal) < 4:
            pal = (list(pal) * 4)[:6]
        band_odd = _blend_with_white(pal[0], 0.34)
        band_even = _blend_with_white(pal[1], 0.14)
        dot_colors = [pal[i % len(pal)] for i in range(14)]
        median_color = pal[2] if len(pal) > 2 else pal[0]
        return band_odd, band_even, dot_colors, median_color, True

    # Default 1:1 original reference palette
    return "#D8D8DA", "#FFFFFF", ["#141414"] * 14, "#E93D3D", False


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    groups = _build_group_data()
    band_odd, band_even, dot_colors, median_color, is_recolor = _resolve_colors()

    n_groups = len(groups)
    fig, ax = plt.subplots(figsize=(4.40, 3.56), dpi=240)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    # Alternating vertical background bands
    for i in range(n_groups):
        color = band_odd if i % 2 == 0 else band_even
        ax.axvspan(i, i + 1, facecolor=color, edgecolor="none", zorder=0)

    # Horizontal dotted reference lines at 1, 10, 100
    for y_ref in (1.0, 10.0, 100.0):
        ax.axhline(
            y_ref,
            color="#3D3D3D",
            linestyle=(0, (1.1, 1.4)),
            linewidth=0.55,
            zorder=1,
        )

    # Sorted scatter points and median horizontal bars per group
    x_pad = 0.14
    med_pad = 0.08
    for i, (_label, count, arr) in enumerate(groups):
        if count == 1:
            xs = np.array([i + 0.5])
        else:
            xs = np.linspace(i + x_pad, i + 1.0 - x_pad, count)

        ax.scatter(
            xs,
            arr,
            s=2.3 if not is_recolor else 3.8,
            c=dot_colors[i],
            marker="o",
            linewidths=0,
            zorder=3,
            rasterized=False,
        )

        med = float(np.median(arr))
        ax.plot(
            [i + med_pad, i + 1.0 - med_pad],
            [med, med],
            color=median_color,
            linewidth=1.35,
            solid_capstyle="butt",
            zorder=4,
        )

    # Log Y axis matching 0.1 to 1000
    ax.set_yscale("log")
    ax.set_ylim(0.1, 1000.0)
    ax.set_xlim(0.0, float(n_groups))

    y_ticks = [0.1, 1.0, 10.0, 100.0, 1000.0]
    ax.set_yticks(y_ticks)
    ax.set_yticklabels(["0.1", "1", "10", "100", "1000"], fontsize=7.2, color="#1A1A1A")
    ax.yaxis.set_minor_locator(plt.NullLocator())
    ax.tick_params(axis="y", which="major", direction="out", length=0, pad=2.8)

    # Bottom X axis: sample counts
    centers = np.arange(n_groups) + 0.5
    ax.set_xticks(centers)
    ax.set_xticklabels([str(g[1]) for g in groups], fontsize=6.8, color="#1A1A1A")
    ax.tick_params(axis="x", which="major", bottom=False, top=False, labelbottom=True, labeltop=False, pad=3.2)

    # Top angled category labels placed cleanly above the top spine
    for i, (label, _count, _arr) in enumerate(groups):
        ax.text(
            i + 0.58,
            1.026,
            label,
            transform=ax.get_xaxis_transform(),
            rotation=-42,
            ha="right",
            va="bottom",
            fontsize=6.6,
            fontweight="bold",
            color="#111111",
            rotation_mode="anchor",
            clip_on=False,
        )

    # Axis titles
    ax.set_ylabel("每兆单元异常事件频次", fontsize=8.2, fontweight="bold", color="#111111", labelpad=4.0)
    ax.set_xlabel("样本数量", fontsize=8.2, fontweight="bold", color="#111111", labelpad=5.5)

    # Crisp Science-style closed box spines
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.85)

    # Panel label "B" aligned above y-axis left area
    fig.text(0.052, 0.858, "B", fontsize=11.0, fontweight="bold", color="#111111", ha="left", va="bottom")

    fig.subplots_adjust(left=0.185, right=0.955, bottom=0.165, top=0.805)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
