import sys
import types
import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl
import matplotlib.colors as mcolors
from matplotlib.patches import Rectangle, Circle, FancyBboxPatch
from scipy.stats import spearmanr

# ==============================================================================
# 原生动态配色接口 (带自包含容错回退，保证独立可运行)
# ==============================================================================
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    # 构造符合顶刊审美的暖红-灰白-冷黑发散渐变色图
    _cmap_colors = [
        (0.72, 0.16, 0.14),   # -1.0 深红
        (0.86, 0.42, 0.38),   # -0.6 珊瑚红
        (0.95, 0.76, 0.73),   # -0.2 浅粉红
        (0.98, 0.96, 0.95),   #  0.0 暖白中点
        (0.82, 0.82, 0.83),   # +0.2 浅银灰
        (0.46, 0.47, 0.49),   # +0.6 中深灰
        (0.11, 0.12, 0.14),   # +1.0 炭黑
    ]
    CMAP = mcolors.LinearSegmentedColormap.from_list('NatureCorr', _cmap_colors, N=256)
    PALETTE = {
        'microbe': '#5A9AB5',
        'site': '#D98A3C',
        'land': '#5FA87A',
        'basin': '#8A71B8',
        'text': '#333333',
    }

# ==============================================================================
# 全局字体与出版级版式配置
# ==============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['text.color'] = '#222222'
plt.rcParams['axes.labelcolor'] = '#222222'
plt.rcParams['xtick.color'] = '#222222'
plt.rcParams['ytick.color'] = '#222222'

# ==============================================================================
# 100% 原创科研题材变量与合成相关矩阵数据
# 题材：流域水库防洪与生态流量评估
# ==============================================================================
np.random.seed(42)

# 分组信息：4大维度，共16个核心水文生态指标
groups = [
    ('生态流量', '#5A9AB5', ['保障率', '丰枯均衡', '脉冲同步', '生态超额']),
    ('库区样点', '#D98A3C', ['经度', '纬度', '调蓄深度', '洪峰削减']),
    ('土地覆被', '#5FA87A', ['林地', '草地', '耕地', '建设用地', '湿地']),
    ('流域水文', '#8A71B8', ['降水量', '径流深', '气温']),
]

var_names = []
var_colors = []
var_short = []
for g_name, g_color, v_list in groups:
    for v in v_list:
        var_names.append(v)
        var_colors.append(g_color)
        var_short.append(v)

n_vars = len(var_names)  # 16个变量

# 设计符合流域防洪与生态流量物理规律的相关矩阵结构
base_blocks = [
    # 生态流量组内强正相关
    (0, 1, 0.76), (0, 2, 0.58), (0, 3, 0.68),
    (1, 2, 0.64), (1, 3, 0.52),
    (2, 3, 0.61),
    # 库区样点组内相关
    (4, 5, -0.48), (4, 6, 0.72), (4, 7, 0.66),
    (5, 6, -0.35), (5, 7, -0.42),
    (6, 7, 0.81),
    # 土地覆被组内相关
    (8, 9, 0.63), (8, 10, -0.56), (8, 11, -0.68), (8, 12, 0.64),
    (9, 10, -0.45), (9, 11, -0.52), (9, 12, 0.49),
    (10, 11, 0.78), (10, 12, -0.51),
    (11, 12, -0.71),
    # 流域水文组内相关
    (13, 14, 0.84), (13, 15, -0.38),
    (14, 15, -0.44),
    # 跨组强关联
    (0, 8, 0.54), (0, 9, 0.46), (0, 10, -0.59), (0, 11, -0.63), (0, 12, 0.62),
    (0, 13, 0.69), (0, 14, 0.74), (0, 15, -0.48),
    (1, 8, 0.41), (1, 10, -0.44), (1, 11, -0.51), (1, 13, 0.52), (1, 14, 0.57),
    (2, 8, 0.47), (2, 10, -0.45), (2, 12, 0.48), (2, 13, 0.61), (2, 14, 0.61),
    (3, 6, 0.49), (3, 7, 0.56), (3, 15, -0.47),
    (4, 13, -0.32), (4, 14, -0.35), (4, 15, 0.46),
    (6, 10, -0.38), (6, 15, 0.38), (7, 10, -0.41), (7, 14, 0.42),
    (8, 13, 0.66), (8, 14, 0.59), (8, 15, -0.47),
    (9, 13, 0.55), (9, 14, 0.48), (9, 15, -0.39),
    (10, 13, -0.62), (10, 14, -0.56), (10, 15, 0.58),
    (11, 13, -0.65), (11, 14, -0.60), (11, 15, 0.62),
    (12, 13, 0.52), (12, 14, 0.47), (12, 15, -0.41),
]

# 生成对称相关矩阵
corr_matrix = np.eye(n_vars)
for i in range(n_vars):
    for j in range(i + 1, n_vars):
        # 基础微弱背景噪声（部分稀疏弱相关）
        corr_matrix[i, j] = 0.0
        corr_matrix[j, i] = 0.0

for i, j, val in base_blocks:
    corr_matrix[i, j] = val
    corr_matrix[j, i] = val

# 注入模型残差与非对角线随机扰动
rng = np.random.RandomState(42)
noise_mat = rng.normal(0, 0.04, size=(n_vars, n_vars))
noise_mat = (noise_mat + noise_mat.T) / 2.0
np.fill_diagonal(noise_mat, 0.0)

corr_matrix = corr_matrix + noise_mat
# 稀疏化未指定单元，只保留显著或弱信号
for i in range(n_vars):
    for j in range(i + 1, n_vars):
        if abs(corr_matrix[i, j]) < 0.14:
            # 保留极少量微弱相关以还原参考图的点阵感
            if rng.rand() > 0.35:
                corr_matrix[i, j] = 0.04 + rng.rand() * 0.08
                corr_matrix[j, i] = corr_matrix[i, j]

np.fill_diagonal(corr_matrix, 1.0)
# 严格裁剪至 [-1, 1]
corr_matrix = np.clip(corr_matrix, -1.0, 1.0)

# ==============================================================================
# 创建画布与精准网格布局
# ==============================================================================
fig = plt.figure(figsize=(11.8, 9.6), dpi=200, facecolor='#FFFFFF')

# 主矩阵位于左侧与底部，右侧为紧凑垂直分组图例，底部为垂直发散色标
gs = fig.add_gridspec(
    2, 3,
    width_ratios=[1.0, 0.052, 0.20],
    height_ratios=[1.0, 0.068],
    wspace=0.015,
    hspace=0.015,
    left=0.07, right=0.89, top=0.93, bottom=0.10
)

ax_main = fig.add_subplot(gs[0, 0])
ax_cbar = fig.add_subplot(gs[1, 0])
ax_right_legend = fig.add_subplot(gs[0, 2])
ax_right_legend.axis('off')

# ==============================================================================
# 绘制主相关矩阵面板：上三角(颜色+半径双编码圆点) + 下三角(色块+文本星号)
# ==============================================================================
ax_main.set_facecolor('#FFFFFF')
ax_main.set_xlim(-0.55, n_vars - 0.45)
ax_main.set_ylim(n_vars - 0.45, -0.55)  # 反转Y轴使0,0在左上角

# 固定归一化对象 [−1, 1]
norm = mcolors.Normalize(vmin=-1.0, vmax=1.0)

# 绘制单元格网格线、圆点与数值星号
max_r = 0.43
for i in range(n_vars):
    for j in range(n_vars):
        # 绘制极淡正方形单元格底框，还原参考图精致网格感
        rect = Rectangle(
            (j - 0.44, i - 0.44), 0.88, 0.88,
            facecolor='#FDFDFD', edgecolor='#ECECEC', linewidth=0.6, zorder=1
        )
        ax_main.add_patch(rect)

        if i == j:
            # 对角线：深黑圆角方块/大圆点，代表自相关 1.0
            sq = FancyBboxPatch(
                (j - 0.37, i - 0.37), 0.74, 0.74,
                boxstyle="round,pad=0.0,rounding_size=0.08",
                facecolor=CMAP(norm(1.0)),
                edgecolor='none', zorder=4
            )
            ax_main.add_patch(sq)
        elif j > i:
            # 上三角区域：颜色 + 半径双编码圆点 (Corrplot 风格)
            val = corr_matrix[i, j]
            c = CMAP(norm(val))
            # 半径随 |r| 非线性但单调映射，弱相关呈精致小点，强相关呈饱满大圆
            radius = max_r * (0.10 + 0.90 * (abs(val) ** 0.75))
            circle = Circle(
                (j, i), radius=radius,
                facecolor=c, edgecolor='none', alpha=0.96, zorder=3
            )
            ax_main.add_patch(circle)
        else:
            # 下三角区域：保留完整对称色块与显著性星号标注
            val = corr_matrix[i, j]
            c = CMAP(norm(val))
            # 下三角放置柔和色块展示数值层次
            sq_alpha = 0.88 if abs(val) > 0.35 else 0.65
            sq_val = FancyBboxPatch(
                (j - 0.36, i - 0.36), 0.72, 0.72,
                boxstyle="round,pad=0.0,rounding_size=0.06",
                facecolor=c, edgecolor='none', alpha=sq_alpha, zorder=3
            )
            ax_main.add_patch(sq_val)

            # 显著的强相关打显著性星号 (* / **)，文字自动反差色
            if abs(val) >= 0.62:
                stars = '***' if abs(val) >= 0.72 else '**'
                txt_color = '#FFFFFF' if abs(val) > 0.45 else '#1A1A1A'
                ax_main.text(
                    j, i, stars,
                    ha='center', va='center', fontsize=6.5,
                    color=txt_color, fontweight='bold', zorder=5
                )

# 坐标轴刻度与四边分组标签配置
ax_main.set_xticks(np.arange(n_vars))
ax_main.set_xticklabels(var_short, rotation=90, fontsize=9.5, va='bottom', ha='center')
# 顶部X轴刻度作为主标签展示
ax_main.xaxis.tick_top()
ax_main.xaxis.set_label_position('top')

ax_main.set_yticks(np.arange(n_vars))
ax_main.set_yticklabels(var_short, fontsize=9.5, va='center', ha='right')

# 根据归属分组对上下、左右刻度文字施加分级色彩
for tick_idx, txt in enumerate(ax_main.get_xticklabels()):
    txt.set_color(var_colors[tick_idx])
    # 轻微偏移增加呼吸感
    txt.set_y(1.03)
for tick_idx, txt in enumerate(ax_main.get_yticklabels()):
    txt.set_color(var_colors[tick_idx])

# 移除主框架多余边框与刻度短线，洁净顶刊风格
for spine in ax_main.spines.values():
    spine.set_visible(True)
    spine.set_color('#CCCCCC')
    spine.set_linewidth(0.8)

ax_main.tick_params(axis='both', which='both', length=0, pad=2)
ax_main.grid(False)

# ==============================================================================
# 右侧中轴分组竖条 + 右侧外延文字图例 (严格对齐每一小节)
# ==============================================================================
# 在 gs[0, 1] 放置与主矩阵完全等高的垂直分组色带
ax_group_bar = fig.add_subplot(gs[0, 1])
ax_group_bar.set_xlim(0, 1)
ax_group_bar.set_ylim(n_vars - 0.44, -0.44)
ax_group_bar.axis('off')

idx_cursor = 0
for g_name, g_color, v_list in groups:
    cnt = len(v_list)
    # 绘制圆角分组色带
    bar_patch = FancyBboxPatch(
        (0.16, idx_cursor - 0.34), 0.68, cnt - 0.32,
        boxstyle="round,pad=0.0,rounding_size=0.12",
        facecolor=g_color, edgecolor='none', alpha=0.92
    )
    ax_group_bar.add_patch(bar_patch)
    idx_cursor += cnt

# ==============================================================================
# 底部垂直发散色标
# ==============================================================================
cb = mpl.colorbar.ColorbarBase(
    ax_cbar, cmap=CMAP, norm=norm,
    orientation='horizontal'
)
cb.set_ticks([-1.0, -0.5, 0.0, 0.5, 1.0])
cb.set_ticklabels(['-1.0', '-0.5', '0.0', '0.5', '1.0'])
cb.ax.tick_params(labelsize=8.5, length=2.5, color='#666666')
cb.outline.set_edgecolor('#CCCCCC')
cb.outline.set_linewidth(0.6)
ax_cbar.set_xlabel('Spearman 相关系数 r', fontsize=10, color='#333333', labelpad=4)

plt.show()