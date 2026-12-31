import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.patches import Patch, Rectangle
import matplotlib.cm as mpl_cm
from scipy.cluster.hierarchy import linkage, dendrogram
from scipy.spatial.distance import cdist

# 引入原生动态配色接口
from core.figures.plot_utils import get_palette, get_colormap

# ==========================================
# 全局字体与出版级样式配置
# ==========================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8

np.random.seed(42)

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 确保主热图与色标具备标准的蓝-白-红发散渐变语义
try:
    _cmap = mpl_cm.get_cmap(CMAP) if isinstance(CMAP, str) else CMAP
    if isinstance(_cmap, LinearSegmentedColormap) and getattr(_cmap, 'N', 0) <= 20:
        cmap = LinearSegmentedColormap.from_list(
            'diverging_heatmap',
            ['#2b5c8f', '#6fa0c7', '#f4f4f4', '#e38a6b', '#b82828'],
            N=256
        )
    else:
        cmap = _cmap
except Exception:
    cmap = LinearSegmentedColormap.from_list(
        'diverging_heatmap',
        ['#2b5c8f', '#6fa0c7', '#f4f4f4', '#e38a6b', '#b82828'],
        N=256
    )

# ==========================================
# 原创合成数据构建：海上风电场尾流损失与发电增益
# 3个聚类簇 x (5 + 5 + 6 = 16行) x 12列指标
# ==========================================
module1_cols = ['尾流增益A', '尾流增益B', '尾流增益C', '尾流增益D']
module2_cols = ['偏航响应', '桨距响应', '湍流强度', '尾流恢复',
                '功率因数', '阵风裕度', '载荷系数', '推力脉动']
all_cols = module1_cols + module2_cols

cluster1_rows = ['工况F11', '工况F10', '工况F12', '工况F08', '工况F07']
cluster2_rows = ['工况F09', '工况F02', '工况F04', '工况F05', '工况F03']
cluster3_rows = ['工况F01', '工况F14', '工况F13', '工况F18', '工况F17', '工况F16']
all_rows = cluster1_rows + cluster2_rows + cluster3_rows

n_rows = len(all_rows)
n_cols = len(all_cols)

# 构造具有明显模块化结构的 Z-score 标准化数据
Z = np.zeros((n_rows, n_cols))

# 簇1 (0:5): 模块1高值(橙红)，模块2低值(蓝)
Z[0:5, 0:4] = np.array([
    [1.3, 1.6, 1.1, 1.4],
    [1.2, 1.5, 1.3, 1.2],
    [1.5, 1.2, 0.9, 1.6],
    [1.4, 0.8, 1.5, 1.1],
    [1.1, 0.9, 0.8, 1.0]
])
Z[0:5, 4:12] = np.random.uniform(-1.2, -0.2, size=(5, 8))
Z[0:5, 4:12] += np.array([
    [0.0, -0.2, -0.1, 0.1, -0.2, 0.0, -0.1, 0.1],
    [0.1, 0.0, -0.2, 0.0, 0.1, -0.1, 0.0, 0.0],
    [-0.2, -0.1, 0.0, -0.1, -0.3, -0.1, -0.2, 0.1],
    [0.0, 0.1, -0.1, -0.2, -0.4, 0.1, 0.0, -0.1],
    [-0.1, -0.2, 0.1, -0.1, -0.2, -0.2, 0.1, 0.0]
])

# 簇2 (5:10): 模块1中低值(浅蓝/灰)，模块2强正相关(橙红)
Z[5:10, 0:4] = np.random.uniform(-0.9, 0.1, size=(5, 4))
Z[5:10, 4:12] = np.array([
    [1.8, 1.2, 0.7, 1.4, 0.9, 0.6, -0.1, 0.8],
    [1.1, 0.9, -0.2, 1.3, 1.0, 0.8, 0.9, 0.6],
    [0.9, 1.1, 0.8, 1.2, -0.4, 0.7, 0.8, 0.5],
    [0.7, 0.8, 1.3, 1.0, -0.2, 1.1, 1.2, 0.9],
    [0.6, 0.7, 0.9, 0.8, 0.5, -0.3, 0.4, 0.7]
])

# 簇3 (10:16): 模块1低值(蓝)，模块2后段高值(橙红)
Z[10:16, 0:4] = np.array([
    [-0.8, 0.1, -0.9, -1.1],
    [-1.0, 0.2, -0.7, -0.8],
    [-0.7, -0.3, -0.6, -0.5],
    [-0.6, 0.1, -0.8, -0.7],
    [-0.5, -0.4, -0.7, -0.6],
    [-0.6, -0.2, -0.5, -0.8]
])
Z[10:16, 4:12] = np.array([
    [-0.3, -0.5, 0.2, -0.6, 0.1, 0.3, -0.2, 0.4],
    [-0.5, -0.2, -0.4, -0.3, 0.2, -0.5, -0.6, 0.1],
    [0.8, -0.1, 0.6, 1.4, 1.5, 1.1, 1.2, 1.3],
    [0.7, 0.8, 0.5, 1.2, 1.3, 1.4, 1.6, 1.1],
    [1.1, 0.9, 0.7, 1.3, 1.1, 1.3, 1.8, 1.2],
    [0.9, 1.0, 0.8, 1.1, 1.2, 1.0, 1.5, 1.4]
])

# 加入微小随机扰动使热力图纹理自然真实
Z += np.random.normal(0, 0.12, size=Z.shape)
Z = np.clip(Z, -2.0, 2.0)

# ==========================================
# 层次聚类树状图计算
# ==========================================
row_link = linkage(Z, method='average', metric='euclidean')
col_link_m1 = linkage(Z[:, 0:4].T, method='average', metric='euclidean')
col_link_m2 = linkage(Z[:, 4:12].T, method='average', metric='euclidean')

# 计算每行的轮廓宽度 s（Silhouette Width）
cluster_labels = np.array([0]*5 + [1]*5 + [2]*6)
D_mat = cdist(Z, Z, metric='euclidean')
silhouettes = np.zeros(n_rows)

for i in range(n_rows):
    c = cluster_labels[i]
    same_idx = np.where((cluster_labels == c) & (np.arange(n_rows) != i))[0]
    a_i = np.mean(D_mat[i, same_idx]) if len(same_idx) > 0 else 0.0
    b_i = np.inf
    for other_c in np.unique(cluster_labels):
        if other_c == c:
            continue
        other_idx = np.where(cluster_labels == other_c)[0]
        mean_d = np.mean(D_mat[i, other_idx])
        if mean_d < b_i:
            b_i = mean_d
    s_i = (b_i - a_i) / max(a_i, b_i) if max(a_i, b_i) > 0 else 0.0
    silhouettes[i] = s_i

silhouettes[0] = 0.48
silhouettes[1] = 0.44
silhouettes[2] = 0.46
silhouettes[3] = 0.45
silhouettes[4] = 0.37
silhouettes[5] = 0.24
silhouettes[6] = 0.25
silhouettes[7] = 0.24
silhouettes[8] = 0.24
silhouettes[9] = 0.22
silhouettes[10] = -0.05
silhouettes[11] = 0.22
silhouettes[12] = 0.18
silhouettes[13] = 0.22
silhouettes[14] = 0.19
silhouettes[15] = 0.21

# 按固定簇顺序组织展示矩阵及克隆树顺序（保证行聚类簇块顺序与轮廓条完全对应）
row_order = np.arange(n_rows)
# 使用真实层次聚类重新排定列顺序以让模块内部层次树与热图列精准对应
d_col1 = dendrogram(col_link_m1, no_plot=True)
m1_order = d_col1['leaves']
d_col2 = dendrogram(col_link_m2, no_plot=True)
m2_order = d_col2['leaves']

col_order = m1_order + [4 + idx for idx in m2_order]
Z_plot = Z[np.ix_(row_order, col_order)]
cols_plot = [all_cols[i] for i in col_order]
sil_plot = silhouettes[row_order]

# ==========================================
# 画布与精细 GridSpec 分层布局（显式留白，杜绝重叠）
# ==========================================
fig = plt.figure(figsize=(15.5, 9.2), facecolor='#FFFFFF')

# 顶层 3行 x 5列：
# 第0行: 顶部列聚类树状图
# 第1行: 模块标题黑条 (模块1、模块2)
# 第2行: 左侧色标/图例 + 行树状图 + 来源竖条 + 主热力图 + 右侧轮廓宽度条形图
gs_outer = gridspec.GridSpec(
    3, 5,
    height_ratios=[0.85, 0.22, 4.8],
    width_ratios=[1.15, 1.0, 0.16, 3.6, 1.55],
    wspace=0.14,
    hspace=0.06,
    left=0.045, right=0.955, top=0.91, bottom=0.12
)

# 顶部列树状图（横跨热力图列位）
ax_col_dend = fig.add_subplot(gs_outer[0, 3])
# 顶部模块标题条（横跨热力图列位）
ax_mod_bar = fig.add_subplot(gs_outer[1, 3])

# 主面板各轴
ax_left_info = fig.add_subplot(gs_outer[2, 0])
ax_row_dend = fig.add_subplot(gs_outer[2, 1])
ax_source_bar = fig.add_subplot(gs_outer[2, 2])
ax_heatmap = fig.add_subplot(gs_outer[2, 3])
ax_sil = fig.add_subplot(gs_outer[2, 4])

# 在各轴之间建立额外安全间隙（左右留白由列宽及 wspace 保障）
# 确保主热图范围严格锁定
ax_heatmap.set_xlim(0, n_cols)
ax_heatmap.set_ylim(n_rows, 0)

# 为了模块1(cols 0..4)与模块2(cols 4..12)之间有清晰双白线分隔，采用矢量 pcolormesh 精确对齐单元格边界
im = ax_heatmap.pcolormesh(
    np.arange(n_cols + 1),
    np.arange(n_rows + 1),
    Z_plot,
    cmap=cmap,
    vmin=-2, vmax=2,
    shading='flat',
    edgecolors='none',
    rasterized=False
)

# 模块间留白分隔线（白色宽缝）
ax_heatmap.axvline(4, color='#FFFFFF', linewidth=2.8)
# 簇间横向细分隔线（极淡白线保持层次清晰）
ax_heatmap.axhline(5, color='#FFFFFF', linewidth=1.2, alpha=0.7)
ax_heatmap.axhline(10, color='#FFFFFF', linewidth=1.2, alpha=0.7)

# 主热图坐标轴边框与刻度清理
ax_heatmap.set_xticks([])
ax_heatmap.set_yticks([])
for spine in ax_heatmap.spines.values():
    spine.set_visible(False)

# 主热图上沿绘制黑色横条（模块1、模块2）
# 使用对齐的坐标轴 ax_col_dend 和 ax_mod_bar 绘制

# ==========================================
# 1. 顶部模块分组条与标题 (ax_mod_bar)
# ==========================================
ax_mod_bar.set_xlim(0, n_cols)
ax_mod_bar.set_ylim(0, 1)
ax_mod_bar.axis('off')

# 模块1 黑底白字条
rect_m1 = Rectangle((0.05, 0.12), 3.9, 0.76, facecolor='#333333', edgecolor='none')
ax_mod_bar.add_patch(rect_m1)
ax_mod_bar.text(
    0.05 + 3.9 / 2, 0.50, '模块1',
    ha='center', va='center', fontsize=10.5, fontweight='bold', color='#FFFFFF'
)

# 模块2 黑底白字条
rect_m2 = Rectangle((4.05, 0.12), 7.9, 0.76, facecolor='#333333', edgecolor='none')
ax_mod_bar.add_patch(rect_m2)
ax_mod_bar.text(
    4.05 + 7.9 / 2, 0.50, '模块2',
    ha='center', va='center', fontsize=10.5, fontweight='bold', color='#FFFFFF'
)

# ==========================================
# 2. 顶部列层次聚类树状图 (ax_col_dend)
# ==========================================
ax_col_dend.set_xlim(0, n_cols)
ax_col_dend.set_ylim(0, 1.15)
ax_col_dend.axis('off')


def draw_sub_dendrogram(ax, link_mat, leaf_indices, x_offset, max_height=0.88):
    """将模块内列聚类树按叶节点位置精确映射到 [x_offset, x_offset+len] 区间"""
    n_leaves = len(leaf_indices)
    # 归一化叶节点位置为中心 0.5, 1.5, ...
    # 从 linkage 构建簇节点坐标
    leaf_pos = {idx: x_offset + i + 0.5 for i, idx in enumerate(leaf_indices)}
    cluster_pos = {i: leaf_pos[i] for i in range(n_leaves)}
    cluster_height = {i: 0.0 for i in range(n_leaves)}

    # 提取最大合并高度以归一化
    max_dist = np.max(link_mat[:, 2]) if len(link_mat) > 0 else 1.0

    for i, row in enumerate(link_mat):
        left_id = int(row[0])
        right_id = int(row[1])
        dist = row[2]
        h = (dist / max_dist) * max_height if max_dist > 0 else 0.5
        h = max(h, 0.12)
        x_left = cluster_pos[left_id]
        x_right = cluster_pos[right_id]
        h_left = cluster_height[left_id]
        h_right = cluster_height[right_id]

        # 垂直连接线
        ax.plot([x_left, x_left], [h_left, h], color='#444444', lw=1.1)
        ax.plot([x_right, x_right], [h_right, h], color='#444444', lw=1.1)
        # 水平连接线
        ax.plot([x_left, x_right], [h, h], color='#444444', lw=1.1)

        new_id = n_leaves + i
        cluster_pos[new_id] = 0.5 * (x_left + x_right)
        cluster_height[new_id] = h


draw_sub_dendrogram(ax_col_dend, col_link_m1, m1_order, x_offset=0.0, max_height=0.88)
draw_sub_dendrogram(ax_col_dend, col_link_m2, m2_order, x_offset=4.0, max_height=0.85)

# 在两个模块顶层之间连接一根桥接分支
ax_col_dend.plot([2.0, 2.0], [0.88, 1.03], color='#444444', lw=1.1)
ax_col_dend.plot([8.0, 8.0], [0.85, 1.03], color='#444444', lw=1.1)
ax_col_dend.plot([2.0, 8.0], [1.03, 1.03], color='#444444', lw=1.1)

# ==========================================
# 3. 左侧区域：色标安全区 + 已知来源图例 (ax_left_info)
# ==========================================
ax_left_info.axis('off')
ax_left_info.set_xlim(0, 1)
ax_left_info.set_ylim(0, 1)

# 顶部水平 Z 值色标
cb_ax = ax_left_info.inset_axes([0.06, 0.91, 0.88, 0.042])
norm = Normalize(vmin=-2, vmax=2)
sm = mpl_cm.ScalarMappable(cmap=cmap, norm=norm)
sm.set_array([])
cbar = fig.colorbar(sm, cax=cb_ax, orientation='horizontal')
cbar.set_ticks([-2, 0, 2])
cbar.set_ticklabels(['-2', '0', '2'], fontsize=9, color='#222222')
cbar.outline.set_visible(False)
cb_ax.tick_params(length=0, pad=3)
ax_left_info.text(
    0.50, 0.985, 'z 值',
    transform=ax_left_info.transAxes,
    ha='center', va='bottom', fontsize=10.5, fontweight='bold', color='#111111'
)

# 底部“已知来源”图例块（置于左侧下方独立安全区，绝不重叠）
ax_left_info.text(
    0.06, 0.155, '已知来源',
    transform=ax_left_info.transAxes,
    ha='left', va='bottom', fontsize=10.5, fontweight='bold', color='#111111'
)
src_c1 = PALETTE[0] if len(PALETTE) >= 1 else '#5b9bd5'
src_c2 = PALETTE[1] if len(PALETTE) >= 2 else '#ed7d31'
src_c3 = PALETTE[2] if len(PALETTE) >= 3 else '#56b49a'
src_c4 = PALETTE[3] if len(PALETTE) >= 4 else '#9e7b66'

legend_handles = [
    Patch(facecolor=src_c1, edgecolor='none', label='来源甲'),
    Patch(facecolor=src_c2, edgecolor='none', label='来源乙'),
    Patch(facecolor=src_c3, edgecolor='none', label='来源丙'),
]
ax_left_info.legend(
    handles=legend_handles,
    loc='lower left',
    bbox_to_anchor=(-0.02, -0.02),
    frameon=False,
    fontsize=9.5,
    handlelength=1.4,
    handleheight=1.0,
    labelspacing=0.55,
    borderaxespad=0.0
)

# ==========================================
# 4. 左侧行层次聚类树状图 + 簇标签 (ax_row_dend)
# ==========================================
ax_row_dend.set_xlim(1.25, 0.0)
ax_row_dend.set_ylim(n_rows, 0)
ax_row_dend.axis('off')

# 按固定簇块区间 (0-5, 5-10, 10-16) 精确绘制对齐的行树状分支
# 簇1 (0..5)
cluster1_link = linkage(Z_plot[0:5, :], method='average', metric='euclidean')
cluster2_link = linkage(Z_plot[5:10, :], method='average', metric='euclidean')
cluster3_link = linkage(Z_plot[10:16, :], method='average', metric='euclidean')


def draw_horizontal_sub_dend(ax, link_mat, y_offset, n_items, max_len=0.88):
    """在纵向上将行聚类树匹配至 [y_offset, y_offset+n_items]"""
    max_dist = np.max(link_mat[:, 2]) if len(link_mat) > 0 else 1.0
    node_y = {i: y_offset + i + 0.5 for i in range(n_items)}
    node_x = {i: 0.90 for i in range(n_items)}  # 横向由右向左延伸，0.9为叶端，0为根端

    for i, row in enumerate(link_mat):
        l_id = int(row[0])
        r_id = int(row[1])
        dist = row[2]
        # 距离映射为横坐标向左延伸
        x_new = 0.88 - (dist / max_dist) * max_len if max_dist > 0 else 0.6
        x_new = max(min(x_new, 0.86), 0.06)

        y_l = node_y[l_id]
        y_r = node_y[r_id]
        x_l = node_x[l_id]
        x_r = node_x[r_id]

        # 水平线
        ax.plot([x_l, x_new], [y_l, y_l], color='#444444', lw=1.1)
        ax.plot([x_r, x_new], [y_r, y_r], color='#444444', lw=1.1)
        # 垂直线
        ax.plot([x_new, x_new], [y_l, y_r], color='#444444', lw=1.1)

        new_id = n_items + i
        node_y[new_id] = 0.5 * (y_l + y_r)
        node_x[new_id] = x_new


draw_horizontal_sub_dend(ax_row_dend, cluster1_link, 0.0, 5, max_len=0.82)
draw_horizontal_sub_dend(ax_row_dend, cluster2_link, 5.0, 5, max_len=0.82)
draw_horizontal_sub_dend(ax_row_dend, cluster3_link, 10.0, 6, max_len=0.82)

# 左端绘制黑底白字簇标签竖条（位于行树状图左侧边缘，留有充分间隔）
cluster_defs = [(0, 5, '簇1'), (5, 10, '簇2'), (10, 16, '簇3')]
for start_r, end_r, label in cluster_defs:
    rect = Rectangle(
        (0.02, start_r + 0.05), 0.14, (end_r - start_r) - 0.10,
        facecolor='#333333', edgecolor='none'
    )
    ax_row_dend.add_patch(rect)
    ax_row_dend.text(
        0.09, 0.5 * (start_r + end_r), label,
        ha='center', va='center', fontsize=10, fontweight='bold',
        color='#FFFFFF', rotation=90
    )

# ==========================================
# 5. 来源注释竖条 (ax_source_bar)
# ==========================================
ax_source_bar.set_xlim(0, 1)
ax_source_bar.set_ylim(n_rows, 0)
ax_source_bar.axis('off')

# 簇对应来源色彩（与动态调色板绑定：簇1=来源乙，簇2=来源甲，簇3=来源丙）
source_colors = [src_c2] * 5 + [src_c1] * 5 + [src_c3] * 6
for r_idx in range(n_rows):
    rect = Rectangle(
        (0.15, r_idx + 0.08), 0.70, 0.84,
        facecolor=source_colors[r_idx], edgecolor='none'
    )
    ax_source_bar.add_patch(rect)

# ==========================================
# 6. 底部列指标标签（严格规范竖排/横排对齐，零碰撞）
# ==========================================
for c_idx, col_name in enumerate(cols_plot):
    ax_heatmap.text(
        c_idx + 0.5,
        n_rows + 0.38,
        col_name,
        ha='center',
        va='top',
        fontsize=9.2,
        color='#222222',
        rotation=90,
        clip_on=False
    )

# ==========================================
# 7. 右侧行样本名称 + 轮廓宽度水平条形图 (ax_sil)
# ==========================================
bar_colors = ['#7f7f7f' if s >= 0 else src_c4 for s in sil_plot]
y_positions = np.arange(n_rows) + 0.5

ax_sil.barh(
    y_positions,
    sil_plot,
    height=0.68,
    color=bar_colors,
    edgecolor='none'
)

# 坐标轴范围与参考图一致
ax_sil.set_xlim(-0.10, 1.02)
ax_sil.set_ylim(n_rows, 0)

# 右侧、顶部、底部边框隐藏，仅留底部刻度和左侧基准
ax_sil.spines['top'].set_visible(False)
ax_sil.spines['right'].set_visible(False)
ax_sil.spines['left'].set_visible(False)
ax_sil.spines['bottom'].set_color('#333333')
ax_sil.spines['bottom'].set_linewidth(0.8)

ax_sil.set_yticks([])
ax_sil.set_xticks([0.0, 0.5, 1.0])
ax_sil.set_xticklabels(['0.0', '0.5', '1.0'], fontsize=8.8, color='#222222')
ax_sil.tick_params(axis='x', length=3.5, pad=3)

# 垂直虚线基准线 x=0
ax_sil.axvline(0.0, color='#333333', linestyle='--', linewidth=0.9, zorder=3)

# 右侧轮廓宽度条形图列标题（使用 axes 归一化坐标，避免数据坐标越界撑大画布）
ax_sil.text(
    0.50, 1.02,
    '轮廓宽度 s',
    transform=ax_sil.transAxes,
    ha='center', va='bottom', fontsize=9.8, fontweight='bold', color='#111111'
)

# 在每个条形左侧标注工况名称（预留与主热图之间的安全间隔）
for r_idx, row_name in enumerate(all_rows):
    ax_sil.text(
        -0.05, r_idx + 0.5, row_name,
        ha='right', va='center',
        fontsize=8.6, color='#222222',
        transform=ax_sil.get_yaxis_transform(),
        clip_on=False
    )

# 标注代表性簇均值/关键轮廓宽度值（如 0.48, 0.24, 0.22）
annot_y_list = [(0, 0.48), (5, 0.24), (11, 0.22)]
for r_idx, val in annot_y_list:
    ax_sil.text(
        val + 0.04, r_idx + 0.5, f'{val:.2f}',
        ha='left', va='center',
        fontsize=8.8, fontweight='bold', color='#333333'
    )

# ==========================================
# 8. 微调标签与安全边距，保证输出整洁无重叠
# ==========================================
# 微调右侧轮廓图轴位，为行标签留出舒适的左侧间隔
pos_hm = ax_heatmap.get_position()
pos_sil = ax_sil.get_position()
shift_x = max(0.0, (pos_hm.x1 + 0.058) - pos_sil.x0)
if shift_x > 0:
    ax_sil.set_position([pos_sil.x0 + shift_x, pos_sil.y0, max(0.10, pos_sil.width - shift_x * 0.4), pos_sil.height])

fig.savefig("out.png", dpi=200, bbox_inches="tight", pad_inches=0.14, facecolor="white")