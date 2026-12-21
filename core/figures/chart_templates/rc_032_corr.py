import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import Normalize
from core.figures.plot_utils import get_colormap, get_palette

# ---------------------------------------------------------------------------
# Global style — pure white, thin dark spines, CJK-ready sans-serif
# ---------------------------------------------------------------------------
plt.rcParams.update({
    'font.sans-serif': ['Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'SimHei',
                        'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans'],
    'axes.unicode_minus': False,
    'figure.facecolor': '#FFFFFF',
    'axes.facecolor': '#FFFFFF',
    'savefig.facecolor': '#FFFFFF',
    'axes.edgecolor': '#334155',
    'axes.linewidth': 0.8,
    'font.size': 9.0,
    'axes.labelsize': 9.5,
    'xtick.labelsize': 8.5,
    'ytick.labelsize': 8.5,
    'legend.fontsize': 8.5,
})

CMAP = get_colormap()
PALETTE = get_palette('auto')

# ---------------------------------------------------------------------------
# Synthetic dataset — Li-ion cell aging / thermal stability descriptors
# ---------------------------------------------------------------------------
features = [
    'SEI厚度', 'CEI厚度', '界面阻抗', '锂库存损失',
    '正极裂纹', '石墨剥离', '产气速率', '自放热起始温度',
    '热失控峰值温度', '隔膜收缩率', '电解液分解热',
    '容量保持率'
]
n = len(features)

rng = np.random.default_rng(20240617)

rho = rng.normal(0.0, 0.04, size=(n, n))
rho = np.clip(rho, -0.09, 0.09)
np.fill_diagonal(rho, 1.0)

# Interfacial degradation cluster (0-3)
rho[1, 0] = 0.81
rho[2, 0] = 0.69
rho[2, 1] = 0.74
rho[3, 0] = 0.63
rho[3, 1] = 0.58
rho[3, 2] = 0.55

# Electrode mechanical cluster (4-5)
rho[5, 4] = -0.52

# Cross-cluster interface ↔ mechanics
rho[4, 2] = 0.47
rho[5, 3] = 0.41

# Thermal cluster (6-10)
rho[7, 6] = -0.61
rho[8, 6] = 0.44
rho[8, 7] = -0.56
rho[9, 6] = 0.39
rho[9, 7] = -0.34
rho[9, 8] = 0.51
rho[10, 6] = 0.58
rho[10, 7] = -0.49
rho[10, 8] = 0.62
rho[10, 9] = 0.43

# Coupling of interfacial with thermal
rho[7, 0] = -0.31
rho[7, 2] = -0.28
rho[8, 3] = 0.36
rho[10, 2] = 0.34
rho[10, 3] = 0.29

# Capacity retention (11) — anti-correlated with degradation
rho[11, 0] = -0.72
rho[11, 1] = -0.64
rho[11, 2] = -0.58
rho[11, 3] = -0.77
rho[11, 4] = 0.42
rho[11, 5] = 0.35
rho[11, 6] = -0.61
rho[11, 8] = -0.53
rho[11, 10] = -0.67

# Mirror lower triangle
for i in range(n):
    for j in range(i):
        rho[j, i] = rho[i, j]

# Row-wise summary bar: |ρ| mean against the capacity-retention target
bar_vals = np.array([
    0.72, 0.64, 0.58, 0.77, 0.42, 0.35,
    0.61, 0.31, 0.53, 0.27, 0.67, 0.00
])
bar_signs = np.array([
    -1, -1, -1, -1, +1, +1,
    -1, -1, -1, -1, -1, 0
])

# ---------------------------------------------------------------------------
# Figure + manually positioned panel axes
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(7.2, 4.4), facecolor='#FFFFFF')
ax_heat = fig.add_axes([0.185, 0.155, 0.555, 0.80])
ax_bar = fig.add_axes([0.760, 0.155, 0.145, 0.80])

# ---------------------- Correlation matrix (lower triangle) ----------------
ax_heat.set_xlim(-0.5, n - 0.5)
ax_heat.set_ylim(n - 0.5, -0.5)
for s in ('top', 'right', 'left', 'bottom'):
    ax_heat.spines[s].set_visible(False)
ax_heat.set_xticks([])
ax_heat.set_yticks([])

# Subtle cell grid behind data
for i in range(n):
    for j in range(n):
        ax_heat.add_patch(mpatches.Rectangle(
            (j - 0.5, i - 0.5), 1.0, 1.0,
            facecolor='#FFFFFF', edgecolor='#E2E8F0',
            linewidth=0.4, zorder=0
        ))

norm = Normalize(vmin=-1.0, vmax=1.0)

for i in range(1, n):
    for j in range(i):
        val = rho[i, j]
        r = 0.42 * abs(val) ** 0.75 + 0.06
        circ = mpatches.Circle(
            (j, i), radius=r, facecolor=CMAP(norm(val)),
            edgecolor='none', zorder=3
        )
        ax_heat.add_patch(circ)
        if abs(val) >= 0.30:
            text_col = '#FFFFFF' if abs(val) >= 0.62 else '#1F2937'
            ax_heat.text(j, i, f'{val:.2f}', ha='center', va='center',
                         fontsize=6.4, color=text_col, zorder=4)

# Feature labels (rows on left, columns on top rotated)
ax_heat.set_yticks(range(n))
ax_heat.set_yticklabels(features, fontsize=8.4, color='#1F2937')
ax_heat.yaxis.tick_left()

# Column labels rotated on top
for j, name in enumerate(features[:-1]):
    ax_heat.text(j, -0.75, name, ha='right', va='bottom',
                 rotation=38, fontsize=8.2, color='#1F2937',
                 rotation_mode='anchor')

# Colorbar for |rho| encoding
cax = fig.add_axes([0.188, 0.045, 0.55, 0.022])
cbar = fig.colorbar(
    plt.cm.ScalarMappable(norm=norm, cmap=CMAP),
    cax=cax, orientation='horizontal', ticks=[-1, -0.5, 0, 0.5, 1]
)
cbar.ax.tick_params(labelsize=7.5, length=2.2, width=0.6,
                    color='#334155', labelcolor='#334155')
cbar.outline.set_linewidth(0.6)
cbar.outline.set_edgecolor('#334155')
cbar.set_label('Spearman 秩相关系数 ρ', fontsize=8.4, color='#1F2937', labelpad=3)

# ---------------------- Row bar chart (target depletion) -------------------
bar_full = np.full(n, np.nan)
bar_full[:-1] = bar_vals[:-1]
y_pos = np.arange(n - 1)

pos_mask = bar_signs[:n - 1] > 0
neg_mask = bar_signs[:n - 1] < 0

if PALETTE is not None and len(PALETTE) >= 2:
    c_pos = PALETTE[0]
    c_neg = PALETTE[1]
else:
    c_pos = '#C0392B'
    c_neg = '#2E5C8A'

ax_bar.barh(y_pos[pos_mask], bar_full[:n - 1][pos_mask],
            color=c_pos, edgecolor='none', height=0.62, alpha=0.90)
ax_bar.barh(y_pos[neg_mask], -np.abs(bar_full[:n - 1][neg_mask]),
            color=c_neg, edgecolor='none', height=0.62, alpha=0.90)

ax_bar.axvline(0.0, color='#334155', linewidth=0.8, zorder=2)
ax_bar.set_xlim(-0.95, 0.95)
ax_bar.set_ylim(n - 0.5, -0.5)

# Mirror alignment with the heatmap rows
ax_bar.set_yticks([])
ax_bar.set_xticks([-0.8, -0.4, 0.0, 0.4, 0.8])
ax_bar.set_xticklabels(['0.8', '0.4', '0', '0.4', '0.8'], fontsize=7.6)
ax_bar.tick_params(axis='x', length=2.2, width=0.6,
                   color='#334155', labelcolor='#334155')

ax_bar.spines['top'].set_visible(False)
ax_bar.spines['right'].set_visible(False)
ax_bar.spines['left'].set_visible(False)
ax_bar.spines['bottom'].set_color('#334155')
ax_bar.spines['bottom'].set_linewidth(0.8)

ax_bar.grid(axis='x', linestyle='--', linewidth=0.5,
            color='#94A3B8', alpha=0.28)
ax_bar.set_axisbelow(True)

ax_bar.set_xlabel('|ρ| 与容量保持率', fontsize=8.4, color='#1F2937', labelpad=4)

# Frameless legend for bar sign
legend_handles = [
    mpatches.Patch(facecolor=c_pos, edgecolor='none', label='正相关'),
    mpatches.Patch(facecolor=c_neg, edgecolor='none', label='负相关'),
]
ax_bar.legend(handles=legend_handles, loc='lower right',
              bbox_to_anchor=(1.30, -0.02), frameon=False,
              fontsize=7.6, handlelength=0.9, handleheight=0.9,
              labelspacing=0.35, borderaxespad=0.0)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')