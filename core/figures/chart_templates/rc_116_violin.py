import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from scipy import stats

from core.figures.plot_utils import get_palette

# ------------------------------------------------------------------
# Global style — top-journal, white ground, crisp thin dark spines
# ------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Noto Sans CJK SC', 'WenQuanYi Micro Hei',
    'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['savefig.facecolor'] = '#FFFFFF'
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.color'] = '#334155'
plt.rcParams['ytick.color'] = '#334155'
plt.rcParams['text.color'] = '#1f2937'
plt.rcParams['axes.labelcolor'] = '#1f2937'

PALETTE = get_palette('auto')
SPINE_C = '#334155'
GRID_C = '#94A3B8'

np.random.seed(20240517)

# ------------------------------------------------------------------
# Synthetic data — Li-ion battery cycling life & thermal stability
# ------------------------------------------------------------------
def make_cycle_life(mean, sd, n=96, low_out=None, high_out=None):
    """Cycle life (cycles) with optional injected outliers."""
    d = np.random.normal(mean, sd, n)
    if low_out is not None:
        d = np.concatenate([d[:n - len(low_out)], np.asarray(low_out)])
    if high_out is not None:
        d = np.concatenate([d[:n - len(high_out)], np.asarray(high_out)])
    return np.clip(d, 150.0, 1750.0)


def make_thermal_stability(mean, sd, n=96, low_out=None, high_out=None):
    """Onset temperature of thermal runaway (°C) with optional outliers."""
    d = np.random.normal(mean, sd, n)
    if low_out is not None:
        d = np.concatenate([d[:n - len(low_out)], np.asarray(low_out)])
    if high_out is not None:
        d = np.concatenate([d[:n - len(high_out)], np.asarray(high_out)])
    return np.clip(d, 100.0, 235.0)


# Two facet panels × three formulations
facets = [
    {
        'key': 'life',
        'facet_tag': '(a) 循环寿命',
        'ylabel': '循环寿命 (cycles)',
        'ylim': (150, 1780),
        'yticks': [200, 500, 800, 1100, 1400, 1700],
        'groups': [
            make_cycle_life(1180, 118, 96),
            make_cycle_life(955, 132, 96, low_out=[540.0, 585.0]),
            make_cycle_life(1390, 104, 96, high_out=[1610.0]),
        ],
    },
    {
        'key': 'thermal',
        'facet_tag': '(b) 热稳定性',
        'ylabel': '热失控起始温度 (°C)',
        'ylim': (100, 236),
        'yticks': [110, 135, 160, 185, 210],
        'groups': [
            make_thermal_stability(158, 10.5, 96, low_out=[118.0], high_out=[188.0, 192.5]),
            make_thermal_stability(171, 9.2, 96),
            make_thermal_stability(186, 8.4, 96, low_out=[152.0]),
        ],
    },
]

group_labels = ['NMC811 基线', 'NMC622 掺混', 'NMC532 包覆']
positions = [1, 2, 3]


def fmt_p(p):
    if p < 0.001:
        return r'$\mathit{P}$<0.001'
    return rf'$\mathit{P}$={p:.3f}'


fig, axes = plt.subplots(
    1, 2, figsize=(7.3, 4.3), sharey=False,
    gridspec_kw={'width_ratios': [1, 1], 'wspace': 0.30}
)

for ax, facet in zip(axes, facets):
    # Subtle dashed grid behind data
    ax.set_axisbelow(True)
    ax.grid(axis='y', linestyle='--', linewidth=0.6, color=GRID_C, alpha=0.28)
    ax.grid(axis='x', visible=False)

    data_list = facet['groups']

    for i, data in enumerate(data_list):
        pos = positions[i]
        face_col = PALETTE[i]
        edge_col = PALETTE[i]

        # ---- Violin body
        parts = ax.violinplot(
            [data], positions=[pos], widths=0.70,
            showmeans=False, showextrema=False, showmedians=False,
            points=220
        )
        for pc in parts['bodies']:
            pc.set_facecolor(mcolors.to_rgba(face_col, 0.34))
            pc.set_edgecolor(mcolors.to_rgba(edge_col, 0.95))
            pc.set_linewidth(0.9)
            pc.set_alpha(1.0)

        # ---- Jittered raw points inside violin
        jitter = np.random.uniform(-0.13, 0.13, size=len(data))
        ax.scatter(
            pos + jitter, data,
            s=6.5, color=mcolors.to_rgba(edge_col, 0.30),
            edgecolors='none', zorder=2
        )

        # ---- Mean ± SD
        mu = float(np.mean(data))
        sd = float(np.std(data, ddof=1))
        lo, hi = mu - sd, mu + sd

        ax.plot([pos, pos], [lo, hi], color=edge_col, linewidth=2.0,
                solid_capstyle='butt', zorder=4)
        cap_w = 0.12
        ax.plot([pos - cap_w, pos + cap_w], [lo, lo], color=edge_col,
                linewidth=1.7, zorder=4)
        ax.plot([pos - cap_w, pos + cap_w], [hi, hi], color=edge_col,
                linewidth=1.7, zorder=4)
        mean_w = 0.17
        ax.plot([pos - mean_w, pos + mean_w], [mu, mu], color=edge_col,
                linewidth=2.3, zorder=5)

    # ---- Pairwise P brackets (computed live from the data)
    y0, ytop = facet['ylim']
    span = ytop - y0
    levels = [0.70, 0.80, 0.90]  # fraction of span for the three brackets
    pairs = [(0, 1), (1, 2), (0, 2)]
    tick_h = span * 0.016

    for (g1, g2), frac in zip(pairs, levels):
        d1 = data_list[g1]
        d2 = data_list[g2]
        try:
            _, pval = stats.ttest_ind(d1, d2, equal_var=False)
        except Exception:
            pval = 1.0
        y_b = y0 + frac * span
        x1, x2 = positions[g1], positions[g2]
        ax.plot(
            [x1, x1, x2, x2],
            [y_b - tick_h, y_b, y_b, y_b - tick_h],
            color='#334155', linewidth=0.9, zorder=6
        )
        ax.text(
            (x1 + x2) / 2.0, y_b + span * 0.010,
            fmt_p(pval), ha='center', va='bottom',
            fontsize=8.6, color='#111827'
        )

    # ---- Axes cosmetics
    ax.set_xlim(0.40, 3.60)
    ax.set_ylim(*facet['ylim'])
    ax.set_yticks(facet['yticks'])
    ax.set_xticks(positions)
    ax.set_xticklabels(group_labels, rotation=18, ha='right', fontsize=9.0)
    ax.set_ylabel(facet['ylabel'], fontsize=9.6, labelpad=6)
    ax.tick_params(axis='both', which='major', labelsize=8.8,
                   length=3.2, width=0.8, direction='out')

    # Hide top/right spines; thin dark left/bottom
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    for side in ('left', 'bottom'):
        ax.spines[side].set_color(SPINE_C)
        ax.spines[side].set_linewidth(0.8)

    # Left-aligned bold panel tag (multi-panel only)
    ax.text(
        -0.12, 1.045, facet['facet_tag'],
        transform=ax.transAxes, ha='left', va='bottom',
        fontsize=10.0, fontweight='bold', color='#111827'
    )

# ---- Frameless legend (no dashboard boxes)
handles = [
    plt.Line2D([0], [0], marker='o', linestyle='', markersize=5.5,
               markerfacecolor=mcolors.to_rgba(PALETTE[i], 0.55),
               markeredgecolor=PALETTE[i], label=group_labels[i])
    for i in range(3)
]
axes[0].legend(
    handles=handles, loc='upper left', bbox_to_anchor=(0.01, 0.99),
    frameon=False, fontsize=8.3, handletextpad=0.35,
    labelspacing=0.35, borderaxespad=0.0
)

fig.tight_layout(pad=0.5, w_pad=1.2)
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')