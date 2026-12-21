import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from core.figures.plot_utils import get_palette

# ----------------------------------------------------------------------
# Global style: strict white-ground, top-journal aesthetics
# ----------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9.0
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['figure.facecolor'] = '#FFFFFF'

PALETTE = get_palette('auto')

SPINE_COLOR = '#334155'
INK = '#1F2937'
MUTED = '#4B5563'

np.random.seed(20240417)

# ----------------------------------------------------------------------
# Synthetic data: reservoir flood-control & ecological-flow coefficient
# ----------------------------------------------------------------------
n_spec = 9
spec_idx = np.arange(1, n_spec + 1)
spec_labels = [f'(S{i})' for i in spec_idx]

# Core coefficient = ecological flow guarantee elasticity (dimensionless)
baseline = 0.4120
est = np.array([0.4120, 0.4048, 0.3992, 0.3961, 0.3934, 0.3912, 0.3887, 0.3851, 0.3783])
ci_half = np.array([0.0125, 0.0127, 0.0124, 0.0126, 0.0128, 0.0126, 0.0125, 0.0127, 0.0130])

band_lo, band_hi = baseline * 0.94, baseline * 1.06

# Specification inclusion matrix (rows = controls / fixed effects)
row_names = [
    '入库径流系数', '汛限水位变幅', '泥沙淤积指数', '生态需水下限',
    '水库调度规则', '流域面积', '年份固定效应', '站点固定效应'
]
n_rows = len(row_names)
matrix = np.array([
    [0, 1, 1, 1, 1, 1, 1, 1, 1],
    [0, 0, 1, 1, 1, 1, 1, 1, 1],
    [0, 0, 0, 1, 1, 1, 1, 1, 1],
    [0, 0, 0, 0, 1, 1, 1, 1, 1],
    [0, 0, 0, 0, 0, 1, 1, 1, 1],
    [0, 0, 0, 0, 0, 0, 1, 1, 1],
    [0, 0, 0, 0, 0, 0, 0, 1, 1],
    [0, 0, 0, 0, 0, 0, 0, 0, 1],
])

fit_r2 = ['0.31', '0.34', '0.36', '0.37', '0.38', '0.39', '0.40', '0.41', '0.43']
rel_shift = ['—', '-1.7%', '-3.1%', '-3.9%', '-4.5%', '-5.0%', '-5.7%', '-6.5%', '-8.2%']

# ----------------------------------------------------------------------
# Figure layout
# ----------------------------------------------------------------------
fig = plt.figure(figsize=(7.1, 4.55))
gs = fig.add_gridspec(2, 1, height_ratios=[2.85, 3.30], hspace=0.08)

ax_top = fig.add_subplot(gs[0])
ax_bot = fig.add_subplot(gs[1])

# ----------------------------------------------------------------------
# Top panel: coefficient stability with CI
# ----------------------------------------------------------------------
ax_top.set_axisbelow(True)
ax_top.grid(True, axis='y', linestyle=(0, (3, 3)), linewidth=0.6, color='#CBD5E1', alpha=0.28)

ax_top.axhspan(band_lo, band_hi, color=PALETTE[0], alpha=0.10, zorder=0)
ax_top.axhline(baseline, color=INK, linestyle=(0, (5, 3)), linewidth=0.95, zorder=1)

for i, (x, y, e) in enumerate(zip(spec_idx, est, ci_half), start=1):
    if i == 1:
        col, ms, lw = INK, 5.6, 1.35
    elif i == n_spec:
        col, ms, lw = PALETTE[1], 5.6, 1.35
    else:
        col, ms, lw = PALETTE[0], 4.2, 1.20
    ax_top.errorbar(
        x, y, yerr=e, fmt='o', color=col, ecolor=col,
        markersize=ms, elinewidth=lw, capsize=2.8, capthick=lw,
        markeredgecolor='#FFFFFF', markeredgewidth=0.7, zorder=3
    )

# Significance bracket between (S1) and (S9)
bx1, bx2 = 1.0, float(n_spec)
bar_y = 0.4555
drop_y = 0.4445
ax_top.plot(
    [bx1, bx1, bx2, bx2],
    [drop_y, bar_y, bar_y, drop_y],
    color=SPINE_COLOR, linewidth=0.9, clip_on=False, zorder=4
)
ax_top.text(
    (bx1 + bx2) / 2, bar_y + 0.0028, 'Δ = -8.2%   p = 0.004',
    ha='center', va='bottom', fontsize=8.8, color=INK
)

ax_top.set_xlim(0.45, n_spec + 0.55)
ax_top.set_ylim(0.335, 0.475)
ax_top.set_yticks([0.34, 0.37, 0.40, 0.43, 0.46])
ax_top.set_yticklabels(['0.34', '0.37', '0.40', '0.43', '0.46'], fontsize=8.8)
ax_top.set_xticks(spec_idx)
ax_top.set_xticklabels(spec_labels, fontsize=8.8)
ax_top.tick_params(axis='x', length=0, pad=3)
ax_top.tick_params(axis='y', length=3.5, width=0.8, direction='out', colors=SPINE_COLOR)

ax_top.set_ylabel('生态流量保障弹性系数 θ', fontsize=9.6, labelpad=6, color=INK)

ax_top.spines['top'].set_visible(False)
ax_top.spines['right'].set_visible(False)
ax_top.spines['bottom'].set_visible(False)
ax_top.spines['left'].set_color(SPINE_COLOR)
ax_top.spines['left'].set_linewidth(0.8)

handles_top = [
    Line2D([0], [0], color=PALETTE[0], marker='o', markersize=4.0,
           linewidth=1.1, label='系数估计值 (95% CI)'),
    Patch(facecolor=PALETTE[0], alpha=0.10, edgecolor='none', label='基准 ±6% 区间'),
    Line2D([0], [0], color=INK, linestyle=(0, (5, 3)),
           linewidth=0.95, label='基准模型 (S1)'),
    Line2D([0], [0], color=PALETTE[1], marker='o', markersize=5.0,
           linewidth=0, markeredgecolor='#FFFFFF', label='完全设定 (S9)')
]
ax_top.legend(
    handles=handles_top, loc='lower left', bbox_to_anchor=(-0.015, 1.02),
    ncol=4, frameon=False, fontsize=8.3, handletextpad=0.45, columnspacing=1.05,
    labelcolor=INK
)

# ----------------------------------------------------------------------
# Bottom panel: model specification matrix + fit summaries
# ----------------------------------------------------------------------
y_rows = np.arange(n_rows, 0, -1)
ax_bot.set_axisbelow(True)

for y in y_rows:
    ax_bot.barh(
        y, width=n_spec + 0.42, left=0.52, height=0.82,
        color='#F3F4F6', edgecolor='none', zorder=0
    )

for r_idx, y in enumerate(y_rows):
    for m_idx in range(n_spec):
        x = m_idx + 1
        included = matrix[r_idx, m_idx] == 1
        if not included:
            ax_bot.scatter(x, y, s=13, color='#C9CDD4', zorder=2,
                           edgecolors='none')
        else:
            if x == 1:
                col = INK
            elif x == n_spec:
                col = PALETTE[1]
            else:
                col = PALETTE[0]
            ax_bot.scatter(
                x, y, s=52, color=col, edgecolors='#FFFFFF',
                linewidths=0.7, zorder=3
            )

# Summary rows below the matrix
y_r2 = 0.15
y_rel = -0.70

ax_bot.text(0.40, y_r2, '调整 R²', ha='right', va='center',
            fontsize=8.6, color=MUTED)
ax_bot.text(0.40, y_rel, '相对基准', ha='right', va='center',
            fontsize=8.6, color=MUTED)

for i, (r2_txt, rel_txt) in enumerate(zip(fit_r2, rel_shift), start=1):
    ax_bot.text(i, y_r2, r2_txt, ha='center', va='center',
                fontsize=8.6, color=INK)
    rel_color = PALETTE[1] if i == n_spec else INK
    ax_bot.text(i, y_rel, rel_txt, ha='center', va='center',
                fontsize=8.6, color=rel_color)

ax_bot.set_xlim(0.48, n_spec + 0.55)
ax_bot.set_ylim(-1.20, n_rows + 0.65)
ax_bot.set_yticks(y_rows)
ax_bot.set_yticklabels(row_names, fontsize=9.0, color=INK)
ax_bot.tick_params(axis='y', length=0, pad=5)
ax_bot.set_xticks([])

for sp in ax_bot.spines.values():
    sp.set_visible(False)

plt.subplots_adjust(left=0.205, right=0.975, top=0.885, bottom=0.035)
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')