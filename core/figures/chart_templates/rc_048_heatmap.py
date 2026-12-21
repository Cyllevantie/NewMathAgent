import numpy as np
from matplotlib import pyplot as plt
from matplotlib import gridspec
from matplotlib import colors
from matplotlib import patches
from core.figures.plot_utils import get_palette, get_colormap

# ==================== 1. 全局样式与原生配色接口 ====================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['text.color'] = '#222222'
plt.rcParams['axes.edgecolor'] = '#CCCCCC'

PALETTE = get_palette('auto')
CMAP = get_colormap()

np.random.seed(42)

# ==================== 2. 原创科研数据构建 ====================
# 题材：锂离子电池循环寿命与热稳定性
# 横轴：7类极端/典型工况测试环境
col_labels = ['高温存储', '低温循环', '快充冲击', '过充应力', '深度放电', '热滥用', '机械挤压']

# 纵轴分组 1：电解液添加剂 (6项)
group1_name = '电解液添加剂'
rows_g1 = ['碳酸酯', '氟代醚', '硫酸酯', '磷酸酯', '腈类', '硅烷类']

# 纵轴分组 2：正极界面改性 (16项)
group2_name = '界面与结构改性'
rows_g2 = [
    '包覆 Al2O3', '包覆 ZrO2', '包覆 LiF', '包覆碳层',
    '掺杂 Mg', '掺杂 Ti', '掺杂 Nb', '掺杂 W',
    'SEI 膜', 'CEI 膜', '晶界钝化', '表面还原',
    '粒径级配', '单晶化', '核壳结构', '梯度结构'
]

n_cols = len(col_labels)
n_g1 = len(rows_g1)
n_g2 = len(rows_g2)

# 构造对数刻度下的平缓背景值 (10^0 ~ 10^2)，整体偏柔和的青绿与浅红对比
# 使用确定性随机种子与结构化倾向生成原创数据
base_g1 = np.array([
    [0.4, 0.3, 1.9, 1.2, 0.35, 1.1, 0.55],
    [0.35, 0.6, 0.5, 1.3, 0.8, 0.7, 1.1],
    [1.1, 2.2, 1.8, 0.9, 1.1, 1.9, 1.4],
    [0.8, 1.6, 0.7, 0.6, 1.1, 1.4, 0.85],
    [0.65, 0.75, 1.1, 0.8, 0.7, 0.95, 1.9],
    [0.5, 0.55, 2.3, 2.1, 0.45, 0.75, 0.6],
])

base_g2 = np.array([
    [0.4, 0.35, 2.2, 0.6, 1.15, 1.4, 1.3],
    [0.8, 0.5, 0.4, 1.35, 0.45, 0.75, 0.7],
    [0.9, 0.75, 0.5, 0.45, 1.2, 0.85, 1.7],
    [0.35, 1.5, 0.7, 1.15, 1.9, 0.45, 0.65],
    [1.1, 1.0, 0.45, 1.9, 1.1, 1.45, 0.6],
    [0.6, 0.8, 0.5, 0.65, 1.05, 0.85, 1.3],
    [0.45, 0.65, 1.15, 0.85, 0.55, 1.55, 1.65],
    [0.65, 0.55, 0.8, 0.95, 0.45, 0.95, 1.1],
    [0.55, 0.6, 0.45, 0.75, 1.0, 1.05, 1.8],
    [0.8, 0.9, 0.6, 0.5, 0.9, 1.6, 1.5],
    [0.35, 1.3, 1.4, 0.8, 0.75, 0.65, 0.9],
    [0.5, 0.55, 0.4, 2.1, 0.65, 0.7, 0.8],
    [0.4, 0.6, 0.35, 0.7, 1.1, 0.85, 1.15],
    [0.7, 1.45, 0.8, 0.75, 0.5, 0.9, 0.6],
    [0.5, 0.45, 0.9, 0.65, 0.85, 1.25, 1.45],
    [0.5, 0.45, 0.7, 0.95, 1.05, 1.7, 1.55],
])

# 赋予轻微扰动确保视觉自然
data_g1 = np.clip(base_g1 * np.random.uniform(0.88, 1.12, size=base_g1.shape), 0.28, 2.4)
data_g2 = np.clip(base_g2 * np.random.uniform(0.88, 1.12, size=base_g2.shape), 0.28, 2.4)

# 显著性星号掩码 (约 52% 单元格带星号)
sig_mask_g1 = np.array([
    [1, 1, 1, 0, 0, 1, 1],
    [1, 0, 0, 1, 0, 0, 1],
    [1, 1, 1, 1, 1, 1, 1],
    [0, 1, 0, 0, 0, 1, 1],
    [0, 0, 0, 0, 0, 0, 1],
    [0, 0, 1, 1, 0, 0, 0],
], dtype=bool)

sig_mask_g2 = np.array([
    [0, 0, 1, 0, 1, 1, 1],
    [0, 0, 0, 1, 0, 0, 0],
    [0, 0, 0, 0, 1, 0, 1],
    [1, 1, 0, 0, 1, 0, 0],
    [0, 0, 0, 1, 1, 1, 0],
    [0, 0, 0, 0, 0, 0, 1],
    [0, 0, 1, 0, 0, 1, 1],
    [0, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 1, 1, 1],
    [0, 0, 0, 0, 0, 1, 1],
    [0, 0, 0, 0, 0, 0, 0],
    [1, 1, 0, 0, 0, 0, 0],
    [0, 0, 0, 1, 0, 0, 0],
    [0, 0, 1, 0, 0, 0, 0],
    [1, 0, 0, 0, 0, 0, 0],
    [0, 0, 0, 0, 1, 1, 1],
], dtype=bool)


# ==================== 3. 构建设计感版式 ====================
fig = plt.figure(figsize=(8.6, 11.4), facecolor='white')

# 主热图 + 顶部色标区域布局
# 空白行用空行分隔，共 n_g1 + 1(blank) + n_g2 = 23 行
gap = 1.2  # 分组间的空白高度（行单位）
total_h = n_g1 + gap + n_g2

# 将纵轴坐标自下而上排列或自上而下排列，这里采用自上而下：
# 第一组在最上方 (y 从 0 到 n_g1)，空行过渡，第二组在下 (y 从 n_g1+gap 到 total_h)
g1_y0 = 0.0
g2_y0 = n_g1 + gap

# 主绘图区域
ax = fig.add_axes([0.24, 0.09, 0.56, 0.81])
# 顶部色标区域（与主图右对齐，紧凑匹配）
cax = fig.add_axes([0.56, 0.915, 0.24, 0.018])
# 左侧分组色带区域与标签
ax_band1 = fig.add_axes([0.185, 0.09 + 0.81 * (g2_y0 / total_h), 0.032, 0.81 * (n_g1 / total_h)])
ax_band2 = fig.add_axes([0.185, 0.09, 0.032, 0.81 * (n_g2 / total_h)])

# 主色阶设置：对数色标映射 10^0 到 10^2，即数值 0.28 ~ 2.4
# 使用从柔和青绿到浅白再到柔和珊瑚红的渐变
cmap_custom = colors.LinearSegmentedColormap.from_list(
    'battery_soft_div',
    ['#2A8E78', '#6BBBA4', '#C4E3D8', '#F7F8F8', '#F9C9C2', '#E87D72', '#C93B2B'],
    N=256
)
norm = colors.TwoSlopeNorm(vmin=-0.5, vcenter=1.0, vmax=2.5)

# 为 pcolormesh 准备完整网格（包含中间空白分隔带）
Z = np.full((n_g1 + 1 + n_g2, n_cols), np.nan)
Z[:n_g1, :] = data_g1
Z[n_g1 + 1:, :] = data_g2

# 使矩阵行向下排列（y=0在顶部），将 y 轴反转
ax.set_xlim(0, n_cols)
ax.set_ylim(total_h, 0)

# 绘制有效网格并保留分组间空白行
# 第一组 y 范围 [0, n_g1]
x_edges = np.arange(n_cols + 1)
y_edges_g1 = np.arange(n_g1 + 1)
ax.pcolormesh(
    x_edges, y_edges_g1, data_g1,
    cmap=cmap_custom, norm=norm, edgecolors='white', linewidth=1.8, shading='flat'
)

# 第二组 y 范围 [g2_y0, total_h]
y_edges_g2 = np.arange(g2_y0, total_h + 1)
ax.pcolormesh(
    x_edges, y_edges_g2, data_g2,
    cmap=cmap_custom, norm=norm, edgecolors='white', linewidth=1.8, shading='flat'
)

# ==================== 4. 绘制单元格内显著性星号 ====================
for r in range(n_g1):
    for c in range(n_cols):
        if sig_mask_g1[r, c]:
            ax.text(c + 0.5, r + 0.53, '*', ha='center', va='center',
                    fontsize=12.5, color='#232323', fontweight='bold')

for r in range(n_g2):
    y_center = g2_y0 + r + 0.53
    for c in range(n_cols):
        if sig_mask_g2[r, c]:
            ax.text(c + 0.5, y_center, '*', ha='center', va='center',
                    fontsize=12.5, color='#232323', fontweight='bold')

# ==================== 5. 坐标轴与行名标签设置 ====================
all_row_labels = rows_g1 + rows_g2
y_ticks = list(np.arange(n_g1) + 0.5) + list(np.arange(n_g2) + g2_y0 + 0.5)

ax.set_yticks(y_ticks)
ax.set_yticklabels(all_row_labels, fontsize=10.5, color='#262626')
ax.tick_params(axis='y', length=0, pad=6)

# 隐藏所有边框线
for spine in ax.spines.values():
    spine.set_visible(False)
ax.tick_params(axis='both', which='both', length=0)

# 底部横轴标签，倾斜 40 度清晰展示
ax.set_xticks(np.arange(n_cols) + 0.5)
ax.set_xticklabels(col_labels, fontsize=10.5, rotation=42, ha='right', rotation_mode='anchor', color='#262626')
ax.xaxis.tick_bottom()
ax.tick_params(axis='x', pad=6)

# 在底部添加轻柔的分类细线或标记（纯净无冗余）

# ==================== 6. 左侧分组色带与垂直文字 ====================
ax_band1.set_facecolor('#2B2B2B')
ax_band1.set_xticks([])
ax_band1.set_yticks([])
for sp in ax_band1.spines.values():
    sp.set_visible(False)
ax_band1.text(
    -1.25, 0.5, group1_name,
    transform=ax_band1.transAxes,
    ha='center', va='center', rotation=90,
    fontsize=12, color='#1E1E1E', fontweight='bold'
)

ax_band2.set_facecolor('#2B2B2B')
ax_band2.set_xticks([])
ax_band2.set_yticks([])
for sp in ax_band2.spines.values():
    sp.set_visible(False)
ax_band2.text(
    -1.25, 0.5, group2_name,
    transform=ax_band2.transAxes,
    ha='center', va='center', rotation=90,
    fontsize=12, color='#1E1E1E', fontweight='bold'
)

# ==================== 7. 右侧顶部紧凑色标 ====================
sm = plt.cm.ScalarMappable(cmap=cmap_custom, norm=colors.Normalize(vmin=0.0, vmax=2.5))
sm.set_array([])

cb = fig.colorbar(sm, cax=cax, orientation='horizontal')
cb.outline.set_visible(False)
cb.ax.tick_params(length=3, width=0.8, labelsize=10.5, pad=4, colors='#222222')

# 设置色标刻度对应 10^0, 10^1, 10^2 即 log10 值 0, 1, 2
ticks_val = [0.0, 1.0, 2.0]
cb.set_ticks(ticks_val)
cb.set_ticklabels(['10$^0$', '10$^1$', '10$^2$'], fontsize=10.5)

# 色标标题置于左侧/上方
cax.text(
    -0.12, 1.15, '倍 数',
    transform=cax.transAxes,
    ha='center', va='bottom',
    fontsize=11, color='#222222'
)

# 保存高清结果
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)