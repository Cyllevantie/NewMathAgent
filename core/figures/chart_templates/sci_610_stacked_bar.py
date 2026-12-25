import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Patch

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

# 15 个系统模块类别（图例自上而下顺序；堆叠条形自左向右为逆序 14 -> 0）
CATEGORIES = [
    "边缘网关",
    "计算与存储节点",
    "核心总线",
    "调度中心",
    "汇聚交换",
    "时序数据库",
    "接入层",
    "消息队列",
    "网关代理",
    "缓存集群",
    "负载均衡",
    "备份节点",
    "日志采集",
    "上游链路",
    "终端节点",
]

# 原图精确配色（从图例色块采样）
DEFAULT_COLORS = [
    "#72BEB7",  # 0 边缘网关
    "#CCCCCC",  # 1 计算与存储节点
    "#931E18",  # 2 核心总线
    "#F0BE3D",  # 3 调度中心
    "#5C5D9E",  # 4 汇聚交换
    "#009E73",  # 5 时序数据库
    "#56B4E9",  # 6 接入层
    "#666666",  # 7 消息队列
    "#E8CDDA",  # 8 网关代理
    "#20235B",  # 9 缓存集群
    "#C25757",  # 10 负载均衡
    "#DA7901",  # 11 备份节点
    "#8785BA",  # 12 日志采集
    "#95AAD3",  # 13 上游链路
    "#9B5C97",  # 14 终端节点
]

# 21 项核心指标（自上而下），值为 {类别索引: 出现次数}
DATA_ROWS = [
    ("M01", {13: 6, 7: 3, 11: 5, 10: 1, 9: 1, 6: 9, 5: 2, 3: 19, 2: 24, 1: 69, 0: 20}),
    ("M02", {13: 5, 8: 2, 7: 1, 6: 8, 4: 4, 3: 103, 2: 8, 0: 1}),
    ("M03", {14: 9, 13: 7, 11: 2, 9: 6, 6: 1, 5: 1, 4: 14, 2: 81, 0: 2}),
    ("M04", {14: 7, 13: 6, 11: 2, 10: 1, 9: 4, 5: 1, 4: 11, 2: 78, 0: 2}),
    ("M05", {14: 3, 13: 6, 7: 2, 11: 9, 9: 1, 8: 4, 6: 5, 3: 1, 2: 60, 1: 2, 0: 18}),
    ("M06", {13: 2, 6: 4, 5: 1, 3: 35, 2: 5, 1: 54, 0: 2}),
    ("M07", {14: 1, 9: 1, 6: 9, 4: 3, 3: 1, 2: 79, 1: 1, 0: 2}),
    ("M08", {14: 9, 13: 7, 12: 2, 11: 3, 9: 4, 6: 11, 4: 12, 3: 2, 2: 28, 1: 14, 0: 2}),
    ("M09", {14: 1, 9: 1, 6: 8, 4: 3, 3: 1, 2: 73, 1: 1, 0: 2}),
    ("M10", {14: 1, 13: 1, 9: 1, 6: 2, 5: 1, 3: 4, 2: 2, 1: 41}),
    ("M11", {6: 3, 3: 21, 2: 2, 1: 14, 0: 2}),
    ("M12", {14: 3, 13: 8, 9: 5, 6: 3, 5: 1, 4: 1, 3: 1, 2: 7, 1: 5, 0: 3}),
    ("M13", {2: 30, 1: 1, 0: 2}),
    ("M14", {4: 28, 0: 1}),
    ("M15", {13: 5, 4: 5, 2: 18}),
    ("M16", {13: 2, 9: 1, 6: 2, 2: 2, 1: 13, 0: 3}),
    ("M17", {13: 7, 9: 1, 6: 3, 4: 1, 3: 2, 2: 6, 1: 2}),
    ("M18", {7: 1, 3: 17, 10: 1, 2: 1}),
    ("M19", {14: 1, 13: 3, 9: 2, 8: 1, 6: 11, 3: 3}),
    ("M20", {14: 9, 13: 2, 9: 6, 6: 3}),
    ("M21", {6: 2, 2: 17, 0: 1}),
]


def _resolve_colors() -> list[str]:
    n = len(CATEGORIES)
    if os.environ.get("NMA_FIG_PALETTE") or os.environ.get("NMA_FIG_CUSTOM_COLORS"):
        pal = list(get_palette("auto"))
        if os.environ.get("NMA_FIG_CMAP"):
            cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
            # 结合离散主题色与连续色图以确保充分换色差异与区分度
            colors = []
            for i in range(n):
                if i < len(pal):
                    colors.append(pal[i])
                else:
                    colors.append(matplotlib.colors.to_hex(cmap(0.15 + 0.7 * (i - len(pal)) / max(1, n - len(pal)))))
            return colors
        return [pal[i % len(pal)] for i in range(n)]
    if os.environ.get("NMA_FIG_CMAP"):
        cmap = plt.get_cmap(os.environ["NMA_FIG_CMAP"])
        return [matplotlib.colors.to_hex(cmap(0.08 + 0.84 * i / max(1, n - 1))) for i in range(n)]
    return DEFAULT_COLORS


def main() -> None:
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors()
    n_rows = len(DATA_ROWS)
    y_pos = np.arange(n_rows, dtype=float)
    bar_height = 0.90

    # 与原图 591x872 (AR=0.6778) 严格等比例
    fig = plt.figure(figsize=(5.91, 8.72), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.255, 0.048, 0.610, 0.832], facecolor="#FFFFFF")

    # 按逆序（14 -> 0）绘制水平堆叠柱，与原图左->右色块顺序一致
    left = np.zeros(n_rows, dtype=float)
    stack_order = list(range(len(CATEGORIES) - 1, -1, -1))
    for cat_idx in stack_order:
        vals = np.array([row[1].get(cat_idx, 0) for row in DATA_ROWS], dtype=float)
        mask = vals > 0
        if np.any(mask):
            ax.barh(
                y_pos[mask],
                vals[mask],
                left=left[mask],
                height=bar_height,
                color=colors[cat_idx],
                edgecolor="none",
                linewidth=0.0,
                antialiased=False,
            )
            left += vals

    # 坐标轴范围与方向（首行 M01 在最上方）
    ax.set_xlim(0, 175)
    ax.set_ylim(n_rows - 0.38, -0.66)

    # 顶部 x 轴与刻线
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")
    ax.set_xticks([0, 50, 100, 150])
    ax.set_xticklabels(["0", "50", "100", "150"], fontsize=13.0, color="#111111")
    ax.set_xlabel("高频事件出现次数", fontsize=13.5, color="#111111", labelpad=5.5)

    # 左侧 y 轴标签（斜体简短编号，贴合原图版式节奏）
    ax.set_yticks(y_pos)
    ax.set_yticklabels([row[0] for row in DATA_ROWS], fontsize=12.5, style="italic", color="#111111")
    ax.set_ylabel("核心指标", fontsize=13.5, color="#111111", labelpad=9.0)

    # 轴线与刻度线样式：仅保留顶部与左侧黑线
    ax.spines["right"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    ax.spines["top"].set_color("#1A1A1A")
    ax.spines["top"].set_linewidth(1.15)
    ax.spines["left"].set_color("#1A1A1A")
    ax.spines["left"].set_linewidth(1.15)
    ax.tick_params(axis="x", which="major", top=True, bottom=False, direction="out", length=3.2, width=1.0, pad=2.5, colors="#1A1A1A")
    ax.tick_params(axis="y", which="major", left=True, right=False, direction="out", length=3.2, width=1.0, pad=4.0, colors="#1A1A1A")

    # 面板角标 b（左上角）
    fig.text(0.085, 0.926, "b", fontsize=21, fontweight="bold", color="#000000", ha="left", va="center")

    # 右下角无边框垂直图例（色块左边缘对齐 x≈90，宽高与行距 1:1 对齐原图）
    handles = [
        Patch(facecolor=colors[i], edgecolor="none", label=CATEGORIES[i])
        for i in range(len(CATEGORIES))
    ]
    ax.legend(
        handles=handles,
        loc="lower left",
        bbox_to_anchor=(0.505, 0.010),
        frameon=False,
        fontsize=12.0,
        handlelength=1.45,
        handleheight=0.92,
        handletextpad=0.45,
        labelspacing=0.22,
        borderaxespad=0.0,
        borderpad=0.0,
    )

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.24, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
