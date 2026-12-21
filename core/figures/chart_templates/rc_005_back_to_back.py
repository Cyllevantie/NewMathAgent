import numpy as np
import matplotlib.pyplot as plt
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------------------
# Global style: pure white canvas, crisp spines, CJK-capable sans-serif
# ---------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC', 'WenQuanYi Micro Hei',
    'PingFang SC', 'Heiti SC', 'Arial Unicode MS', 'DejaVu Sans',
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['figure.facecolor'] = '#FFFFFF'

PALETTE = get_palette('auto')
np.random.seed(20240517)

# ---------------------------------------------------------------------------
# Synthetic dataset — 智能制造车间多目标调度性能
# Each resource group is decomposed into two stacked contributions:
#   "加工能耗当量" (energy)   -> PALETTE[0]
#   "在制品缓冲占用" (WIP)    -> PALETTE[1]
# Left / right wings represent two competing objectives:
#   left  = 设备利用率导向负载 (%)
#   right = 交付准时率导向负载 (%)
# ---------------------------------------------------------------------------
resource_groups = [
    '智能立库',
    '柔性装配线',
    'AGV 运输群',
    '数控加工中心',
    '视觉检测站',
    '焊接机器人',
    '压铸成型单元',
    '抛磨工作站',
    '包装码垛线',
]

energy_left  = np.array([11.4,  7.8,  3.2,  12.6,  5.1,  9.3, 14.2,  6.4,  4.0])
wip_left     = np.array([ 2.1,  4.6,  8.9,   1.8,  6.7,  3.5,  2.4,  5.2,  7.6])
energy_right = np.array([ 0.0,  6.2, 10.8,   4.9,  9.5,  7.1,  3.3,  8.0, 11.2])
wip_right    = np.array([13.5,  3.9,  2.0,   8.3,  1.4,  6.4,  7.9,  2.7,  1.9])

y_pos = np.arange(len(resource_groups) - 1, -1, -1)  # bottom -> top
bar_h = 0.62
edge_c = '#334155'

# ---------------------------------------------------------------------------
# Figure with a central text corridor (two mirrored panels)
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(7.4, 4.6), dpi=150, facecolor='#FFFFFF')
ax_l = fig.add_axes([0.085, 0.135, 0.345, 0.79])
ax_r = fig.add_axes([0.615, 0.135, 0.345, 0.79])

for ax in (ax_l, ax_r):
    ax.set_facecolor('#FFFFFF')
    ax.set_axisbelow(True)
    ax.grid(True, axis='x', linestyle='--', linewidth=0.55,
            color=PALETTE[4], alpha=0.28, zorder=0)
    ax.set_ylim(-0.75, len(resource_groups) - 0.25)
    ax.tick_params(axis='both', labelsize=8.6, colors='#334155',
                   length=3.2, width=0.8)
    for sp in ('top', 'right'):
        ax.spines[sp].set_visible(False)
    ax.spines['left'].set_color(edge_c);  ax.spines['left'].set_linewidth(0.8)
    ax.spines['bottom'].set_color(edge_c); ax.spines['bottom'].set_linewidth(0.8)

# ---- Left wing: 设备利用率导向负载 (%)
for i, y in enumerate(y_pos):
    ax_l.barh(y, energy_left[i], height=bar_h, left=0, color=PALETTE[0],
              edgecolor=edge_c, linewidth=0.6, zorder=3)
    ax_l.barh(y, wip_left[i], height=bar_h, left=energy_left[i],
              color=PALETTE[1], edgecolor=edge_c, linewidth=0.6, zorder=3)

# ---- Right wing: 交付准时率导向负载 (%)
for i, y in enumerate(y_pos):
    ax_r.barh(y, energy_right[i], height=bar_h, left=0, color=PALETTE[0],
              edgecolor=edge_c, linewidth=0.6, zorder=3)
    ax_r.barh(y, wip_right[i], height=bar_h, left=energy_right[i],
              color=PALETTE[1], edgecolor=edge_c, linewidth=0.6, zorder=3)

xmax = 0.5 * (max((energy_left + wip_left).max(),
                  (energy_right + wip_right).max()) * 1.22)
ax_l.set_xlim(xmax, 0)     # inverted axis -> mirrors to the left
ax_r.set_xlim(0, xmax)

xticks = np.arange(0, xmax, 4)
ax_l.set_xticks(xticks); ax_r.set_xticks(xticks)
ax_l.set_xticklabels([f'{t:.0f}' for t in xticks])
ax_r.set_xticklabels([f'{t:.0f}' for t in xticks])

# Category labels only on the left wing (centred text between the panels)
ax_l.set_yticks(y_pos)
ax_l.set_yticklabels(resource_groups, fontsize=8.8, color='#1E293B')
ax_r.set_yticks(y_pos)
ax_r.set_yticklabels([])

# Total-load annotations, hugging the outer bar tips
for i, y in enumerate(y_pos):
    tot_l = energy_left[i] + wip_left[i]
    ax_l.text(tot_l + 0.55, y, f'{tot_l:.1f}', va='center', ha='right',
              fontsize=7.2, color='#475569')
    tot_r = energy_right[i] + wip_right[i]
    if tot_r > 0:
        ax_r.text(tot_r + 0.55, y, f'{tot_r:.1f}', va='center', ha='left',
                  fontsize=7.2, color='#475569')

# ---- Objective captions (axis-level, not a figure title) ----
ax_l.set_xlabel('设备利用率导向负载 (%)', fontsize=9.4, color='#1E293B',
                labelpad=5)
ax_r.set_xlabel('交付准时率导向负载 (%)', fontsize=9.4, color='#1E293B',
                labelpad=5)

# ---- Frameless legend --
from matplotlib.patches import Patch
handles = [Patch(facecolor=PALETTE[0], edgecolor=edge_c, linewidth=0.6),
           Patch(facecolor=PALETTE[1], edgecolor=edge_c, linewidth=0.6)]
ax_l.legend(handles, ['加工能耗当量', '在制品缓冲占用'],
            loc='lower left', bbox_to_anchor=(0.0, 1.015), ncol=2,
            frameon=False, fontsize=8.6, handlelength=1.4,
            handleheight=0.9, columnspacing=1.1, borderaxespad=0.0)

# Panel identifiers in the central corridor
fig.text(0.5, 0.135 + 0.79 + 0.012, '', ha='center')  # spacer, no text
fig.text(0.052, 0.955, '(a)', fontsize=9.2, fontweight='bold', color='#1E293B')
fig.text(0.652, 0.955, '(b)', fontsize=9.2, fontweight='bold', color='#1E293B')

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')