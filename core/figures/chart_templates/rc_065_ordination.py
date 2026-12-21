import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Ellipse
from core.figures.plot_utils import get_palette, get_colormap

# ==================== 全局样式与中文回退配置 ====================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 1.0
plt.rcParams['xtick.color'] = '#333333'
plt.rcParams['ytick.color'] = '#333333'
plt.rcParams['text.color'] = '#222222'

# 动态配色接口
PALETTE = get_palette('auto')
CMAP = get_colormap()

# 统一三组主色映射（取自 PALETTE[0..5]）：对照橙色、高脂蓝色、干预绿色
COL_CTRL = PALETTE[1] if len(PALETTE) > 1 else '#e08b4d'   # 对照
COL_HIGH = PALETTE[0] if len(PALETTE) > 0 else '#5a9bd4'   # 高脂
COL_INTR = PALETTE[2] if len(PALETTE) > 2 else '#66b28c'   # 干预

GROUP_COLORS = [COL_CTRL, COL_HIGH, COL_INTR]
GROUP_LABELS = ['对照', '高脂', '干预']
GROUP_MARKERS = ['s', 'o', '^']

# ==================== 生成固定随机种子科研评测数据 ====================
np.random.seed(42)
rng = np.random.default_rng(42)

# 主排序空间坐标 (PCoA1: 42.4%, PCoA2: 8.8%)
# 每组14个样本，均匀铺满主面板并形成清晰置信椭圆
n_per_group = 14

# 对照模型：位于右侧 PCoA1 ~ +0.16，PCoA2 纵向铺展 [-0.14, 0.13]
pcoa1_ctrl = np.clip(
    np.random.normal(loc=0.16, scale=0.038, size=n_per_group),
    0.10, 0.21
)
pcoa2_ctrl = np.linspace(-0.14, 0.13, n_per_group) + rng.normal(0, 0.012, n_per_group)

# 高脂/高维模型：位于左侧 PCoA1 ~ -0.14，PCoA2 ~ +0.02，呈椭圆弥散分布
pcoa1_high = np.clip(
    np.random.normal(loc=-0.14, scale=0.055, size=n_per_group),
    -0.24, -0.05
)
pcoa2_high = np.clip(
    np.random.normal(loc=0.02, scale=0.055, size=n_per_group),
    -0.09, 0.12
)

# 干预/协同模型：位于中间偏下 PCoA1 ~ -0.02，PCoA2 ~ -0.05
pcoa1_intr = np.clip(
    np.random.normal(loc=-0.02, scale=0.040, size=n_per_group),
    -0.10, 0.04
)
pcoa2_intr = np.clip(
    np.random.normal(loc=-0.05, scale=0.046, size=n_per_group),
    -0.13, 0.08
)

pcoa1_list = [pcoa1_ctrl, pcoa1_high, pcoa1_intr]
pcoa2_list = [pcoa2_ctrl, pcoa2_high, pcoa2_intr]

# ==================== 创建画布与 GridSpec 布局 ====================
fig = plt.figure(figsize=(10.2, 7.8), facecolor='#FFFFFF')
gs = GridSpec(
    nrows=2, ncols=3,
    figure=fig,
    width_ratios=[4.5, 1.45, 1.50],
    height_ratios=[1.20, 4.20],
    wspace=0.10, hspace=0.10
)

ax_top = fig.add_subplot(gs[0, 0])      # 顶部边际箱线图（对应 PCoA1）
ax_main = fig.add_subplot(gs[1, 0])     # 主 PCoA 排序面板
ax_right = fig.add_subplot(gs[1, 1])    # 右侧边际箱线图（对应 PCoA2）
ax_stat = fig.add_subplot(gs[0, 1:])    # 右上角 PERMANOVA 统计信息框

ax_stat.axis('off')

# ==================== 1. 主面板：PCoA 散点 + 95% 置信椭圆 ====================
ax_main.axhline(0.0, color='#999999', linestyle=':', linewidth=1.0, zorder=1)
ax_main.axvline(0.0, color='#999999', linestyle=':', linewidth=1.0, zorder=1)


def add_confidence_ellipse(ax, x, y, color, n_std=1.72):
    """根据协方差矩阵绘制95%置信椭圆"""
    cov = np.cov(x, y)
    vals, vecs = np.linalg.eigh(cov)
    order = vals.argsort()[::-1]
    vals, vecs = vals[order], vecs[:, order]

    theta = np.degrees(np.arctan2(*vecs[:, 0][::-1]))
    width, height = 2 * n_std * np.sqrt(np.maximum(vals, 1e-6))

    ellipse = Ellipse(
        xy=(np.mean(x), np.mean(y)),
        width=width, height=height, angle=theta,
        facecolor='none', edgecolor=color,
        linewidth=1.45, alpha=0.90, zorder=2
    )
    ax.add_patch(ellipse)


for x_arr, y_arr, color, marker in zip(pcoa1_list, pcoa2_list, GROUP_COLORS, GROUP_MARKERS):
    ax_main.scatter(
        x_arr, y_arr,
        s=55, c=color, marker=marker,
        edgecolors='#222222', linewidths=0.85,
        alpha=0.88, zorder=4
    )
    add_confidence_ellipse(ax_main, x_arr, y_arr, color, n_std=1.72)

ax_main.set_xlim(-0.26, 0.26)
ax_main.set_ylim(-0.21, 0.21)
ax_main.set_xticks(np.arange(-0.2, 0.21, 0.1))
ax_main.set_yticks(np.arange(-0.20, 0.21, 0.05))
ax_main.set_xlabel('PCoA1 (42.4%)', fontsize=12.5, fontweight='medium', labelpad=6)
ax_main.set_ylabel('PCoA2 (8.8%)', fontsize=12.5, fontweight='medium', labelpad=6)
ax_main.tick_params(axis='both', which='major', labelsize=10.5, length=4, width=1)
ax_main.spines['top'].set_visible(True)
ax_main.spines['right'].set_visible(True)

# 图例放置于主面板左上安全区，顺序与配色严格一致：对照橙、高脂蓝、干预绿
legend_handles = []
for label, color, marker in zip(GROUP_LABELS, GROUP_COLORS, GROUP_MARKERS):
    handle = ax_main.scatter(
        [], [], s=50, c=color, marker=marker,
        edgecolors='#222222', linewidths=0.8, label=label
    )
    legend_handles.append(handle)

ax_main.legend(
    handles=legend_handles,
    loc='upper left',
    bbox_to_anchor=(0.02, 0.98),
    frameon=False,
    fontsize=10.8,
    handletextpad=0.45,
    labelspacing=0.38
)


# ==================== 2. 顶部边际面板：PCoA1 分组箱线图 ====================
# 严格对齐分组顺序与纵向排布：自上而下依次为 干预(3) / 高脂(2) / 对照(1)
# 输入序列顺序为 [purple/purple/high/intr] -> 映射到位置 [1, 2, 3]
top_positions = [1, 2, 3]
bp_top = ax_top.boxplot(
    pcoa1_list,
    vert=False,
    positions=top_positions,
    widths=0.50,
    patch_artist=True,
    showfliers=False,
    medianprops={'color': '#111111', 'linewidth': 1.35},
    boxprops={'edgecolor': '#222222', 'linewidth': 0.95},
    whiskerprops={'color': '#222222', 'linewidth': 0.95},
    capprops={'color': '#222222', 'linewidth': 0.95}
)

for patch, color in zip(bp_top['boxes'], GROUP_COLORS):
    patch.set_facecolor(color)
    patch.set_edgecolor('#222222')
    patch.set_alpha(0.88)

for y_pos, x_arr, color, marker in zip(top_positions, pcoa1_list, GROUP_COLORS, GROUP_MARKERS):
    jitter = rng.uniform(-0.15, 0.15, size=len(x_arr))
    ax_top.scatter(
        x_arr, y_pos + jitter,
        s=24, c=color, marker=marker,
        edgecolors='#222222', linewidths=0.65,
        alpha=0.88, zorder=5
    )

ax_top.set_xlim(-0.26, 0.26)
ax_top.set_ylim(0.42, 3.58)
ax_top.set_yticks(top_positions)
ax_top.set_yticklabels(GROUP_LABELS, fontsize=10.8)
ax_top.set_xticklabels([])
ax_top.tick_params(axis='y', length=3)
ax_top.spines['top'].set_visible(True)
ax_top.spines['right'].set_visible(True)
ax_top.spines['bottom'].set_visible(True)


# ==================== 3. 右侧边际面板：PCoA2 分组箱线图 ====================
# 从左到右依次为 对照(1) / 高脂(2) / 干预(3)，配色与主图及顶部完全统一
right_positions = [1, 2, 3]
bp_right = ax_right.boxplot(
    pcoa2_list,
    vert=True,
    positions=right_positions,
    widths=0.50,
    patch_artist=True,
    showfliers=False,
    medianprops={'color': '#111111', 'linewidth': 1.35},
    boxprops={'edgecolor': '#222222', 'linewidth': 0.95},
    whiskerprops={'color': '#222222', 'linewidth': 0.95},
    capprops={'color': '#222222', 'linewidth': 0.95}
)

for patch, color in zip(bp_right['boxes'], GROUP_COLORS):
    patch.set_facecolor(color)
    patch.set_edgecolor('#222222')
    patch.set_alpha(0.88)

for x_pos, y_arr, color, marker in zip(right_positions, pcoa2_list, GROUP_COLORS, GROUP_MARKERS):
    jitter = rng.uniform(-0.15, 0.15, size=len(y_arr))
    ax_right.scatter(
        x_pos + jitter, y_arr,
        s=24, c=color, marker=marker,
        edgecolors='#222222', linewidths=0.65,
        alpha=0.88, zorder=5
    )

ax_right.set_ylim(-0.21, 0.21)
ax_right.set_xlim(0.42, 3.58)
ax_right.set_xticks(right_positions)
ax_right.set_xticklabels(
    GROUP_LABELS, fontsize=10.8,
    rotation=52, ha='right', rotation_mode='anchor'
)
ax_right.set_yticks(np.arange(-0.20, 0.21, 0.05))
ax_right.set_yticklabels([])
ax_right.tick_params(axis='x', length=3)
ax_right.spines['top'].set_visible(True)
ax_right.spines['right'].set_visible(True)
ax_right.spines['left'].set_visible(True)


# ==================== 4. 右上角 PERMANOVA 统计信息框 ====================
ax_stat.text(
    0.50, 0.70, 'PERMANOVA',
    fontsize=13.5, fontweight='normal',
    ha='center', va='center', color='#1a1a1a',
    transform=ax_stat.transAxes
)
ax_stat.text(
    0.50, 0.44, r'$\mathrm{R}^2 = 0.459$',
    fontsize=12.5, ha='center', va='center', color='#1a1a1a',
    transform=ax_stat.transAxes
)
ax_stat.text(
    0.50, 0.20, 'P = 0.001',
    fontsize=12.5, ha='center', va='center', color='#1a1a1a',
    transform=ax_stat.transAxes
)

# 显式调整全局边距，确保面板留白均衡且无重叠
fig.subplots_adjust(left=0.09, right=0.96, top=0.94, bottom=0.12, wspace=0.10, hspace=0.08)

# ==================== 保存高清成品图 ====================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()