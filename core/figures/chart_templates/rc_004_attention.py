import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import Normalize
from matplotlib.gridspec import GridSpec
import matplotlib.patches as mpatches

# ----------------- 字体与全局样式 -----------------
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.color'] = '#333333'
plt.rcParams['ytick.color'] = '#333333'

# ----------------- 原创配色接口（含安全回退） -----------------
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap(cmap_type='sequential') if callable(get_colormap) else get_colormap
except Exception:
    PALETTE = {
        'bar_top': '#7A7A7A',
        'bar_right': '#7A7A7A',
        'highlight': '#B8860B',
        'grid': '#EAEAEA',
        'text': '#222222'
    }
    from matplotlib.colors import LinearSegmentedColormap
    CMAP = LinearSegmentedColormap.from_list(
        'microgrid_gold',
        ['#FFFDF5', '#F7E7C4', '#DFBE7A', '#B88A32', '#6E4B0E'],
        N=256
    )

if not isinstance(PALETTE, dict):
    PALETTE = {'bar_top': '#7A7A7A', 'bar_right': '#7A7A7A'}

# ----------------- 固定随机种子与原创科学数据 -----------------
np.random.seed(42)

tokens = [
    '[CLS]', '微网', '储能', '荷峰', '碳排',
    '优化', '削峰', '填谷', '配额', '交易',
    '调频', '成本', '绿电', '校验', '[SEP]'
]
N = len(tokens)

# 构造具有自注意力和局部跨词耦合特征的热力图矩阵 (N x N)
base_att = np.random.uniform(0.004, 0.025, size=(N, N))
# 对角线自注意力增强
for i in range(N):
    base_att[i, i] = np.random.uniform(0.28, 0.46)
# 特殊词元与核心词元之间的强注意力关联
strong_pairs = [
    (0, 0), (0, 10), (0, 11), (0, 14),
    (1, 1), (2, 2), (3, 3), (3, 4), (4, 3), (4, 4),
    (5, 5), (6, 1), (7, 7), (7, 9), (7, 12),
    (8, 8), (9, 7), (9, 9), (10, 10), (11, 9), (11, 11),
    (12, 12), (13, 13), (14, 14)
]
for r, c in strong_pairs:
    if r != c:
        base_att[r, c] = np.random.uniform(0.26, 0.44)
    else:
        base_att[r, c] = np.random.uniform(0.32, 0.48)

# 引入轻微平滑邻域耦合
kernel_shift = np.roll(base_att, 1, axis=1) * 0.12 + np.roll(base_att, -1, axis=1) * 0.10
att_matrix = base_att + kernel_shift * (np.eye(N) == 0)
att_matrix = np.clip(att_matrix, 0.005, 0.50)

# 顶部边缘条形图数据：各词元被关注度（跨头平均权重）
top_weights = np.array([
    0.145, 0.112, 0.072, 0.078, 0.065,
    0.062, 0.054, 0.056, 0.048, 0.146,
    0.132, 0.098, 0.102, 0.082, 0.068
])
top_err = np.array([
    0.008, 0.007, 0.005, 0.006, 0.005,
    0.004, 0.004, 0.004, 0.003, 0.009,
    0.008, 0.006, 0.007, 0.005, 0.005
])

# 右侧边缘水平条形图数据：每个Query词元注意力分布的熵 (bit)
right_entropy = np.array([
    2.28, 2.52, 2.48, 2.56, 2.42,
    2.45, 2.38, 2.18, 2.46, 1.98,
    2.34, 2.46, 2.42, 2.50, 2.32
])
right_err = np.array([
    0.06, 0.05, 0.05, 0.06, 0.05,
    0.05, 0.06, 0.05, 0.06, 0.05,
    0.05, 0.06, 0.05, 0.05, 0.06
])
uniform_entropy = np.log2(N)  # 均匀分布的熵 ~ 3.906 bit (归一化后 ~2.6 bit 对应8头平均有效熵)

# 判断一致性标记（8头一致度高于阈值）
consistent_top = top_weights > 0.095
consistent_right = right_entropy < 2.28

# ----------------- 画布与 GridSpec 布局 -----------------
fig = plt.figure(figsize=(11.2, 7.6), facecolor='#FFFFFF')
gs = GridSpec(
    2, 3,
    width_ratios=[6.4, 2.2, 0.42],
    height_ratios=[1.35, 6.4],
    wspace=0.14,
    hspace=0.14,
    left=0.09, right=0.90, top=0.90, bottom=0.11
)

ax_top = fig.add_subplot(gs[0, 0])
ax_main = fig.add_subplot(gs[1, 0])
ax_right = fig.add_subplot(gs[1, 1])
ax_cbar = fig.add_subplot(gs[1, 2])

# ----------------- 1. 顶部边缘条形图 -----------------
x_pos = np.arange(N)
bar_width = 0.62
ax_top.bar(
    x_pos, top_weights, width=bar_width,
    color=PALETTE.get('bar_top', '#7A7A7A'),
    edgecolor='#4A4A4A', linewidth=0.5, zorder=3
)
ax_top.errorbar(
    x_pos, top_weights, yerr=top_err,
    fmt='none', ecolor='#2B2B2B', elinewidth=0.9, capsize=2.2, zorder=4
)
# 标记高一致度词元
mask_top = consistent_top
ax_top.scatter(
    x_pos[mask_top], top_weights[mask_top] + top_err[mask_top] + 0.022,
    marker='o', s=22, facecolors='#2B2B2B', edgecolors='#2B2B2B', linewidths=0.8, zorder=5
)
ax_top.set_xlim(-0.6, N - 0.4)
ax_top.set_ylim(0, 0.20)
ax_top.set_yticks([0.0, 0.1])
ax_top.set_yticklabels(['0.0', '0.1'], fontsize=9.5)
ax_top.set_xticks([])
ax_top.set_ylabel('被关注度', fontsize=10.5, labelpad=8, color='#222222')
ax_top.spines['top'].set_visible(False)
ax_top.spines['right'].set_visible(False)
ax_top.spines['bottom'].set_visible(False)
ax_top.tick_params(axis='y', length=3, pad=2)

# 顶部右侧图例说明
ax_top.text(
    N - 0.2, 0.145, '○ 多头一致高于 1/n', fontsize=8.8,
    color='#222222', ha='right', va='center'
)

# ----------------- 2. 主矩阵热力图 -----------------
vmin, vmax = 0.0, 0.52
norm = Normalize(vmin=vmin, vmax=vmax)
X, Y = np.meshgrid(np.arange(N + 1) - 0.5, np.arange(N + 1) - 0.5)
mesh = ax_main.pcolormesh(
    X, Y, att_matrix,
    cmap=CMAP, norm=norm, shading='flat', edgecolors='#FFFFFF', linewidth=0.4
)

# 绘制主对角线及高权重单元的深色细框块强化视觉层次
for i in range(N):
    for j in range(N):
        if att_matrix[i, j] > 0.24:
            rect = mpatches.Rectangle(
                (j - 0.46, i - 0.46), 0.92, 0.92,
                fill=False, edgecolor='#2B2B2B', linewidth=0.65, zorder=3
            )
            ax_main.add_patch(rect)
        if att_matrix[i, j] > 0.28:
            ax_main.scatter(
                j, i, s=14, facecolors='#FFFFFF', edgecolors='#222222',
                linewidths=0.65, zorder=4
            )

ax_main.set_xlim(-0.5, N - 0.5)
ax_main.set_ylim(N - 0.5, -0.5)
ax_main.set_xticks(np.arange(N))
ax_main.set_xticklabels(tokens, rotation=90, fontsize=9.5, color='#222222')
ax_main.set_yticks(np.arange(N))
ax_main.set_yticklabels(tokens, fontsize=9.5, color='#222222')
ax_main.set_xlabel('Key (被关注的词)', fontsize=11, labelpad=7, color='#222222')
ax_main.set_ylabel('Query (查询词)', fontsize=11, labelpad=7, color='#222222')
ax_main.tick_params(axis='both', length=2.5, pad=2.5)

for spine in ax_main.spines.values():
    spine.set_linewidth(0.8)
    spine.set_edgecolor('#333333')

# ----------------- 3. 右侧边缘水平条形图 -----------------
y_pos = np.arange(N)
bar_h = 0.60
ax_right.barh(
    y_pos, right_entropy, height=bar_h,
    color=PALETTE.get('bar_right', '#7A7A7A'),
    edgecolor='#4A4A4A', linewidth=0.5, zorder=3
)
ax_right.errorbar(
    right_entropy, y_pos, xerr=right_err,
    fmt='none', ecolor='#2B2B2B', elinewidth=0.9, capsize=2.2, zorder=4
)

# 均匀分布熵参考线
ax_right.axvline(
    uniform_entropy, color='#2B2B2B', linestyle='--', linewidth=1.1, zorder=5
)
ax_right.text(
    uniform_entropy + 0.08, -1.35, '均匀分布熵',
    fontsize=8.8, color='#222222', ha='right', va='bottom'
)

# 高一致度标记点
for idx in np.where(consistent_right)[0]:
    ax_right.scatter(
        right_entropy[idx] - right_err[idx] - 0.08, idx,
        marker='o', s=20, facecolors='#2B2B2B', edgecolors='#2B2B2B', linewidths=0.8, zorder=5
    )

ax_right.set_xlim(0, 4.25)
ax_right.set_ylim(N - 0.5, -0.5)
ax_right.set_xticks([0, 1, 2, 3])
ax_right.set_xticklabels(['0', '1', '2', '3'], fontsize=9.5)
ax_right.set_yticks([])
ax_right.set_xlabel('熵 (bit)', fontsize=10.5, labelpad=7, color='#222222')
ax_right.spines['top'].set_visible(False)
ax_right.spines['right'].set_visible(False)
ax_right.spines['left'].set_visible(False)
ax_right.tick_params(axis='x', length=3, pad=2.5)

# 右侧图例与文字说明放在顶部空白区
ax_top.text(
    N - 0.2, 0.185, '--- 均匀分布的熵 / 8头平均', fontsize=8.5,
    color='#333333', ha='right', va='center'
)

# ----------------- 4. 右下独立色标 -----------------
cbar = fig.colorbar(
    mesh, cax=ax_cbar, orientation='vertical'
)
cbar.set_ticks([0.0, 0.1, 0.2, 0.3, 0.4, 0.5])
cbar.ax.tick_params(labelsize=9.0, length=2.5, pad=2)
cbar.outline.set_linewidth(0.6)
cbar.outline.set_edgecolor('#333333')
cbar.set_label('注意力权重 (8 头平均)', fontsize=9.8, labelpad=10, color='#222222')

# 调整色标高度与主热力图自然匹配
pos_cbar = ax_cbar.get_position()
ax_cbar.set_position([
    pos_cbar.x0 + 0.008,
    pos_cbar.y0 + 0.07,
    pos_cbar.width * 0.55,
    pos_cbar.height * 0.78
])

# 简洁子图角标（出版级格式）
ax_top.text(
    -0.055, 1.08, 'a', transform=ax_top.transAxes,
    fontsize=12, fontweight='bold', va='top', ha='right', color='#111111'
)
ax_main.text(
    -0.055, 1.02, 'b', transform=ax_main.transAxes,
    fontsize=12, fontweight='bold', va='top', ha='right', color='#111111'
)
ax_right.text(
    -0.04, 1.02, 'c', transform=ax_right.transAxes,
    fontsize=12, fontweight='bold', va='top', ha='right', color='#111111'
)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")