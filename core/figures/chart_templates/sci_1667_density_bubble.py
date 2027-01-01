import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.lines import Line2D
from matplotlib.cm import ScalarMappable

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


def _build_cmap():
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_env:
        return plt.get_cmap(cmap_env)

    has_discrete = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    if has_discrete:
        pal = list(get_palette("auto"))
        if len(pal) >= 3:
            stops = pal[: min(5, len(pal))]
        else:
            stops = pal + ["#2A7B9B", "#D1495B"]
        return LinearSegmentedColormap.from_list("custom_theme_ramp", stops, N=256)

    # Faithful green -> chartreuse -> amber-olive -> orange-red -> bright red ramp
    return LinearSegmentedColormap.from_list(
        "ref_enrichment_ramp",
        [
            (0.00, "#00FF00"),
            (0.16, "#4EEB00"),
            (0.38, "#9EC400"),
            (0.62, "#DA8400"),
            (0.85, "#F73F0C"),
            (1.00, "#FF1000"),
        ],
        N=256,
    )


def _count_to_area(count):
    arr = np.asarray(count, dtype=float)
    return 205.0 * np.power(np.clip(arr, 1.0, None) / 100.0, 1.25)


def main():
    # Ordered from bottom (y=0) to top (y=19) to match the reference figure layout
    records = [
        # (label, direction_x: 0=上调, 1=下调, count, neg_log10_padj)
        ("U2型序列重组模块", 0, 32, 22.0),
        ("执行单元核心子模块", 0, 44, 22.2),
        ("高能子域多组分复合体", 0, 45, 22.5),
        ("基础合成执行单元", 0, 48, 22.8),
        ("二阶段重组触发模块", 0, 32, 23.0),
        ("前置组装子结构", 0, 36, 23.8),
        ("核心域聚集斑块", 0, 62, 25.0),
        ("态转换耦合复合模块", 0, 48, 27.6),
        ("序列重组复合模块", 0, 52, 28.1),
        ("主链能流转换模块", 0, 52, 37.8),
        ("回收调度辅助模块", 1, 18, 17.8),
        ("回收调度调节子单元", 1, 13, 18.6),
        ("回收调度复合模块", 1, 26, 19.6),
        ("传输腔体核心通道", 1, 52, 20.4),
        ("主域传输腔体内部", 1, 52, 20.8),
        ("输出型微簇内腔", 1, 52, 21.2),
        ("富集Ⅰ型微簇单元", 1, 40, 21.6),
        ("富集Ⅰ型微簇内腔", 1, 35, 22.0),
        ("局部锚定响应节点", 1, 96, 36.8),
        ("节点-基底耦合接口", 1, 98, 38.0),
    ]

    labels = [r[0] for r in records]
    xs = np.array([r[1] for r in records], dtype=float)
    ys = np.arange(len(records), dtype=float)
    counts = np.array([r[2] for r in records], dtype=float)
    vals = np.array([r[3] for r in records], dtype=float)

    cmap = _build_cmap()
    norm = Normalize(vmin=17.2, vmax=38.0)

    fig = plt.figure(figsize=(6.80, 6.52), facecolor="#FFFFFF")
    # Tall slender main panel matching reference geometry (838x803, AR=1.044)
    ax = fig.add_axes([0.610, 0.112, 0.214, 0.808], facecolor="#FFFFFF")

    sizes = _count_to_area(counts)
    ax.scatter(
        xs,
        ys,
        s=sizes,
        c=vals,
        cmap=cmap,
        norm=norm,
        edgecolors="none",
        linewidths=0.0,
        zorder=3,
    )

    ax.set_xlim(-0.58, 1.58)
    ax.set_ylim(-0.62, len(records) - 0.38)

    ax.set_xticks([0, 1])
    ax.set_xticklabels(["上调", "下调"], fontsize=13.0, color="#111111")
    ax.set_yticks(ys)
    ax.set_yticklabels(labels, fontsize=12.6, color="#111111")

    ax.tick_params(
        axis="x",
        which="major",
        direction="out",
        length=5.5,
        width=0.95,
        color="#111111",
        pad=7,
    )
    ax.tick_params(
        axis="y",
        which="major",
        direction="out",
        length=5.5,
        width=0.95,
        color="#111111",
        pad=8,
    )

    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_color("#111111")
        spine.set_linewidth(0.95)

    # Top-left panel label aligned near top of main panel
    fig.text(
        0.048,
        0.935,
        "h",
        fontsize=24,
        fontweight="bold",
        family="DejaVu Sans",
        color="#000000",
        ha="left",
        va="top",
    )

    # Size legend ("数量") on the right side
    size_ticks = [20, 40, 60, 80, 100]
    legend_handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="none",
            markerfacecolor="#000000",
            markeredgecolor="none",
            markersize=float(np.sqrt(_count_to_area(val) / np.pi) * 2.0),
            label=str(val),
        )
        for val in size_ticks
    ]
    leg = fig.legend(
        handles=legend_handles,
        title="数量",
        loc="upper left",
        bbox_to_anchor=(0.842, 0.768),
        frameon=False,
        handletextpad=0.60,
        labelspacing=0.52,
        borderpad=0.2,
        borderaxespad=0.0,
        fontsize=11.8,
        title_fontsize=12.4,
    )
    leg._legend_box.align = "left"
    leg.get_title().set_color("#111111")
    for txt in leg.get_texts():
        txt.set_color("#111111")

    # Colorbar legend ("-log10(Padj)") below size legend
    cax = fig.add_axes([0.858, 0.276, 0.036, 0.184])
    sm = ScalarMappable(norm=norm, cmap=cmap)
    sm.set_array([])
    cbar = fig.colorbar(sm, cax=cax, orientation="vertical")
    cbar.outline.set_visible(False)
    cbar.set_ticks([20, 25, 30, 35])
    cbar.ax.set_yticklabels(["20", "25", "30", "35"], fontsize=11.8, color="#111111")
    cbar.ax.tick_params(
        axis="y",
        which="both",
        direction="in",
        length=3.5,
        width=0.9,
        color="#FFFFFF",
        right=True,
        left=False,
        labelright=True,
        labelleft=False,
        pad=6,
    )

    fig.text(
        0.856,
        0.474,
        "$-\\log_{10}$\n$(P_{\\mathrm{adj}})$",
        fontsize=12.0,
        color="#111111",
        ha="left",
        va="bottom",
        linespacing=1.18,
    )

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
