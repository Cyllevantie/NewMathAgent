import numpy as np
import matplotlib.pyplot as plt
from scipy import stats
from core.figures.plot_utils import get_palette

plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC',
    'PingFang SC', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')
rng = np.random.default_rng(2024)

# ---- Synthetic data: 高速铁路客流预测与准点率诊断 ----
# 三组：基准模型 / 时序增强 / 融合诊断（准点率 %）
baseline = np.clip(rng.normal(loc=86.4, scale=1.9, size=34), 80.5, 90.2)
temporal = np.clip(rng.normal(loc=91.8, scale=1.5, size=34), 87.0, 95.5)
fusion = np.clip(rng.normal(loc=94.6, scale=1.2, size=34), 90.8, 97.8)

groups = ['基准模型', '时序增强', '融合诊断']
datasets = [baseline, temporal, fusion]
means = [d.mean() for d in datasets]
sems = [d.std(ddof=1) / np.sqrt(len(d)) for d in datasets]

# ---- One-way ANOVA + Tukey HSD ----
f_stat, p_anova = stats.f_oneway(*datasets)
try:
    from statsmodels.stats.multicomp import pairwise_tukeyhsd
    _all = np.concatenate(datasets)
    _lab = np.concatenate([[g] * len(d) for g, d in zip(groups, datasets)])
    tukey = pairwise_tukeyhsd(_all, _lab, alpha=0.05)
    tukey_pairs = {}
    for row in tukey.summary().data[1:]:
        key = (row[0], row[1])
        tukey_pairs[key] = float(row[3])
except Exception:
    tukey_pairs = {}

def _p_to_stars(p):
    if p < 0.001:
        return '***'
    if p < 0.01:
        return '**'
    if p < 0.05:
        return '*'
    return 'ns'

def _tukey_p(i, j):
    a, b = groups[i], groups[j]
    if (a, b) in tukey_pairs:
        return tukey_pairs[(a, b)]
    if (b, a) in tukey_pairs:
        return tukey_pairs[(b, a)]
    # fallback: Welch t-test
    return stats.ttest_ind(datasets[i], datasets[j], equal_var=False).pvalue

p_pairs = {
    (0, 1): _tukey_p(0, 1),
    (1, 2): _tukey_p(1, 2),
    (0, 2): _tukey_p(0, 2),
}

# ---- Figure ----
fig, ax = plt.subplots(figsize=(6.6, 4.3), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

x_pos = np.arange(len(groups))
bar_width = 0.60

# Bars (light fill via palette with alpha, crisp edge)
for i, (x, m, s) in enumerate(zip(x_pos, means, sems)):
    ax.bar(
        x, m, width=bar_width,
        facecolor=PALETTE[i], alpha=0.22,
        edgecolor=PALETTE[i], linewidth=1.6,
        zorder=2, label=groups[i]
    )
    ax.errorbar(
        x, m, yerr=s, fmt='none',
        ecolor='#334155', elinewidth=1.0, capsize=3.5, capthick=1.0, zorder=4
    )

# Jittered scatter
for i, (x, d) in enumerate(zip(x_pos, datasets)):
    jitter = rng.uniform(-0.16, 0.16, size=len(d))
    ax.scatter(
        x + jitter, d,
        color=PALETTE[i], s=17, alpha=0.88,
        edgecolors='white', linewidths=0.35, zorder=5
    )

# Significance brackets
y_top = max(np.max(d) for d in datasets)
span = y_top - min(np.min(d) for d in datasets)
step = span * 0.10
brackets = [
    (0, 1, y_top + step * 1.2, _p_to_stars(p_pairs[(0, 1)])),
    (1, 2, y_top + step * 1.2, _p_to_stars(p_pairs[(1, 2)])),
    (0, 2, y_top + step * 2.6, _p_to_stars(p_pairs[(0, 2)])),
]

for x1, x2, yb, stars in brackets:
    ax.plot([x1, x1, x2, x2], [yb - step * 0.35, yb, yb, yb - step * 0.35],
            color='#334155', linewidth=1.0, zorder=6)
    ax.text((x1 + x2) / 2, yb + step * 0.15, stars,
            ha='center', va='bottom', fontsize=11, color='#1e293b', zorder=7)

# Axis labels & limits
ax.set_ylabel('列车准点率 (%)', fontsize=10.5, color='#1e293b', labelpad=8)
ax.set_xlabel('客流预测模型方案', fontsize=10.5, color='#1e293b', labelpad=8)
ax.set_xticks(x_pos)
ax.set_xticklabels(groups, fontsize=10, color='#1e293b')
ax.set_yticks([80, 85, 90, 95, 100])
ax.tick_params(axis='y', labelsize=9.5, colors='#1e293b')
ax.tick_params(axis='x', labelsize=10, colors='#1e293b')

ax.set_xlim(-0.55, len(groups) - 0.45)
ax.set_ylim(78, y_top + step * 3.8)

# Grid & spines
ax.yaxis.grid(True, linestyle='--', linewidth=0.55, color='#94a3b8', alpha=0.28)
ax.set_axisbelow(True)
for side in ('top', 'right'):
    ax.spines[side].set_visible(False)
for side in ('left', 'bottom'):
    ax.spines[side].set_color('#334155')
    ax.spines[side].set_linewidth(0.8)
ax.tick_params(axis='both', which='major', direction='out', length=3.2, width=0.8, colors='#334155')

# Legend
ax.legend(
    loc='lower right', frameon=False, fontsize=9,
    handlelength=1.2, labelspacing=0.5
)

ax.annotate(
    f'单因素方差分析: F = {f_stat:.2f}, p = {p_anova:.3g}；括号为 Tukey HSD 显著性',
    xy=(0.01, 0.02), xycoords='axes fraction',
    fontsize=8.2, color='#475569'
)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')