import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.lines import Line2D
from core.figures.plot_utils import get_palette

# ---------- Global style ----------
plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'PingFang SC', 'Heiti SC',
    'Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9.0
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.major.width'] = 0.8
plt.rcParams['ytick.major.width'] = 0.8
plt.rcParams['xtick.major.size'] = 3.0
plt.rcParams['ytick.major.size'] = 3.0

PALETTE = get_palette('auto')
np.random.seed(20240617)

# ---------- Synthetic data: urban heat island & vegetation greening campaigns ----------
# (label, group, y, start_month, duration_months, p90_end, target_end, readiness)
tasks = [
    ('遥感影像预处理',   'G1', 9, 0.2, 2.6, 3.35, 3.5, 96),
    ('地表温度反演',     'G1', 8, 2.4, 3.1, 6.05, 6.2, 91),
    ('植被指数计算',     'G1', 7, 4.9, 3.4, 8.70, 9.0, 88),

    ('热岛强度时序建模', 'G2', 6, 2.1, 3.6, 6.30, 6.5, 74),
    ('植被覆盖响应分析', 'G2', 5, 5.5, 3.8, 9.80, 10.2, 81),
    ('空间聚类分区',     'G2', 4, 8.4, 2.7, 11.55, 11.8, 69),
    ('耦合关系归因',     'G2', 3, 10.8, 3.3, 14.40, 15.0, 76),

    ('情景模拟与预测',   'G3', 2, 0.4, 4.2, 5.05, 5.2, 95),
    ('降温效应评估',     'G3', 1, 5.0, 3.0, 8.35, 8.6, 84),
    ('成果集成与制图',   'G3', 0, 9.3, 3.4, 13.05, 13.6, 72),
]

group_meta = {
    'G1': {'face': PALETTE[0], 'edge': PALETTE[0], 'name': '数据基础层'},
    'G2': {'face': PALETTE[1], 'edge': PALETTE[1], 'name': '机制分析层'},
    'G3': {'face': PALETTE[2], 'edge': PALETTE[2], 'name': '模拟应用层'},
}

fig = plt.figure(figsize=(7.4, 4.4), dpi=150, facecolor='white')
ax = fig.add_axes([0.155, 0.175, 0.80, 0.775])

# Shaded deadline zone
ax.axvspan(16.0, 18.4, color='#f1f5f9', alpha=0.9, zorder=0)
ax.axvline(16.0, color=PALETTE[5], linestyle='--', linewidth=1.0, zorder=2)
ax.text(16.15, 9.55, '计划节点 16.0 月', ha='left', va='top',
        fontsize=8.3, color=PALETTE[5])

bar_height = 0.54

for label, group, y, start, dur, p90, target, readiness in tasks:
    style = group_meta[group]
    end = start + dur

    # P10-P90 uncertainty whisker
    ax.plot([end, p90], [y, y], color='#1e293b', linewidth=1.05, zorder=3)
    ax.plot([end, end], [y - 0.14, y + 0.14], color='#1e293b', linewidth=1.05, zorder=3)
    ax.plot([p90, p90], [y - 0.14, y + 0.14], color='#1e293b', linewidth=1.05, zorder=3)

    # Bar
    rect = patches.FancyBboxPatch(
        (start, y - bar_height / 2), dur, bar_height,
        boxstyle='round,pad=0,rounding_size=0.06',
        facecolor=style['face'], edgecolor=style['edge'],
        linewidth=0.8, alpha=0.82, zorder=2
    )
    ax.add_patch(rect)

    # Target marker
    if target is not None:
        ax.plot([target, target], [y - 0.30, y + 0.30],
                color='#475569', linestyle=(0, (2.0, 1.6)),
                linewidth=0.9, zorder=3)

ax.set_yticks([t[2] for t in tasks])
ax.set_yticklabels([t[0] for t in tasks], fontsize=8.6, color='#1f2937')
ax.set_ylim(-0.75, 9.85)
ax.set_xlim(0.0, 18.4)
ax.set_xlabel('项目推进时间（月）', fontsize=9.2, color='#1f2937', labelpad=5)

ax.set_axisbelow(True)
ax.grid(True, axis='x', linestyle='--', linewidth=0.6,
        color='#94a3b8', alpha=0.28, zorder=1)
ax.grid(True, axis='y', linestyle=':', linewidth=0.5,
        color='#94a3b8', alpha=0.20, zorder=1)

ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#334155')
ax.spines['bottom'].set_color('#334155')
ax.tick_params(axis='both', labelsize=8.4, colors='#334155')

# ---------- Frameless legend ----------
legend_handles = [
    patches.Patch(facecolor=group_meta['G1']['face'], edgecolor=group_meta['G1']['edge'],
                  alpha=0.82, linewidth=0.8, label='数据基础层'),
    patches.Patch(facecolor=group_meta['G2']['face'], edgecolor=group_meta['G2']['edge'],
                  alpha=0.82, linewidth=0.8, label='机制分析层'),
    patches.Patch(facecolor=group_meta['G3']['face'], edgecolor=group_meta['G3']['edge'],
                  alpha=0.82, linewidth=0.8, label='模拟应用层'),
    Line2D([0], [0], color='#1e293b', linewidth=1.05, label='P90 上限'),
    Line2D([0], [0], color='#475569', linewidth=0.9,
           linestyle=(0, (2.0, 1.6)), label='目标完成期'),
]
leg = ax.legend(handles=legend_handles, loc='upper right',
                bbox_to_anchor=(1.005, 1.005), frameon=False,
                fontsize=7.9, handlelength=1.5, labelspacing=0.45,
                borderaxespad=0.4, ncol=1)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')