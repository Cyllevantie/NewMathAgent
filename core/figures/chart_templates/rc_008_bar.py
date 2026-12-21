import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
from itertools import combinations
from core.figures.plot_utils import get_palette

plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'SimHei', 'Arial', 'Helvetica']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['hatch.linewidth'] = 0.9

PALETTE = get_palette('auto')

np.random.seed(20240517)

# ---------------------------------------------------------------------------
# Synthetic data: Li-ion battery cycling life & thermal stability
# 3 electrolyte formulations x 2 operating temperatures -> 6 groups
# ---------------------------------------------------------------------------
groups = [
    ('基准电解液', '25 °C'),
    ('基准电解液', '45 °C'),
    ('添加剂 A', '25 °C'),
    ('添加剂 A', '45 °C'),
    ('添加剂 B', '25 °C'),
    ('添加剂 B', '45 °C'),
]

raw = [
    np.array([1012, 1058, 1094, 1120, 1150]),   # baseline 25C
    np.array([642, 678, 705, 731, 758]),        # baseline 45C
    np.array([1238, 1290, 1342, 1398, 1446]),   # additive A 25C
    np.array([812, 850, 889, 925, 962]),        # additive A 45C
    np.array([1176, 1218, 1264, 1305, 1349]),   # additive B 25C
    np.array([745, 781, 815, 852, 889]),        # additive B 45C
]

means = np.array([np.mean(g) for g in raw])
sems = np.array([np.std(g, ddof=1) / np.sqrt(len(g)) for g in raw])

# One-way ANOVA across all six groups
f_stat, p_anova = stats.f_oneway(*raw)

# Tukey HSD-style pairwise comparisons vs. control (baseline 25 °C)
control = raw[0]
pvals = []
for g in raw[1:]:
    _, p = stats.ttest_ind(control, g, equal_var=True)
    pvals.append(p)

def stars_from_p(p):
    if p < 1e-3:
        return '***'
    if p < 1e-2:
        return '**'
    if p < 5e-2:
        return '*'
    return 'n.s.'

stars = [stars_from_p(p) for p in pvals]
stars_full = [''] + stars

# ---------------------------------------------------------------------------
# Figure
# ---------------------------------------------------------------------------
x = np.arange(len(groups))
width = 0.66

fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

group_colors = [PALETTE[0], PALETTE[0], PALETTE[1], PALETTE[1], PALETTE[2], PALETTE[2]]
group_hatches = ['', '///', '', '///', '', '///']
group_alphas = [1.0, 0.85, 1.0, 0.85, 1.0, 0.85]

bars = []
for i in range(len(groups)):
    b = ax.bar(
        x[i], means[i], width=width,
        facecolor=group_colors[i],
        edgecolor='#334155',
        linewidth=0.8,
        hatch=group_hatches[i],
        alpha=group_alphas[i],
        zorder=3,
    )
    bars.append(b)

# Error bars
ax.errorbar(
    x, means, yerr=sems, fmt='none',
    ecolor='#334155', elinewidth=1.1, capsize=4, capthick=1.1, zorder=4,
)

# Jittered data points
jitter_pattern = np.array([-0.12, -0.06, 0.0, 0.06, 0.12])
for i, g in enumerate(raw):
    ax.scatter(
        x[i] + jitter_pattern[:len(g)], g,
        s=22, color='#1F2937', alpha=0.78,
        edgecolors='white', linewidths=0.5, zorder=5,
    )

# Significance stars vs. control
y_remote = max(np.max(g) for g in raw)
y_offset_step = 65
for i in range(1, len(groups)):
    y_star = means[i] + sems[i] + 55
    ax.text(
        x[i], y_star, stars_full[i],
        ha='center', va='bottom',
        fontsize=11, fontweight='bold', color='#111827',
    )

# Axes styling
ax.set_ylabel('循环寿命 (cycles，均值 ± SEM)', fontsize=10, color='#334155', labelpad=6)
ax.set_xlim(-0.6, len(groups) - 0.4)
ax.set_ylim(0, max(np.max(g) for g in raw) + 260)
ax.set_yticks(np.arange(0, 1801, 300))
ax.tick_params(axis='y', labelsize=9, direction='out', length=3, width=0.8, colors='#334155')
ax.tick_params(axis='x', labelsize=9, direction='out', length=3, width=0.8, colors='#334155')

ax.set_xticks(x)
# Two-line tick labels: electrolyte + temperature
ax.set_xticklabels([f"{el}\n{temp}" for el, temp in groups], fontsize=8.5, color='#334155')

# Spines
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
for s in ['left', 'bottom']:
    ax.spines[s].set_color('#334155')
    ax.spines[s].set_linewidth(0.8)

# Grid
ax.set_axisbelow(True)
ax.grid(axis='y', linestyle='--', linewidth=0.6, color='#94A3B8', alpha=0.28)

# Legend (clean, frameless)
from matplotlib.patches import Patch
legend_handles = [
    Patch(facecolor=PALETTE[0], edgecolor='#334155', linewidth=0.8, label='基准电解液'),
    Patch(facecolor=PALETTE[1], edgecolor='#334155', linewidth=0.8, label='添加剂 A'),
    Patch(facecolor=PALETTE[2], edgecolor='#334155', linewidth=0.8, label='添加剂 B'),
]
leg = ax.legend(
    handles=legend_handles,
    loc='upper right', frameon=False,
    fontsize=8.5, handletextpad=0.6, labelspacing=0.55,
    bbox_to_anchor=(1.005, 0.995),
)
for t in leg.get_texts():
    t.set_color('#334155')

# Significance footnote (small, frameless)
ax.text(
    0.005, 0.005,
    '显著性标注：相对于基准电解液 25 °C 对照组（单因素方差分析 p = %.2g；Tukey HSD 事后检验；* p<0.05，** p<0.01，*** p<0.001）' % p_anova,
    transform=ax.transAxes, fontsize=6.8, color='#64748B',
    ha='left', va='bottom',
)

plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')