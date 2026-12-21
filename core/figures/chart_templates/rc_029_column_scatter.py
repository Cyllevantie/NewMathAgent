import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from core.figures.plot_utils import get_palette, get_colormap

# ==============================================================================
# 全局样式与随机种子设置
# ==============================================================================
np.random.seed(42)

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')
CMAP = get_colormap()

# ==============================================================================
# 原创科研数据构建：异质车队配送成本与时效灵敏度
# ==============================================================================
categories = [
    '轻卡冷链',
    '厢式微卡',
    '重载干线',
    '新能源城配',
    '无人末端车',
    '应急快反车',
    '多温区混配',
    '共享众包车'
]

group_labels = [
    '基准路线-平峰',
    '调优路线-平峰',
    '基准路线-高峰',
    '调优路线-高峰'
]

# 各车队类别在4种策略组合下的中心值 (元·h 综合指数) 与离散程度
means_matrix = np.array([
    [1820, 2120, 1950, 2320],  # 轻卡冷链
    [2680, 3150, 2780, 3350],  # 厢式微卡
    [1280, 1320, 1260, 1680],  # 重载干线
    [640,  720,  650,  790],   # 新能源城配
    [3680, 4620, 3120, 4760],  # 无人末端车
    [2380, 2580, 2320, 3120],  # 应急快反车
    [2680, 2920, 2740, 3780],  # 多温区混配
    [1980, 2220, 2040, 3280],  # 共享众包车
])

stds_matrix = np.array([
    [260, 240, 380, 260],
    [360, 340, 320, 360],
    [140, 160, 130, 210],
    [105, 95,  110, 85],
    [460, 380, 420, 560],
    [280, 320, 260, 310],
    [340, 360, 310, 390],
    [420, 360, 390, 520],
])

# 显著性标注配置：(类别索引, 星号文本, 左组索引, 右组索引)
sig_annotations = [
    (0, '**', 1, 3),  # 轻卡冷链
    (3, '**', 1, 3),  # 新能源城配
    (4, '**', 2, 3),  # 无人末端车
    (6, '**', 1, 3),  # 多温区混配
    (7, '*',  1, 3),  # 共享众包车
]

n_points = 9
x_base = np.arange(len(categories), dtype=float)
group_offsets = np.array([-0.27, -0.09, 0.09, 0.27])

# 视觉层次风格：前两组空心圆，后两组实心圆
group_colors = [
    PALETTE[0],
    PALETTE[1],
    PALETTE[2],
    PALETTE[3],
]
group_filled = [False, False, True, True]

# 生成合成散点数据（固定截断下界，模拟正偏态/生理合理范围）
scatter_data = {}
for ci in range(len(categories)):
    for gi in range(4):
        mu = means_matrix[ci, gi]
        sd = stds_matrix[ci, gi]
        vals = np.random.normal(mu, sd, size=n_points)
        # 轻微正偏态微调并限制最小正值
        vals = np.clip(vals, 220, 6650)
        jitter_x = np.random.uniform(-0.055, 0.055, size=n_points)
        scatter_data[(ci, gi)] = (vals, jitter_x)

# ==============================================================================
# 画布与单面板宽幅布局配置
# ==============================================================================
fig, ax = plt.subplots(figsize=(13.8, 7.4), dpi=200, facecolor='#FFFFFF')
fig.subplots_adjust(left=0.085, right=0.80, top=0.93, bottom=0.18)

# 绘制各类别间垂直分隔点状虚线
for sep_x in np.arange(0.5, len(categories) - 0.5, 1.0):
    ax.axvline(
        x=sep_x,
        color='#4A4A4A',
        linestyle=(0, (1.8, 2.8)),
        linewidth=1.25,
        alpha=0.88,
        zorder=1
    )

# 绘制分组散点与组内均值短横线
for ci in range(len(categories)):
    for gi in range(4):
        vals, jx = scatter_data[(ci, gi)]
        x_center = x_base[ci] + group_offsets[gi]
        x_pos = x_center + jx

        color = group_colors[gi]
        if group_filled[gi]:
            ax.scatter(
                x_pos, vals,
                s=46,
                facecolor=color,
                edgecolor=color,
                linewidth=0.9,
                alpha=0.92,
                zorder=3
            )
        else:
            ax.scatter(
                x_pos, vals,
                s=46,
                facecolor='#FFFFFF',
                edgecolor=color,
                linewidth=1.6,
                alpha=0.95,
                zorder=3
            )

        # 组均值短横线
        mean_val = np.mean(vals)
        ax.plot(
            [x_center - 0.062, x_center + 0.062],
            [mean_val, mean_val],
            color='#2B2B2B' if group_filled[gi] else color,
            linewidth=1.8,
            solid_capstyle='butt',
            zorder=4
        )

# 绘制显著性横线与星号
for ci, stars, g_left, g_right in sig_annotations:
    left_vals = scatter_data[(ci, g_left)][0]
    right_vals = scatter_data[(ci, g_right)][0]
    y_top = max(np.max(left_vals), np.max(right_vals)) + 260
    x_left = x_base[ci] + group_offsets[g_left] - 0.03
    x_right = x_base[ci] + group_offsets[g_right] + 0.03

    ax.plot(
        [x_left, x_right],
        [y_top, y_top],
        color='#222222',
        linewidth=1.6,
        zorder=5
    )
    ax.text(
        (x_left + x_right) * 0.5,
        y_top + 115,
        stars,
        ha='center',
        va='bottom',
        fontsize=13.5,
        fontweight='bold',
        color='#111111',
        zorder=6
    )

# ==============================================================================
# 坐标轴、刻度与出版级格式化
# ==============================================================================
ax.set_xlim(-0.52, len(categories) - 0.48)
ax.set_ylim(0, 7700)

ax.set_xticks(x_base)
ax.set_xticklabels(
    categories,
    rotation=43,
    ha='right',
    va='top',
    fontsize=11.5,
    color='#222222'
)

ax.set_yticks(np.arange(0, 7001, 1000))
ax.yaxis.set_major_formatter(FuncFormatter(lambda v, pos: f"{int(v):,}"))
ax.tick_params(axis='y', labelsize=11.5, colors='#222222', length=4, width=1.1)
ax.tick_params(axis='x', length=4, width=1.1, pad=4)

ax.set_ylabel('配送成本-时效灵敏度综合指数 (元·h)', fontsize=13.5, color='#111111', labelpad=14)

# 移除上、右边框线，保留干净左、底轴线
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#333333')
ax.spines['bottom'].set_color('#333333')
ax.spines['left'].set_linewidth(1.15)
ax.spines['bottom'].set_linewidth(1.15)

# 极浅横向辅助刻度参考（零冗余，保持纯净）
ax.grid(axis='y', visible=False)

# ==============================================================================
# 右侧外部图例构建
# ==============================================================================
legend_handles = []
for gi in range(4):
    color = group_colors[gi]
    if group_filled[gi]:
        handle = plt.Line2D(
            [0], [0],
            marker='o',
            color='none',
            markerfacecolor=color,
            markeredgecolor=color,
            markeredgewidth=1.0,
            markersize=8.5,
            label=group_labels[gi]
        )
    else:
        handle = plt.Line2D(
            [0], [0],
            marker='o',
            color='none',
            markerfacecolor='#FFFFFF',
            markeredgecolor=color,
            markeredgewidth=1.6,
            markersize=8.5,
            label=group_labels[gi]
        )
    legend_handles.append(handle)

leg = ax.legend(
    handles=legend_handles,
    loc='center left',
    bbox_to_anchor=(1.025, 0.54),
    frameon=False,
    fontsize=11.5,
    handletextpad=0.6,
    labelspacing=1.15,
    borderaxespad=0.0
)
for text in leg.get_texts():
    text.set_color('#222222')

# 保存高分辨率图片
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()