import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------------------
# Global style
# ---------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'DejaVu Sans', 'Microsoft YaHei', 'SimHei',
    'WenQuanYi Micro Hei', 'Noto Sans CJK SC', 'Arial Unicode MS'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')

rng = np.random.default_rng(20240617)

# ---------------------------------------------------------------------------
# Synthetic data: heterogeneous-fleet delivery cost vs. time-window
# sensitivity.  x = cost per order (normalized), y = service-level index.
# Bubble area = dispatch fleet size (vehicles).
# ---------------------------------------------------------------------------
families = {
    '纯电轻卡调度 (Electric LCV)': dict(
        color=PALETTE[0],
        marker='o',
        x=np.array([0.34, 0.52, 0.71, 0.95, 1.18]),
        y=np.array([71.4, 74.8, 77.9, 80.2, 81.6]),
        s=np.array([95, 150, 210, 265, 320]),
    ),
    '混动厢式车调度 (Hybrid Van)': dict(
        color=PALETTE[1],
        marker='s',
        x=np.array([0.58, 0.82, 1.06, 1.34, 1.62]),
        y=np.array([76.2, 79.1, 81.4, 83.0, 84.1]),
        s=np.array([110, 175, 235, 300, 355]),
    ),
    '柴油重卡+电动微车 (Diesel+Micro)': dict(
        color=PALETTE[2],
        marker='^',
        x=np.array([0.90, 1.22, 1.55, 1.90, 2.30]),
        y=np.array([78.6, 81.8, 84.3, 86.1, 87.3]),
        s=np.array([130, 205, 285, 360, 430]),
    ),
    '需求响应联合调度 (Demand-Response)': dict(
        color=PALETTE[3],
        marker='D',
        x=np.array([1.44, 1.78, 2.12, 2.52, 2.95]),
        y=np.array([84.9, 87.0, 88.8, 90.1, 91.0]),
        s=np.array([160, 240, 330, 415, 500]),
    ),
}

# Pareto-optimal envelope (staircase, lower cost–higher service trade-off)
pareto_x = np.array([0.30, 0.52, 0.52, 0.95, 0.95, 1.55, 1.55, 2.30, 2.30, 3.05])
pareto_y = np.array([70.6, 70.6, 74.8, 74.8, 80.2, 80.2, 84.3, 84.3, 87.3, 87.3])

# ---------------------------------------------------------------------------
# Figure
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.9, 4.3), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

# Dominance / target region
ax.add_patch(Rectangle(
    (0.10, 86.0), 3.30, 6.2,
    facecolor=PALETTE[4], edgecolor='none', alpha=0.10, zorder=0
))
ax.text(0.16, 90.6, '高时效—低成本理想区', fontsize=7.6,
        color=PALETTE[4], alpha=0.95, ha='left', va='top', zorder=3)

# Pareto frontier
ax.plot(pareto_x, pareto_y, color='#334155', linestyle=(0, (5.0, 3.0)),
        linewidth=1.25, zorder=2, solid_capstyle='round')
ax.text(2.72, 78.9, 'Pareto 前沿', fontsize=7.8, color='#334155',
        rotation=0, ha='left', va='center', zorder=3)

# Scatter bubbles
for label, spec in families.items():
    ax.scatter(
        spec['x'], spec['y'],
        s=spec['s'],
        c=spec['color'],
        marker=spec['marker'],
        alpha=0.82,
        edgecolors='#FFFFFF',
        linewidths=1.1,
        zorder=4,
        label=label,
    )

# Small jitter-sampled error bars on the leading family only (illustrative)
lead = families['需求响应联合调度 (Demand-Response)']
ax.errorbar(
    lead['x'], lead['y'],
    yerr=rng.uniform(0.35, 0.55, size=lead['y'].size),
    xerr=rng.uniform(0.04, 0.07, size=lead['x'].size),
    fmt='none', ecolor=PALETTE[3], elinewidth=0.85,
    capsize=2.0, capthick=0.85, alpha=0.65, zorder=3
)

# ---------------------------------------------------------------------------
# Axes cosmetics
# ---------------------------------------------------------------------------
ax.set_xlim(0.05, 3.45)
ax.set_ylim(68.5, 92.5)

ax.set_xlabel('单位订单配送成本 (归一化, ×)', fontsize=9.4, labelpad=6, color='#1F2937')
ax.set_ylabel('配送时效服务水平指数 (%)', fontsize=9.4, labelpad=6, color='#1F2937')

ax.grid(True, linestyle='--', linewidth=0.6, color='#94A3B8', alpha=0.28)
ax.set_axisbelow(True)

for spine in ('top', 'right'):
    ax.spines[spine].set_visible(False)
ax.spines['left'].set_linewidth(0.8)
ax.spines['bottom'].set_linewidth(0.8)

ax.tick_params(axis='both', labelsize=8.6, colors='#334155',
               width=0.8, length=3.2, direction='out')

# ---------------------------------------------------------------------------
# Legend (frameless)
# ---------------------------------------------------------------------------
handles = [
    Line2D([0], [0], marker=spec['marker'], color='none',
           markerfacecolor=spec['color'], markeredgecolor='#FFFFFF',
           markersize=8.2, markeredgewidth=0.9, label=label)
    for label, spec in families.items()
]
handles.append(Line2D([0], [0], color='#334155', linestyle=(0, (5.0, 3.0)),
                      linewidth=1.25, label='Pareto 前沿'))
handles.append(Patch(facecolor=PALETTE[4], alpha=0.16, edgecolor='none',
                     label='理想时效—成本区'))

leg = ax.legend(
    handles=handles,
    loc='lower right',
    frameon=False,
    fontsize=7.6,
    handletextpad=0.7,
    labelspacing=0.55,
    borderaxespad=0.4,
)
for txt in leg.get_texts():
    txt.set_color('#1F2937')

# Bubble-size annotation (fleet size), framed-free
for size_val, x_pos, y_pos in zip((160, 340, 500), (2.98, 3.06, 3.14), (70.3, 70.3, 70.3)):
    ax.scatter([x_pos], [y_pos], s=size_val * 0.55,
               facecolor='none', edgecolor='#64748B', linewidth=0.75, zorder=3)
ax.text(3.16, 71.9, '气泡面积 ∝ 投运车辆数', fontsize=7.4, color='#475569',
        ha='right', va='bottom')

fig.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')