import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.lines import Line2D

from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------------
# Global style
# ----------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'SimHei',
    'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')
np.random.seed(20240517)

# ----------------------------------------------------------------------------
# Synthetic data — 供应链韧性恢复与应急库存权衡
# Each record: (lane_id, group, duration_weeks, markers, censored, extended)
# markers: list of (week, event_symbol)
#   'S' = 库存补货达标 (Stock target met)
#   'R' = 韧性恢复确认 (Resilience recovery)
#   'D' = 需求突变冲击 (Demand shock)
# ----------------------------------------------------------------------------
groups = ['稳健型', '敏捷型', '高风险型']

records = [
    # 稳健型
    ('S-01', '稳健型', 6.2,  [(1.8, 'S'), (4.1, 'D')], False, False),
    ('S-02', '稳健型', 7.4,  [(1.8, 'S'), (4.6, 'R')], False, False),
    ('S-03', '稳健型', 8.1,  [(1.8, 'S'), (4.9, 'R'), (6.5, 'D')], False, False),
    ('S-04', '稳健型', 9.3,  [(1.8, 'S'), (5.2, 'R')], True, False),
    ('S-05', '稳健型', 10.7, [(1.8, 'S'), (4.8, 'R'), (8.0, 'D')], False, False),
    ('S-06', '稳健型', 12.4, [(1.8, 'S'), (5.5, 'R'), (9.2, 'R')], True, False),
    ('S-07', '稳健型', 14.9, [(1.8, 'S'), (5.0, 'R'), (9.5, 'R')], False, True),

    # 敏捷型
    ('A-01', '敏捷型', 5.5,  [(1.8, 'S'), (3.9, 'D')], False, False),
    ('A-02', '敏捷型', 6.8,  [(1.8, 'S'), (4.2, 'R'), (5.8, 'D')], False, False),
    ('A-03', '敏捷型', 7.9,  [(1.8, 'S'), (4.5, 'R')], True, False),
    ('A-04', '敏捷型', 9.1,  [(1.8, 'S'), (4.0, 'R'), (7.2, 'R')], False, False),
    ('A-05', '敏捷型', 11.3, [(1.8, 'S'), (4.8, 'R'), (8.6, 'D')], True, False),
    ('A-06', '敏捷型', 13.8, [(1.8, 'S'), (5.1, 'R'), (9.9, 'R')], False, True),
    ('A-07', '敏捷型', 16.2, [(1.8, 'S'), (5.3, 'R'), (11.4, 'R')], False, False),

    # 高风险型
    ('H-01', '高风险型', 4.4,  [(1.8, 'S'), (3.3, 'D')], False, False),
    ('H-02', '高风险型', 5.1,  [(1.8, 'S'), (3.7, 'D')], False, False),
    ('H-03', '高风险型', 6.0,  [(1.8, 'S'), (4.1, 'R'), (5.2, 'D')], False, False),
    ('H-04', '高风险型', 7.2,  [(1.8, 'S'), (4.4, 'D')], True, False),
    ('H-05', '高风险型', 8.6,  [(1.8, 'S'), (4.7, 'R'), (6.9, 'D')], False, False),
    ('H-06', '高风险型', 10.1, [(1.8, 'S'), (5.0, 'R'), (8.3, 'D')], True, False),
    ('H-07', '高风险型', 12.7, [(1.8, 'S'), (5.4, 'R'), (9.6, 'D')], False, True),
    ('H-08', '高风险型', 15.4, [(1.8, 'S'), (5.6, 'R'), (11.2, 'R')], False, False),
]

group_color = {'稳健型': PALETTE[0], '敏捷型': PALETTE[1], '高风险型': PALETTE[2]}
marker_style = {
    'S': dict(marker='o', color=PALETTE[3], s=32, zorder=5),
    'R': dict(marker='^', color=PALETTE[4], s=38, zorder=5),
    'D': dict(marker='s', color=PALETTE[5], s=30, zorder=5),
}

# ----------------------------------------------------------------------------
# Figure
# ----------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 4.6))
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

y_positions = {}
y = 0
group_centers = []
group_spans = []
for g in groups:
    members = [r for r in records if r[1] == g]
    start = y
    for rec in members:
        y_positions[rec[0]] = y
        y += 1
    group_centers.append((start + y - 1) / 2.0)
    group_spans.append((start, y - 1))
    y += 1.2
n_total = y - 1.2

# Thin dashed grid behind data
ax.grid(True, axis='both', linestyle='--', linewidth=0.55,
        color='#94A3B8', alpha=0.28, zorder=0)
ax.set_axisbelow(True)

# Swimmer bars + markers
for rec in records:
    rid, grp, dur, markers, censored, extended = rec
    yy = y_positions[rid]
    col = group_color[grp]

    ax.barh(yy, dur, height=0.62, left=0.0,
            color=col, edgecolor='#334155', linewidth=0.55,
            alpha=0.82, zorder=2)

    # Response / shock markers
    for wk, sym in markers:
        st = marker_style[sym]
        ax.scatter(wk, yy, marker=st['marker'], s=st['s'],
                   color=st['color'], edgecolor='white',
                   linewidth=0.6, zorder=st['zorder'])

    # Censoring tick
    if censored:
        ax.plot([dur, dur], [yy - 0.32, yy + 0.32],
                color='#1F2937', linewidth=1.0, zorder=6)

    # Extended follow-up arrow
    if extended:
        ax.annotate('', xy=(dur + 2.2, yy), xytext=(dur, yy),
                    arrowprops=dict(arrowstyle='-|>', color='#333333',
                                    lw=0.9, shrinkA=0, shrinkB=0), zorder=4)

# Group separators
for g, (s, e) in zip(groups, group_spans):
    if s > 0:
        ax.axhline(s - 0.85, color='#334155', linewidth=0.6,
                   linestyle=':', alpha=0.65, zorder=1)

# Y-axis labels (record IDs)
ax.set_yticks([y_positions[r[0]] for r in records])
ax.set_yticklabels([r[0] for r in records], fontsize=7.5, color='#334155')

# Group labels on right margin
xmax = max(r[2] for r in records)
for g, c in zip(groups, group_centers):
    ax.text(xmax + 3.4, c, g, fontsize=9, fontweight='bold',
            color=group_color[g], va='center', ha='left')

# Axes formatting
ax.set_xlabel('恢复周期（周）', fontsize=9.5, color='#1E293B')
ax.set_xlim(0, xmax + 3.0)
ax.set_ylim(-0.9, n_total + 0.9)
ax.tick_params(axis='x', labelsize=8.2, colors='#334155', length=3)
ax.tick_params(axis='y', length=2.5, colors='#334155')

ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#334155')
ax.spines['bottom'].set_color('#334155')
ax.spines['left'].set_linewidth(0.8)
ax.spines['bottom'].set_linewidth(0.8)

# Frameless legend
legend_handles = [
    Line2D([0], [0], marker='o', color='none', markerfacecolor=PALETTE[3],
           markeredgecolor='white', markersize=6, label='库存补货达标'),
    Line2D([0], [0], marker='^', color='none', markerfacecolor=PALETTE[4],
           markeredgecolor='white', markersize=6.5, label='韧性恢复确认'),
    Line2D([0], [0], marker='s', color='none', markerfacecolor=PALETTE[5],
           markeredgecolor='white', markersize=6, label='需求突变冲击'),
    Line2D([0], [0], color='#1F2937', lw=1.0, label='右删失'),
    Line2D([0], [0], color='#333333', lw=0.9, label='随访延长'),
]
for g in groups:
    legend_handles.insert(
        0,
        Line2D([0], [0], marker='s', color='none',
               markerfacecolor=group_color[g], markeredgecolor='#334155',
               markersize=7, label=g)
    )

ax.legend(handles=legend_handles, loc='upper right', frameon=False,
          fontsize=7.8, ncol=2, handletextpad=0.5, columnspacing=1.0,
          borderaxespad=0.4).set_zorder(10)

plt.subplots_adjust(left=0.08, right=0.86, top=0.95, bottom=0.13)
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')