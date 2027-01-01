# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
from scipy.cluster.hierarchy import dendrogram

_HERE = Path(__file__).resolve()
for _cand in (Path(r"C:\Users\Cyl\Downloads\NewMathAgent"), _HERE.parents[3]):
    if (_cand / "core" / "figures" / "plot_utils.py").is_file() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))
        break
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"

_DEFAULT_COLORS = [
    "#1F77B4",
    "#FF7F0E",
    "#2CA02C",
    "#D62728",
    "#9467BD",
    "#8C564B",
    "#E377C2",
    "#BCBD22",
]

# 28 个脱敏系统模块/节点标签（自上而下排列，对应原图行 0..27）
LABELS_TOP_TO_BOTTOM = [
    "枢纽节点",
    "缓冲模块",
    "主干链路",
    "核心阵列",
    "精细过滤单元",
    "主调配通道",
    "核心处理器",
    "末端输出区",
    "主回收区",
    "分流缓存",
    "隔离表层",
    "主反应仓",
    "纯化模块",
    "导流管道",
    "控制阀门",
    "合成工位",
    "稳压腔体",
    "储能容器",
    "调节面板",
    "外防护层",
    "热交换器",
    "进气干道",
    "排液支路",
    "主驱动单元",
    "基准源端",
    "接入端口",
    "核心泵站",
    "入口端",
]

# 每行 8 类组分比例（自上而下，严格归一化至 1.0）
_RAW_PROPS = np.array([
    [0.2816, 0.5711, 0.1079, 0.0053, 0.0000, 0.0237, 0.0079, 0.0026],  # 0
    [0.1842, 0.4105, 0.3079, 0.0132, 0.0053, 0.0026, 0.0368, 0.0395],  # 1
    [0.0211, 0.4737, 0.1526, 0.0000, 0.0000, 0.1368, 0.2158, 0.0000],  # 2
    [0.0553, 0.2211, 0.3289, 0.0000, 0.0026, 0.2237, 0.1658, 0.0026],  # 3
    [0.0579, 0.1474, 0.6289, 0.0000, 0.0553, 0.0605, 0.0474, 0.0026],  # 4
    [0.0000, 0.1079, 0.4316, 0.0368, 0.1921, 0.0132, 0.1579, 0.0605],  # 5
    [0.0343, 0.0475, 0.2612, 0.0317, 0.2744, 0.1741, 0.1741, 0.0026],  # 6
    [0.1868, 0.1263, 0.1447, 0.0132, 0.1000, 0.0079, 0.1526, 0.2684],  # 7
    [0.1789, 0.2237, 0.2816, 0.0079, 0.2316, 0.0237, 0.0053, 0.0474],  # 8
    [0.3711, 0.2211, 0.1974, 0.0000, 0.0000, 0.1211, 0.0895, 0.0000],  # 9
    [0.2605, 0.2289, 0.3921, 0.0000, 0.0000, 0.0026, 0.1158, 0.0000],  # 10
    [0.3026, 0.1421, 0.4316, 0.0000, 0.0763, 0.0105, 0.0158, 0.0211],  # 11
    [0.0000, 0.0079, 0.0211, 0.0000, 0.9342, 0.0026, 0.0316, 0.0026],  # 12
    [0.0026, 0.0026, 0.0000, 0.0185, 0.9261, 0.0000, 0.0026, 0.0475],  # 13
    [0.0000, 0.0000, 0.0000, 0.0525, 0.8898, 0.0026, 0.0026, 0.0525],  # 14
    [0.0000, 0.0158, 0.0421, 0.1026, 0.5263, 0.0079, 0.0132, 0.2921],  # 15
    [0.0000, 0.0000, 0.0000, 0.0737, 0.3553, 0.0079, 0.0026, 0.5605],  # 16
    [0.0026, 0.0237, 0.0553, 0.0316, 0.3974, 0.0000, 0.0500, 0.4395],  # 17
    [0.0106, 0.0449, 0.0422, 0.1240, 0.3826, 0.0053, 0.0317, 0.3588],  # 18
    [0.0000, 0.0184, 0.0053, 0.1395, 0.3237, 0.0026, 0.0842, 0.4263],  # 19
    [0.0105, 0.0658, 0.0658, 0.0211, 0.2368, 0.0868, 0.4868, 0.0263],  # 20
    [0.0263, 0.0447, 0.1868, 0.1211, 0.4605, 0.0053, 0.0421, 0.1132],  # 21
    [0.0105, 0.1105, 0.1132, 0.0211, 0.4342, 0.0395, 0.1658, 0.1053],  # 22
    [0.0263, 0.0132, 0.0421, 0.1579, 0.0000, 0.0421, 0.1026, 0.6158],  # 23
    [0.0000, 0.0000, 0.0000, 0.1601, 0.0000, 0.0026, 0.1024, 0.7349],  # 24
    [0.0342, 0.0158, 0.0053, 0.1237, 0.0105, 0.0053, 0.0658, 0.7395],  # 25
    [0.0000, 0.0000, 0.0026, 0.6526, 0.0000, 0.0000, 0.0316, 0.3132],  # 26
    [0.0158, 0.0579, 0.0421, 0.4105, 0.0553, 0.0053, 0.0737, 0.3395],  # 27
], dtype=float)
PROPS_TOP_TO_BOTTOM = _RAW_PROPS / _RAW_PROPS.sum(axis=1, keepdims=True)


def _resolve_colors(n=8):
    pal_env = os.environ.get("NMA_FIG_PALETTE", "").strip()
    cust_env = os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    cmap_env = os.environ.get("NMA_FIG_CMAP", "").strip()
    if pal_env or cust_env:
        pal = list(get_palette("auto"))
        return [pal[i % len(pal)] for i in range(n)]
    if cmap_env:
        cmap = plt.get_cmap(cmap_env)
        return [matplotlib.colors.to_hex(cmap(v)) for v in np.linspace(0.08, 0.92, n)]
    return list(_DEFAULT_COLORS[:n])


def _build_linkage_matrix():
    """构造与 28 个有序叶子（自下而上 idx=0..27）严格一致的层次聚类连接矩阵。
    叶子索引 idx = 27 - row_top，即 idx=0 为最底行(入口端)，idx=27 为最顶行(枢纽节点)。
    """
    n = 28

    def _leaf(row_top):
        return n - 1 - row_top

    # 自底向上递归遍历（先 bottom_tree 后 top_tree），使 leaves 在 y=5..275 处自底向上严格对应 idx=0..27
    top_tree = (
        (
            (
                (11, 10, 0.13),
                9,
                0.21,
            ),
            (8, 7, 0.19),
            0.26,
        ),
        (
            (6, 5, 0.15),
            (
                4,
                (
                    (3, 2, 0.16),
                    (1, 0, 0.14),
                    0.22,
                ),
                0.25,
            ),
            0.30,
        ),
        0.34,
    )

    mid_upper_tree = (
        (14, 13, 0.08),
        12,
        0.11,
    )

    mid_lower_tree = (
        (
            (22, 21, 0.15),
            20,
            0.27,
        ),
        (
            (19, (18, 17, 0.14), 0.21),
            (16, 15, 0.17),
            0.39,
        ),
        0.52,
    )

    bottom_tree = (
        (27, 26, 0.16),
        ((25, 24, 0.11), 23, 0.17),
        0.41,
    )

    root_tree = (
        (
            (bottom_tree, mid_lower_tree, 0.72),
            mid_upper_tree,
            1.02,
        ),
        top_tree,
        1.42,
    )

    # 递归收集合并事件并用临时 id，然后按 height 升序重映射
    raw = []

    def _collect(node):
        if isinstance(node, int):
            return ("L", _leaf(node)), 1
        left, right, h = node
        lt, lsz = _collect(left)
        rt, rsz = _collect(right)
        tag = ("N", len(raw))
        raw.append((lt, rt, float(h), lsz + rsz, tag))
        return tag, lsz + rsz

    _collect(root_tree)
    raw.sort(key=lambda x: x[2])

    tag_to_id = {("L", i): i for i in range(n)}
    Z = np.zeros((n - 1, 4), dtype=float)
    for k, (lt, rt, h, sz, tag) in enumerate(raw):
        a = tag_to_id[lt]
        b = tag_to_id[rt]
        Z[k, 0] = min(a, b)
        Z[k, 1] = max(a, b)
        Z[k, 2] = h
        Z[k, 3] = sz
        tag_to_id[tag] = n + k
    return Z


def main():
    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)

    colors = _resolve_colors(8)
    n_rows = len(LABELS_TOP_TO_BOTTOM)
    y_pos = np.arange(n_rows)

    # 自下而上排列（y=0 为最底行，y=27 为最顶行）
    labels_bt = LABELS_TOP_TO_BOTTOM[::-1]
    props_bt = PROPS_TOP_TO_BOTTOM[::-1]

    # 画布尺寸严格匹配原图 729x1031 (AR = 0.7071)
    fig = plt.figure(figsize=(7.29, 10.31), facecolor="#FFFFFF")
    # 隐形边框锁死整图纵横比与四周原生留白
    fig.patches.append(
        Rectangle(
            (0.0, 0.0), 1.0, 1.0,
            transform=fig.transFigure,
            facecolor="#FFFFFF",
            edgecolor="#FFFFFF",
            linewidth=0.2,
            zorder=-10,
        )
    )

    # 主堆叠柱图坐标系（精准保持原图柱区长宽比，仅微调水平居中以适配中文字宽）
    ax_bar = fig.add_axes([0.295, 0.118, 0.530, 0.809])
    ax_dend = fig.add_axes([0.825, 0.118, 0.095, 0.809])

    left = np.zeros(n_rows, dtype=float)
    bar_height = 0.91
    for k in range(props_bt.shape[1]):
        vals = props_bt[:, k]
        ax_bar.barh(
            y_pos,
            vals,
            left=left,
            height=bar_height,
            color=colors[k],
            edgecolor="none",
            linewidth=0.0,
            align="center",
        )
        left = left + vals

    ax_bar.set_xlim(-0.016, 1.002)
    ax_bar.set_ylim(-0.62, n_rows - 0.38)

    ax_bar.set_yticks(y_pos)
    ax_bar.set_yticklabels(labels_bt, fontsize=12.5, color="#000000")
    ax_bar.set_xticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax_bar.set_xticklabels(["0", "0.25", "0.50", "0.75", "1.00"], fontsize=12.5, color="#000000")
    ax_bar.set_xlabel("组分占比", fontsize=13.5, labelpad=11, color="#000000")

    ax_bar.spines["top"].set_visible(False)
    ax_bar.spines["right"].set_visible(False)
    ax_bar.spines["left"].set_linewidth(1.2)
    ax_bar.spines["left"].set_color("#000000")
    ax_bar.spines["bottom"].set_linewidth(1.2)
    ax_bar.spines["bottom"].set_color("#000000")
    ax_bar.tick_params(axis="y", length=6.0, width=1.2, color="#000000", pad=6)
    ax_bar.tick_params(axis="x", length=6.0, width=1.2, color="#000000", pad=6)

    # 右侧层次聚类树：与 28 条横向柱严格一一对齐
    Z = _build_linkage_matrix()
    with plt.rc_context({"lines.linewidth": 1.45}):
        dendrogram(
            Z,
            ax=ax_dend,
            orientation="right",
            no_labels=True,
            color_threshold=0.0,
            above_threshold_color="#000000",
            leaf_rotation=0.0,
        )

    # scipy dendrogram 默认叶子位于 y = 5, 15, ..., 10*n - 5
    ax_dend.set_ylim(((-0.62) + 0.5) * 10.0, ((n_rows - 0.38) + 0.5) * 10.0)
    ax_dend.set_xlim(0.0, 1.48)
    ax_dend.axis("off")

    # 左上角面板标识 c
    fig.text(0.056, 0.952, "c", fontsize=26, fontweight="bold", color="#000000", va="center", ha="left")

    fig.savefig(out_png, dpi=240, bbox_inches="tight", pad_inches=0.0, facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
