import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from core.figures.plot_utils import get_colormap, get_palette

# ---------------------------------------------------------------------------
# Global style (white-ground, top-journal aesthetic)
# ---------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'SimHei', 'Microsoft YaHei',
    'WenQuanYi Micro Hei', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9.0

CMAP = get_colormap()
PALETTE = get_palette('auto')
np.random.seed(20240517)

# ---------------------------------------------------------------------------
# 1. Synthetic railway-corridor geometry
#    (fictional "HX High-Speed Corridor" spanning 112–122°E, 31–36°N)
# ---------------------------------------------------------------------------
corridor = np.array([
    [112.2, 32.6], [112.6, 33.7], [113.9, 34.4], [115.6, 34.9],
    [117.3, 35.4], [119.1, 35.6], [121.0, 35.2], [121.4, 34.3],
    [120.3, 33.3], [118.9, 32.6], [117.2, 32.0], [115.5, 31.4],
    [113.9, 31.2], [112.6, 31.7]
])

# 7 station-cluster seeds -> Voronoi service zones
stations = np.array([
    [112.9, 32.6],   # S0 西部枢纽
    [114.2, 34.1],   # S1 北中
    [114.4, 32.0],   # S2 南中
    [116.2, 34.1],   # S3 中部
    [116.4, 32.1],   # S4 中南
    [118.6, 34.8],   # S5 东北
    [119.2, 33.4]    # S6 东部
])


def _clip_halfplane(poly, p0, normal):
    """Keep the part of `poly` where (x - p0) · normal <= 0."""
    if len(poly) == 0:
        return np.empty((0, 2))
    out = []
    n = len(poly)
    for k in range(n):
        a = poly[k]
        b = poly[(k + 1) % n]
        da = np.dot(a - p0, normal)
        db = np.dot(b - p0, normal)
        if da <= 1e-9:
            out.append(a)
        if (da > 1e-9 and db < -1e-9) or (da < -1e-9 and db > 1e-9):
            t = da / (da - db)
            out.append(a + t * (b - a))
    return np.array(out) if out else np.empty((0, 2))


def _voronoi_cells(poly, pts):
    cells = []
    for i in range(len(pts)):
        cell = poly.copy()
        for j in range(len(pts)):
            if i == j:
                continue
            mid = 0.5 * (pts[i] + pts[j])
            nrm = pts[j] - pts[i]
            cell = _clip_halfplane(cell, mid, nrm)
            if len(cell) == 0:
                break
        cells.append(cell)
    return cells


service_zones = _voronoi_cells(corridor, stations)

# ---------------------------------------------------------------------------
# 2. Synthetic layer fields
#    Top    = passenger-flow intensity (归一化客流强度)
#    Bottom = on-time-rate deficit      (归一化晚点指数)
# ---------------------------------------------------------------------------
def z_flow(x, y):
    return 0.95 + 0.06 * np.sin((x - 112) * np.pi / 6.0) * np.cos((y - 30) * np.pi / 5.0)


def z_delay(x, y):
    return 0.13 + 0.05 * np.cos((x - 112) * np.pi / 5.0) * np.sin((y - 30) * np.pi / 5.5)


def _slab(poly, zf, dz=0.028):
    """Return (top triangles, skirt quads) forming an extruded polygon slab."""
    if len(poly) < 3:
        return np.zeros((0, 3, 3)), np.zeros((0, 3, 3))
    centroid = poly.mean(axis=0)
    ring1 = 0.55 * poly + 0.45 * centroid
    center = centroid.reshape(1, 2)

    def to3d(p2, off=0.0):
        return np.column_stack([p2, zf(p2[:, 0], p2[:, 1]) + off])

    p0 = to3d(poly)
    p1 = to3d(ring1)
    pc = to3d(center)[0]
    p0b = to3d(poly, -dz)

    tris = []
    n = len(poly)
    for k in range(n):
        kn = (k + 1) % n
        tris.append([p0[k], p0[kn], p1[kn]])
        tris.append([p0[k], p1[kn], p1[k]])
        tris.append([p1[k], p1[kn], pc])

    skirts = []
    for k in range(n):
        kn = (k + 1) % n
        skirts.append([p0[k], p0[kn], p0b[kn], p0b[k]])

    return np.array(tris), np.array(skirts)


def draw_layer(ax, cells, values, cmap, zf, vmin=0.0, vmax=1.0, dz=0.028):
    norm = mcolors.Normalize(vmin=vmin, vmax=vmax)
    for poly, val in zip(cells, values):
        if len(poly) < 3:
            continue
        base = np.array(cmap(norm(np.clip(val, vmin, vmax))))
        skirt = base.copy()
        skirt[:3] *= 0.6
        tris, skirts = _slab(poly, zf, dz)

        for idx, tri in enumerate(tris):
            shade = 0.94 + 0.08 * np.sin(idx * 1.3 + val * 10.0)
            tc = base.copy()
            tc[:3] = np.clip(tc[:3] * shade, 0, 1)
            ax.add_collection3d(
                Poly3DCollection([tri], facecolors=[tc], edgecolors='none', alpha=1.0)
            )
        ax.add_collection3d(
            Poly3DCollection(skirts, facecolors=[skirt], edgecolors='none', alpha=1.0)
        )

        ring = np.column_stack([poly[:, 0], poly[:, 1], zf(poly[:, 0], poly[:, 1]) + 0.003])
        ring = np.vstack([ring, ring[0]])
        ax.plot(ring[:, 0], ring[:, 1], ring[:, 2],
                color='#253449', linewidth=0.7, alpha=0.9, zorder=10)


# ---------------------------------------------------------------------------
# 3. Two diurnal operating scenarios (means per service zone, normalized)
# ---------------------------------------------------------------------------
scenarios = [
    dict(
        panel='(a) 工作日早高峰  (07:00–09:00)',
        flow=[0.58, 0.68, 0.49, 0.74, 0.61, 0.54, 0.50],
        delay=[0.88, 0.84, 0.79, 0.90, 0.38, 0.42, 0.36],
    ),
    dict(
        panel='(b) 节假日傍晚  (17:00–19:00)',
        flow=[0.42, 0.51, 0.37, 0.88, 0.91, 0.77, 0.71],
        delay=[0.29, 0.37, 0.32, 0.86, 0.90, 0.82, 0.45],
    ),
]

# ---------------------------------------------------------------------------
# 4. Figure (white background, no figure-level suptitle)
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(8.4, 4.7), facecolor='#FFFFFF')
fig.subplots_adjust(left=0.02, right=0.92, top=0.92, bottom=0.10, wspace=0.18)
cmap_flow = CMAP if CMAP is not None else plt.get_cmap('Blues')
cmap_delay = plt.get_cmap('YlOrRd')

for i, sc in enumerate(scenarios):
    ax = fig.add_subplot(1, 2, i + 1, projection='3d')
    ax.set_facecolor('#FFFFFF')

    draw_layer(ax, service_zones, sc['flow'], cmap_flow, z_flow, vmin=0.3, vmax=0.95)
    draw_layer(ax, service_zones, sc['delay'], cmap_delay, z_delay, vmin=0.2, vmax=0.95)

    # faint vertical reference drop-lines
    for gx in (113, 117, 121):
        for gy in (32, 34, 36):
            ax.plot([gx, gx], [gy, gy], [0.06, 1.09],
                    color='#CBD5E1', linestyle=':', linewidth=0.6, alpha=0.7)

    # reference frame lines
    ax.plot([123, 123], [30, 37], [0, 0], color='#94A3B8', lw=0.6, ls=':')
    ax.plot([123, 123], [30, 37], [1.15, 1.15], color='#94A3B8', lw=0.6, ls=':')
    ax.plot([112, 123], [37, 37], [1.15, 1.15], color='#94A3B8', lw=0.6, ls=':')
    ax.plot([123.3, 123.3], [37.4, 37.4], [0.10, 1.14], color='#64748B', lw=0.8)

    ax.text(123.4, 37.6, 1.12, '客流强度', fontsize=8.5, color='#334155',
            ha='left', va='center')
    ax.text(123.4, 37.6, 0.18, '晚点指数', fontsize=8.5, color='#334155',
            ha='left', va='center')

    ax.set_xlim(112, 123.5)
    ax.set_ylim(30, 38.0)
    ax.set_zlim(0.0, 1.22)
    ax.set_box_aspect((1.15, 0.85, 0.78))
    ax.view_init(elev=22, azim=-62)

    ax.set_xticks([112, 116, 120])
    ax.set_xticklabels(['112', '116', '120'], fontsize=8.0, color='#334155')
    ax.set_yticks([31, 34, 37])
    ax.set_yticklabels(['31', '34', '37'], fontsize=8.0, color='#334155')
    ax.set_zticks([])

    ax.set_xlabel('经度 (°E)', fontsize=8.5, labelpad=-2, color='#1E293B')
    ax.set_ylabel('纬度 (°N)', fontsize=8.5, labelpad=-2, color='#1E293B')

    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.pane.fill = False
        axis.pane.set_edgecolor('#E2E8F0')
        axis.line.set_color('#94A3B8')
        axis._axinfo['grid']['color'] = '#CBD5E1'
        axis._axinfo['grid']['linestyle'] = ':'
        axis._axinfo['grid']['linewidth'] = 0.55

    ax.set_title(sc['panel'], loc='left', fontsize=10.5, color='#0F172A', pad=-4)

# Frameless legend (no colored KPI pills)
from matplotlib.lines import Line2D
proxy_flow = Line2D([0], [0], color=PALETTE[0] if len(PALETTE) >= 1 else '#1E4E79', lw=2.2)
proxy_delay = Line2D([0], [0], color=PALETTE[2] if len(PALETTE) >= 3 else '#D97706', lw=2.2)
fig.legend(
    handles=[proxy_flow, proxy_delay],
    labels=['上层：归一化客流强度', '下层：归一化晚点指数'],
    loc='lower center', ncol=2, frameon=False, fontsize=8.5,
    bbox_to_anchor=(0.48, 0.01)
)

fig.savefig('out.svg', bbox_inches='tight', pad_inches=0.28, facecolor='white')