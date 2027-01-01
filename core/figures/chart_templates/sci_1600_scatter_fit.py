# -*- coding: utf-8 -*-
"""d09155: 分组散点叠加统计与显著性标注 (1:1 纯代码复刻，中文脱敏版)"""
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


def _resolve_colors():
    """默认严格使用原图配色；环境变量触发换色时显著替换为新主题色。"""
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    recolored = bool(pal_env or cust_env or cmap_env)

    if cmap_env:
        cm = plt.get_cmap(cmap_env)
        c0 = matplotlib.colors.to_hex(cm(0.22))
        c1 = matplotlib.colors.to_hex(cm(0.55))
        c2 = matplotlib.colors.to_hex(cm(0.86))
        med_c = matplotlib.colors.to_hex(cm(0.95))
        return [c0, c1, c2], med_c, recolored

    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        if len(pal) < 3:
            pal = (pal * 3)[:3]
        return [pal[0], pal[1], pal[2]], "#111111", True

    # 原图精确配色：纯白 / 浅蓝灰 / 饱和钴蓝
    return ["#FFFFFF", "#CADCEB", "#0565B4"], "#000000", False


def _gen_group_data():
    """按原图各列分布密度、极值、平顶聚集带与中位数精确合成离散整数序列。"""
    rng = np.random.default_rng(20250915)

    def _from_weights(value_counts, exact_extras=()):
        arr = []
        for (lo, hi), n in value_counts:
            if lo == hi:
                arr.extend([lo] * n)
            else:
                arr.extend(rng.integers(lo, hi + 1, size=n).tolist())
        arr.extend(exact_extras)
        return np.array(arr, dtype=int)

    # Col 0: 基准参照域 - 晚期群 (n~148, max=54, median~17.5)
    g0 = _from_weights(
        [
            ((0, 0), 8),
            ((1, 5), 24),
            ((6, 12), 31),
            ((13, 21), 24),
            ((22, 29), 18),
            ((30, 38), 11),
            ((39, 46), 19),
            ((47, 53), 12),
        ],
        exact_extras=[54],
    )

    # Col 1: 基准参照域 - 留存群 (n~195, max=54 outlier, shelf at 24, median~8.5)
    g1 = _from_weights(
        [
            ((0, 0), 10),
            ((1, 5), 50),
            ((6, 11), 54),
            ((12, 18), 44),
            ((19, 23), 23),
            ((24, 24), 10),
        ],
        exact_extras=[27, 27, 28, 32, 54],
    )

    # Col 2: 基准参照域 - 终端群 (n~182, max=40, shelf at 24, median~9.0)
    g2 = _from_weights(
        [
            ((0, 0), 14),
            ((1, 5), 42),
            ((6, 11), 50),
            ((12, 18), 38),
            ((19, 23), 22),
            ((24, 24), 8),
        ],
        exact_extras=[25, 25, 26, 33, 34, 34, 36, 40],
    )

    # Col 3: 扰动参照域 - 晚期群 (n~156, max=71, median~21.0)
    g3 = _from_weights(
        [
            ((0, 0), 8),
            ((1, 6), 18),
            ((7, 14), 25),
            ((15, 22), 34),
            ((23, 30), 22),
            ((31, 38), 18),
            ((39, 46), 19),
            ((47, 51), 9),
        ],
        exact_extras=[69, 71, 71],
    )

    # Col 4: 扰动参照域 - 留存群 (n~212, max=56 outlier, median~8.5)
    g4 = _from_weights(
        [
            ((0, 0), 10),
            ((1, 5), 56),
            ((6, 11), 62),
            ((12, 18), 48),
            ((19, 26), 30),
        ],
        exact_extras=[31, 31, 34, 35, 40, 56],
    )

    # Col 5: 扰动参照域 - 终端群 (n~150, wide base at 0, max=44, median~8.5)
    g5 = _from_weights(
        [
            ((0, 0), 16),
            ((1, 5), 34),
            ((6, 11), 40),
            ((12, 18), 26),
            ((19, 23), 21),
        ],
        exact_extras=[25, 30, 32, 33, 33, 34, 35, 38, 38, 41, 44],
    )

    # Col 6: 目标聚合域 - 晚期群 (n~54, sparse, shelf at 7, max=33, median~7.0)
    g6 = _from_weights(
        [
            ((0, 0), 4),
            ((1, 3), 10),
            ((4, 6), 11),
            ((7, 7), 10),
            ((8, 9), 11),
        ],
        exact_extras=[10, 11, 19, 20, 21, 29, 33],
    )

    # Col 7: 目标聚合域 - 留存群 (n~210, max=49, median~7.5)
    g7 = _from_weights(
        [
            ((0, 0), 14),
            ((1, 4), 56),
            ((5, 9), 58),
            ((10, 15), 40),
            ((16, 22), 26),
            ((23, 28), 10),
        ],
        exact_extras=[33, 33, 37, 46, 48, 49],
    )

    # Col 8: 目标聚合域 - 终端群 (n~360, densest column, max=48, median~14.0)
    g8 = _from_weights(
        [
            ((0, 0), 16),
            ((1, 5), 60),
            ((6, 11), 74),
            ((12, 18), 80),
            ((19, 24), 52),
            ((25, 30), 41),
            ((31, 35), 24),
            ((36, 41), 11),
        ],
        exact_extras=[47, 48],
    )

    return [g0, g1, g2, g3, g4, g5, g6, g7, g8]


def _beeswarm_offsets(values, x_center, max_half_width=0.295, dx_unit=0.056, dy_unit=1.18):
    """近似 Prism 真实碰撞排布的蜂群散点定位，保留 y=0 / 平顶带自然堆叠且消除网格感。"""
    order = np.argsort(values, kind="stable")
    sorted_y = values[order].astype(float)
    placed_x = []
    placed_y = []

    # 预先生成对称候选偏移序列，保持左右视觉平衡
    rng = np.random.default_rng(int(round(x_center * 1000)) + 73)
    xs_out = np.empty(len(values), dtype=float)
    ys_out = np.empty(len(values), dtype=float)

    for idx_in_sorted, y0 in enumerate(sorted_y):
        # 仅对非零处加极小垂直抖动，保留水平平顶带与 y=0 齐底特征
        y = y0
        best_x = x_center
        # 只检查 y 距离在 dy_unit*1.2 内的已放置点，确保 O(n) 极速运行
        near = [
            (px, py)
            for px, py in zip(placed_x[-48:], placed_y[-48:])
            if abs(py - y) < dy_unit * 1.15
        ]

        if not near:
            best_x = x_center
        else:
            # 交替向左右尝试候选位置
            step = dx_unit * 0.42
            max_k = int(max_half_width / step) + 1
            side = 1 if (idx_in_sorted % 2 == 0) else -1
            found = False
            for k in range(max_k + 1):
                cands = [x_center] if k == 0 else [x_center + side * k * step, x_center - side * k * step]
                for cx in cands:
                    if abs(cx - x_center) > max_half_width:
                        continue
                    ok = True
                    for px, py in near:
                        nx = (cx - px) / dx_unit
                        ny = (y - py) / dy_unit
                        if nx * nx + ny * ny < 0.86:
                            ok = False
                            break
                    if ok:
                        best_x = cx
                        found = True
                        break
                if found:
                    break
            if not found:
                # 极密行在最大宽度内均匀错落（保持 y=0 平齐，其它极小抖动）
                best_x = x_center + rng.uniform(-max_half_width, max_half_width)
                if y0 > 0:
                    y = y0 + rng.uniform(-0.32, 0.32)

        placed_x.append(best_x)
        placed_y.append(y)
        orig_idx = order[idx_in_sorted]
        xs_out[orig_idx] = best_x
        ys_out[orig_idx] = y

    return xs_out, ys_out


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(
        os.environ.get("NMA_FIG_OUT_PNG", "out.png")
    )
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors, med_color, recolored = _resolve_colors()
    groups = _gen_group_data()
    # 目标中位线位置微调展示（与合成数据实际中位数保持一致）
    sub_labels = ["后期群", "留存群", "终端群"] * 3
    super_labels = [
        (0, 2, "基准参照域"),
        (3, 5, "扰动参照域"),
        (6, 8, "目标聚合域"),
    ]

    # 画布尺寸精确匹配原图 1035x598 (AR = 1.7308)
    fig = plt.figure(figsize=(8.625, 4.983), dpi=240, facecolor="#FFFFFF")
    ax = fig.add_axes([0.135, 0.218, 0.818, 0.592])
    ax.set_facecolor("#FFFFFF")

    # 绘制 9 列蜂群散点与中位线（匹配原图圆点大小与粗黑描边）
    edge_color = "#111111"
    for i, vals in enumerate(groups):
        half_w = 0.305 if i == 8 else (0.255 if i % 3 == 0 else 0.285)
        xs, ys = _beeswarm_offsets(vals, float(i), max_half_width=half_w, dx_unit=0.068, dy_unit=1.35)
        fill = colors[i % 3]
        ax.scatter(
            xs,
            ys,
            s=23.5,
            facecolors=fill,
            edgecolors=edge_color,
            linewidths=0.78,
            zorder=3,
            clip_on=False,
        )
        # 粗黑中位数横线
        med = float(np.median(vals))
        ax.plot(
            [i - 0.25, i + 0.25],
            [med, med],
            color=med_color,
            linewidth=2.75,
            solid_capstyle="butt",
            zorder=5,
        )

    # 组间竖向虚线分隔符（仅画至数据顶部 y=67）
    for div_x in (2.5, 5.5):
        ax.plot(
            [div_x, div_x],
            [0.0, 67.0],
            color="#222222",
            linewidth=0.82,
            linestyle=(0, (6.5, 5.5)),
            zorder=2,
        )

    # 顶部三条显著性横线与标注（无垂线短脚，还原原图风格）
    sig_specs = [
        (0.0, 6.0, 74.2, 3.0, "$P < 0.001$"),
        (5.0, 8.0, 76.2, 6.80, "$P < 0.001$"),
        (2.0, 8.0, 85.2, 5.0, "$P < 0.001$"),
    ]
    for x1, x2, y_line, x_txt, txt in sig_specs:
        ax.plot(
            [x1, x2],
            [y_line, y_line],
            color="#000000",
            linewidth=0.88,
            solid_capstyle="butt",
            clip_on=False,
            zorder=6,
        )
        ax.text(
            x_txt,
            y_line + 1.4,
            txt,
            ha="center",
            va="bottom",
            fontsize=11.8,
            color="#000000",
            clip_on=False,
            zorder=6,
        )

    # 坐标轴范围、刻度与脊线
    ax.set_xlim(-0.52, 8.52)
    ax.set_ylim(0, 80)
    ax.set_yticks([0, 20, 40, 60, 80])
    ax.set_yticklabels(["0", "20", "40", "60", "80"], fontsize=11.0, color="#000000")
    ax.set_xticks(np.arange(9))
    ax.set_xticklabels(sub_labels, fontsize=10.6, color="#000000")
    ax.tick_params(axis="y", direction="out", length=6.0, width=0.85, pad=6, colors="#000000")
    ax.tick_params(axis="x", direction="out", length=4.5, width=0.85, pad=6, colors="#000000")

    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_linewidth(0.85)
    ax.spines["bottom"].set_linewidth(0.85)
    ax.spines["left"].set_color("#000000")
    ax.spines["bottom"].set_color("#000000")

    # Y 轴标题
    ax.set_ylabel("单单元特征偏移量 (单位)", fontsize=12.4, color="#000000", labelpad=10)

    # 底部三级大组横线与中文标题（使用 x轴数据 + y轴比例混合坐标）
    trans = ax.get_xaxis_transform()
    bar_y = -0.150
    lbl_y = -0.195
    line_col = colors[2] if recolored else "#000000"
    for x0, x1, title in super_labels:
        ax.plot(
            [x0 - 0.16, x1 + 0.16],
            [bar_y, bar_y],
            transform=trans,
            color=line_col if recolored else "#000000",
            linewidth=0.95 if not recolored else 1.2,
            solid_capstyle="butt",
            clip_on=False,
        )
        ax.text(
            0.5 * (x0 + x1),
            lbl_y,
            title,
            transform=trans,
            ha="center",
            va="top",
            fontsize=12.6,
            color="#000000",
            clip_on=False,
        )

    # 换色模式下对左上角面板标做轻微视觉呼应，默认纯黑
    panel_col = colors[2] if recolored else "#000000"
    fig.text(
        0.044,
        0.922,
        "d",
        fontsize=23.0,
        fontweight="bold",
        ha="left",
        va="top",
        color=panel_col,
    )

    # 固定画布保存以 1:1 严格锁死原图宽高比 1.731（无裁切溢出）
    fig.savefig(out_png, dpi=240, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
