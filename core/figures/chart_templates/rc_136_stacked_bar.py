import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Patch
from core.figures.plot_utils import get_palette, get_colormap

# ================ 全局配置 ================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.color'] = '#333333'
plt.rcParams['ytick.color'] = '#333333'

np.random.seed(42)

PALETTE = get_palette('auto')
CMAP = get_colormap()

# ================ 合成原创科研数据 ================
# 题材：锂离子电池循环寿命与热稳定性
n_groups = 20
groups = [f"电芯组{n:02d}" for n in range(1, n_groups + 1)]

# 1. 左侧子面板：8类材料/工艺构成占比 (0-1)
comp_labels = [
    "正极基底", "导电网络", "隔膜涂层", "固态电解质",
    "热敏添加剂", "集流体箔", "极耳焊点", "界面钝化层"
]
comp_colors = [
    PALETTE[0], PALETTE[1], '#A6CEE3', '#7FC97F',
    '#FDBF6F', '#F48C42', '#BEBADA', '#8073AC'
]
# 生成柔和的Dirichlet分布占比
raw_comp = np.random.dirichlet(np.ones(8) * 1.6, size=n_groups)
# 调整部分特定组别突出某些特征，确保视觉层次丰富
raw_comp[0] = np.array([0.58, 0.08, 0.09, 0.07, 0.05, 0.05, 0.04, 0.04])
raw_comp[2] = np.array([0.52, 0.08, 0.08, 0.04, 0.06, 0.10, 0.06, 0.06])
raw_comp[7] = np.array([0.49, 0.08, 0.09, 0.07, 0.08, 0.07, 0.06, 0.06])
raw_comp[10] = np.array([0.10, 0.06, 0.17, 0.12, 0.19, 0.13, 0.06, 0.17])
raw_comp[12] = np.array([0.30, 0.16, 0.08, 0.06, 0.16, 0.11, 0.03, 0.10])
raw_comp[14] = np.array([0.17, 0.11, 0.02, 0.13, 0.14, 0.14, 0.06, 0.23])
raw_comp[16] = np.array([0.15, 0.07, 0.04, 0.23, 0.14, 0.12, 0.08, 0.17])
raw_comp[18] = np.array([0.14, 0.15, 0.03, 0.17, 0.12, 0.14, 0.07, 0.18])
# 归一化保障严格为1.0
raw_comp = raw_comp / raw_comp.sum(axis=1, keepdims=True)

# 2. 中间子面板：3类规模与批次等级构成占比 (0-1)
scale_labels = ["大型批次", "中型批次", "小型批次"]
scale_colors = ['#2E8B57', '#A3D3B1', '#E3F1E7']
raw_scale = np.random.dirichlet(np.ones(3) * 2.5, size=n_groups)
# 保证每组有清晰差异
raw_scale[:, 0] = np.clip(raw_scale[:, 0] * 0.8 + 0.15, 0.10, 0.65)
raw_scale[:, 2] = np.clip(raw_scale[:, 2] * 0.6 + 0.10, 0.05, 0.50)
raw_scale = raw_scale / raw_scale.sum(axis=1, keepdims=True)

# 3. 右侧子面板：年均容量保持率/增速指标 (0-6 %)
annual_rate = np.array([
    0.55, 1.72, 1.25, 2.80, 3.02,
    2.45, 2.88, 3.15, 2.50, 1.85,
    3.48, 3.32, 3.02, 3.22, 3.78,
    5.22, 3.45, 2.88, 2.52, 1.95
])

# ================ 画布与网格布局 ================
fig = plt.figure(figsize=(12.8, 8.2), dpi=200, facecolor='#FFFFFF')
gs = GridSpec(
    1, 3, figure=fig,
    width_ratios=[1.35, 1.30, 0.72],
    wspace=0.14,
    left=0.10, right=0.80, top=0.90, bottom=0.11
)

ax1 = fig.add_subplot(gs[0, 0])
ax2 = fig.add_subplot(gs[0, 1], sharey=ax1)
ax3 = fig.add_subplot(gs[0, 2], sharey=ax1)

y = np.arange(n_groups)
bar_height = 0.68

# ================ 子面板 1：产业/材料构成堆积水平柱状图 ================
left_cum = np.zeros(n_groups)
for idx, (col_label, col_color) in enumerate(zip(comp_labels, comp_colors)):
    vals = raw_comp[:, idx]
    ax1.barh(
        y, vals, left=left_cum, height=bar_height,
        color=col_color, edgecolor='none', label=col_label,
        zorder=3
    )
    left_cum += vals

ax1.set_xlim(0.0, 1.0)
ax1.set_xticks([0.0, 0.5, 1.0])
ax1.set_xticklabels(['0.0', '0.5', '1.0'], fontsize=10.5)
ax1.set_xlabel('占比', fontsize=12, labelpad=8, color='#222222')
ax1.set_yticks(y)
ax1.set_yticklabels(groups, fontsize=10.5, color='#222222')
ax1.invert_yaxis()  # 自上而下 01 -> 20

# 去除上右框线并加淡网格
ax1.spines['top'].set_visible(False)
ax1.spines['right'].set_visible(False)
ax1.xaxis.grid(True, linestyle='-', alpha=0.18, color='#666666', zorder=0)
ax1.tick_params(axis='both', length=3.5, width=0.8)

# ================ 子面板 2：批次规模等级堆积水平柱状图 ================
left_cum2 = np.zeros(n_groups)
for idx, (sc_label, sc_color) in enumerate(zip(scale_labels, scale_colors)):
    vals = raw_scale[:, idx]
    ax2.barh(
        y, vals, left=left_cum2, height=bar_height,
        color=sc_color, edgecolor='none', label=sc_label,
        zorder=3
    )
    left_cum2 += vals

ax2.set_xlim(0.0, 1.0)
ax2.set_xticks([0.0, 0.5, 1.0])
ax2.set_xticklabels(['0.0', '0.5', '1.0'], fontsize=10.5)
ax2.set_xlabel('占比', fontsize=12, labelpad=8, color='#222222')

# 去除上右框线并加淡网格
ax2.spines['top'].set_visible(False)
ax2.spines['right'].set_visible(False)
ax2.spines['left'].set_visible(False)
ax2.tick_params(axis='y', left=False, labelleft=False)
ax2.tick_params(axis='x', length=3.5, width=0.8)
ax2.xaxis.grid(True, linestyle='-', alpha=0.18, color='#666666', zorder=0)

# ================ 子面板 3：散点图（年均变化率 %） ================
ax3.scatter(
    annual_rate, y,
    s=35, color='#111111', edgecolor='#111111',
    linewidth=0.5, zorder=4, clip_on=False
)

ax3.set_xlim(0.0, 5.8)
ax3.set_xticks([0, 5])
ax3.set_xticklabels(['0', '5'], fontsize=10.5)
ax3.set_xlabel('年均增速率 (%)', fontsize=12, labelpad=8, color='#222222')

# 去除上右及左边框线，只留底轴
ax3.spines['top'].set_visible(False)
ax3.spines['right'].set_visible(False)
ax3.spines['left'].set_visible(False)
ax3.tick_params(axis='y', left=False, labelleft=False)
ax3.tick_params(axis='x', length=3.5, width=0.8)
ax3.xaxis.grid(True, linestyle='-', alpha=0.18, color='#666666', zorder=0)

# 保证 y 轴上下留有适度余量，防止点或条块贴边
ax1.set_ylim(n_groups - 0.45, -0.55)

# ================ 多子图角标 (a) (b) (c) ================
ax1.text(-0.16, 1.035, '(a)', transform=ax1.transAxes,
         fontsize=13, fontweight='bold', color='#111111', va='bottom', ha='left')
ax2.text(-0.10, 1.035, '(b)', transform=ax2.transAxes,
         fontsize=13, fontweight='bold', color='#111111', va='bottom', ha='left')
ax3.text(-0.14, 1.035, '(c)', transform=ax3.transAxes,
         fontsize=13, fontweight='bold', color='#111111', va='bottom', ha='left')

# ================ 图例区域（画布右侧安全留白区） ================
# 图例 1：材料/构成类型
handles_comp = [
    Patch(facecolor=c, edgecolor='none', label=l)
    for l, c in zip(comp_labels, comp_colors)
]
leg1 = fig.legend(
    handles=handles_comp,
    title='材料构成',
    title_fontsize=11.5,
    fontsize=10.0,
    loc='upper left',
    bbox_to_anchor=(0.808, 0.90),
    frameon=False,
    handlelength=1.1,
    handleheight=1.1,
    handletextpad=0.6,
    labelspacing=0.55,
    borderaxespad=0.0
)
leg1._legend_box.align = "left"
# 调整标题与条目间距
leg1.get_title().set_color('#222222')
leg1.get_title().set_fontweight('medium')

# 图例 2：批次规模等级
handles_scale = [
    Patch(facecolor=c, edgecolor='none', label=l)
    for l, c in zip(scale_labels, scale_colors)
]
leg2 = fig.legend(
    handles=handles_scale,
    title='规模等级',
    title_fontsize=11.5,
    fontsize=10.0,
    loc='upper left',
    bbox_to_anchor=(0.808, 0.42),
    frameon=False,
    handlelength=1.1,
    handleheight=1.1,
    handletextpad=0.6,
    labelspacing=0.65,
    borderaxespad=0.0
)
leg2._legend_box.align = "left"
leg2.get_title().set_color('#222222')
leg2.get_title().set_fontweight('medium')

# 调整图例标题上间距
leg1._legend_box.sep = 10
leg2._legend_box.sep = 10

# ================ 输出保存 ================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)