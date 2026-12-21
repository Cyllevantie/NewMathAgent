import matplotlib.pyplot as plt
import numpy as np
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------------------
# Fonts & global aesthetics
# ---------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = ['SimHei', 'DejaVu Sans', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')
np.random.seed(20240517)

# ---------------------------------------------------------------------------
# Synthetic data: 流域水库防洪与生态流量评估
#   Each reservoir release event is classified as:
#     - 双重达标 (flood-control + ecological flow both satisfied)
#     - 仅防洪达标 (flood-control only)
#     - 仅生态达标 (ecological flow only)
# ---------------------------------------------------------------------------
reservoirs = [
    'R01', 'R02', 'R03', 'R04', 'R05', 'R06', 'R07', 'R08',
    'R09', 'R10', 'R11', 'R12', 'R13', 'R14', 'R15', 'R16',
    'R17', 'R18', 'R19', 'R20'
]

n_both = np.array([
    3, 4, 4, 5, 5, 6, 6, 7, 7, 8,
    8, 9, 9, 10, 10, 11, 12, 13, 14, 15
])
n_flood_only = np.array([
    1, 1, 2, 1, 2, 2, 3, 2, 3, 3,
    3, 4, 3, 4, 5, 4, 5, 6, 6, 7
])
n_eco_only = np.array([
    0, 0, 1, 1, 1, 1, 2, 2, 2, 3,
    3, 3, 4, 4, 4, 5, 5, 6, 7, 8
])
totals = n_both + n_flood_only + n_eco_only

# ---------------------------------------------------------------------------
# Layout: main stacked dot plot + inset pie (aggregate composition)
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=300)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

c_both = PALETTE[0]
c_flood = PALETTE[1]
c_eco = PALETTE[3]

x = np.arange(len(reservoirs))
dot_size = 42

for xi, nb, nf, ne in zip(x, n_both, n_flood_only, n_eco_only):
    # Bottom segment: 双重达标
    for y in range(nb):
        ax.scatter(xi, y, s=dot_size, facecolor=c_both,
                   edgecolor='#334155', linewidth=0.6, zorder=3)
    # Middle segment: 仅防洪达标
    for y in range(nb, nb + nf):
        ax.scatter(xi, y, s=dot_size, facecolor=c_flood,
                   edgecolor='#334155', linewidth=0.6, zorder=3)
    # Top segment: 仅生态达标
    for y in range(nb + nf, nb + nf + ne):
        ax.scatter(xi, y, s=dot_size, facecolor=c_eco,
                   edgecolor='#334155', linewidth=0.6, zorder=3)

# ---------------------------------------------------------------------------
# Axes styling
# ---------------------------------------------------------------------------
ax.set_xticks(x)
ax.set_xticklabels(reservoirs, rotation=0, fontsize=8.0, color='#334155')
ax.set_yticks(np.arange(0, 32, 5))
ax.set_yticklabels(np.arange(0, 32, 5), fontsize=8.5, color='#334155')
ax.set_ylabel('调度场次 (次)', fontsize=9.5, color='#334155', labelpad=6)
ax.set_xlabel('水库编号', fontsize=9.5, color='#334155', labelpad=6)

ax.set_xlim(-0.7, len(reservoirs) - 0.3)
ax.set_ylim(-0.7, 31.0)

ax.grid(axis='y', linestyle='--', linewidth=0.6, color='#94a3b8', alpha=0.28)
ax.set_axisbelow(True)

ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_linewidth(0.8)
ax.spines['bottom'].set_linewidth(0.8)
ax.spines['left'].set_color('#334155')
ax.spines['bottom'].set_color('#334155')
ax.tick_params(axis='both', which='both', length=2.8, width=0.7,
               color='#334155', pad=4)

# ---------------------------------------------------------------------------
# Frameless legend
# ---------------------------------------------------------------------------
legend_elements = [
    plt.Line2D([0], [0], marker='o', color='none', label='防洪与生态双达标',
               markerfacecolor=c_both, markeredgecolor='#334155',
               markersize=7.2, markeredgewidth=0.6),
    plt.Line2D([0], [0], marker='o', color='none', label='仅防洪达标',
               markerfacecolor=c_flood, markeredgecolor='#334155',
               markersize=7.2, markeredgewidth=0.6),
    plt.Line2D([0], [0], marker='o', color='none', label='仅生态达标',
               markerfacecolor=c_eco, markeredgecolor='#334155',
               markersize=7.2, markeredgewidth=0.6),
]
ax.legend(handles=legend_elements, loc='upper left', frameon=False,
          fontsize=8.5, handletextpad=0.35, labelspacing=0.55,
          bbox_to_anchor=(0.005, 0.985))

# ---------------------------------------------------------------------------
# Inset pie: aggregate composition across all reservoirs
# ---------------------------------------------------------------------------
pie_ax = ax.inset_axes([0.665, 0.585, 0.30, 0.375])
pie_ax.set_facecolor('#FFFFFF')

tot_both = int(n_both.sum())
tot_flood = int(n_flood_only.sum())
tot_eco = int(n_eco_only.sum())
pie_sizes = [tot_both, tot_flood, tot_eco]
pie_colors = [c_both, c_flood, c_eco]

wedges, _ = pie_ax.pie(
    pie_sizes,
    colors=pie_colors,
    startangle=90,
    counterclock=False,
    wedgeprops={'edgecolor': '#FFFFFF', 'linewidth': 1.1}
)

# Value annotations at wedge centroids
total_all = sum(pie_sizes)
for w, val in zip(wedges, pie_sizes):
    ang = np.deg2rad((w.theta1 + w.theta2) / 2.0)
    r = 0.60
    pie_ax.text(r * np.cos(ang), r * np.sin(ang),
                f'{val}',
                ha='center', va='center',
                fontsize=7.4, color='#1e293b', fontweight='bold')

pie_ax.set_aspect('equal')
for spine in pie_ax.spines.values():
    spine.set_visible(False)

fig.subplots_adjust(left=0.085, right=0.985, top=0.965, bottom=0.155)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')