import numpy as np
import matplotlib.pyplot as plt
from scipy.interpolate import PchipInterpolator

from core.figures.plot_utils import get_palette

plt.rcParams['font.sans-serif'] = [
    'Microsoft YaHei', 'SimHei', 'Noto Sans CJK SC', 'Noto Sans CJK JP',
    'WenQuanYi Micro Hei', 'PingFang SC', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')
rng = np.random.default_rng(2024)

# ----------------------------------------------------------------------
# Synthetic dataset: Lithium-ion battery cycling life vs. thermal stability
# 6 candidate electrolytes, each evaluated on 6 normalized descriptors
# ----------------------------------------------------------------------
axes_labels = [
    '比容量\n(mAh g$^{-1}$)',
    '循环保持率\n(%)',
    '热失控起始\n温度 (°C)',
    '产气速率\n(mL min$^{-1}$)',
    'SEI 阻抗\n($\\Omega$)',
    '成本指数\n(-)'
]
n_axes = len(axes_labels)
x_nodes = np.arange(n_axes)

# Group A: 磷酸铁锂/常规电解液 (LFP-conventional) — 4 formulations
group_lfp = np.array([
    [0.72, 0.78, 0.55, 0.42, 0.28, 0.30],
    [0.68, 0.81, 0.60, 0.48, 0.31, 0.34],
    [0.75, 0.74, 0.52, 0.38, 0.26, 0.28],
    [0.70, 0.76, 0.58, 0.44, 0.29, 0.32],
])
# Group B: 高镍三元/阻燃添加电解液 (NCM-flame-retardant) — 4 formulations
group_ncm = np.array([
    [0.88, 0.62, 0.82, 0.70, 0.58, 0.66],
    [0.91, 0.58, 0.86, 0.74, 0.62, 0.71],
    [0.85, 0.66, 0.79, 0.67, 0.55, 0.63],
    [0.89, 0.60, 0.84, 0.72, 0.60, 0.68],
])
# Group C: 固态复合电解质 (Solid-composite) — 4 formulations
group_solid = np.array([
    [0.62, 0.90, 0.92, 0.88, 0.78, 0.85],
    [0.58, 0.93, 0.95, 0.91, 0.82, 0.88],
    [0.65, 0.87, 0.90, 0.85, 0.75, 0.82],
    [0.60, 0.91, 0.94, 0.89, 0.80, 0.86],
])

groups = [
    ('LFP-常规电解液', group_lfp, PALETTE[0]),
    ('NCM-阻燃电解液', group_ncm, PALETTE[1]),
    ('固态复合电解质', group_solid, PALETTE[2]),
]

# ----------------------------------------------------------------------
# Figure
# ----------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.3, 4.4), dpi=300)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

# Smooth interpolation across nodes for each formulation
x_dense = np.linspace(0, n_axes - 1, 300)

for name, mat, color in groups:
    for i, row in enumerate(mat):
        # PCHIP smoothing of each parallel coordinate path
        y_dense = np.empty_like(x_dense)
        for j in range(n_axes):
            # Piecewise monotone interpolation between consecutive nodes
            pass
        # Simple piecewise line with slight smoothing via dense sampling
        interp = PchipInterpolator(x_nodes, row, extrapolate=False)
        y_dense = interp(x_dense)
        # Clip to valid range
        y_dense = np.clip(y_dense, 0.0, 1.0)
        ax.plot(
            x_dense, y_dense,
            color=color, lw=1.25 if i == 0 else 1.0,
            alpha=0.65 if i == 0 else 0.42,
            solid_capstyle='round',
            label=name if i == 0 else None,
            zorder=3,
        )
        # Node markers
        ax.scatter(
            x_nodes, row,
            color=color, s=14, edgecolors='white',
            linewidths=0.4, alpha=0.85, zorder=4,
        )

# Vertical axis lines
for j in range(n_axes):
    ax.axvline(x=j, color='#334155', lw=0.8, alpha=0.55, zorder=1)

# Axis labels (top)
ax.set_xticks(x_nodes)
ax.set_xticklabels(axes_labels, fontsize=8.0, color='#1e293b')
ax.tick_params(axis='x', length=0, pad=8)

# Y-axis: normalized descriptor level
ax.set_ylim(-0.02, 1.05)
ax.set_yticks([0.0, 0.25, 0.5, 0.75, 1.0])
ax.set_yticklabels(['0.0', '0.25', '0.50', '0.75', '1.00'], fontsize=8.0, color='#475569')
ax.set_ylabel('归一化水平', fontsize=9.5, color='#1e293b', labelpad=6)

# Grid (subtle dashed, behind data)
ax.grid(axis='y', linestyle='--', linewidth=0.55, alpha=0.28, color='#94a3b8')
ax.set_axisbelow(True)

# Spines
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#334155')
ax.spines['bottom'].set_color('#334155')
ax.spines['left'].set_linewidth(0.8)
ax.spines['bottom'].set_linewidth(0.8)

# Legend — clean, frameless
leg = ax.legend(
    loc='upper center', bbox_to_anchor=(0.5, 1.18),
    ncol=3, frameon=False, fontsize=8.5,
    handlelength=1.6, columnspacing=1.4,
    borderaxespad=0.0,
)
for text in leg.get_texts():
    text.set_color('#1e293b')

# X limits
ax.set_xlim(-0.15, n_axes - 1 + 0.15)

plt.subplots_adjust(left=0.07, right=0.98, top=0.84, bottom=0.16)
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')