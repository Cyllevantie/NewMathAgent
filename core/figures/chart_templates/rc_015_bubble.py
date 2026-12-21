import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from scipy.stats import gaussian_kde
from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

np.random.seed(20240617)

# ---------------------------------------------------------
# 1. Synthetic data: reservoir flood-control & ecological flow
#    x = 生态流量保证率 (%) , y = 防洪库容利用率 (%)
#    bubble size = 水库总库容 (10^8 m^3)
#    color = 综合调度得分 (SRI)
# ---------------------------------------------------------

# Group A: 高生态保障 + 中防洪利用 (生态优先型)
nA = 60
meanA = [78.0, 42.0]
covA = [[6.5**2, 0.30 * 6.5 * 5.2],
        [0.30 * 6.5 * 5.2, 5.2**2]]
ptsA = np.random.multivariate_normal(meanA, covA, nA)

# Group B: 中生态保障 + 高防洪利用 (防洪优先型)
nB = 55
meanB = [55.0, 68.0]
covB = [[6.0**2, -0.25 * 6.0 * 5.5],
        [-0.25 * 6.0 * 5.5, 5.5**2]]
ptsB = np.random.multivariate_normal(meanB, covB, nB)

# Group C: 均衡型 (saddle / bridge)
nC = 30
meanC = [66.0, 55.0]
covC = [[5.5**2, 0.15 * 5.5 * 4.8],
        [0.15 * 5.5 * 4.8, 4.8**2]]
ptsC = np.random.multivariate_normal(meanC, covC, nC)

# Group D: 低生态保障 + 低防洪利用 (低效型)
nD = 22
meanD = [38.0, 30.0]
covD = [[5.0**2, 0.20 * 5.0 * 4.5],
        [0.20 * 5.0 * 4.5, 4.5**2]]
ptsD = np.random.multivariate_normal(meanD, covD, nD)

pts = np.vstack([ptsA, ptsB, ptsC, ptsD])
mask = ((pts[:, 0] > 20) & (pts[:, 0] < 98) &
        (pts[:, 1] > 12) & (pts[:, 1] < 92))
pts = pts[mask]
N = len(pts)

# 水库总库容 (bubble size) in 10^8 m^3 — heavy-tailed
capacity = np.random.lognormal(mean=1.2, sigma=0.75, size=N)
capacity = np.clip(capacity, 0.4, 18.0)

# 综合调度得分 (SRI) — used for color mapping, correlated with location
sri = (
    0.55 * (pts[:, 0] / 100.0)
    + 0.35 * (pts[:, 1] / 100.0)
    + 0.12 * np.random.randn(N)
)
sri = (sri - sri.min()) / (sri.max() - sri.min())

# ---------------------------------------------------------
# 2. Weighted 2D KDE (weighted by reservoir capacity)
# ---------------------------------------------------------
x, y = pts[:, 0], pts[:, 1]
weights = capacity / capacity.sum()

# Weighted Gaussian KDE via covariance-scaling trick
kde = gaussian_kde(np.vstack([x, y]), weights=weights, bw_method=0.42)

xmin, xmax = 15, 100
ymin, ymax = 8, 95
gx, gy = np.meshgrid(np.linspace(xmin, xmax, 220),
                     np.linspace(ymin, ymax, 220))
Z = kde(np.vstack([gx.ravel(), gy.ravel()])).reshape(gx.shape)

# Levels for filled contours (relative density)
z_max = Z.max()
levels_fill = np.linspace(0.10 * z_max, z_max, 14)
levels_line = np.linspace(0.15 * z_max, z_max, 5)

# ---------------------------------------------------------
# 3. Figure & Style (white-ground, top-journal aesthetics)
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.0, 4.4))
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

# Soft bluish-teal colormap built from palette (no hardcoded tab10)
_cm_a = PALETTE[0]
_cm_b = PALETTE[4] if len(PALETTE) > 4 else PALETTE[1]
_cm_mid = '#F1F5F9'
cmap_density = LinearSegmentedColormap.from_list(
    'density_teal', [_cm_mid, _cm_b, _cm_a], N=256
)

# Subtle background grid behind everything
ax.set_axisbelow(True)
ax.grid(True, linestyle=(0, (2.2, 2.6)), linewidth=0.55,
        color='#94A3B8', alpha=0.28)

# Filled KDE contours
cf = ax.contourf(gx, gy, Z, levels=levels_fill,
                 cmap=cmap_density, alpha=0.55, antialiased=True)

# Thin KDE iso-density lines
ax.contour(gx, gy, Z, levels=levels_line,
           colors=PALETTE[0], linewidths=0.75, alpha=0.85)

# Bubble scatter — size ∝ reservoir capacity, color = SRI
size_scale = 18.0
sizes = size_scale * (capacity ** 0.85) * 2.4
scatter = ax.scatter(
    x, y,
    s=sizes,
    c=sri,
    cmap=plt.matplotlib.colors.LinearSegmentedColormap.from_list(
        'sri_seq', [PALETTE[1], PALETTE[5] if len(PALETTE) > 5 else PALETTE[0]], N=256
    ),
    vmin=0.0, vmax=1.0,
    edgecolors='#1E293B',
    linewidths=0.45,
    alpha=0.88,
    zorder=4
)

# Reference crosshair — ecological flow guarantee threshold (60%)
ax.axvline(60.0, linestyle=(0, (5, 3)), linewidth=0.9,
           color='#64748B', alpha=0.75, zorder=2)
ax.text(60.8, 90.0, '生态流量阈值 60%', fontsize=8.2,
        color='#475569', va='top', ha='left', style='italic')

# ---------------------------------------------------------
# 4. Axes, spines, ticks
# ---------------------------------------------------------
ax.set_xlim(xmin, xmax)
ax.set_ylim(ymin, ymax)

ax.set_xlabel('生态流量保证率 (%)', fontsize=9.8, color='#1E293B', labelpad=6)
ax.set_ylabel('防洪库容利用率 (%)', fontsize=9.8, color='#1E293B', labelpad=6)

ax.tick_params(axis='both', labelsize=8.6, colors='#334155',
               length=3.2, width=0.7, direction='out')

for sp in ['top', 'right']:
    ax.spines[sp].set_visible(False)
for sp in ['left', 'bottom']:
    ax.spines[sp].set_linewidth(0.8)
    ax.spines[sp].set_color('#334155')

# ---------------------------------------------------------
# 5. Frameless legend — bubble size + colorbar
# ---------------------------------------------------------
# Size legend (manual)
size_refs = [1.5, 5.0, 12.0]
size_labels = ['1.5', '5.0', '12.0']
handles = [
    ax.scatter([], [], s=size_scale * (v ** 0.85) * 2.4,
               facecolor='#E2E8F0', edgecolor='#1E293B', linewidths=0.45,
               label=v_lbl)
    for v, v_lbl in zip(size_refs, size_labels)
]
leg = ax.legend(
    handles=handles,
    title='水库总库容 (10⁸ m³)',
    loc='lower left',
    bbox_to_anchor=(0.015, 0.015),
    frameon=False,
    fontsize=8.0,
    title_fontsize=8.3,
    labelspacing=0.55,
    handletextpad=0.6,
    borderpad=0.2
)
leg.get_title().set_color('#334155')
for t in leg.get_texts():
    t.set_color('#334155')

# Colorbar for SRI
cbar = fig.colorbar(scatter, ax=ax, fraction=0.038, pad=0.02, aspect=26)
cbar.set_label('综合调度得分 SRI', fontsize=8.6, color='#1E293B', labelpad=6)
cbar.ax.tick_params(labelsize=7.8, colors='#334155', length=2.4, width=0.6)
cbar.outline.set_linewidth(0.6)
cbar.outline.set_edgecolor('#334155')
cbar.set_ticks([0.0, 0.25, 0.5, 0.75, 1.0])

# Save
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')