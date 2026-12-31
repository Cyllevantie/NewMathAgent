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


def resolve_tier_colors():
    """Return (high, mid, low) bar colors respecting theme recolor env vars."""
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()
    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        return cmap(0.88), cmap(0.58), cmap(0.28)
    if os.environ.get("NMA_FIG_PALETTE", "").strip() or os.environ.get(
        "NMA_FIG_CUSTOM_COLORS", ""
    ).strip():
        pal = list(get_palette("auto"))
        if len(pal) >= 4:
            return pal[3], pal[2], pal[1]
        if len(pal) >= 3:
            return pal[0], pal[1], pal[2]
        return pal[0], pal[0], pal[0]
    # Exact reference tier colors sampled from d09224.png
    return "#993720", "#D86127", "#F8992E"


def main():
    items = [
        ("主信号序列处理流程", 24.36),
        ("编码后状态级联调控与反馈", 16.88),
        ("跨层映射驱动因子集合", 16.03),
        ("高维结构折叠收敛过程", 13.46),
        ("单元扰动与综合载荷应激响应", 12.39),
        ("主运行周期调度机制", 11.54),
        ("动态反馈支路执行单元", 10.26),
        ("信号流转速率动态调控", 9.40),
        ("通道节点空间定位分布", 9.19),
        ("结构组件空间定向迁移正调控", 9.19),
        ("反馈耦合支路激活过程", 8.76),
        ("序列映射延展演化过程", 8.76),
        ("底层拓扑架构重组操作", 8.33),
        ("辅助节点群规模扩展机制", 8.33),
        ("双分周期同步化调控", 7.69),
        ("长程链路路径引导策略", 7.69),
        ("系统子组件构成机制负向调控", 7.69),
        ("响应衰减阶段特征识别", 7.26),
        ("表层缓冲单元规模扩展调控", 7.26),
        ("核心节点有序退出过程调控", 7.05),
    ]

    labels = [it[0] for it in items]
    values = np.array([it[1] for it in items], dtype=float)
    n = len(items)
    y_pos = np.arange(n, dtype=float)[::-1]

    c_high, c_mid, c_low = resolve_tier_colors()
    colors = [
        c_high if v >= 20.0 else (c_mid if v >= 10.0 else c_low)
        for v in values
    ]

    fig = plt.figure(figsize=(4.40, 5.45), facecolor="#FFFFFF")
    # Axes geometry tuned so tight bbox (bars + Chinese labels + title + xlabel) matches ref AR=0.721
    ax = fig.add_axes([0.100, 0.145, 0.261, 0.752], facecolor="#FFFFFF")

    ax.barh(
        y_pos,
        values,
        height=0.76,
        color=colors,
        edgecolor="#1C1C1C",
        linewidth=0.95,
        zorder=3,
    )

    ax.set_xlim(0.0, 25.85)
    ax.set_ylim(-1.01, n - 1 + 1.01)

    ax.set_yticks([])
    ax.set_xticks([0, 25])
    ax.set_xticklabels(["0", "25"], fontsize=11.5, color="#1A1A1A")
    ax.tick_params(
        axis="x",
        which="major",
        length=4.0,
        width=0.95,
        pad=3.5,
        color="#1A1A1A",
        direction="out",
    )

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["left"].set_linewidth(0.95)
    ax.spines["bottom"].set_color("#1A1A1A")
    ax.spines["bottom"].set_linewidth(0.95)

    ax.set_xlabel(
        "富集\n倍数",
        fontsize=11.8,
        color="#1A1A1A",
        labelpad=2.5,
        linespacing=1.12,
    )

    # Category labels aligned vertically to the right of the axis end
    text_x = 27.65
    for y, lbl in zip(y_pos, labels):
        ax.text(
            text_x,
            y,
            lbl,
            ha="left",
            va="center",
            fontsize=11.5,
            color="#1D1D1D",
            clip_on=False,
        )

    # Center title over the whole graphic (plot + labels), matching "WM" in reference
    fig.text(
        0.485,
        0.922,
        "模块 M",
        ha="center",
        va="bottom",
        fontsize=14.0,
        color="#1A1A1A",
    )

    out_png = (
        Path(sys.argv[1])
        if len(sys.argv) > 1
        else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(
        out_png,
        dpi=240,
        bbox_inches="tight",
        pad_inches=0.30,
        facecolor="#FFFFFF",
    )
    plt.close(fig)


if __name__ == "__main__":
    main()
