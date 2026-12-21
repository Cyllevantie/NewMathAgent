import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import numpy as np
from scipy.stats import gaussian_kde
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------------------
# Palette & deterministic seed
# ---------------------------------------------------------------------------
PALETTE = get_palette('auto')
np.random.seed(7)

# ---------------------------------------------------------------------------
# Synthetic data configuration: offshore wind farm wake loss & yield gain
# ---------------------------------------------------------------------------
facets = ['Wake Loss (%)', 'Yield Gain (%)', 'Turbulence (TI)', 'Power Deficit (%)']
rows   = ['Baseline', 'Array A', 'Array B', 'Array C', 'Array D', 'Offshore', 'Overall']

n_rows = len(rows)
y_pos = np.arange(n_rows)[::-1].astype(float)   # top -> bottom

x_grids = {
    'Wake Loss (%)':      np.linspace(0, 28, 320),
    'Yield Gain (%)':     np.linspace(-4, 22, 320),
    'Turbulence (TI)':    np.linspace(0.02, 0.22, 320),
    'Power Deficit (%)':  np.linspace(0, 16, 320),
}

facet_xticks = {
    'Wake Loss (%)':      [0, 7, 14, 21, 28],
    'Yield Gain (%)':     [-4, 0, 6, 12, 18, 22],
    'Turbulence (TI)':    [0.02, 0.07, 0.12, 0.17, 0.22],
    'Power Deficit (%)':  [0, 4, 8, 12, 16],
}

facet_xticklabels = {
    'Wake Loss (%)':      ['0', '7', '14', '21', '28'],
    'Yield Gain (%)':     ['-4', '0', '6', '12', '18', '22'],
    'Turbulence (TI)':    ['0.02', '0.07', '0.12', '0.17', '0.22'],
    'Power Deficit (%)':  ['0', '4', '8', '12', '16'],
}

def make_dist(facet, row_idx):
    """Generate realistic synthetic distributions per facet & row."""
    rng = np.random

    if facet == 'Wake Loss (%)':
        if row_idx == 0:  # Baseline
            d = np.concatenate([rng.normal(12.5, 2.4, 700), rng.normal(19.5, 2.0, 250)])
        elif row_idx == 1:  # Array A
            d = np.concatenate([rng.normal(9.0, 1.9, 550), rng.normal(15.0, 1.6, 350)])
        elif row_idx == 2:  # Array B
            d = rng.normal(11.0, 2.3, 800)
        elif row_idx == 3:  # Array C
            d = np.concatenate([rng.normal(7.5, 1.7, 600), rng.normal(13.0, 1.5, 300)])
        elif row_idx == 4:  # Array D
            d = rng.normal(10.2, 2.1, 800)
        elif row_idx == 5:  # Offshore
            d = np.concatenate([rng.normal(8.0, 1.8, 500), rng.normal(14.5, 1.8, 450)])
        else:  # Overall
            d = np.concatenate([rng.normal(9.5, 2.0, 700), rng.normal(16.0, 2.0, 400)])

    elif facet == 'Yield Gain (%)':
        if row_idx == 0:
            d = rng.normal(3.5, 2.0, 800)
        elif row_idx == 1:
            d = np.concatenate([rng.normal(5.0, 2.0, 600), rng.normal(11.0, 2.0, 300)])
        elif row_idx == 2:
            d = rng.normal(4.0, 2.2, 800)
        elif row_idx == 3:
            d = np.concatenate([rng.normal(7.5, 2.0, 650), rng.normal(13.5, 2.1, 300)])
        elif row_idx == 4:
            d = rng.normal(6.0, 2.3, 800)
        elif row_idx == 5:
            d = np.concatenate([rng.normal(8.5, 2.2, 600), rng.normal(15.0, 2.0, 350)])
        else:
            d = np.concatenate([rng.normal(5.5, 2.2, 650), rng.normal(12.0, 2.4, 400)])

    elif facet == 'Turbulence (TI)':
        if row_idx == 0:
            d = rng.normal(0.11, 0.025, 800)
        elif row_idx == 1:
            d = np.concatenate([rng.normal(0.08, 0.018, 600), rng.normal(0.14, 0.02, 300)])
        elif row_idx == 2:
            d = rng.normal(0.10, 0.023, 800)
        elif row_idx == 3:
            d = np.concatenate([rng.normal(0.07, 0.016, 550), rng.normal(0.13, 0.018, 350)])
        elif row_idx == 4:
            d = rng.normal(0.095, 0.022, 800)
        elif row_idx == 5:
            d = np.concatenate([rng.normal(0.075, 0.017, 550), rng.normal(0.135, 0.019, 350)])
        else:
            d = np.concatenate([rng.normal(0.085, 0.02, 650), rng.normal(0.14, 0.022, 400)])

    else:  # 'Power Deficit (%)'
        if row_idx == 0:
            d = np.concatenate([rng.normal(6.5, 1.8, 650), rng.normal(11.0, 1.6, 300)])
        elif row_idx == 1:
            d = rng.normal(5.0, 1.7, 800)
        elif row_idx == 2:
            d = np.concatenate([rng.normal(6.0, 1.8, 600), rng.normal(10.5, 1.7, 300)])
        elif row_idx == 3:
            d = rng.normal(4.2, 1.6, 800)
        elif row_idx == 4:
            d = np.concatenate([rng.normal(5.2, 1.7, 600), rng.normal(9.5, 1.6, 320)])
        elif row_idx == 5:
            d = rng.normal(4.0, 1.8, 800)
        else:
            d = np.concatenate([rng.normal(4.8, 1.9, 650), rng.normal(9.8, 2.0, 400)])

    return d

# ---------------------------------------------------------------------------
# Figure layout
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(7.4, 4.4), facecolor='#FFFFFF')
gs = gridspec.GridSpec(1, len(facets), wspace=0.10, left=0.09, right=0.985,
                       top=0.92, bottom=0.14)

row_colors = [PALETTE[i % len(PALETTE)] for i in range(n_rows)]

for col_idx, facet in enumerate(facets):
    ax = fig.add_subplot(gs[0, col_idx])
    ax.set_facecolor('#FFFFFF')
    ax.set_axisbelow(True)
    ax.grid(True, axis='x', linestyle='--', linewidth=0.55,
            color='#94A3B8', alpha=0.28, zorder=0)

    x_grid = x_grids[facet]

    for row_idx in range(n_rows):
        y_base = y_pos[row_idx]
        data = make_dist(facet, row_idx)
        data = np.clip(data, x_grid[0] + 1e-3, x_grid[-1] - 1e-3)

        kde = gaussian_kde(data, bw_method=0.28)
        density = kde(x_grid)
        peak = np.max(density)
        if peak > 0:
            density = density / peak * 1.05

        color = row_colors[row_idx]
        ax.fill_between(
            x_grid, y_base, y_base + density,
            facecolor=color, edgecolor=color, linewidth=0.8,
            alpha=0.82, zorder=n_rows - row_idx + 1
        )

        # Median vertical line
        med_val = float(np.median(data))
        med_idx = int(np.argmin(np.abs(x_grid - med_val)))
        med_h = float(density[med_idx])
        ax.plot([med_val, med_val], [y_base, y_base + med_h],
                color='#1E293B', linewidth=1.0, zorder=n_rows - row_idx + 1.5)

        # Baseline
        ax.axhline(y_base, color='#CBD5E1', linewidth=0.6, zorder=1)

    # Axes styling
    ax.set_xlim(x_grid[0], x_grid[-1])
    ax.set_ylim(-0.25, n_rows - 0.15)

    ax.set_xticks(facet_xticks[facet])
    ax.set_xticklabels(facet_xticklabels[facet], fontsize=8.5, color='#334155')
    ax.tick_params(axis='x', length=3.5, pad=3, color='#475569', width=0.7)
    ax.tick_params(axis='y', length=0)

    for spine in ['top', 'right']:
        ax.spines[spine].set_visible(False)
    for spine in ['left', 'bottom']:
        ax.spines[spine].set_color('#334155')
        ax.spines[spine].set_linewidth(0.8)

    # Y-axis labels only on first column
    if col_idx == 0:
        ax.set_yticks(y_pos)
        ax.set_yticklabels(rows, fontsize=9, color='#1E293B')
        ax.tick_params(axis='y', length=3.5, color='#475569', width=0.7, pad=4)
    else:
        ax.set_yticks([])

    # Facet label at bottom
    ax.set_xlabel(facet, fontsize=9.5, color='#0F172A', labelpad=5, fontweight='medium')

# ---------------------------------------------------------------------------
# Frameless legend (median line indicator + first-row color hint)
# ---------------------------------------------------------------------------
legend_handles = [
    plt.Line2D([0], [0], color='#1E293B', lw=1.2, label='Median'),
    plt.Rectangle((0, 0), 1, 1, facecolor=row_colors[0], edgecolor=row_colors[0],
                  alpha=0.82, label='Baseline'),
    plt.Rectangle((0, 0), 1, 1, facecolor=row_colors[3], edgecolor=row_colors[3],
                  alpha=0.82, label='Array C'),
    plt.Rectangle((0, 0), 1, 1, facecolor=row_colors[6], edgecolor=row_colors[6],
                  alpha=0.82, label='Overall'),
]
leg = fig.legend(handles=legend_handles, loc='upper center', ncol=4,
                 frameon=False, fontsize=8.8, bbox_to_anchor=(0.52, 1.01),
                 handlelength=1.4, columnspacing=1.6)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')