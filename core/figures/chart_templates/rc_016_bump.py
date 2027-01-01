import numpy as np
import matplotlib.pyplot as plt

from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------------------
# Synthetic data: photovoltaic / wind power forecasting model benchmark
# ---------------------------------------------------------------------------
np.random.seed(20240617)

PALETTE = get_palette('auto')

fig, ax = plt.subplots(figsize=(7.2, 4.3), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

# Evaluation metrics along x-axis
metrics = ['RMSE', 'MAE', 'MAPE', 'R²', 'Skill', 'CRPS']
x_pos = np.arange(len(metrics), dtype=float)

# Rank of each forecasting model per metric (1 = best, 6 = worst)
ranks = {
    'AeroCast':   [1, 1, 2, 1, 2, 1],
    'SolarNet':   [2, 3, 1, 3, 1, 3],
    'WindFormer': [3, 2, 4, 2, 3, 2],
    'TFT-Lite':   [4, 4, 3, 4, 4, 5],
    'GRU-Base':   [5, 5, 5, 5, 5, 4],
    'Persist.':   [6, 6, 6, 6, 6, 6],
}

model_colors = {
    m: PALETTE[i] for i, m in enumerate(
        ['AeroCast', 'SolarNet', 'WindFormer', 'TFT-Lite', 'GRU-Base', 'Persist.']
    )
}

avg_rank = {m: np.mean(v) for m, v in ranks.items()}
left_order = sorted(ranks, key=lambda m: ranks[m][0])
right_order = sorted(ranks, key=lambda m: ranks[m][-1])


def smoothstep(x0, y0, x1, y1, n=100):
    t = np.linspace(0.0, 1.0, n)
    s = 3.0 * t**2 - 2.0 * t**3
    return x0 + (x1 - x0) * t, y0 + (y1 - y0) * s


# Subtle highlight for the overall leading model
lead = 'AeroCast'
for x, r in zip(x_pos, ranks[lead]):
    if r == 1:
        ax.scatter(x, r, s=760, color=PALETTE[0], alpha=0.10,
                   edgecolors='none', zorder=1)
        ax.scatter(x, r, s=430, color=PALETTE[0], alpha=0.16,
                   edgecolors='none', zorder=1)

# Draw bump curves & nodes
for model, y_vals in ranks.items():
    y_vals = np.asarray(y_vals, dtype=float)
    is_lead = (model == lead)
    lw = 2.8 if is_lead else 1.5
    zl = 5 if is_lead else 2
    zd = 7 if is_lead else 4
    col = model_colors[model]

    for i in range(len(x_pos) - 1):
        cx, cy = smoothstep(x_pos[i], y_vals[i], x_pos[i + 1], y_vals[i + 1])
        ax.plot(cx, cy, color=col, linewidth=lw,
                solid_capstyle='round', zorder=zl)

    if is_lead:
        ax.scatter(x_pos, y_vals, s=95, facecolor=col,
                   edgecolor='#2F4157', linewidth=1.0, zorder=zd)
    else:
        ax.scatter(x_pos, y_vals, s=62, facecolor='#FFFFFF',
                   edgecolor=col, linewidth=1.4, zorder=zd)

# Left-side model labels (aligned with first metric rank)
for y_rank, model in enumerate(left_order, start=1):
    is_lead = (model == lead)
    ax.text(-0.42, y_rank, f'{y_rank}  {model}', ha='right', va='center',
            fontsize=9.5,
            fontweight='bold' if is_lead else 'normal',
            color=model_colors[model])

# Metric labels at bottom
for x, name in zip(x_pos, metrics):
    ax.text(x, 6.75, name, ha='center', va='top',
            fontsize=9.5, color='#334155')

# Right-side model labels (aligned with last metric rank)
for y_rank, model in enumerate(right_order, start=1):
    is_lead = (model == lead)
    ax.text(len(metrics) - 1 + 0.42, y_rank, model, ha='left', va='center',
            fontsize=9.5,
            fontweight='bold' if is_lead else 'normal',
            color=model_colors[model])

# Average-rank column
avg_x = len(metrics) - 1 + 1.42
for y_rank, model in enumerate(right_order, start=1):
    ax.text(avg_x, y_rank, f'{avg_rank[model]:.2f}', ha='center', va='center',
            fontsize=9.5, fontweight='bold', color='#0F172A')

ax.text(avg_x, 0.62, 'Mean\nRank', ha='center', va='center',
        fontsize=8.8, color='#64748B', linespacing=1.1)

# Statistic note
ax.text(len(metrics) - 1 + 1.42, 6.45,
        'Friedman P = 0.004', ha='right', va='center',
        fontsize=8.6, color='#475569', style='italic')

# Axis configuration (inverted rank axis: 1 on top)
ax.set_xlim(-1.15, len(metrics) - 1 + 1.95)
ax.set_ylim(7.05, 0.45)
ax.invert_yaxis()

ax.set_xticks([])
ax.set_yticks([])
ax.grid(False)

for spine in ['top', 'right', 'left', 'bottom']:
    ax.spines[spine].set_visible(False)
ax.set_axisbelow(True)

plt.subplots_adjust(left=0.03, right=0.97, top=0.97, bottom=0.06)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')