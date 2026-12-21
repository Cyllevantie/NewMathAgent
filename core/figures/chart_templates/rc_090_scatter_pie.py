import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Circle, Rectangle, Patch
from matplotlib.lines import Line2D
from matplotlib.gridspec import GridSpec

from core.figures.plot_utils import get_palette, get_colormap

# ================= 全局配置与调色接口 =================
np.random.seed(42)
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['figure.facecolor'] = '#FFFFFF'

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 6类下垫面与植被冷却类型主色严格取自 PALETTE[0..5]
BASE_COLORS = [PALETTE[i % len(PALETTE)] for i in range(6)]

TYPE_LABELS = [
    '绿地公园',
    '商住混合区',
    '高密核心区',
    '河湖水体',
    '工业仓储区',
    '城郊农林/其他'
]

# ================= 布局与数据结构定义 =================
# 三个分面面板及其纵轴指标列表
PANELS = [
    {
        'strip': 'TIC / 聚集',
        'rows': ['C', 'FIA', 'FIA-N', 'FIA-R', 'FIB-FII', 'FII', 'HI2', 'M1', 'M2', 'N']
    },
    {
        'strip': 'TIE / 隔离',
        'rows': ['FIA-FIB', 'FII-N', 'FIB-N', 'HI2', 'N']
    },
    {
        'strip': 'HIR-C / 辐射',
        'rows': ['FIA-FIB', 'FIA-FII', 'FIB-FII', 'FII', 'X3']
    }
]

# "城市-片区"横坐标组合
X_LABELS = [
    '广州-A', '广州-B', '广州-C',
    '深圳-A', '深圳-B', '深圳-C',
    '佛山-A', '佛山-B', '佛山-C',
    '东莞-A', '东莞-B', '东莞-C',
    '珠海-A', '珠海-B', '珠海-C',
    '中山-A', '中山-B', '中山-C',
    '惠州-A', '惠州-B', '惠州-C'
]


def build_facet_data():
    """生成具有明确多扇区构成的分面迷你饼图数据"""
    data_by_panel = []
    for p_idx, panel in enumerate(PANELS):
        n_rows = len(panel['rows'])
        n_cols = len(X_LABELS)
        grid = {}
        for r in range(n_rows):
            for c in range(n_cols):
                # 控制稀疏度，首行与周期性关键列保留更丰富的多扇区饼图
                prob = 0.42 if (r == 0 or c % 3 == 0) else 0.24
                if np.random.rand() > prob:
                    continue
                total = int(np.random.choice([2, 3, 5, 8, 12], p=[0.18, 0.22, 0.24, 0.22, 0.14]))
                # 生成多类别混合计数，确保迷你饼图具有清晰扇区分块
                weights = np.random.dirichlet([1.8, 1.5, 1.3, 1.2, 0.9, 0.7])
                counts = np.random.multinomial(total, weights)
                if np.count_nonzero(counts) < 2:
                    # 强制至少两个扇区，避免退化为单色圆点
                    c1, c2 = np.random.choice(6, size=2, replace=False)
                    counts[c1] = max(counts[c1], 1)
                    counts[c2] = max(counts[c2], 1)
                grid[(r, c)] = counts
        data_by_panel.append(grid)
    return data_by_panel


FACET_DATA = build_facet_data()

# ================= 绘图函数 =================
fig = plt.figure(figsize=(17.5, 12.8), dpi=200, facecolor='#FFFFFF')

# 显式使用 GridSpec 均衡三个子面板纵向高度与密度，留足间距与外边距
n_total_rows = sum(len(p['rows']) for p in PANELS)
height_ratios = [len(p['rows']) / n_total_rows for p in PANELS]

gs = GridSpec(
    3, 2,
    figure=fig,
    width_ratios=[0.075, 1.0],
    height_ratios=height_ratios,
    hspace=0.14,
    wspace=0.025,
    left=0.065,
    right=0.835,
    top=0.935,
    bottom=0.105
)

n_cols = len(X_LABELS)

for p_idx, panel in enumerate(PANELS):
    rows = panel['rows']
    n_rows = len(rows)
    grid_data = FACET_DATA[p_idx]

    # --- 左侧纵向分面条 ---
    ax_strip = fig.add_subplot(gs[p_idx, 0])
    ax_strip.set_xlim(0, 1)
    ax_strip.set_ylim(0, n_rows)
    ax_strip.axis('off')
    strip_bg = Rectangle(
        (0.08, 0.08), 0.84, n_rows - 0.16,
        facecolor='#DDDDDD', edgecolor='#7A7A7A', linewidth=0.9
    )
    ax_strip.add_patch(strip_bg)
    ax_strip.text(
        0.50, n_rows / 2.0, panel['strip'],
        ha='center', va='center', rotation=90,
        fontsize=11.0, fontweight='bold', color='#1A1A1A'
    )

    # --- 主分面网格面板 ---
    ax = fig.add_subplot(gs[p_idx, 1])
    ax.set_facecolor('#FFFFFF')
    ax.set_xlim(-0.65, n_cols - 0.35)
    ax.set_ylim(-0.65, n_rows - 0.35)

    # 网格线
    ax.set_xticks(np.arange(n_cols))
    ax.set_yticks(np.arange(n_rows))
    ax.grid(True, which='major', color='#E6E6E6', linestyle='-', linewidth=0.75, zorder=0)
    ax.set_axisbelow(True)

    # 纵轴标签（自上而下排列）
    ax.set_yticklabels(rows[::-1], fontsize=9.5, color='#222222')
    ax.tick_params(axis='y', length=3.5, pad=4, color='#666666')

    # 横轴标签仅在底部面板显示
    if p_idx == len(PANELS) - 1:
        ax.set_xticklabels(X_LABELS, rotation=90, fontsize=9.2, color='#222222')
        ax.tick_params(axis='x', length=3.5, pad=4, color='#666666')
    else:
        ax.set_xticklabels([])
        ax.tick_params(axis='x', length=0)

    # 边框风格
    for spine in ax.spines.values():
        spine.set_edgecolor('#B0B0B0')
        spine.set_linewidth(0.85)

    # 绘制分面迷你饼图散点（半径严格 <= 0.32，不超过网格步长的 35%）
    for (r, c), counts in grid_data.items():
        y_pos = (n_rows - 1) - r
        x_pos = c
        total = counts.sum()

        # 依据样本数映射半径，最大封顶 0.31
        if total <= 2:
            radius = 0.14
        elif total <= 4:
            radius = 0.20
        elif total <= 7:
            radius = 0.26
        else:
            radius = 0.31

        # 绘制多扇区迷你饼图
        start_angle = 90.0
        active_k = [k for k in range(6) if counts[k] > 0]
        for idx_i, k in enumerate(active_k):
            val = counts[k]
            angle = 360.0 * (val / total)
            # 最后一个扇区闭合至 90 度以消除浮点缝隙
            theta2 = 90.0 if idx_i == len(active_k) - 1 else start_angle + angle
            wedge = Wedge(
                (x_pos, y_pos), r=radius,
                theta1=start_angle, theta2=theta2,
                facecolor=BASE_COLORS[k], edgecolor='#4D4D4D',
                linewidth=0.55, zorder=3
            )
            ax.add_patch(wedge)
            start_angle += angle

        # 外轮廓细环增强迷你饼图清晰度
        outer_ring = Circle(
            (x_pos, y_pos), radius=radius,
            facecolor='none', edgecolor='#4D4D4D',
            linewidth=0.6, zorder=4
        )
        ax.add_patch(outer_ring)

    # 面板角标 (a), (b), (c)
    corner_tag = f"({chr(97 + p_idx)})"
    ax.text(
        -0.040, 1.015, corner_tag,
        transform=ax.transAxes,
        ha='left', va='bottom',
        fontsize=10.5, fontweight='bold', color='#1A1A1A'
    )

# ================= 右侧外部图例与样本数标尺 =================
# 1. 优势下垫面类型图例（右上安全区）
legend_handles = [
    Patch(facecolor=BASE_COLORS[i], edgecolor='#4D4D4D', linewidth=0.65, label=TYPE_LABELS[i])
    for i in range(6)
]
leg1 = fig.legend(
    handles=legend_handles,
    title='优势下垫面类型',
    loc='upper left',
    bbox_to_anchor=(0.848, 0.935),
    frameon=False,
    fontsize=9.5,
    title_fontsize=10.5,
    labelspacing=0.70
)
leg1.get_title().set_fontweight('bold')

# 2. 样本数大小标尺（右下安全区）
size_handles = [
    Line2D(
        [0], [0], marker='o', color='none',
        label=str(sz),
        markerfacecolor='#FFFFFF', markeredgecolor='#333333',
        markeredgewidth=0.95,
        markersize=np.sqrt(20 + sz * 16)
    )
    for sz in [1, 5, 10]
]
leg2 = fig.legend(
    handles=size_handles,
    title='样本数',
    loc='upper left',
    bbox_to_anchor=(0.852, 0.380),
    frameon=False,
    fontsize=9.5,
    title_fontsize=10.5,
    labelspacing=0.90
)
leg2.get_title().set_fontweight('bold')

# 安全保存输出
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")