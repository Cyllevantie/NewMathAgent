import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from scipy.stats import gaussian_kde

from core.figures.plot_utils import get_palette

# -----------------------------------------------------------------------------
# Global style: publication-grade white ground, crisp thin dark spines
# -----------------------------------------------------------------------------
plt.rcParams.update({
    'font.sans-serif': ['SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC',
                        'WenQuanYi Micro Hei', 'Arial Unicode MS', 'DejaVu Sans'],
    'axes.unicode_minus': False,
    'figure.facecolor': '#FFFFFF',
    'axes.facecolor': '#FFFFFF',
    'savefig.facecolor': '#FFFFFF',
    'axes.edgecolor': '#334155',
    'axes.linewidth': 0.8,
    'xtick.color': '#334155',
    'ytick.color': '#334155',
    'text.color': '#1F2937',
    'font.size': 9.0,
})

PALETTE = get_palette('auto')

np.random.seed(20240617)

# -----------------------------------------------------------------------------
# Synthetic data: 港口集装箱装卸效率与拥堵分布
#   岸桥平均装卸效率 (moves/h) for four terminal operating regimes
# -----------------------------------------------------------------------------
n_baseline = 132
eff_baseline = np.clip(
    np.random.normal(loc=31.5, scale=3.2, size=n_baseline), 20.0, 44.0
)

n_saturated = 118
eff_saturated = np.clip(
    np.random.normal(loc=26.8, scale=4.4, size=n_saturated), 12.0, 40.0
)

n_mixed = 156
mask_mixed = np.random.rand(n_mixed) < 0.47
eff_mixed = np.where(
    mask_mixed,
    np.random.normal(loc=24.0, scale=3.6, size=n_mixed),
    np.random.normal(loc=37.5, scale=4.2, size=n_mixed),
)
eff_mixed = np.clip(eff_mixed, 11.0, 52.0)

n_peak = 174
mask_peak = np.random.rand(n_peak) < 0.55
eff_peak = np.where(
    mask_peak,
    np.random.normal(loc=28.0, scale=7.8, size=n_peak),
    np.random.normal(loc=41.0, scale=8.5, size=n_peak),
)
eff_peak = np.clip(eff_peak, 9.0, 70.0)
eff_peak[:3] = [64.5, 68.2, 69.8]

GROUPS = [
    {'label': '常规泊位',   'data': eff_baseline,  'y0': 3.0, 'color': PALETTE[0], 'peak': 0.52},
    {'label': '饱和泊位',   'data': eff_saturated, 'y0': 2.0, 'color': PALETTE[1], 'peak': 0.46},
    {'label': '混合工况',   'data': eff_mixed,     'y0': 1.0, 'color': PALETTE[2], 'peak': 0.42},
    {'label': '高峰拥堵段', 'data': eff_peak,      'y0': 0.0, 'color': PALETTE[3], 'peak': 0.42},
]

# -----------------------------------------------------------------------------
# Figure
# -----------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.1, 4.35), dpi=300)
ax.set_facecolor('#FFFFFF')

x_grid = np.linspace(5.0, 74.0, 700)

for g in GROUPS:
    data = g['data']
    y0 = g['y0']
    color = g['color']

    # --- 1. Upper half-violin: Gaussian KDE of handling efficiency ---
    kde = gaussian_kde(data, bw_method='scott')
    dens = kde(x_grid)
    dens = dens / dens.max() * g['peak']

    kept = dens > 0.003 * g['peak']
    x_trim, d_trim = x_grid[kept], dens[kept]

    ax.fill_between(
        x_trim, y0, y0 + d_trim,
        color=color, alpha=0.88, linewidth=0.0, zorder=2,
    )
    ax.plot(
        [x_trim[0], x_trim[-1]], [y0, y0],
        color='#64748B', lw=0.6, alpha=0.7, zorder=3,
    )

    # --- 2. Middle horizontal boxplot ---
    q1, med, q3 = np.percentile(data, [25, 50, 75])
    iqr = q3 - q1
    w_lo = data[data >= q1 - 1.5 * iqr].min()
    w_hi = data[data <= q3 + 1.5 * iqr].max()

    y_box = y0 - 0.055
    box_h = 0.070

    ax.plot([w_lo, w_hi], [y_box, y_box], color='#334155', lw=0.9, zorder=3)
    ax.add_patch(Rectangle(
        (q1, y_box - box_h / 2.0), q3 - q1, box_h,
        facecolor='#FFFFFF', edgecolor='#334155', lw=0.85, zorder=4,
    ))
    ax.plot(
        [med, med], [y_box - box_h / 2.0, y_box + box_h / 2.0],
        color='#1E293B', lw=1.7, zorder=5,
    )

    # --- 3. Lower rug: short vertical ticks per observation ---
    ax.vlines(
        data, y0 - 0.285, y0 - 0.155,
        color=color, alpha=0.55, lw=0.85, zorder=2,
    )

    # --- 4. Row label ---
    ax.text(
        3.0, y0 + 0.36, g['label'],
        fontsize=9.2, fontweight='bold', color='#1F2937',
        va='center', ha='left',
    )

# -----------------------------------------------------------------------------
# Axes cosmetics
# -----------------------------------------------------------------------------
ax.set_xlim(1.0, 75.0)
ax.set_ylim(-0.34, 3.74)

for side in ('top', 'right', 'left'):
    ax.spines[side].set_visible(False)

ax.spines['bottom'].set_color('#334155')
ax.spines['bottom'].set_linewidth(0.8)
ax.spines['bottom'].set_bounds(10, 72)

ax.set_yticks([])
ax.set_xticks([10, 20, 30, 40, 50, 60, 70])
ax.tick_params(axis='x', which='major', length=3.0, width=0.8,
               colors='#334155', labelsize=8.6, pad=4)

ax.set_xlabel('岸桥平均装卸效率 (moves·h⁻¹)', fontsize=9.6,
              color='#1F2937', labelpad=7)

# Subtle dashed vertical reference grid behind data
ax.set_axisbelow(True)
ax.xaxis.grid(True, linestyle=(0, (3.0, 3.0)), linewidth=0.55,
              color='#94A3B8', alpha=0.28)

# Frameless legend conveying the three visual encodings
handles = [
    plt.Line2D([], [], color='#475569', lw=0.9, label='箱线：四分位与中位数'),
    plt.Line2D([], [], marker='|', linestyle='none', markersize=9,
               color='#475569', alpha=0.75, label='短竖线：单航次样本'),
    Rectangle((0, 0), 1, 1, facecolor=PALETTE[0], alpha=0.88,
              edgecolor='none', label='核密度：分布轮廓'),
]
ax.legend(
    handles=handles, loc='upper right', bbox_to_anchor=(1.0, 1.055),
    frameon=False, fontsize=8.2, handlelength=1.5,
    labelspacing=0.55, borderaxespad=0.0,
)

fig.tight_layout(pad=0.6)
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')