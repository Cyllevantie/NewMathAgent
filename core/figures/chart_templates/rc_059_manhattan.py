import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.colors import to_rgba

from core.figures.plot_utils import get_palette, get_colormap

# =============================================================================
# 全局样式与动态配色接口
# =============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

np.random.seed(42)

PALETTE = get_palette('auto')
CMAP = get_colormap()

if isinstance(PALETTE, dict):
    _palette_list = list(PALETTE.values())
else:
    _palette_list = list(PALETTE)

# 主系列色彩严格取自 PALETTE[0..5]，并延展高饱和度交替色谱（模拟多簇饱满层次，但不破坏主色约束）
BASE_COLORS = [_palette_list[i % len(_palette_list)] for i in range(6)]
# 6 主色 + 6 轻混合互补色，共 12 个高饱满度交替色，供 14 列簇交替着色
EXTRA_COLORS = []
for i in range(6):
    c1 = np.array(to_rgba(BASE_COLORS[i]))
    c2 = np.array(to_rgba(BASE_COLORS[(i + 2) % 6]))
    mix = 0.68 * c1 + 0.32 * c2
    mix[3] = 1.0
    EXTRA_COLORS.append(tuple(mix))

CLUSTER_PALETTE = BASE_COLORS + EXTRA_COLORS

# =============================================================================
# 原创合成数据生成：海上风电场尾流损失与发电增益（密集曼哈顿气泡图）
# 3行分面 × 14条交替着色机组/分区簇 × 每簇35~46个真实散点（总计超过1500点）
# =============================================================================
n_rows = 3
n_clusters = 14
cluster_centers = np.arange(n_clusters, dtype=float)
cluster_colors = [CLUSTER_PALETTE[i % len(CLUSTER_PALETTE)] for i in range(n_clusters)]

row_titles = [
    "处理 A vs 对照",
    "处理 B vs 对照",
    "处理 C vs 对照",
]

# 每行 Top 显著指标峰值锚点（簇索引, 峰值y, 标注文本）
top_anchors = [
    [
        (2, 4.85, "簇03·尾流偏转增益 (WT-07)"),
        (6, 5.10, "簇07·阵列协同增效 (WT-15)"),
        (11, 4.75, "簇12·风向追踪改善 (WT-26)"),
    ],
    [
        (3, 4.95, "簇04·近场尾流恢复 (WT-09)"),
        (8, 5.05, "簇09·气动载荷优化 (WT-19)"),
        (12, 4.70, "簇13·转矩波动抑制 (WT-28)"),
    ],
    [
        (1, 4.80, "簇02·全场发电增益 (WT-05)"),
        (5, 5.15, "簇06·远场湍流衰减 (WT-13)"),
        (10, 4.90, "簇11·功率曲线抬升 (WT-24)"),
    ],
]

row_data = []
for r in range(n_rows):
    rng = np.random.default_rng(42 + r * 101)
    clusters_x = []
    clusters_y = []
    clusters_s = []
    clusters_c = []

    anchor_map = {idx: y_val for idx, y_val, _ in top_anchors[r]}

    for i in range(n_clusters):
        # 每簇 35-46 个真实散点，确保密集饱满峰谷簇
        n_pts = int(rng.integers(35, 47))
        x_jit = rng.uniform(-0.43, 0.43, size=n_pts)
        x_val = i + x_jit

        # 构造饱满峰谷的簇基线 + 重尾分布，形成连续波峰波谷
        base_mean = (
            1.15 * np.sin(0.88 * i + r * 1.10)
            + 0.48 * np.cos(1.62 * i - 0.75 * r)
            + rng.uniform(-0.28, 0.28)
        )
        n_core = int(n_pts * 0.65)
        n_tail = n_pts - n_core

        y_core = rng.normal(base_mean, 0.78, size=n_core)
        y_tail = rng.laplace(base_mean * 0.85, 1.28, size=n_tail)
        y_val = np.concatenate([y_core, y_tail])

        # 保证左下/右下注释安全区留白，避免文字压点
        if r == 0 and i <= 1:
            y_val = np.clip(y_val, -2.6, 3.8)
        if r == 2 and i >= n_clusters - 3:
            y_val = np.clip(y_val, -2.6, 3.8)

        # 注入高显著峰值簇，形成丰富上下离群峰簇
        if i in anchor_map:
            peak_y = anchor_map[i]
            y_val[0] = peak_y
            y_val[1] = peak_y - rng.uniform(0.25, 0.65)
            y_val[2] = peak_y - rng.uniform(0.65, 1.15)
        else:
            if rng.random() < 0.55:
                y_val[0] = rng.uniform(2.9, 4.35)
            if rng.random() < 0.50:
                y_val[1] = rng.uniform(2.2, 3.50)
            if rng.random() < 0.55 and not (r == 0 and i <= 1) and not (r == 2 and i >= n_clusters - 3):
                y_val[-1] = rng.uniform(-4.4, -2.7)
            if rng.random() < 0.45 and not (r == 0 and i <= 1) and not (r == 2 and i >= n_clusters - 3):
                y_val[-2] = rng.uniform(-3.6, -2.1)

        y_val = np.clip(y_val, -5.25, 5.35)

        # 气泡面积：严格控制上限，杜绝异常超大圆点，保持 24-155 柔和饱满尺度
        sizes = rng.lognormal(mean=3.15, sigma=0.42, size=n_pts)
        sizes = np.clip(sizes, 22, 155)
        if i in anchor_map:
            sizes[0] = rng.uniform(105, 150)
            sizes[1] = rng.uniform(85, 125)
        if rng.random() < 0.12:
            sizes[int(rng.integers(2, n_pts))] = rng.uniform(130, 162)

        clusters_x.append(x_val)
        clusters_y.append(y_val)
        clusters_s.append(sizes)
        clusters_c.extend([cluster_colors[i]] * n_pts)

    row_data.append({
        "x": np.concatenate(clusters_x),
        "y": np.concatenate(clusters_y),
        "s": np.concatenate(clusters_s),
        "c": clusters_c,
    })

# =============================================================================
# 画布与 GridSpec 版式
# =============================================================================
fig = plt.figure(figsize=(16.8, 9.2), dpi=200, facecolor='#FFFFFF')
gs = GridSpec(
    n_rows, 1,
    figure=fig,
    hspace=0.18,
    top=0.945,
    bottom=0.175,
    left=0.065,
    right=0.975,  # 右侧预留充足安全边距，避免右上角标注越界裁切
)

axes = [fig.add_subplot(gs[r, 0]) for r in range(n_rows)]
thresh = 0.65

for r, ax in enumerate(axes):
    data = row_data[r]

    # 背景参考线与显著性阈值虚线（与参考图一致的 ±0.65 阈值）
    ax.axhline(0.0, color='#B8C0CC', lw=0.9, ls='-', zorder=1)
    ax.axhline(thresh, color='#6B7280', lw=1.05, ls='--', zorder=1)
    ax.axhline(-thresh, color='#6B7280', lw=1.05, ls='--', zorder=1)

    # 逐散点绘制：半透明填充 + 清晰边缘，恢复高密度气泡簇层次
    for i in range(len(data["x"])):
        c_hex = data["c"][i]
        rgba_fill = to_rgba(c_hex, alpha=0.45)
        rgba_edge = to_rgba(c_hex, alpha=0.86)
        ax.scatter(
            data["x"][i],
            data["y"][i],
            s=data["s"][i],
            c=[rgba_fill],
            edgecolors=[rgba_edge],
            linewidths=0.70,
            zorder=3,
        )

    # 网格与簇间分隔线
    ax.set_axisbelow(True)
    ax.yaxis.grid(True, color='#E5E8EF', lw=0.75, zorder=0)
    ax.xaxis.grid(True, color='#EEF0F5', lw=0.65, zorder=0)

    # 坐标范围与刻度
    ax.set_xlim(-0.65, n_clusters - 0.35)
    ax.set_ylim(-5.65, 7.65)  # 顶部留足约 32% 留白区，确保标注不裁切
    ax.set_yticks([-5, 0, 5])
    ax.set_yticklabels(["-5", "0", "5"], fontsize=10, color='#374151')
    ax.set_ylabel(r"log$_2$FC", fontsize=12, fontweight='bold', color='#1F2937', labelpad=8)

    # 去除上右框线，保留清爽坐标轴
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#9CA3AF')
    ax.spines['bottom'].set_color('#9CA3AF')
    ax.spines['left'].set_linewidth(0.85)
    ax.spines['bottom'].set_linewidth(0.85)
    ax.tick_params(axis='y', length=3.5, color='#9CA3AF', pad=4)
    ax.tick_params(axis='x', length=0)

    # 行内处理 vs 对照标注
    if r == 0:
        ax.text(
            0.015, 0.11, row_titles[r],
            transform=ax.transAxes,
            fontsize=12.2, fontweight='bold', color='#111827',
            ha='left', va='bottom',
            bbox=dict(boxstyle='round,pad=0.20', fc='white', ec='none', alpha=0.82),
            zorder=15,
        )
    else:
        ax.text(
            0.985, 0.11, row_titles[r],
            transform=ax.transAxes,
            fontsize=12.2, fontweight='bold', color='#111827',
            ha='right', va='bottom',
            bbox=dict(boxstyle='round,pad=0.20', fc='white', ec='none', alpha=0.82),
            zorder=15,
        )

    # 显著性阈值说明（置于右上角空白安全区）
    if r == 0:
        ax.text(
            n_clusters - 0.55, thresh + 0.22,
            r"阈值 $\pm$0.65",
            fontsize=8.8, color='#6B7280', ha='right', va='bottom',
            style='italic',
            bbox=dict(boxstyle='round,pad=0.12', fc='white', ec='none', alpha=0.75),
            zorder=15,
        )

    # Top 指标峰值标注：缩小字号并严格限定水平偏移在左右安全区内，杜绝越界裁切
    for cl_idx, peak_y, label_txt in top_anchors[r]:
        # 对靠近左右边界的锚点做内收对齐控制
        if cl_idx <= 1:
            ha_align = 'left'
            text_x = max(cl_idx - 0.15, 0.35)
        elif cl_idx >= n_clusters - 2:
            ha_align = 'right'
            text_x = min(cl_idx + 0.05, n_clusters - 0.55)
        else:
            ha_align = 'center'
            text_x = float(cl_idx)

        ax.annotate(
            label_txt,
            xy=(cl_idx, peak_y),
            xytext=(text_x, 6.30),
            fontsize=8.4,
            fontweight='semibold',
            color='#1F2937',
            ha=ha_align,
            va='bottom',
            bbox=dict(boxstyle='round,pad=0.18', fc='white', ec='#D1D5DB', lw=0.6, alpha=0.92),
            arrowprops=dict(
                arrowstyle='-',
                color='#6B7280',
                lw=0.85,
                shrinkA=2,
                shrinkB=3,
            ),
            zorder=18,
        )

    # 非末行隐藏 x 轴刻度标签
    if r < n_rows - 1:
        ax.set_xticks(cluster_centers)
        ax.set_xticklabels([])
    else:
        ax.set_xticks(cluster_centers)
        tick_labels = [f"{i + 1:02d}" for i in range(n_clusters)]
        ax.set_xticklabels(
            tick_labels,
            rotation=90,
            fontsize=9.5,
            color='#374151',
        )
        ax.tick_params(axis='x', length=3, color='#9CA3AF', pad=22)

        # 底部染色体/机组簇交替着色圆点（紧随横轴下方）
        for i, c_hex in enumerate(cluster_colors):
            ax.scatter(
                i,
                -0.088,
                s=58,
                color=c_hex,
                alpha=0.88,
                edgecolors='none',
                transform=ax.get_xaxis_transform(),
                clip_on=False,
                zorder=20,
            )

# 保存最终高清图片
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")