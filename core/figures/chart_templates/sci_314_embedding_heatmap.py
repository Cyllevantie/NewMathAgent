import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.path import Path as MplPath
import numpy as np
from scipy.ndimage import gaussian_filter

_NMA_ROOT = str(Path(__file__).resolve().parents[3]) if len(Path(__file__).resolve().parents) >= 4 and (Path(__file__).resolve().parents[3] / "core" / "figures").is_dir() else r"C:\Users\Cyl\Downloads\NewMathAgent"
if _NMA_ROOT not in sys.path and Path(_NMA_ROOT).is_dir():
    sys.path.insert(0, _NMA_ROOT)
from core.figures.plot_utils import get_palette  # noqa: E402

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["svg.fonttype"] = "none"
plt.rcParams["mathtext.fontset"] = "stix"


def _is_recolor_mode():
    return bool(
        os.environ.get("NMA_FIG_PALETTE", "").strip()
        or os.environ.get("NMA_FIG_CUSTOM_COLORS", "").strip()
    )


def _get_colors():
    default_pca = [
        "#F50A0A",  # 簇群 A (红)
        "#8A2BE2",  # 簇群 B (紫)
        "#00E5EE",  # 簇群 C (青)
        "#FFA500",  # 簇群 D (橙)
        "#111111",  # 簇群 E (黑)
        "#0B24FB",  # 簇群 F (蓝)
        "#14F014",  # 其他簇群 (绿)
    ]
    default_seg = [
        "#FFA96E",  # M1 浅橙
        "#78AAB5",  # M2 灰蓝青
        "#A7B2C9",  # M3 雾蓝灰
        "#DEC2BA",  # M4 暖藕粉
        "#D8B0B5",  # M5 淡玫瑰
        "#BBDCD3",  # M6 浅薄荷
        "#949494",  # M7 中灰
    ]
    default_inv = "#64EF64"
    default_box = ["#F8766D", "#00BFC4"]  # 受控组, 开放组

    if _is_recolor_mode():
        pal = list(get_palette("auto"))
        if len(pal) < 7:
            base = list(pal)
            while len(pal) < 7:
                pal.extend(base)
        pca_cols = [pal[i % len(pal)] for i in range(7)]
        seg_cols = [pal[(i + 1) % len(pal)] for i in range(7)]
        inv_col = pal[3 % len(pal)]
        box_cols = [pal[0], pal[1 % len(pal)]]
    else:
        pca_cols = default_pca
        seg_cols = default_seg
        inv_col = default_inv
        box_cols = default_box

    env_cmap = os.environ.get("NMA_FIG_CMAP", "").strip()
    if env_cmap:
        cmap = plt.get_cmap(env_cmap)
    else:
        # 复刻原图鲜明黄-橙-红热图配色
        cmap = LinearSegmentedColormap.from_list(
            "ref_hot_yellow",
            [
                (0.00, "#FFF900"),
                (0.22, "#FFEE00"),
                (0.45, "#FFC400"),
                (0.66, "#FF6E00"),
                (0.84, "#F51A00"),
                (1.00, "#C40000"),
            ],
        )

    return pca_cols, seg_cols, inv_col, box_cols, cmap


def _draw_ribbon(ax, x0a, x0b, y0, x1a, x1b, y1, color, alpha=0.88, edgecolor="none", lw=0.0, zorder=2):
    """用三次贝塞尔曲线绘制两层模块间的平滑共线性/易位/倒位带状连接。"""
    ym = 0.5 * (y0 + y1)
    verts = [
        (x0a, y0),
        (x0a, ym),
        (x1a, ym),
        (x1a, y1),
        (x1b, y1),
        (x1b, ym),
        (x0b, ym),
        (x0b, y0),
        (x0a, y0),
    ]
    codes = [
        MplPath.MOVETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.LINETO,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CURVE4,
        MplPath.CLOSEPOLY,
    ]
    patch = mpatches.PathPatch(
        MplPath(verts, codes),
        facecolor=color,
        edgecolor=edgecolor,
        linewidth=lw,
        alpha=alpha,
        zorder=zorder,
    )
    ax.add_patch(patch)


def _generate_pca_data(rng):
    """构建与原图 PC3-PC4 星芒多臂几何形状一致的背景点云与高亮样本。"""
    parts = []

    # 1. 核心宽厚云团 (偏下偏右)
    n1 = 3600
    u1 = rng.normal(0.001, 0.0046, n1)
    v1 = rng.normal(-0.0015, 0.0038, n1)
    parts.append(np.column_stack([u1, v1]))

    # 2. 左向细长臂 (-0.012, -0.001)
    t2 = rng.beta(1.8, 1.3, 1200)
    x2 = -0.0125 + 0.012 * t2 + rng.normal(0, 0.0007, 1200)
    y2 = -0.0012 + 0.0022 * t2 + rng.normal(0, 0.0011 * (0.4 + 0.9 * t2), 1200)
    parts.append(np.column_stack([x2, y2]))

    # 3. 顶部尖塔臂 (-0.003, 0.0185) + 右肩 (0.003, 0.013)
    t3 = rng.beta(1.5, 1.4, 1300)
    x3 = -0.0032 + 0.0035 * t3 + rng.normal(0, 0.0010 + 0.0020 * t3, 1300)
    y3 = 0.0188 - 0.019 * t3 + rng.normal(0, 0.0009, 1300)
    parts.append(np.column_stack([x3, y3]))

    # 上右肩
    n3b = 450
    x3b = rng.normal(0.0018, 0.0022, n3b)
    y3b = rng.normal(0.0115, 0.0024, n3b)
    parts.append(np.column_stack([x3b, y3b]))

    # 4. 下左细长垂臂 (-0.004, -0.0225)
    t4 = rng.beta(1.7, 1.3, 1050)
    x4 = -0.0042 + 0.0032 * t4 + rng.normal(0, 0.00055 + 0.0011 * t4, 1050)
    y4 = -0.0225 + 0.021 * t4 + rng.normal(0, 0.0008, 1050)
    parts.append(np.column_stack([x4, y4]))

    # 5. 右下密集三角尾角 (0.013, -0.0075)
    t5 = rng.beta(1.5, 1.2, 1100)
    x5 = 0.0138 - 0.011 * t5 + rng.normal(0, 0.0012, 1100)
    y5 = -0.0078 + 0.0065 * t5 + rng.normal(0, 0.0012 + 0.0016 * t5, 1100)
    parts.append(np.column_stack([x5, y5]))

    # 6. 右上稀疏翼展 (0.014, 0.0075)
    t6 = rng.uniform(0, 1, 550)
    x6 = 0.002 + 0.0128 * t6 + rng.normal(0, 0.0015, 550)
    y6 = 0.001 + 0.0072 * t6 + rng.normal(0, 0.0023 * (1 - 0.35 * t6), 550)
    parts.append(np.column_stack([x6, y6]))

    # 7. 右中边缘散点
    n7 = 350
    x7 = rng.normal(0.0085, 0.0024, n7)
    y7 = rng.normal(-0.0012, 0.0025, n7)
    parts.append(np.column_stack([x7, y7]))

    bg = np.vstack(parts)
    # 裁剪至自然视觉边界
    mask = (
        (bg[:, 0] > -0.0140)
        & (bg[:, 0] < 0.0155)
        & (bg[:, 1] > -0.0235)
        & (bg[:, 1] < 0.0205)
    )
    bg = bg[mask]

    # 高亮前景 7 个簇群坐标（高度还原原图空间分布）
    groups = {
        "簇群 A": np.array([
            [-0.0118, -0.0005], [-0.0104, -0.0009], [-0.0094, -0.0005],
            [-0.0074, -0.0001], [-0.0067, -0.0009], [-0.0061, -0.0002],
            [-0.0060, -0.0012], [-0.0023, 0.0031],  [-0.0001, 0.0005],
            [0.0001, 0.0138],   [0.0031, -0.0046],  [0.0039, -0.0018],
            [0.0138, -0.0082],
        ]),
        "簇群 B": np.array([
            [0.0110, 0.0048], [0.0138, 0.0076], [0.0146, 0.0072],
        ]),
        "簇群 C": np.array([
            [0.0007, -0.0001], [0.0009, -0.0017], [0.0013, -0.0026],
        ]),
        "簇群 D": np.array([
            [-0.0101, 0.0026], [-0.0087, 0.0030], [-0.0068, 0.0054],
            [-0.0064, 0.0036], [-0.0039, 0.0051], [-0.0024, 0.0145],
            [-0.0017, 0.0082], [-0.0016, 0.0124], [0.0014, 0.0132],
            [0.0021, 0.0132],  [0.0056, 0.0097],  [0.0085, -0.0002],
            [0.0106, -0.0079],
        ]),
        "簇群 E": np.array([
            [-0.0040, -0.0013], [-0.0025, 0.0185], [-0.0024, 0.0175],
            [-0.0021, 0.0078],  [-0.0016, 0.0078], [0.0001, 0.0172],
            [0.0004, 0.0102],   [0.0005, 0.0118],
        ]),
        "簇群 F": np.array([
            [-0.0043, -0.0220], [-0.0038, -0.0193], [-0.0037, -0.0135],
            [0.0057, -0.0085],
        ]),
        "其他簇群": np.array([
            [-0.0082, -0.0003], [-0.0037, 0.0013], [0.0033, -0.0020],
        ]),
    }
    return bg, groups


def _generate_heatmap_matrix(rng, seg_lengths):
    """生成 1:1 结构化对称相关/连锁热图（含对角强块与 M2-M4 交叉热点）。"""
    total_len = sum(seg_lengths)
    n = 160
    edges = np.round(np.cumsum([0.0] + list(seg_lengths)) / total_len * n).astype(int)
    edges[-1] = n
    centers = 0.5 * (edges[:-1] + edges[1:])
    widths = np.maximum(edges[1:] - edges[:-1], 1).astype(float)

    yy, xx = np.mgrid[0:n, 0:n]
    dist = np.abs(xx - yy)

    # 1. 基础背景与微弱随机噪声
    mat = 0.06 + rng.uniform(0.0, 0.08, (n, n))
    # 添加行列条纹感
    row_bias = rng.normal(0.0, 0.032, n)
    mat += row_bias[:, None] + row_bias[None, :]

    # 2. 对角带（锐利细窄红线 + 清晰方正热点块，1:1 复刻原图）
    mat += 0.80 * np.exp(-dist / 2.2) + 0.13 * np.exp(-dist / 6.0)

    # 3. 各模块内部强对角红块 (M5 最醒目宽厚，M2/M4/M6/M7 次之)
    diag_strengths = [0.42, 0.68, 0.34, 0.56, 0.82, 0.58, 0.52]
    diag_sigmas = [2.6, 4.8, 2.3, 4.2, 5.4, 4.0, 3.8]
    for i in range(7):
        c = centers[i]
        s = diag_sigmas[i]
        blk = np.exp(-(((xx - c) ** 2 + (yy - c) ** 2) / (2.0 * s * s)))
        sq = np.exp(-((np.abs(xx - c) / (s * 1.12)) ** 4 + (np.abs(yy - c) / (s * 1.12)) ** 4))
        mat += diag_strengths[i] * (0.35 * blk + 0.65 * sq)

    # 4. 标志性非对角热点：(M2, M4) 极强，(M2, M6)/(M4, M6) 中等，(M2, M7)/(M4, M7) 轻微
    cross_pairs = [
        (1, 3, 0.80, 4.0),  # M2 <-> M4 强热点
        (1, 5, 0.28, 3.8),  # M2 <-> M6
        (3, 5, 0.30, 3.8),  # M4 <-> M6
        (1, 6, 0.19, 3.6),  # M2 <-> M7
        (3, 6, 0.21, 3.6),  # M4 <-> M7
        (5, 6, 0.17, 3.3),  # M6 <-> M7
        (0, 3, 0.13, 3.1),  # M1 <-> M4
        (0, 1, 0.12, 3.0),  # M1 <-> M2
        (2, 4, 0.10, 3.3),  # M3 <-> M5
    ]
    for i, j, amp, sig in cross_pairs:
        ci, cj = centers[i], centers[j]
        patch_ij = np.exp(-(((xx - ci) / sig) ** 2 + ((yy - cj) / sig) ** 2) * 0.72)
        patch_ji = np.exp(-(((xx - cj) / sig) ** 2 + ((yy - ci) / sig) ** 2) * 0.72)
        mat += amp * (patch_ij + patch_ji)

    # 5. 模拟真实高密矩阵的细微网格起伏纹理
    low_freq = gaussian_filter(rng.normal(0.0, 0.085, (n, n)), sigma=1.9)
    low_freq = 0.5 * (low_freq + low_freq.T)
    hi_freq = gaussian_filter(rng.normal(0.0, 0.052, (n, n)), sigma=0.55)
    hi_freq = 0.5 * (hi_freq + hi_freq.T)
    stripe = gaussian_filter(rng.normal(0.0, 0.030, n), sigma=0.8)
    mat = mat + low_freq + hi_freq + 0.55 * (stripe[:, None] + stripe[None, :])

    # 保证严格对称并强化黄底与深红对比
    mat = 0.5 * (mat + mat.T)
    mat = np.clip(mat, 0.0, 1.0)
    mat = np.power(mat, 1.24)
    return mat, edges, centers


def _generate_box_data(rng):
    """生成两条单拷贝核心规模饱和曲线箱线数据（受控组 n=53, 开放组 n=23）。"""
    # 受控组: n = 1..53
    dom_x = np.arange(1, 54)
    dom_data = []
    # 精确锚点曲线拟合：n=1->426, n=2->472, n=5->524, n=10->557, n=15->581, n=20->598, n=30->620, n=40->635, n=53->651
    for n in dom_x:
        if n == 1:
            med = 426.0
            sd = 6.2
        else:
            med = 423.0 + 41.2 * np.log(n) + 1.18 * n
            sd = max(0.7, 9.2 * np.exp(-n / 18.0) + 1.0 * (54 - n) / 53.0)
        vals = rng.normal(med, sd, 120)
        if n in (1, 2, 3, 4, 5, 6, 7, 8, 9, 11, 13, 15, 17, 19, 21, 23, 25, 27, 29, 31, 33, 35, 38, 40, 42, 44, 46, 48, 50, 52):
            vals = np.append(vals, [med - 3.3 * sd - rng.uniform(0.5, 2.2)])
        if 2 <= n <= 12:
            vals = np.append(vals, [med + 3.0 * sd + rng.uniform(0.3, 1.4)])
        dom_data.append(vals)

    # 开放组: n = 3..23 (从 n=3 开始，陡峭上升至 699)
    wild_x = np.arange(3, 24)
    wild_data = []
    for n in wild_x:
        t = (n - 3) / 20.0
        med = 519.0 + 180.0 * (1.0 - np.exp(-2.15 * t)) / (1.0 - np.exp(-2.15))
        sd = max(0.8, 7.6 * (1.0 - 0.85 * t))
        vals = rng.normal(med, sd, 110)
        if n in (4, 6, 9, 12, 16, 19, 22):
            vals = np.append(vals, [med - 3.0 * sd])
        wild_data.append(vals)

    return dom_x, dom_data, wild_x, wild_data


def main():
    rng = np.random.default_rng(20260314)
    pca_cols, seg_cols, inv_col, box_cols, heatmap_cmap = _get_colors()

    fig = plt.figure(figsize=(11.6, 10.0), facecolor="#FFFFFF")

    # ============================================================
    # Panel a: 主成分散点图 (PC3 vs PC4) + 外部图例
    # ============================================================
    ax_a = fig.add_axes([0.068, 0.556, 0.330, 0.390])
    bg_pts, groups = _generate_pca_data(rng)

    ax_a.scatter(
        bg_pts[:, 0], bg_pts[:, 1],
        s=2.6, c="#D5D6D8", alpha=0.88, linewidths=0, rasterized=True, zorder=1
    )

    legend_handles = []
    for idx, (label, pts) in enumerate(groups.items()):
        c = pca_cols[idx]
        ax_a.scatter(
            pts[:, 0], pts[:, 1],
            s=36, c=c, edgecolors="#FFFFFF", linewidths=0.25, zorder=3 + idx * 0.05
        )
        h = plt.Line2D(
            [0], [0], marker="o", color="none",
            markerfacecolor=c, markeredgecolor="none",
            markersize=7.2, label=label
        )
        legend_handles.append(h)

    ax_a.set_xlim(-0.0153, 0.0170)
    ax_a.set_ylim(-0.0245, 0.0222)
    ax_a.set_xticks([-0.01, 0.0, 0.01])
    ax_a.set_yticks([-0.02, -0.01, 0.0, 0.01, 0.02])
    ax_a.tick_params(axis="both", labelsize=8.5, length=3.8, width=0.8, pad=3.5)
    ax_a.set_xlabel("主成分 3 (1.29%)", fontsize=10.5, labelpad=6)
    ax_a.set_ylabel("主成分 4 (0.91%)", fontsize=10.5, labelpad=4)
    for sp in ax_a.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#111111")

    ax_a.legend(
        handles=legend_handles,
        loc="upper left",
        bbox_to_anchor=(1.03, 0.94),
        frameon=False,
        fontsize=9.4,
        handletextpad=0.35,
        labelspacing=0.68,
        borderaxespad=0.0,
    )

    # ============================================================
    # Panel b: 多工况模块共线性与重排带状图
    # ============================================================
    ax_b = fig.add_axes([0.652, 0.542, 0.340, 0.422])
    seg_names = ["M1", "M2", "M3", "M4", "M5", "M6", "M7"]
    seg_lens = [0.51, 0.72, 0.64, 0.60, 0.63, 0.56, 0.63]
    gap = 0.022
    starts = []
    ends = []
    cur = 0.0
    for L in seg_lens:
        starts.append(cur)
        ends.append(cur + L)
        cur += L + gap
    total_w = cur - gap

    track_names = ["工况 S1", "工况 S2", "工况 S3", "基准 Ref", "工况 S4"]
    y_rows = [4.0, 3.0, 2.0, 1.0, 0.0]
    bar_h = 0.17

    # 顶层比例尺 (1,000 单位)
    scale_x0 = starts[3] + 0.05
    scale_x1 = scale_x0 + 0.92
    scale_y = 4.39
    ax_b.plot([scale_x0, scale_x1], [scale_y, scale_y], color="#C8C8C8", lw=1.2, zorder=1)
    ax_b.plot([scale_x0, scale_x0], [scale_y - 0.055, scale_y + 0.055], color="#C8C8C8", lw=1.2, zorder=1)
    ax_b.plot([scale_x1, scale_x1], [scale_y - 0.055, scale_y + 0.055], color="#C8C8C8", lw=1.2, zorder=1)
    ax_b.text(
        0.5 * (scale_x0 + scale_x1), scale_y - 0.115, "1,000 单位",
        ha="center", va="center", fontsize=8.8, color="#8C8C8C"
    )

    def _draw_standard_collinear(y_top, y_bot, skip_idxs=()):
        for i in range(7):
            if i in skip_idxs:
                continue
            _draw_ribbon(
                ax_b,
                starts[i] + 0.008, ends[i] - 0.008, y_top,
                starts[i] + 0.008, ends[i] - 0.008, y_bot,
                color=seg_cols[i], alpha=0.88, edgecolor=seg_cols[i], lw=0.2, zorder=2
            )

    # ---- 层 0: 工况 S1 (4.0) -> 工况 S2 (3.0) ----
    yt, yb = 4.0 - bar_h / 2, 3.0 + bar_h / 2
    _draw_standard_collinear(yt, yb, skip_idxs=(1, 6))
    # M2 内部交叉重排 + 多色细易位带
    s2, e2 = starts[1], ends[1]
    _draw_ribbon(ax_b, s2 + 0.02, s2 + 0.30, yt, s2 + 0.36, e2 - 0.04, yb, seg_cols[1], alpha=0.68, edgecolor="#7D6250", lw=0.35, zorder=3)
    _draw_ribbon(ax_b, s2 + 0.32, e2 - 0.02, yt, s2 + 0.02, s2 + 0.36, yb, seg_cols[3], alpha=0.58, edgecolor="#6E786E", lw=0.35, zorder=2)
    # 细彩条增加原图真实精细感
    for k, f0, f1, fc in [
        (0, 0.08, 0.11, "#E86850"),
        (1, 0.45, 0.48, "#62BA70"),
        (2, 0.62, 0.66, "#D88050"),
    ]:
        _draw_ribbon(
            ax_b,
            s2 + f0 * seg_lens[1], s2 + f1 * seg_lens[1], yt,
            s2 + (0.9 - f1) * seg_lens[1], s2 + (0.9 - f0) * seg_lens[1], yb,
            fc, alpha=0.72, zorder=4
        )
    # M7 右侧标志性亮绿 X 型倒位
    s7, e7 = starts[6], ends[6]
    _draw_ribbon(ax_b, s7 + 0.01, s7 + 0.43, yt, s7 + 0.01, s7 + 0.43, yb, seg_cols[6], alpha=0.90, zorder=2)
    _draw_ribbon(ax_b, s7 + 0.44, s7 + 0.52, yt, s7 + 0.52, e7 - 0.01, yb, inv_col, alpha=0.88, zorder=3)
    _draw_ribbon(ax_b, s7 + 0.52, e7 - 0.01, yt, s7 + 0.44, s7 + 0.52, yb, inv_col, alpha=0.88, zorder=4)
    # M4 微弱绿条
    _draw_ribbon(ax_b, starts[3] + 0.24, starts[3] + 0.27, yt, starts[3] + 0.24, starts[3] + 0.27, yb, inv_col, alpha=0.72, zorder=3)

    # ---- 层 1: 工况 S2 (3.0) -> 工况 S3 (2.0) ----
    yt, yb = 3.0 - bar_h / 2, 2.0 + bar_h / 2
    _draw_standard_collinear(yt, yb, skip_idxs=(1, 3, 6))
    s4, e4 = starts[3], ends[3]
    # M2 左侧保留窄条直连
    _draw_ribbon(ax_b, s2 + 0.01, s2 + 0.34, yt, s2 + 0.01, s2 + 0.34, yb, seg_cols[1], alpha=0.88, zorder=2)
    # M2 <-> M4 经典双弧交叉编织大易位（跨越 M3）
    _draw_ribbon(ax_b, s2 + 0.32, s2 + 0.65, yt, s4 + 0.05, s4 + 0.46, yb, seg_cols[3], alpha=0.68, edgecolor="#7E706A", lw=0.28, zorder=4)
    _draw_ribbon(ax_b, s4 + 0.05, s4 + 0.46, yt, s2 + 0.32, s2 + 0.65, yb, seg_cols[1], alpha=0.72, edgecolor="#5D7D84", lw=0.28, zorder=5)
    # M4 右侧窄直连 + 细绿倒位
    _draw_ribbon(ax_b, s4 + 0.44, e4 - 0.01, yt, s4 + 0.44, e4 - 0.01, yb, seg_cols[3], alpha=0.86, zorder=2)
    _draw_ribbon(ax_b, s4 + 0.03, s4 + 0.06, yt, s4 + 0.03, s4 + 0.06, yb, inv_col, alpha=0.78, zorder=6)
    # M7 右侧细绿倒位带
    _draw_ribbon(ax_b, s7 + 0.01, s7 + 0.42, yt, s7 + 0.01, s7 + 0.42, yb, seg_cols[6], alpha=0.90, zorder=2)
    _draw_ribbon(ax_b, s7 + 0.45, s7 + 0.54, yt, s7 + 0.45, s7 + 0.54, yb, seg_cols[6], alpha=0.90, zorder=2)
    _draw_ribbon(ax_b, s7 + 0.55, e7 - 0.01, yt, s7 + 0.42, s7 + 0.50, yb, inv_col, alpha=0.88, zorder=3)
    _draw_ribbon(ax_b, s7 + 0.42, s7 + 0.49, yt, s7 + 0.55, e7 - 0.01, yb, inv_col, alpha=0.82, zorder=4)

    # ---- 层 2: 工况 S3 (2.0) -> 基准 Ref (1.0) ----
    yt, yb = 2.0 - bar_h / 2, 1.0 + bar_h / 2
    _draw_standard_collinear(yt, yb, skip_idxs=(1, 3, 5, 6))
    # 再次交叉回换 M2 <-> M4：基准 Ref 的 M4 右侧呈现鲜明青蓝色带
    _draw_ribbon(ax_b, s2 + 0.01, s2 + 0.30, yt, s2 + 0.01, s2 + 0.24, yb, seg_cols[1], alpha=0.88, zorder=2)
    _draw_ribbon(ax_b, s2 + 0.30, s2 + 0.65, yt, s4 + 0.16, e4 - 0.02, yb, seg_cols[1], alpha=0.78, edgecolor="#53757C", lw=0.28, zorder=5)
    _draw_ribbon(ax_b, s4 + 0.06, s4 + 0.44, yt, s2 + 0.06, s2 + 0.46, yb, seg_cols[3], alpha=0.66, edgecolor="#8A766F", lw=0.28, zorder=4)
    # 标志性亮绿细边沿倒位
    _draw_ribbon(ax_b, s4 + 0.01, s4 + 0.04, yt, s4 + 0.01, s4 + 0.04, yb, inv_col, alpha=0.82, zorder=6)
    _draw_ribbon(ax_b, s2 + 0.65, e2 - 0.02, yt, s4 + 0.50, e4 - 0.02, yb, inv_col, alpha=0.62, zorder=6)
    # M6 细绿竖带
    s6, e6 = starts[5], ends[5]
    _draw_ribbon(ax_b, s6 + 0.01, s6 + 0.25, yt, s6 + 0.01, s6 + 0.25, yb, seg_cols[5], alpha=0.90, zorder=2)
    _draw_ribbon(ax_b, s6 + 0.27, e6 - 0.01, yt, s6 + 0.27, e6 - 0.01, yb, seg_cols[5], alpha=0.90, zorder=2)
    _draw_ribbon(ax_b, s6 + 0.24, s6 + 0.28, yt, s6 + 0.24, s6 + 0.28, yb, inv_col, alpha=0.82, zorder=3)
    # M7 + 细绿倒位
    _draw_ribbon(ax_b, s7 + 0.01, s7 + 0.36, yt, s7 + 0.01, s7 + 0.36, yb, seg_cols[6], alpha=0.90, zorder=2)
    _draw_ribbon(ax_b, s7 + 0.40, e7 - 0.01, yt, s7 + 0.40, e7 - 0.01, yb, seg_cols[6], alpha=0.90, zorder=2)
    _draw_ribbon(ax_b, s7 + 0.35, s7 + 0.41, yt, s7 + 0.38, s7 + 0.42, yb, inv_col, alpha=0.85, zorder=3)

    # ---- 层 3: 基准 Ref (1.0) -> 工况 S4 (0.0) ----
    yt, yb = 1.0 - bar_h / 2, 0.0 + bar_h / 2
    _draw_standard_collinear(yt, yb, skip_idxs=(1, 3, 5, 6))
    # M2 标志性亮绿对称沙漏/蝶形 X 倒位（两侧清晰留白）
    ax_b.fill(
        [s2 + 0.06, s2 + 0.62, s2 + 0.38, s2 + 0.30],
        [yt, yt, 0.5 * (yt + yb) + 0.03, 0.5 * (yt + yb) + 0.03],
        color=inv_col, alpha=0.92, edgecolor="#49C849", linewidth=0.3, zorder=3
    )
    ax_b.fill(
        [s2 + 0.30, s2 + 0.38, s2 + 0.66, s2 + 0.08],
        [0.5 * (yt + yb) - 0.03, 0.5 * (yt + yb) - 0.03, yb, yb],
        color=inv_col, alpha=0.92, edgecolor="#49C849", linewidth=0.3, zorder=3
    )
    _draw_ribbon(ax_b, s2 + 0.02, s2 + 0.06, yt, s2 + 0.02, s2 + 0.06, yb, seg_cols[3], alpha=0.55, zorder=2)
    _draw_ribbon(ax_b, e2 - 0.06, e2 - 0.02, yt, e2 - 0.06, e2 - 0.02, yb, seg_cols[3], alpha=0.55, zorder=2)
    # M4 左暖藕粉 + 右青蓝（承接上层 Ref 易位色带，高度还原 Morex 4H）
    _draw_ribbon(ax_b, s4 + 0.01, s4 + 0.16, yt, s4 + 0.01, s4 + 0.16, yb, seg_cols[3], alpha=0.88, zorder=2)
    _draw_ribbon(ax_b, s4 + 0.16, e4 - 0.01, yt, s4 + 0.16, e4 - 0.01, yb, seg_cols[1], alpha=0.88, zorder=2)
    # M6 细绿带
    _draw_ribbon(ax_b, s6 + 0.01, s6 + 0.30, yt, s6 + 0.01, s6 + 0.30, yb, seg_cols[5], alpha=0.90, zorder=2)
    _draw_ribbon(ax_b, s6 + 0.32, e6 - 0.01, yt, s6 + 0.32, e6 - 0.01, yb, seg_cols[5], alpha=0.90, zorder=2)
    _draw_ribbon(ax_b, s6 + 0.30, s6 + 0.325, yt, s6 + 0.30, s6 + 0.325, yb, inv_col, alpha=0.80, zorder=3)
    # M7
    _draw_ribbon(ax_b, s7 + 0.01, e7 - 0.01, yt, s7 + 0.01, e7 - 0.01, yb, seg_cols[6], alpha=0.90, zorder=2)

    # 绘制 5 条轨道上的灰色圆角模块条与标签
    for y, tname in zip(y_rows, track_names):
        ax_b.text(
            -0.08, y, tname,
            ha="right", va="center", fontsize=9.8, color="#111111"
        )
        for i, sname in enumerate(seg_names):
            rect = mpatches.FancyBboxPatch(
                (starts[i] + 0.012, y - bar_h / 2 + 0.01),
                seg_lens[i] - 0.024,
                bar_h - 0.02,
                boxstyle="round,pad=0.01,rounding_size=0.055",
                facecolor="#CED0D2",
                edgecolor="#B8BABD",
                linewidth=0.35,
                zorder=10,
            )
            ax_b.add_patch(rect)
            ax_b.text(
                0.5 * (starts[i] + ends[i]), y, sname,
                ha="center", va="center", fontsize=8.4, color="#111111", zorder=11
            )

    ax_b.set_xlim(-0.02, total_w + 0.03)
    ax_b.set_ylim(-0.22, 4.52)
    ax_b.axis("off")
    ax_b.text(
        0.5 * total_w, -0.34, "按物理位置缩放的模块序列",
        ha="center", va="top", fontsize=9.8, color="#111111"
    )

    # ============================================================
    # Panel c: 对称模块相似性热图 (M1 - M7)
    # ============================================================
    ax_c = fig.add_axes([0.024, 0.048, 0.344, 0.399])  # 精确 1:1 正方形
    mat, edges, centers = _generate_heatmap_matrix(rng, seg_lens)
    ax_c.imshow(
        mat,
        origin="lower",
        cmap=heatmap_cmap,
        vmin=0.0,
        vmax=1.0,
        interpolation="nearest",
        aspect="auto",
        extent=[0, mat.shape[1], 0, mat.shape[0]],
    )

    # 虚线模块分割网格
    for e in edges[1:-1]:
        ax_c.axvline(e, color="#7A7A3A", linestyle="--", linewidth=0.72, alpha=0.58)
        ax_c.axhline(e, color="#7A7A3A", linestyle="--", linewidth=0.72, alpha=0.58)

    ax_c.set_xticks(centers)
    ax_c.set_xticklabels(seg_names, fontsize=9.5)
    ax_c.set_yticks(centers)
    ax_c.set_yticklabels(seg_names, fontsize=9.5)
    ax_c.tick_params(axis="both", length=3.2, width=0.75, pad=3.2)
    for sp in ax_c.spines.values():
        sp.set_linewidth(0.85)
        sp.set_color("#111111")

    # ============================================================
    # Panel d: 单拷贝核心规模累计箱线图
    # ============================================================
    ax_d = fig.add_axes([0.456, 0.048, 0.530, 0.400])
    dom_x, dom_data, wild_x, wild_data = _generate_box_data(rng)

    flier_kw = dict(marker="o", markersize=2.6, markerfacecolor="#464646", markeredgecolor="#464646", linestyle="none", alpha=0.88)
    whisker_kw = dict(color="#4A4A4A", linewidth=0.75)
    med_kw = dict(color="#303030", linewidth=0.95)

    bp_dom = ax_d.boxplot(
        dom_data,
        positions=dom_x,
        widths=0.48,
        patch_artist=True,
        showcaps=False,
        flierprops=flier_kw,
        whiskerprops=whisker_kw,
        medianprops=med_kw,
        boxprops=dict(edgecolor="#4A4A4A", linewidth=0.68),
    )
    for patch in bp_dom["boxes"]:
        patch.set_facecolor(box_cols[0])
        patch.set_alpha(0.92)

    bp_wild = ax_d.boxplot(
        wild_data,
        positions=wild_x,
        widths=0.48,
        patch_artist=True,
        showcaps=False,
        flierprops=flier_kw,
        whiskerprops=whisker_kw,
        medianprops=med_kw,
        boxprops=dict(edgecolor="#4A4A4A", linewidth=0.68),
    )
    for patch in bp_wild["boxes"]:
        patch.set_facecolor(box_cols[1])
        patch.set_alpha(0.92)

    xticks_d = [5, 10, 15, 20, 25, 30, 35, 40, 45, 50]
    ax_d.set_xlim(0.3, 53.7)
    ax_d.set_ylim(386, 714)
    ax_d.set_xticks(xticks_d)
    ax_d.set_xticklabels([str(v) for v in xticks_d])
    ax_d.set_yticks([400, 450, 500, 550, 600, 650, 700])
    ax_d.tick_params(axis="both", labelsize=8.6, length=3.8, width=0.8, pad=3.5)
    ax_d.set_xlabel("样本数量", fontsize=10.5, labelpad=6)
    ax_d.set_ylabel("单拷贝核心规模 (单位)", fontsize=10.5, labelpad=6)
    ax_d.spines["top"].set_visible(False)
    ax_d.spines["right"].set_visible(False)
    ax_d.spines["left"].set_linewidth(0.85)
    ax_d.spines["bottom"].set_linewidth(0.85)

    # 绘制右下角微缩箱线图例（精确还原原图样式）
    def _draw_mini_box(ax, x_c, y_c, color, label):
        w = 1.85
        h = 12.5
        ax.plot([x_c, x_c], [y_c - h * 0.88, y_c + h * 0.88], color="#444444", lw=1.0, zorder=5)
        r = mpatches.Rectangle(
            (x_c - w / 2, y_c - h / 2), w, h,
            facecolor=color, edgecolor="#444444", linewidth=0.95, zorder=6
        )
        ax.add_patch(r)
        ax.plot([x_c - w / 2, x_c + w / 2], [y_c, y_c], color="#303030", lw=1.1, zorder=7)
        ax.text(x_c + w / 2 + 1.0, y_c, label, ha="left", va="center", fontsize=10.2, color="#111111")

    _draw_mini_box(ax_d, 28.4, 456, box_cols[0], r"受控组 ($n = 53$)")
    _draw_mini_box(ax_d, 28.4, 412, box_cols[1], r"开放组 ($n = 23$)")

    # ============================================================
    # 面板字母标注 a, b, c, d
    # ============================================================
    fig.text(0.008, 0.968, "a", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.580, 0.968, "b", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.008, 0.474, "c", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")
    fig.text(0.402, 0.474, "d", fontsize=14.5, fontweight="bold", va="top", ha="left", color="#000000")

    out_png = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(os.environ.get("NMA_FIG_OUT_PNG", "out.png"))
    out_png.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_png, dpi=240, bbox_inches="tight", facecolor="#FFFFFF")
    plt.close(fig)


if __name__ == "__main__":
    main()
