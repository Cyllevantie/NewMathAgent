import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch
from core.figures.plot_utils import get_colormap, get_palette

# ---------------------------------------------------------------
# Global style: pure white background, crisp thin spines
# ---------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC',
    'Noto Sans CJK JP', 'WenQuanYi Micro Hei', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['savefig.facecolor'] = '#FFFFFF'

SPINE_DARK = '#334155'
TEXT_DARK = '#1E293B'

np.random.seed(20240517)

CMAP = get_colormap()
PALETTE = get_palette('auto')

# ---------------------------------------------------------------
# Synthetic data: urban microgrid storage dispatch routing
# ---------------------------------------------------------------
# Coordinates (km, East-North grid).  Substation hub at (48, 50).
hub = np.array([48.0, 50.0])

# Each route = ordered list of node coordinates (hub first & last)
routes = [
    {   # Route R1 - 东南 corridor, 4 storage nodes
        'id': 'R1',
        'coords': [(48, 50), (62, 40), (66, 32), (58, 25), (49, 30), (48, 50)],
        'scaled_cap': [0, 0.55, 0.95, 0.75, 0.40, 0],   # normalized capacity
    },
    {   # Route R2 - 东北 corridor, 5 storage nodes
        'id': 'R2',
        'coords': [(48, 50), (58, 62), (70, 68), (78, 60), (72, 50), (61, 54), (48, 50)],
        'scaled_cap': [0, 0.45, 0.88, 0.60, 0.92, 0.35, 0],
    },
    {   # Route R3 - 西北 corridor, 5 storage nodes
        'id': 'R3',
        'coords': [(48, 50), (40, 62), (30, 68), (20, 62), (26, 54), (36, 58), (48, 50)],
        'scaled_cap': [0, 0.50, 0.82, 0.68, 0.90, 0.42, 0],
    },
    {   # Route R4 - 西南 corridor, 4 storage nodes
        'id': 'R4',
        'coords': [(48, 50), (38, 40), (28, 34), (18, 40), (26, 48), (48, 50)],
        'scaled_cap': [0, 0.62, 0.78, 0.55, 0.35, 0],
    },
]

# Emission / distance summary per route (for panel b)
route_labels = ['R1 东南', 'R2 东北', 'R3 西北', 'R4 西南']
emission_reduction = [28.4, 41.7, 36.2, 22.9]  # % CO2 reduction vs baseline
route_distance = [43, 51, 49, 38]               # km

# ---------------------------------------------------------------
# Figure & axes layout
# ---------------------------------------------------------------
fig = plt.figure(figsize=(7.2, 4.3), dpi=150, facecolor='#FFFFFF')
ax_map = fig.add_axes([0.075, 0.13, 0.55, 0.83])
ax_bar = fig.add_axes([0.695, 0.13, 0.28, 0.83])

# ---------------------------------------------------------------
# Panel (a): storage dispatch route map
# ---------------------------------------------------------------
all_x = [p[0] for r in routes for p in r['coords']]
all_y = [p[1] for r in routes for p in r['coords']]
all_cap = [c for r in routes for c in r['scaled_cap']]

# Continuous scalar (capacity) encoded via vector scatter using colormap
sc = None
for r, base_col in zip(routes, PALETTE[:4]):
    coords = np.asarray(r['coords'], dtype=float)
    caps = np.asarray(r['scaled_cap'], dtype=float)

    # route polyline
    ax_map.plot(coords[:, 0], coords[:, 1], color=base_col,
                linewidth=1.25, alpha=0.88, zorder=2, solid_capstyle='round')

    # direction arrows along segments
    for i in range(len(coords) - 1):
        p1, p2 = coords[i], coords[i + 1]
        v = p2 - p1
        d = np.linalg.norm(v)
        if d < 1e-6:
            continue
        u = v / d
        mid = p1 + 0.55 * v
        a0 = mid - 1.9 * u
        a1 = mid + 1.9 * u
        ax_map.add_patch(FancyArrowPatch(
            posA=tuple(a0), posB=tuple(a1),
            arrowstyle='-|>', mutation_scale=6.0,
            color='#334155', linewidth=0.55, zorder=3, alpha=0.85
        ))

    # storage nodes: size + colormap color by normalized capacity
    mask = caps > 0
    sc = ax_map.scatter(
        coords[mask, 0], coords[mask, 1],
        s=18 + 95 * caps[mask],
        c=CMAP(caps[mask] * 0.85 + 0.05),
        edgecolors='#FFFFFF', linewidths=0.7,
        zorder=5, alpha=0.95
    )

# Hub marker
ax_map.scatter(hub[0], hub[1], s=110, marker='s',
               color='#1E293B', edgecolors='#FFFFFF',
               linewidths=0.9, zorder=10)

# subtle dashed grid behind data
ax_map.grid(True, linestyle=(0, (3, 3)), linewidth=0.55,
            color='#94A3B8', alpha=0.28, zorder=0)
ax_map.set_axisbelow(True)

ax_map.set_xlim(8, 88)
ax_map.set_ylim(18, 78)
ax_map.set_xticks(np.arange(10, 91, 20))
ax_map.set_yticks(np.arange(20, 81, 15))
ax_map.tick_params(axis='both', colors='#475569', labelsize=8.5,
                   length=3, width=0.7, pad=2.5)
ax_map.set_xlabel('东向坐标 (km)', fontsize=9.5, color=TEXT_DARK, labelpad=5)
ax_map.set_ylabel('北向坐标 (km)', fontsize=9.5, color=TEXT_DARK, labelpad=5)

for sp in ['top', 'right']:
    ax_map.spines[sp].set_visible(False)
for sp in ['left', 'bottom']:
    ax_map.spines[sp].set_color(SPINE_DARK)
    ax_map.spines[sp].set_linewidth(0.8)

# left-aligned bold panel label (no figure title)
ax_map.text(-0.10, 1.035, '(a)', transform=ax_map.transAxes,
            fontsize=10.5, fontweight='bold', color=TEXT_DARK,
            ha='left', va='bottom')
ax_map.text(0.02, 1.035, '微电网储能调度路径',
            transform=ax_map.transAxes, fontsize=9.8,
            color=TEXT_DARK, ha='left', va='bottom')

# --- inline map legend (frameless) ---
leg_items = [
    ('hub', '中心变电站'),
    ('node_s', '低调度储能 (≤0.5)'),
    ('node_l', '高调度储能 (≥0.85)'),
    ('arrow', '路径方向'),
]
leg_handles = [
    plt.Line2D([], [], marker='s', linestyle='none', markersize=7,
               markerfacecolor='#1E293B', markeredgecolor='#FFFFFF',
               markeredgewidth=0.7, label=leg_items[0][1]),
    plt.Line2D([], [], marker='o', linestyle='none', markersize=5.5,
               markerfacecolor=CMAP(0.30), markeredgecolor='#FFFFFF',
               markeredgewidth=0.7, label=leg_items[1][1]),
    plt.Line2D([], [], marker='o', linestyle='none', markersize=8.5,
               markerfacecolor=CMAP(0.82), markeredgecolor='#FFFFFF',
               markeredgewidth=0.7, label=leg_items[2][1]),
    plt.Line2D([], [], color='#334155', linewidth=0.9,
               marker='>', markersize=4.5, label=leg_items[3][1]),
]
ax_map.legend(handles=leg_handles, loc='upper right',
              bbox_to_anchor=(1.0, 0.99), frameon=False,
              fontsize=7.6, handletextpad=0.55, labelspacing=0.45,
              borderaxespad=0.35).set_zorder(20)

# colorbar for continuous capacity encoding
cbar_ax = fig.add_axes([0.075, 0.035, 0.28, 0.014])
cbar = fig.colorbar(sc, cax=cbar_ax, orientation='horizontal')
cbar.set_ticks([0.15, 0.5, 0.9])
cbar.set_ticklabels(['0.15', '0.50', '0.90'])
cbar.ax.tick_params(labelsize=7.4, colors='#475569', length=2, width=0.6)
cbar.outline.set_visible(False)
cbar.set_label('归一化储能调度容量', fontsize=8.0, color=TEXT_DARK, labelpad=4)

# ---------------------------------------------------------------
# Panel (b): CO2 reduction ranking bars
# ---------------------------------------------------------------
y_pos = np.arange(len(route_labels))[::-1]
base_cols = PALETTE[:4]

ax_bar.axvline(0, color=SPINE_DARK, linewidth=0.8, zorder=1)

for i, (y, val) in enumerate(zip(y_pos, emission_reduction)):
    ax_bar.barh(y, val, height=0.58, color=base_cols[i],
                edgecolor='none', alpha=0.88, zorder=3)
    ax_bar.text(val + 1.2, y, f'{val:.1f}%', va='center', ha='left',
                fontsize=8.6, color=TEXT_DARK, zorder=5)
    ax_bar.text(-1.0, y, f'{route_distance[i]} km', va='center', ha='right',
                fontsize=7.6, color='#64748B', zorder=5)

ax_bar.set_yticks(y_pos)
ax_bar.set_yticklabels(route_labels, fontsize=9.0, color=TEXT_DARK)
ax_bar.tick_params(axis='y', length=0, pad=4)
ax_bar.tick_params(axis='x', colors='#475569', labelsize=8.5,
                   length=3, width=0.7, pad=2.5)
ax_bar.set_xlim(-14, 55)
ax_bar.set_xticks([0, 20, 40])
ax_bar.set_xlabel('碳减排率 (%)', fontsize=9.5, color=TEXT_DARK, labelpad=5)

ax_bar.grid(True, axis='x', linestyle=(0, (3, 3)), linewidth=0.55,
            color='#94A3B8', alpha=0.28, zorder=0)
ax_bar.set_axisbelow(True)

for sp in ['top', 'left', 'right']:
    ax_bar.spines[sp].set_visible(False)
ax_bar.spines['bottom'].set_color(SPINE_DARK)
ax_bar.spines['bottom'].set_linewidth(0.8)

ax_bar.text(-0.50, 1.035, '(b)', transform=ax_bar.transAxes,
            fontsize=10.5, fontweight='bold', color=TEXT_DARK,
            ha='left', va='bottom')
ax_bar.text(-0.30, 1.035, '减排对比',
            transform=ax_bar.transAxes, fontsize=9.8,
            color=TEXT_DARK, ha='left', va='bottom')

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')