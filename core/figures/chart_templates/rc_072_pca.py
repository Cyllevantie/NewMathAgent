import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, ConnectionPatch
from core.figures.plot_utils import get_palette

np.random.seed(11)

plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'SimHei', 'Microsoft YaHei',
    'WenQuanYi Micro Hei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')

# --- Synthetic data: offshore wind farm wake-loss & power-gain regimes ---
# Features compressed into PC1/PC2 (e.g., operating condition clusters)
groups = [
    ("协同增发",       PALETTE[0]),
    ("导流提效",       PALETTE[1]),
    ("弱尾流耦合",     PALETTE[2]),
    ("临界失速过渡",   PALETTE[3]),
    ("强尾流干扰",     PALETTE[4]),
    ("深度尾流屏蔽",   PALETTE[5]),
]

blueprint = {
    "协同增发":     ( 22.0,  6.0, 3.0, 4.5, 28),
    "导流提效":     ( 17.5,  2.5, 3.4, 5.5, 30),
    "弱尾流耦合":   ( 13.2, -1.5, 3.6, 6.5, 34),
    "临界失速过渡": (  4.5,  0.5, 4.5, 8.5, 26),
    "强尾流干扰":   ( -9.5, -2.5, 5.5, 9.5, 32),
    "深度尾流屏蔽": (-22.0,  3.0, 6.0, 9.0, 30),
}

main_data = {}
for name, (mx, my, sx, sy, n) in blueprint.items():
    pts = np.column_stack([np.random.normal(mx, sx, n), np.random.normal(my, sy, n)])
    pts[:, 0] = np.clip(pts[:, 0], -34, 27)
    pts[:, 1] = np.clip(pts[:, 1], -22, 26)
    main_data[name] = pts

# Dense zoom sub-population (region x: 9..25, y: -7..14)
zoom_data = {
    "深度尾流屏蔽": np.column_stack([
        np.random.normal(15.5, 2.2, 40), np.random.normal(-2.0, 4.2, 40)]),
    "强尾流干扰": np.column_stack([
        np.random.normal(12.8, 1.8, 34), np.random.normal( 3.0, 4.6, 34)]),
    "临界失速过渡": np.column_stack([
        np.random.normal(14.5, 2.0, 22), np.random.normal( 1.0, 3.5, 22)]),
    "弱尾流耦合": np.column_stack([
        np.random.normal(17.2, 2.0, 36), np.random.normal( 4.0, 4.0, 36)]),
    "导流提效": np.column_stack([
        np.random.normal(20.8, 2.0, 40), np.random.normal( 2.0, 4.4, 40)]),
}

fig = plt.figure(figsize=(7.4, 4.4), facecolor='white', dpi=150)

ax_zoom = fig.add_axes([0.030, 0.215, 0.445, 0.735])
ax_main = fig.add_axes([0.535, 0.255, 0.435, 0.635])

color_map = dict(groups)

# --- Zoom panel (left) ---
for name in ["深度尾流屏蔽", "强尾流干扰", "临界失速过渡", "弱尾流耦合", "导流提效"]:
    p = zoom_data[name]
    ax_zoom.scatter(p[:, 0], p[:, 1], s=42, c=color_map[name],
                    edgecolors='none', alpha=0.92, zorder=3)

ax_zoom.set_xlim(9.0, 25.5)
ax_zoom.set_ylim(-7.5, 14.5)
ax_zoom.set_xticks([])
ax_zoom.set_yticks([])
for sp in ax_zoom.spines.values():
    sp.set_visible(True)
    sp.set_linewidth(0.9)
    sp.set_color('#334155')

# --- Main PCA panel (right) ---
for name, _ in groups:
    p = main_data[name]
    ax_main.scatter(p[:, 0], p[:, 1], s=20, c=color_map[name],
                    edgecolors='none', alpha=0.92, zorder=3)

ax_main.set_xlim(-36, 28)
ax_main.set_ylim(-23, 27)
ax_main.set_xticks([-30, -20, -10, 0, 10, 20])
ax_main.set_yticks([-20, -10, 0, 10, 20])
ax_main.tick_params(axis='both', which='major', labelsize=9,
                    length=3.0, width=0.8, direction='out', pad=3)
ax_main.set_xlabel("PC1 (55.8%)", fontsize=10, labelpad=4)
ax_main.set_ylabel("PC2 (21.4%)", fontsize=10, labelpad=4)
ax_main.spines['top'].set_visible(False)
ax_main.spines['right'].set_visible(False)
ax_main.spines['left'].set_linewidth(0.8)
ax_main.spines['bottom'].set_linewidth(0.8)
ax_main.spines['left'].set_color('#334155')
ax_main.spines['bottom'].set_color('#334155')
ax_main.grid(True, linestyle=(0, (3, 3)), alpha=0.28, zorder=0)
ax_main.set_axisbelow(True)

# --- Zoom rectangle + connectors ---
zx0, zx1, zy0, zy1 = 9.0, 25.5, -7.5, 14.5
rect = Rectangle((zx0, zy0), zx1 - zx0, zy1 - zy0,
                 fill=False, edgecolor='#334155',
                 linestyle=(0, (4, 3)), linewidth=1.0, zorder=10)
ax_main.add_patch(rect)

fig.add_artist(ConnectionPatch(
    xyA=(zx0, zy1), coordsA=ax_main.transData,
    xyB=(1.0, 0.90), coordsB=ax_zoom.transAxes,
    linestyle=(0, (4, 3)), linewidth=1.0, color='#334155',
    zorder=15, clip_on=False))
fig.add_artist(ConnectionPatch(
    xyA=(zx0, zy0), coordsA=ax_main.transData,
    xyB=(1.0, 0.10), coordsB=ax_zoom.transAxes,
    linestyle=(0, (4, 3)), linewidth=1.0, color='#334155',
    zorder=15, clip_on=False))

# --- Legend ---
handles = []
for name, _ in groups:
    h = ax_main.scatter([], [], s=45, c=color_map[name],
                        edgecolors='none', label=name)
    handles.append(h)

fig.legend(handles=handles, loc='lower center', bbox_to_anchor=(0.50, 0.015),
           ncol=3, frameon=False, fontsize=9.5,
           handletextpad=0.35, columnspacing=1.25,
           labelspacing=0.35, handlelength=1.0, markerscale=1.0)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')