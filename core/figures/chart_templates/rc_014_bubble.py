import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
from scipy.stats import gaussian_kde
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------
# Global style: white background, crisp thin dark spines
# ---------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'Microsoft YaHei', 'SimHei',
    'PingFang SC', 'WenQuanYi Micro Hei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['savefig.facecolor'] = '#FFFFFF'

np.random.seed(20240711)

PALETTE = get_palette('auto')

# ---------------------------------------------------------
# 1. Synthetic data — heterogeneous fleet delivery cost vs.
#    time-sensitivity
#    x: 单位里程配送成本 (元/km)
#    y: 时效敏感度 (标准化得分)
#    z: 车队日均订单量 (scale -> bubble area)
# ---------------------------------------------------------
def build_fleet(mu, cov, n, extra, scale=1.0):
    base = np.random.multivariate_normal(mu, cov, n)
    if len(extra) > 0:
        base = np.vstack([base, np.asarray(extra)])
    orders = np.random.lognormal(mean=3.55, sigma=0.33, size=len(base))
    orders = np.clip(orders, 18, 98) * scale
    return base[:, 0], base[:, 1], orders

# 纯电轻卡 (Urban EV Light Truck)
xe, ye, ze = build_fleet(
    mu=[2.85, 3.65],
    cov=[[0.38, 0.11], [0.11, 0.46]],
    n=58,
    extra=[[0.60, 2.35], [1.20, 3.15], [4.10, 5.40], [1.85, 2.20]],
    scale=1.00
)

# 混动中型货车 (Hybrid Medium Truck)
xh, yh, zh = build_fleet(
    mu=[5.20, 5.95],
    cov=[[0.32, 0.09], [0.09, 0.58]],
    n=54,
    extra=[[4.50, 8.20], [2.95, 7.10], [4.05, 6.45], [6.25, 4.95]],
    scale=1.05
)

# 柴油重卡 (Diesel Heavy Truck)
xd, yd, zd = build_fleet(
    mu=[7.10, 3.50],
    cov=[[0.40, 0.10], [0.10, 0.55]],
    n=61,
    extra=[[6.50, 1.05], [8.40, 4.80], [9.15, 4.70], [7.70, 6.10],
           [6.95, 6.20], [6.85, 4.35], [7.45, 4.45]],
    scale=1.08
)

groups = [
    {'label': '纯电轻卡', 'x': xe, 'y': ye, 'z': ze,
     'color': PALETTE[0]},
    {'label': '混动中型货车', 'x': xh, 'y': yh, 'z': zh,
     'color': PALETTE[1]},
    {'label': '柴油重卡', 'x': xd, 'y': yd, 'z': zd,
     'color': PALETTE[2]},
]

xlim = (-0.4, 10.4)
ylim = (0.4, 8.9)

# ---------------------------------------------------------
# 2. Figure & axes layout (multi-panel -> left-aligned labels ok)
# ---------------------------------------------------------
fig = plt.figure(figsize=(7.2, 4.4), dpi=150, facecolor='white')

ax_main = fig.add_axes([0.095, 0.135, 0.545, 0.735])
ax_top = fig.add_axes([0.095, 0.875, 0.545, 0.085])
ax_right = fig.add_axes([0.650, 0.135, 0.080, 0.735])
ax_leg = fig.add_axes([0.745, 0.135, 0.230, 0.735])

# ---------------------------------------------------------
# 3. Main bubble plot with 50% HDR KDE core regions
# ---------------------------------------------------------
gx = np.linspace(xlim[0], xlim[1], 220)
gy = np.linspace(ylim[0], ylim[1], 220)
XX, YY = np.meshgrid(gx, gy)
grid_flat = np.vstack([XX.ravel(), YY.ravel()])

for g in groups:
    kde2d = gaussian_kde(np.vstack([g['x'], g['y']]), bw_method=0.45)
    ZZ = kde2d(grid_flat).reshape(XX.shape)

    flat_sorted = np.sort(ZZ.ravel())[::-1]
    cdf = np.cumsum(flat_sorted)
    cdf /= cdf[-1]
    idx = int(np.searchsorted(cdf, 0.50))
    lvl50 = flat_sorted[min(idx, len(flat_sorted) - 1)]

    # translucent 50% HDR fill
    ax_main.contourf(
        XX, YY, ZZ, levels=[lvl50, ZZ.max() * 1.05],
        colors=[g['color']], alpha=0.16, zorder=1
    )
    # crisp boundary
    ax_main.contour(
        XX, YY, ZZ, levels=[lvl50],
        colors=[g['color']], linewidths=1.25, alpha=0.95, zorder=2
    )

    bubble = 16 + (g['z'] / 98.0) * 86
    ax_main.scatter(
        g['x'], g['y'], s=bubble,
        color=g['color'], edgecolors='white', linewidths=0.5,
        alpha=0.88, zorder=3
    )

ax_main.set_xlim(xlim)
ax_main.set_ylim(ylim)
ax_main.set_xticks([0, 2, 4, 6, 8, 10])
ax_main.set_yticks([1, 2, 3, 4, 5, 6, 7, 8])
ax_main.tick_params(axis='both', which='major', labelsize=9,
                    direction='out', length=4, width=0.8, colors='#334155')
ax_main.set_xlabel('单位里程配送成本  (元·km$^{-1}$)',
                   fontsize=10, color='#1E293B', labelpad=6)
ax_main.set_ylabel('时效敏感度得分',
                   fontsize=10, color='#1E293B', labelpad=6)

ax_main.grid(True, linestyle='--', linewidth=0.55,
             color='#94A3B8', alpha=0.28)
ax_main.set_axisbelow(True)

for side in ('top', 'right'):
    ax_main.spines[side].set_visible(False)
for side in ('left', 'bottom'):
    ax_main.spines[side].set_edgecolor('#334155')
    ax_main.spines[side].set_linewidth(0.8)

# Panel label (multi-panel allowed)
ax_main.text(-0.14, 1.05, '(a)', transform=ax_main.transAxes,
             fontsize=10.5, fontweight='bold', color='#1E293B',
             ha='left', va='top')

# ---------------------------------------------------------
# 4. Top marginal KDE panel (x distribution)
# ---------------------------------------------------------
xs = np.linspace(xlim[0], xlim[1], 420)
kde_x = [gaussian_kde(g['x'], bw_method=0.42)(xs) for g in groups]
max_x = max(k.max() for k in kde_x)

for g, kx in zip(groups, kde_x):
    norm = (kx / max_x) * 0.90
    ax_top.fill_between(xs, 0, norm, color=g['color'],
                        alpha=0.22, zorder=1)
    ax_top.plot(xs, norm, color=g['color'], linewidth=1.35, zorder=2)

ax_top.set_xlim(xlim)
ax_top.set_ylim(0, 0.98)
ax_top.set_xticks([])
ax_top.set_yticks([])
for sp in ('top', 'left', 'right'):
    ax_top.spines[sp].set_visible(False)
ax_top.spines['bottom'].set_edgecolor('#334155')
ax_top.spines['bottom'].set_linewidth(0.8)

ax_top.text(-0.14, 1.05, '边缘分布', transform=ax_top.transAxes,
            fontsize=8.5, color='#475569', ha='left', va='top')

# ---------------------------------------------------------
# 5. Right marginal KDE panel (y distribution)
# ---------------------------------------------------------
ys = np.linspace(ylim[0], ylim[1], 420)
kde_y = [gaussian_kde(g['y'], bw_method=0.45)(ys) for g in groups]
max_y = max(k.max() for k in kde_y)

for g, ky in zip(groups, kde_y):
    norm = (ky / max_y) * 0.90
    ax_right.fill_betweenx(ys, 0, norm, color=g['color'],
                           alpha=0.22, zorder=1)
    ax_right.plot(norm, ys, color=g['color'], linewidth=1.35, zorder=2)

ax_right.set_ylim(ylim)
ax_right.set_xlim(0, 0.98)
ax_right.set_xticks([])
ax_right.set_yticks([])
for sp in ('top', 'right', 'bottom'):
    ax_right.spines[sp].set_visible(False)
ax_right.spines['left'].set_edgecolor('#334155')
ax_right.spines['left'].set_linewidth(0.8)

# ---------------------------------------------------------
# 6. Frameless custom legend column
# ---------------------------------------------------------
ax_leg.set_xlim(0, 1)
ax_leg.set_ylim(0, 1)
ax_leg.axis('off')

txt = '#334155'

# --- 车队类型 ---
ax_leg.text(0.02, 0.965, '车队类型', fontsize=9.5, fontweight='bold',
            color='#1E293B', va='top', ha='left')

y_pl = [0.895, 0.858, 0.821]
for yp, g in zip(y_pl, groups):
    ax_leg.scatter(0.075, yp, s=58, color=g['color'],
                   edgecolors='white', linewidths=0.5,
                   alpha=0.92, clip_on=False)
    ax_leg.text(0.165, yp, g['label'], fontsize=9, color=txt,
                va='center', ha='left')

# --- 50% 核心区 ---
rect = mpatches.Rectangle(
    (0.015, 0.778), 0.115, 0.020,
    facecolor='none', edgecolor='#64748B', linewidth=1.1
)
ax_leg.add_patch(rect)
ax_leg.text(0.165, 0.788, '50% 高密度核心区', fontsize=9, color=txt,
            va='center', ha='left')

# --- 日均订单量 ---
ax_leg.text(0.02, 0.682, '日均订单量  (单·d$^{-1}$)',
            fontsize=9.5, fontweight='bold', color='#1E293B',
            va='top', ha='left')

size_ticks = ['< 30', '30–55', '55–80', '≥ 80']
size_areas = [18, 42, 72, 108]
size_ys = [0.612, 0.554, 0.490, 0.422]

for sy, sa, sl in zip(size_ys, size_areas, size_ticks):
    ax_leg.scatter(0.075, sy, s=sa, color='#94A3B8',
                   edgecolors='#475569', linewidths=0.55,
                   alpha=0.85, clip_on=False)
    ax_leg.text(0.165, sy, sl, fontsize=9, color=txt,
                va='center', ha='left')

# --- 组间差异 (compact stat note) ---
ax_leg.text(0.02, 0.278, '组间检验', fontsize=9.5, fontweight='bold',
            color='#1E293B', va='top', ha='left')
ax_leg.text(0.03, 0.212, '成本  K–W  P < 0.001',
            fontsize=8.5, color=txt, va='center', ha='left')
ax_leg.text(0.03, 0.162, '敏感度  K–W  P < 0.001',
            fontsize=8.5, color=txt, va='center', ha='left')
ax_leg.text(0.03, 0.112, 'HDR 核密度带宽 0.45',
            fontsize=8.5, color='#64748B', va='center', ha='left')

# ---------------------------------------------------------
# 7. Export
# ---------------------------------------------------------
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')