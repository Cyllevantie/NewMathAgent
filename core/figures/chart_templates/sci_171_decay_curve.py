"""
d00171: 多工况系统留存概率阶梯演化曲线与对数秩显著性对比联图
参考风格: Nature 刊级 Kaplan-Meier 多组阶梯可靠性演化曲线 + 右侧成对显著性括号与汇总卡
支持环境变量换色钩子: NMA_FIG_PALETTE / NMA_FIG_CUSTOM_COLORS / NMA_FIG_CMAP
"""
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import to_rgb
import numpy as np

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _mix_with_white(color, alpha=0.14):
    r, g, b = to_rgb(color)
    return (1.0 - alpha + alpha * r, 1.0 - alpha + alpha * g, 1.0 - alpha + alpha * b)


def _resolve_colors():
    """默认严格使用原图精确采样色；设置换色环境变量时动态替换。"""
    default_colors = [
        "#020202",  # 基准组 A (黑)
        "#939393",  # 基准组 B (灰)
        "#a8c8e6",  # 轻扰组 A (浅蓝)
        "#3c4e9f",  # 轻扰组 B (深蓝)
        "#e43425",  # 强扰组 A (珊瑚朱红)
        "#f08f24",  # 强扰组 B (暖橙)
    ]
    default_box_bg = "#e6e7e8"

    env_pal = os.environ.get("NMA_FIG_PALETTE", "").strip()
    env_custom = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()

    if env_pal or env_custom:
        pal = get_palette("auto")
        if len(pal) >= 6:
            colors = list(pal[:6])
        else:
            cmap_fb = plt.get_cmap(env_cmap if env_cmap else "viridis")
            colors = [matplotlib.colors.to_hex(cmap_fb(v)) for v in np.linspace(0.10, 0.88, 6)]
        box_bg = _mix_with_white(colors[0], alpha=0.16)
        return colors, box_bg, True

    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
        colors = [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.10, 0.90, 6)]
        box_bg = _mix_with_white(colors[2], alpha=0.16)
        return colors, box_bg, True

    return default_colors, default_box_bg, False


def _draw_bracket_right(ax, x_br, y0, y1, tick_w=0.006, lw=0.85, color="#111111"):
    """在图例右侧绘制向左侧开口的方括号 `]`"""
    ax.plot([x_br - tick_w, x_br, x_br, x_br - tick_w], [y0, y0, y1, y1],
            color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter", clip_on=False)


def _draw_bracket_left(ax, x_br, y0, y1, tick_w=0.008, lw=0.95, color="#111111"):
    """在汇总卡左侧绘制向右侧开口的方括号 `[`"""
    ax.plot([x_br + tick_w, x_br, x_br, x_br + tick_w], [y0, y0, y1, y1],
            color=color, lw=lw, solid_capstyle="butt", solid_joinstyle="miter", clip_on=False)


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, box_bg, is_recolored = _resolve_colors()

    # 六条阶梯式留存概率曲线数据 (运行时间[月], 留存概率[%])
    series_data = [
        {
            "label": "基准组 A ($n$ = 342)",
            "t": [0.0, 0.08, 0.5, 2.0, 2.5, 3.0, 9.0, 13.4, 19.6, 20.1, 20.6, 23.7],
            "s": [100.0, 98.5, 98.0, 97.5, 97.0, 96.0, 94.0, 90.3, 81.2, 72.1, 63.1, 63.1],
            "y_leg": 0.848,
        },
        {
            "label": "基准组 B ($n$ = 331)",
            "t": [0.0, 0.15, 1.1, 2.9, 3.1, 14.0, 14.1, 14.6, 20.5, 21.2, 22.6, 25.8],
            "s": [100.0, 99.1, 98.5, 98.0, 97.4, 97.0, 94.0, 90.0, 72.0, 54.0, 35.8, 35.8],
            "y_leg": 0.793,
        },
        {
            "label": "轻扰组 A ($n$ = 609)",
            "t": [0.0, 0.10, 1.8, 2.4, 3.4, 10.2, 10.5, 13.9, 21.7],
            "s": [100.0, 98.6, 98.0, 97.1, 96.1, 94.1, 92.2, 88.0, 88.0],
            "y_leg": 0.711,
        },
        {
            "label": "轻扰组 B ($n$ = 632)",
            "t": [0.0, 0.12, 0.8, 3.0, 3.5, 16.5, 17.9, 18.6, 24.3],
            "s": [100.0, 98.6, 98.0, 97.5, 97.0, 88.9, 77.9, 64.9, 64.9],
            "y_leg": 0.647,
        },
        {
            "label": "强扰组 A ($n$ = 122)",
            "t": [0.0, 0.06, 0.15, 0.25, 0.7, 2.2, 6.0, 10.8, 11.0, 11.4, 11.7,
                  14.2, 14.6, 15.1, 15.5, 15.7, 16.1, 16.3, 17.0, 17.3, 17.8,
                  18.6, 19.1, 19.4, 21.5, 22.0, 24.1],
            "s": [100.0, 94.2, 93.3, 92.4, 91.6, 91.0, 89.4, 87.5, 86.0, 84.8, 83.0,
                  78.0, 75.0, 72.5, 69.8, 63.5, 60.0, 56.8, 52.4, 48.0, 43.5,
                  39.0, 34.4, 29.1, 23.4, 17.4, 17.4],
            "y_leg": 0.548,
        },
        {
            "label": "强扰组 B ($n$ = 96)",
            "t": [0.0, 0.06, 0.15, 0.45, 1.1, 1.8, 2.2, 2.5, 4.4, 9.0, 9.5,
                  10.8, 11.7, 11.9, 12.2, 12.5, 12.7, 13.2, 13.5, 15.1, 16.2,
                  16.8, 17.9, 19.7, 19.9, 20.8, 24.3],
            "s": [100.0, 96.0, 93.8, 92.6, 91.2, 90.0, 88.5, 87.2, 86.0, 84.0, 81.2,
                  75.5, 73.0, 70.1, 67.1, 64.0, 61.0, 57.6, 54.4, 50.5, 45.9,
                  41.3, 34.5, 29.0, 25.8, 17.3, 17.3],
            "y_leg": 0.495,
        },
    ]

    # 画布尺寸按原图 1358 x 723 纵横比 (1.8783) 严格设定
    fig = plt.figure(figsize=(9.053, 4.820), facecolor="#FFFFFF")

    # 主阶梯曲线坐标轴
    ax = fig.add_axes([0.181, 0.335, 0.415, 0.545], facecolor="#FFFFFF")

    # 按层级绘制: 橙->红->浅蓝->深蓝->灰->黑，确保视觉遮挡关系与原图一致
    draw_order = [5, 4, 2, 3, 1, 0]
    for idx in draw_order:
        item = series_data[idx]
        ax.step(
            item["t"],
            item["s"],
            where="post",
            color=colors[idx],
            lw=1.85,
            solid_capstyle="butt",
            solid_joinstyle="miter",
            zorder=2 + (5 - draw_order.index(idx)) * 0.1 if idx != 0 else 5,
        )

    ax.set_xlim(-0.08, 26.35)
    ax.set_ylim(0.0, 100.6)
    ax.set_xticks([0, 2, 6, 10, 14, 18, 22, 26])
    ax.set_xticklabels(["0", "2", "6", "10", "14", "18", "22", "26"], fontsize=10.5, color="#111111")
    ax.set_yticks([0, 20, 40, 60, 80, 100])
    ax.set_yticklabels(["", "20", "40", "60", "80", "100"], fontsize=10.5, color="#111111")

    ax.tick_params(axis="both", which="major", direction="out", length=4.5, width=0.85, color="#111111", pad=5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#111111")
    ax.spines["bottom"].set_color("#111111")

    ax.set_xlabel("运行时间 (月)", fontsize=11.5, color="#111111", labelpad=8)
    ax.set_ylabel("留存概率 (%)", fontsize=11.5, color="#111111", labelpad=8)

    # 全图覆盖层用于精确放置面板编号、图例、显著性括号与灰色汇总卡
    ov = fig.add_axes([0.0, 0.0, 1.0, 1.0], frameon=False)
    ov.set_xlim(0.0, 1.0)
    ov.set_ylim(0.0, 1.0)
    ov.set_xticks([])
    ov.set_yticks([])

    # 左上角子图编号
    ov.text(0.042, 0.903, "b", fontsize=17.5, fontweight="bold", color="#111111",
            va="center", ha="left")

    # 右侧图例（短线 + 组别标签）
    x_sw0, x_sw1 = 0.602, 0.618
    x_txt = 0.626
    for idx, item in enumerate(series_data):
        yy = item["y_leg"]
        ov.plot([x_sw0, x_sw1], [yy, yy], color=colors[idx], lw=2.0, solid_capstyle="butt")
        ov.text(x_txt, yy, item["label"], fontsize=10.2, color="#111111", va="center", ha="left")

    # 显著性成对括号与标注 (严格避让，零重叠)
    sig_color = colors[3] if is_recolored else "#111111"
    # 内层括号 1: 基准组 A vs B
    _draw_bracket_right(ov, 0.840, 0.793, 0.848, tick_w=0.0055, lw=0.85, color=sig_color)
    ov.text(0.846, 0.8205, "NS", fontsize=9.5, color="#111111", va="center", ha="left")

    # 内层括号 2: 轻扰组 A vs B
    _draw_bracket_right(ov, 0.840, 0.647, 0.711, tick_w=0.0055, lw=0.85, color=sig_color)
    ov.text(0.846, 0.679, "NS", fontsize=9.5, color="#111111", va="center", ha="left")

    # 内层括号 3: 强扰组 A vs B
    _draw_bracket_right(ov, 0.840, 0.495, 0.548, tick_w=0.0055, lw=0.85, color=sig_color)
    ov.text(0.851, 0.5215, "**", fontsize=11.0, color="#111111", va="center", ha="center", rotation=90)

    # 中层括号 4: 基准组 vs 轻扰组
    _draw_bracket_right(ov, 0.884, 0.647, 0.848, tick_w=0.0055, lw=0.85, color=sig_color)
    ov.text(0.890, 0.7475, "NS", fontsize=9.5, color="#111111", va="center", ha="left")

    # 中层括号 5: 轻扰组 vs 强扰组
    _draw_bracket_right(ov, 0.928, 0.495, 0.711, tick_w=0.0055, lw=0.85, color=sig_color)
    ov.text(0.938, 0.603, "****", fontsize=10.5, color="#111111", va="center", ha="center", rotation=90)

    # 最外层括号 6: 基准组 vs 强扰组
    _draw_bracket_right(ov, 0.962, 0.495, 0.848, tick_w=0.0055, lw=0.85, color=sig_color)
    ov.text(0.972, 0.6715, "****", fontsize=10.5, color="#111111", va="center", ha="center", rotation=90)

    # 右下角浅灰汇总信息卡片
    box_x, box_y, box_w, box_h = 0.630, 0.082, 0.312, 0.355
    rect = mpatches.Rectangle(
        (box_x, box_y), box_w, box_h,
        facecolor=box_bg, edgecolor="none", zorder=1
    )
    ov.add_patch(rect)

    # 卡片标题
    ov.text(box_x + box_w * 0.50, box_y + box_h * 0.875, "平均留存周期：",
            fontsize=10.4, color="#111111", va="center", ha="center", zorder=3)

    # 上分组: 基准 / 轻扰
    y_g1_top = box_y + box_h * 0.74
    y_g1_bot = box_y + box_h * 0.47
    y_g1_mid = 0.5 * (y_g1_top + y_g1_bot)
    _draw_bracket_left(ov, box_x + 0.056, y_g1_bot - 0.015, y_g1_top + 0.015,
                       tick_w=0.010, lw=0.95, color="#111111")
    ov.text(box_x + 0.032, y_g1_mid, "基准\n轻扰", fontsize=9.2, color="#111111",
            va="center", ha="center", rotation=90, linespacing=1.18, zorder=3)
    ov.text(box_x + 0.084, y_g1_top - 0.008, "A", fontsize=10.2, color="#111111", va="center", ha="center", zorder=3)
    ov.text(box_x + 0.084, y_g1_bot + 0.008, "B", fontsize=10.2, color="#111111", va="center", ha="center", zorder=3)
    ov.text(box_x + 0.118, y_g1_mid, "运行 2 年后\n留存率 >50%", fontsize=9.8, color="#111111",
            va="center", ha="left", linespacing=1.35, zorder=3)

    # 下分组: 强扰
    y_g2_top = box_y + box_h * 0.30
    y_g2_bot = box_y + box_h * 0.10
    y_g2_mid = 0.5 * (y_g2_top + y_g2_bot)
    _draw_bracket_left(ov, box_x + 0.056, y_g2_bot - 0.015, y_g2_top + 0.015,
                       tick_w=0.010, lw=0.95, color="#111111")
    ov.text(box_x + 0.032, y_g2_mid, "强扰", fontsize=9.2, color="#111111",
            va="center", ha="center", rotation=90, zorder=3)
    ov.text(box_x + 0.084, y_g2_top, "A", fontsize=10.2, color="#111111", va="center", ha="center", zorder=3)
    ov.text(box_x + 0.084, y_g2_bot, "B", fontsize=10.2, color="#111111", va="center", ha="center", zorder=3)
    ov.text(box_x + 0.118, y_g2_top, "17.6 个月", fontsize=10.0, color="#111111", va="center", ha="left", zorder=3)
    ov.text(box_x + 0.118, y_g2_bot, "15.5 个月", fontsize=10.0, color="#111111", va="center", ha="left", zorder=3)

    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
