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


def _darken(color, factor=0.76):
    rgb = np.array(mcolors.to_rgb(color), dtype=float)
    return mcolors.to_hex(np.clip(rgb * factor, 0.0, 1.0))


def _resolve_colors():
    """Return (top_bar, top_text, bot_bar, bot_text)."""
    has_pal = bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )
    cmap_name = os.environ.get("NMA_FIG_CMAP", "").strip()

    if has_pal:
        pal = get_palette("auto")
        top_bar = pal[0]
        bot_bar = pal[1] if len(pal) > 1 else pal[0]
        return top_bar, _darken(top_bar, 0.80), bot_bar, _darken(bot_bar, 0.80)

    if cmap_name:
        cmap = plt.get_cmap(cmap_name)
        top_bar = mcolors.to_hex(cmap(0.22))
        bot_bar = mcolors.to_hex(cmap(0.78))
        return top_bar, _darken(top_bar, 0.78), bot_bar, _darken(bot_bar, 0.78)

    # Default exact reference colors (muted sage-mint top, orchid-purple bottom)
    return "#BDD8CD", "#62B296", "#A767A7", "#853885"


def build_figure():
    top_bar_c, top_txt_c, bot_bar_c, bot_txt_c = _resolve_colors()

    # Exact aspect ratio matching 899x839 (AR = 1.0715) after tight bbox crop
    fig = plt.figure(figsize=(6.30, 5.55), facecolor="#FFFFFF")

    # Title and horizontal divider rule spanning full plot width
    fig.text(
        0.520,
        0.936,
        "工况A组 vs 工况B组（核心功能模块对比）",
        ha="center",
        va="center",
        fontsize=16.2,
        color="#111111",
    )
    divider = plt.Line2D(
        [0.095, 0.948],
        [0.896, 0.896],
        transform=fig.transFigure,
        color="#111111",
        linewidth=1.55,
    )
    fig.add_artist(divider)

    # Top panel data (bottom-to-top order for barh)
    top_labels = [
        "全局拓扑结构重构调控",
        "基础资源调度与分配过程",
        "脉冲触发式状态清除机制",
        "周期性同步序列复制过程",
        "系统运行周期正向调节",
    ]
    top_vals = np.array([1.75, 1.80, 2.00, 8.85, 9.25])
    top_label_colors = ["#111111", top_txt_c, top_txt_c, "#111111", top_txt_c]

    # Bottom panel data (bottom-to-top order for barh)
    bot_labels = [
        "扰动激活型级联响应信号",
        "系统对异常波动的适应响应",
        "核心模块激活状态负向抑制",
        "外部介质输入动态响应",
        "多节点协同连接与稳固",
    ]
    bot_vals = np.array([1.70, 3.30, 5.00, 8.20, 12.30])
    bot_label_colors = ["#111111", bot_txt_c, bot_txt_c, bot_txt_c, "#111111"]

    # Aligned bar chart axes positions (tall narrow boxes on right, generous left labels)
    ax_left = 0.648
    ax_width = 0.232
    ax_height = 0.290
    ax_top_bottom = 0.586
    ax_bot_bottom = 0.192

    ax_top = fig.add_axes([ax_left, ax_top_bottom, ax_width, ax_height])
    ax_bot = fig.add_axes([ax_left, ax_bot_bottom, ax_width, ax_height])

    y_pos = np.arange(5)

    def _style_panel(ax, vals, labels, label_colors, bar_color, xlim, xticks):
        ax.set_facecolor("#FFFFFF")
        ax.barh(
            y_pos,
            vals,
            height=0.58,
            color=bar_color,
            edgecolor="#111111",
            linewidth=1.35,
            zorder=3,
        )
        ax.set_xlim(xlim)
        ax.set_xticks(xticks)
        ax.set_xticklabels([str(x) for x in xticks], fontsize=12.8, color="#111111")

        ax.set_ylim(-0.66, 4.66)
        ax.set_yticks(y_pos)
        ax.set_yticklabels(labels, fontsize=15.2)
        for tick_lbl, col in zip(ax.get_yticklabels(), label_colors):
            tick_lbl.set_color(col)

        # Open top spine, crisp left/bottom/right spines
        ax.spines["top"].set_visible(False)
        for side in ("left", "bottom", "right"):
            ax.spines[side].set_visible(True)
            ax.spines[side].set_color("#111111")
            ax.spines[side].set_linewidth(1.35)

        # Long crisp outward ticks matching Cell style
        ax.tick_params(
            axis="x",
            direction="out",
            length=11.5,
            width=1.35,
            color="#111111",
            pad=5,
            top=False,
        )
        ax.tick_params(
            axis="y",
            direction="out",
            length=13.5,
            width=1.35,
            color="#111111",
            pad=7,
            right=False,
        )

    _style_panel(
        ax_top,
        top_vals,
        top_labels,
        top_label_colors,
        top_bar_c,
        xlim=(0, 10),
        xticks=[0, 2, 4, 6, 8, 10],
    )
    _style_panel(
        ax_bot,
        bot_vals,
        bot_labels,
        bot_label_colors,
        bot_bar_c,
        xlim=(0, 15),
        xticks=[0, 5, 10, 15],
    )

    # Bottom x-axis label centered directly under bottom bar box
    ax_bot.set_xlabel(
        r"显著性指标 ($-\log_{10}\,q$)",
        fontsize=13.8,
        color="#111111",
        labelpad=8,
    )

    # Right-side vertical rotated group labels and connecting double-headed arrow
    right_x = 0.928
    top_center_y = ax_top_bottom + ax_height / 2.0
    bot_center_y = ax_bot_bottom + ax_height / 2.0

    fig.text(
        right_x,
        top_center_y,
        "工况A组",
        ha="center",
        va="center",
        rotation=90,
        fontsize=15.0,
        color=top_txt_c,
    )
    fig.text(
        right_x,
        bot_center_y,
        "工况B组",
        ha="center",
        va="center",
        rotation=90,
        fontsize=15.0,
        color=bot_txt_c,
    )

    fig.add_artist(
        matplotlib.patches.FancyArrowPatch(
            (right_x, bot_center_y + 0.088),
            (right_x, top_center_y - 0.088),
            transform=fig.transFigure,
            arrowstyle="<->,head_length=4.5,head_width=2.8",
            color="#111111",
            linewidth=1.15,
            shrinkA=0,
            shrinkB=0,
        )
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
    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.14, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
