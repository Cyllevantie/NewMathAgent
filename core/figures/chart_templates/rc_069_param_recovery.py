import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
from scipy.stats import gaussian_kde

from core.figures.plot_utils import get_palette

# ------------------------------------------------------------------
# Global style — top-journal white-ground aesthetics
# ------------------------------------------------------------------
rcParams['font.sans-serif'] = ['SimSun', 'Songti SC', 'STSong',
                               'DejaVu Sans', 'Arial']
rcParams['axes.unicode_minus'] = False
rcParams['mathtext.fontset'] = 'dejavusans'

PALETTE = get_palette('auto')

np.random.seed(20240607)

# ------------------------------------------------------------------
# Domain: 港口集装箱装卸效率与拥堵分布 (Port container handling
# efficiency & congestion distribution) — parameter recovery.
#
# Rows: sample sizes N ∈ {120, 400, 1200}
# Columns: four recoverable model parameters
#   α (baseline throughput intercept)
#   β_crane (quay-crane intensity slope)
#   β_berth (berth-occupancy congestion slope)
#   σ (residual dispersion)
# ------------------------------------------------------------------

fig, axes = plt.subplots(
    3, 4, figsize=(7.2, 4.5), dpi=150,
    gridspec_kw={'wspace': 0.18, 'hspace': 0.24}
)
fig.subplots_adjust(left=0.075, right=0.985, top=0.90, bottom=0.10)

col_titles = [
    r'$\alpha$ 基准吞吐',
    r'$\beta_{\mathrm{crane}}$ 岸桥强度',
    r'$\beta_{\mathrm{berth}}$ 泊位拥挤',
    r'$\sigma$ 残差离散',
]
col_colors = [PALETTE[0], PALETTE[1], PALETTE[2], PALETTE[3]]
true_vals = [2.35, 0.62, -0.41, 0.28]

row_labels = [r'$N = 120$', r'$N = 400$', r'$N = 1200$']

# Per-panel: (xlim, xticks, std, skew, shift, taper_frac)
panel_cfg = [
    # Row 0 — N = 120
    [
        ([1.30, 3.40], [1.6, 2.4, 3.2], 0.42, -0.10, 0.03, 0.16),
        ([-0.20, 1.55], [0.0, 0.8, 1.4], 0.30,  0.20, 0.02, 0.15),
        ([-1.25, 0.45], [-1.0, -0.4, 0.2], 0.35, 0.15, 0.02, 0.15),
        ([-0.10, 0.85], [0.0, 0.4, 0.8], 0.20, -0.15, 0.02, 0.16),
    ],
    # Row 1 — N = 400
    [
        ([1.85, 2.90], [2.0, 2.4, 2.8], 0.22, -0.05, 0.02, 0.14),
        ([0.30, 1.05], [0.4, 0.7, 1.0], 0.16,  0.10, 0.02, 0.14),
        ([-0.75, -0.05], [-0.7, -0.4, -0.1], 0.18, 0.25, 0.02, 0.14),
        ([0.10, 0.50], [0.15, 0.30, 0.45], 0.09, 0.05, 0.02, 0.14),
    ],
    # Row 2 — N = 1200
    [
        ([2.18, 2.55], [2.25, 2.35, 2.45], 0.085, -0.05, 0.01, 0.13),
        ([0.50, 0.76], [0.55, 0.62, 0.70], 0.060,  0.05, 0.01, 0.13),
        ([-0.55, -0.28], [-0.52, -0.41, -0.30], 0.065, 0.10, 0.01, 0.13),
        ([0.19, 0.38], [0.22, 0.28, 0.34], 0.040, -0.05, 0.01, 0.13),
    ],
]

y_split = 0.40
y_top = 0.98

for r in range(3):
    for c in range(4):
        ax = axes[r, c]
        xlim, xticks, std, skew_s, shift, taper_frac = panel_cfg[r][c]
        mu_true = true_vals[c]
        mu_gen = mu_true + shift

        # --- Synthesize recovered-estimate distribution --------
        n_pts = 72
        raw = np.random.normal(0.0, 1.0, size=n_pts * 6)
        # mild skew via cubic tilt
        raw = raw + skew_s * 0.5 * (raw ** 2 - 1.0)
        raw = raw - raw.mean()
        cand = raw / raw.std() * std + mu_gen
        span = xlim[1] - xlim[0]
        mask = (cand >= xlim[0] + 0.06 * span) & \
               (cand <= xlim[1] - 0.06 * span)
        samples = cand[mask][:n_pts]

        # --- KDE density ---
        x_grid = np.linspace(xlim[0], xlim[1], 320)
        kde = gaussian_kde(samples, bw_method=0.42)
        dens = kde(x_grid)
        edge = np.minimum(x_grid - xlim[0], xlim[1] - x_grid) / \
               (taper_frac * span)
        dens = dens * np.clip(edge, 0.0, 1.0) ** 1.6
        dens = dens / dens.max() * (y_top - y_split - 0.06)
        y_curve = y_split + dens

        # --- Draw density ---
        ax.fill_between(x_grid, y_split, y_curve,
                        color=col_colors[c], alpha=0.92,
                        linewidth=0.0, zorder=2)
        ax.plot(x_grid, y_curve, color='#1e293b',
                lw=1.05, zorder=3)

        # --- Baseline separating density & strip ---
        ax.axhline(y_split, color='#334155', lw=0.8, zorder=4)

        # --- Jitter strip of individual recovered estimates ---
        jit_y = np.random.uniform(0.06, y_split - 0.06, size=len(samples))
        ax.scatter(samples, jit_y, s=11,
                   facecolors=PALETTE[5], edgecolors=PALETTE[4],
                   linewidths=0.55, alpha=0.85, zorder=5)

        # --- True parameter markers ---
        ax.plot([mu_true], [y_split], marker='D', markersize=4.6,
                markerfacecolor=PALETTE[4], markeredgecolor='#7c2d12',
                markeredgewidth=0.5, zorder=6, clip_on=False)
        ax.plot([mu_true], [0.008], marker='D', markersize=4.0,
                markerfacecolor=PALETTE[4], markeredgecolor='#7c2d12',
                markeredgewidth=0.4, clip_on=True, zorder=6)

        # --- Axis styling ---
        ax.set_xlim(xlim)
        ax.set_ylim(0.0, 1.0)
        ax.set_yticks([])

        ax.set_xticks(xticks)
        ax.set_xticklabels([f'{t:g}' for t in xticks],
                           fontsize=8.5, color='#1e293b')
        ax.tick_params(axis='x', direction='out', length=2.6,
                       width=0.7, pad=2.5, colors='#334155')

        for side in ('top', 'right'):
            ax.spines[side].set_visible(False)
        for side in ('left', 'bottom'):
            ax.spines[side].set_linewidth(0.8)
            ax.spines[side].set_color('#334155')

        # --- Column headers (top row) ---
        if r == 0:
            ax.text(0.02, 1.16, col_titles[c],
                    transform=ax.transAxes,
                    ha='left', va='bottom',
                    fontsize=9.2, color='#0f172a')

        # --- Row labels (leftmost column) ---
        if c == 0:
            ax.text(-0.30, 0.50, row_labels[r],
                    transform=ax.transAxes,
                    rotation=90, ha='center', va='center',
                    fontsize=9.2, color='#0f172a')

# Frameless legend (only once, top-right of composite figure)
handles = [
    plt.Line2D([], [], color=col_colors[i], lw=5.5, alpha=0.92,
               label=col_titles[i].split(' ')[0])
    for i in range(4)
]
handles.append(
    plt.Line2D([], [], marker='D', linestyle='', markersize=5,
               markerfacecolor=PALETTE[4], markeredgecolor='#7c2d12',
               label='真值')
)
handles.append(
    plt.Line2D([], [], marker='o', linestyle='', markersize=4.5,
               markerfacecolor=PALETTE[5], markeredgecolor=PALETTE[4],
               label='恢复估计')
)
fig.legend(handles=handles, loc='upper center',
           bbox_to_anchor=(0.55, 1.015),
           ncol=6, frameon=False,
           fontsize=8.2, handlelength=1.4,
           columnspacing=1.1, handletextpad=0.45)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')