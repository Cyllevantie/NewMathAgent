import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
from core.figures.plot_utils import get_palette

# -------------------------------------------------------------------------
# 0. Reproducibility & global style
# -------------------------------------------------------------------------
np.random.seed(20240517)

plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC',
    'WenQuanYi Micro Hei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9.5
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.major.width'] = 0.8
plt.rcParams['ytick.major.width'] = 0.8

PALETTE = get_palette('auto')

SPINE_COLOR = '#334155'
TEXT_COLOR = '#1F2937'
GRID_COLOR = '#94A3B8'

# -------------------------------------------------------------------------
# 1. Synthetic placebo-test data: 流域水库防洪与生态流量评估
#    (Placebo permutation of 生态调度事件 on 水库防洪调度效益指标)
# -------------------------------------------------------------------------
n_perm = 1000
n_cascade = 86                      # 流域梯级水库数量

# Placebo coefficients (permuted ecological flow release dummy -> flood-control index)
placebo_coef = (
    0.68 * np.random.normal(0.0, 0.031, n_perm)
    + 0.32 * np.random.normal(0.004, 0.058, n_perm)
)

# true estimated effect on the observed (unpermuted) assignment
true_effect = 0.186

# Kernel density estimate of the placebo distribution
kde_x = np.linspace(placebo_coef.min() - 0.04, placebo_coef.max() + 0.04, 400)
kde = stats.gaussian_kde(placebo_coef, bw_method=0.28)
kde_y = kde(kde_x)

# Two-sided permutation p-value (empirical tail)
p_value = np.mean(np.abs(placebo_coef) >= abs(true_effect))

# -------------------------------------------------------------------------
# 2. Figure & axes
# -------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.9, 4.3))
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

# -------------------------------------------------------------------------
# 3. Placebo coefficient histogram (thin bars, layered behind KDE)
# -------------------------------------------------------------------------
bins = np.linspace(placebo_coef.min() - 0.02, placebo_coef.max() + 0.02, 40)
counts, edges, _ = ax.hist(
    placebo_coef, bins=bins, density=True,
    color=PALETTE[0], alpha=0.28,
    edgecolor=PALETTE[0], linewidth=0.45, zorder=2,
    label='置换估计值分布 (n = 1,000)'
)

# Kernel density curve on top
ax.plot(
    kde_x, kde_y, color=PALETTE[0], linewidth=1.7,
    zorder=4, label='核密度拟合曲线'
)

# Mean of placebo distribution
ax.axvline(
    np.mean(placebo_coef), color=PALETTE[1], linewidth=1.1,
    linestyle='--', zorder=3,
    label=f'安慰剂均值 = {np.mean(placebo_coef):.3f}'
)

# True estimated effect
ax.axvline(
    true_effect, color=PALETTE[2], linewidth=1.6,
    linestyle='-', zorder=5,
    label=f'真实估计效应 = {true_effect:.3f}'
)

# Reference zero line
ax.axvline(0.0, color=SPINE_COLOR, linewidth=0.7, alpha=0.55, zorder=1)

# Annotation of permutation p-value
ax.text(
    true_effect + 0.008, ax.get_ylim()[1] * 0.92,
    f'$p_{{\\mathrm{{perm}}}} = {p_value:.3f}$',
    color=PALETTE[2], fontsize=9.5, va='top', ha='left'
)

# -------------------------------------------------------------------------
# 4. Axis cosmetics
# -------------------------------------------------------------------------
ax.set_xlabel('安慰剂处理效应系数（生态流量调度 → 防洪效益指标）', fontsize=9.8, color=TEXT_COLOR)
ax.set_ylabel('概率密度', fontsize=9.8, color=TEXT_COLOR)

ax.set_xlim(kde_x.min(), kde_x.max())
ax.set_ylim(0, kde_y.max() * 1.18)

ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color(SPINE_COLOR)
ax.spines['bottom'].set_color(SPINE_COLOR)
ax.spines['left'].set_linewidth(0.8)
ax.spines['bottom'].set_linewidth(0.8)

ax.tick_params(axis='both', colors=TEXT_COLOR, labelsize=8.8, length=3.2, width=0.8)

ax.grid(True, linestyle='--', linewidth=0.55, color=GRID_COLOR, alpha=0.28)
ax.set_axisbelow(True)

# Frameless legend
leg = ax.legend(
    loc='upper left', frameon=False, fontsize=8.6,
    handlelength=1.6, labelspacing=0.45
)
for txt in leg.get_texts():
    txt.set_color(TEXT_COLOR)

fig.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')