import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
import numpy as np

from core.figures.plot_utils import get_palette

# ------------------------------------------------------------------
# Global aesthetic configuration
# ------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Noto Sans CJK SC', 'WenQuanYi Micro Hei',
    'PingFang SC', 'Microsoft YaHei', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

np.random.seed(20240517)

PALETTE = get_palette('auto')

# ------------------------------------------------------------------
# Synthetic data: 公共卫生传播干预政策效应分析
# 18 个地市/干预场景
# ------------------------------------------------------------------
regions = [
    '城东片区', '滨江新城', '高新南区', '老城中心', '临港片区',
    '西山组团', '北站枢纽', '南湖片区', '东湖新城', '机场走廊',
    '大学城', '生态走廊', '工业北区', '滨海南岸', '中央商务区',
    '古镇文旅', '运河带', '远郊乡镇'
]

# 左轴：干预覆盖人数（万人）
coverage_pop = np.array([
    182, 156, 148, 243, 134,
    97, 121, 165, 139, 88,
    174, 112, 129, 141, 208,
    76, 103, 64
], dtype=float)

# 右轴：政策效应指数（综合传播抑制率 / 干预弹性指标）
policy_effect = np.array([
    72.4, 65.8, 63.1, 88.6, 58.2,
    41.7, 52.3, 69.5, 60.4, 37.9,
    74.2, 48.6, 55.1, 61.7, 81.3,
    33.4, 45.8, 28.9
])

x = np.arange(len(regions))

# ------------------------------------------------------------------
# Figure construction
# ------------------------------------------------------------------
fig, ax1 = plt.subplots(figsize=(7.4, 4.4), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax1.set_facecolor('#FFFFFF')

# Bars on left axis
bar_width = 0.62
bars = ax1.bar(
    x, coverage_pop, width=bar_width,
    color=PALETTE[0], edgecolor='#334155', linewidth=0.8,
    zorder=2, alpha=0.92, label='干预覆盖人数（万人）'
)

# Subtle dashed grid behind data
ax1.grid(axis='y', linestyle='--', linewidth=0.6, alpha=0.28, zorder=0)
ax1.set_axisbelow(True)

# Left Y-axis
ax1.set_ylabel('干预覆盖人数（万人）', fontsize=9.5, labelpad=6, color='#1e293b')
ax1.set_ylim(0, 280)
ax1.set_yticks(np.arange(0, 281, 40))
ax1.tick_params(axis='y', direction='out', length=3.2, width=0.7, labelsize=8.8, colors='#1e293b')

# X-axis
ax1.set_xticks(x)
ax1.set_xticklabels(regions, rotation=42, ha='right', va='top', fontsize=8.6, color='#1e293b')
ax1.set_xlim(-0.62, len(regions) - 0.38)
ax1.tick_params(axis='x', direction='out', length=2.4, width=0.7, pad=2, colors='#1e293b')

# Spines
for spine in ('left', 'bottom'):
    ax1.spines[spine].set_color('#334155')
    ax1.spines[spine].set_linewidth(0.8)
ax1.spines['top'].set_visible(False)
ax1.spines['right'].set_visible(False)

# Secondary Y-axis
ax2 = ax1.twinx()
ax2.set_facecolor('none')

line = ax2.plot(
    x, policy_effect,
    color=PALETTE[1],
    linestyle='-',
    linewidth=1.4,
    marker='D',
    markersize=5.4,
    markerfacecolor=PALETTE[2],
    markeredgecolor=PALETTE[1],
    markeredgewidth=0.9,
    zorder=4,
    label='政策效应指数'
)

ax2.set_ylabel('政策效应指数', fontsize=9.5, labelpad=8, color='#1e293b')
ax2.set_ylim(20, 100)
ax2.set_yticks(np.arange(20, 101, 15))
ax2.tick_params(axis='y', direction='out', length=3.2, width=0.7, labelsize=8.8, colors='#1e293b')

for spine in ('right',):
    ax2.spines[spine].set_color('#334155')
    ax2.spines[spine].set_linewidth(0.8)
ax2.spines['top'].set_visible(False)
ax2.spines['left'].set_visible(False)

# Subtle value labels on top bars
for bar, val in zip(bars, coverage_pop):
    ax1.text(
        bar.get_x() + bar.get_width() / 2.0,
        bar.get_height() + 4.0,
        f'{int(val)}',
        ha='center', va='bottom',
        fontsize=7.4,
        color='#334155',
        zorder=5
    )

# Frameless legend above the axes
legend_handles = [
    mpatches.Patch(facecolor=PALETTE[0], edgecolor='#334155', linewidth=0.8,
                   label='干预覆盖人数（万人）'),
    Line2D(
        [0], [0],
        color=PALETTE[1], linestyle='-', linewidth=1.4,
        marker='D', markersize=5.2,
        markerfacecolor=PALETTE[2], markeredgecolor=PALETTE[1],
        markeredgewidth=0.9,
        label='政策效应指数'
    )
]

ax1.legend(
    handles=legend_handles,
    loc='lower center',
    bbox_to_anchor=(0.5, 1.02),
    ncol=2,
    frameon=False,
    fontsize=8.8,
    handlelength=1.8,
    columnspacing=1.4,
    handletextpad=0.6
)

plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')