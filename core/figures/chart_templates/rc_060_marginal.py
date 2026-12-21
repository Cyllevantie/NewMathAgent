import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from core.figures.plot_utils import get_palette

plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC',
    'PingFang SC', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')
np.random.seed(20240617)

fig = plt.figure(figsize=(7.2, 4.5), dpi=150, facecolor='white')
gs = gridspec.GridSpec(
    2, 2,
    height_ratios=[3.4, 1.0],
    width_ratios=[1.0, 1.0],
    hspace=0.12,
    wspace=0.28
)

ax_a = fig.add_subplot(gs[0, 0])
ax_a_hist = fig.add_subplot(gs[1, 0], sharex=ax_a)

ax_b = fig.add_subplot(gs[0, 1])
ax_b_hist = fig.add_subplot(gs[1, 1], sharex=ax_b)

# ==========================================
# Panel (a): Marginal Effect of Wake Deficit on Power Gain
# ==========================================
c0 = PALETTE[0]
c1 = PALETTE[1]
c2 = PALETTE[2]
c3 = PALETTE[3]

u_a = np.linspace(0.02, 0.92, 220)
me_a = 0.86 - 1.42 * u_a
ci_a = 0.24 + 0.10 * (u_a - 0.45) ** 2

ax_a.fill_between(
    u_a, me_a - ci_a, me_a + ci_a,
    color=c0, alpha=0.16, edgecolor='none', zorder=1
)
ax_a.plot(u_a, me_a, color=c0, linewidth=2.0, zorder=3)
ax_a.axhline(0.0, color='#475569', linewidth=1.0, zorder=2)

for vx, lbl in [(0.52, '临界 0.52'), (0.68, '转折 0.68')]:
    ax_a.axvline(
        vx, color='#64748b', linestyle='--',
        linewidth=1.0, dashes=(4, 2.5), zorder=2
    )
    ax_a.text(
        vx, 1.02, lbl, ha='center', va='bottom',
        fontsize=8.5, color='#334155'
    )

mx = np.array([0.18, 0.42, 0.66])
my = np.array([0.60, 0.26, -0.07])
myerr = np.array([0.09, 0.08, 0.09])

ax_a.errorbar(
    mx, my, yerr=myerr, fmt='o',
    color='#1e293b', ecolor='#1e293b',
    elinewidth=1.0, capsize=3.0, capthick=1.0,
    markerfacecolor='white', markeredgecolor='#1e293b',
    markeredgewidth=1.1, markersize=6.5, zorder=5
)

ax_a.set_ylabel('尾流损失对发电增益的边际效应', fontsize=10, labelpad=6, color='#1e293b')
ax_a.set_ylim(-0.80, 1.15)
ax_a.set_xlim(0.0, 0.95)
ax_a.set_yticks([-0.75, -0.50, -0.25, 0.00, 0.25, 0.50, 0.75, 1.00])
ax_a.set_yticklabels(
    ['-0.75', '-0.50', '-0.25', '0.00', '0.25', '0.50', '0.75', '1.00'],
    fontsize=8.5, color='#334155'
)
ax_a.tick_params(axis='y', length=3.0, width=0.8, color='#64748b')
ax_a.tick_params(axis='x', bottom=False, labelbottom=False)

ax_a.spines['top'].set_visible(False)
ax_a.spines['right'].set_visible(False)
ax_a.spines['bottom'].set_visible(False)
ax_a.spines['left'].set_linewidth(0.8)
ax_a.spines['left'].set_color('#334155')
ax_a.spines['left'].set_bounds(-0.75, 1.00)
ax_a.grid(axis='y', linestyle='--', linewidth=0.6, alpha=0.28, color='#94a3b8')
ax_a.set_axisbelow(True)

ax_a.text(
    -0.10, 1.06, r'(a) 边际效应 $\beta_{\mathrm{int}}=-1.38^{***}$',
    transform=ax_a.transAxes, fontsize=10.5,
    fontweight='bold', color='#0f172a', ha='left', va='bottom'
)

# Histogram of moderator distribution
edges_a = np.linspace(0.02, 0.92, 28)
centers_a = 0.5 * (edges_a[:-1] + edges_a[1:])
heights_a = np.exp(-0.5 * ((centers_a - 0.48) / 0.24) ** 2)
heights_a *= (0.85 + 0.15 * np.cos(6.0 * centers_a))
heights_a = heights_a / heights_a.max()

ax_a_hist.fill_between(
    edges_a,
    np.append(heights_a, heights_a[-1]),
    step='post', color=c0, alpha=0.55, edgecolor='none'
)
ax_a_hist.step(
    edges_a, np.append(heights_a, heights_a[-1]),
    where='post', color=c0, linewidth=1.0
)

ax_a_hist.set_xlim(0.0, 0.95)
ax_a_hist.set_ylim(0, 1.10)
ax_a_hist.set_yticks([])
ax_a_hist.set_xticks([0.2, 0.4, 0.6, 0.8])
ax_a_hist.set_xticklabels(['0.2', '0.4', '0.6', '0.8'], fontsize=8.5, color='#334155')
ax_a_hist.tick_params(axis='x', length=3.0, width=0.8, color='#64748b', pad=3)
ax_a_hist.set_xlabel('尾流损失系数 $W_d$（无量纲）', fontsize=10, labelpad=5, color='#1e293b')

for sp in ['top', 'right', 'left', 'bottom']:
    ax_a_hist.spines[sp].set_visible(False)

# ==========================================
# Panel (b): Predicted Gain vs Tilt/Direction
# ==========================================
v_b = np.linspace(-1.8, 1.8, 200)
base = 3.15
slope_lo = 0.82
slope_mid = 0.35
slope_hi = -0.14
se_b = np.sqrt(0.09**2 + (0.10 * v_b) ** 2)

y_lo = base + slope_lo * v_b
y_mid = base + slope_mid * v_b
y_hi = base + slope_hi * v_b

ax_b.fill_between(v_b, y_lo - se_b, y_lo + se_b, color=c1, alpha=0.14, edgecolor='none')
ax_b.fill_between(v_b, y_mid - se_b, y_mid + se_b, color=c2, alpha=0.14, edgecolor='none')
ax_b.fill_between(v_b, y_hi - se_b, y_hi + se_b, color=c3, alpha=0.14, edgecolor='none')

ax_b.plot(v_b, y_lo, color=c1, linewidth=1.9, label='弱湍流阈值')
ax_b.plot(v_b, y_mid, color=c2, linewidth=1.9, label='中等湍流阈值')
ax_b.plot(v_b, y_hi, color=c3, linewidth=1.9, label='强湍流阈值')

ax_b.text(1.85, y_lo[-1] + 0.15, '+0.82***', fontsize=8.5, color=c1, ha='left', va='center')
ax_b.text(1.85, y_mid[-1] + 0.05, '+0.35***', fontsize=8.5, color=c2, ha='left', va='center')
ax_b.text(1.85, y_hi[-1] - 0.10, '-0.14**', fontsize=8.5, color=c3, ha='left', va='center')

ax_b.set_ylabel('预测发电增益 G (%)', fontsize=10, labelpad=6, color='#1e293b')
ax_b.set_ylim(1.0, 5.6)
ax_b.set_xlim(-2.0, 2.9)
ax_b.set_yticks([1, 2, 3, 4, 5])
ax_b.set_yticklabels(['1', '2', '3', '4', '5'], fontsize=8.5, color='#334155')
ax_b.tick_params(axis='y', length=3.0, width=0.8, color='#64748b')
ax_b.tick_params(axis='x', bottom=False, labelbottom=False)

ax_b.spines['top'].set_visible(False)
ax_b.spines['right'].set_visible(False)
ax_b.spines['bottom'].set_visible(False)
ax_b.spines['left'].set_linewidth(0.8)
ax_b.spines['left'].set_color('#334155')
ax_b.spines['left'].set_bounds(1, 5)
ax_b.grid(axis='y', linestyle='--', linewidth=0.6, alpha=0.28, color='#94a3b8')
ax_b.set_axisbelow(True)

ax_b.legend(
    loc='upper left', frameon=False, fontsize=8.2,
    handlelength=1.6, handletextpad=0.6, labelspacing=0.35,
    bbox_to_anchor=(0.02, 0.98)
)

ax_b.text(
    -0.10, 1.06, '(b) 情境预测 n = 1,280',
    transform=ax_b.transAxes, fontsize=10.5,
    fontweight='bold', color='#0f172a', ha='left', va='bottom'
)

# Distribution of wind direction deviation
edges_b = np.linspace(-1.8, 1.8, 26)
centers_b = 0.5 * (edges_b[:-1] + edges_b[1:])
heights_b = np.exp(-0.5 * (centers_b / 0.62) ** 2)
heights_b *= (0.90 + 0.10 * np.sin(4.0 * centers_b))
heights_b = heights_b / heights_b.max()

ax_b_hist.fill_between(
    edges_b,
    np.append(heights_b, heights_b[-1]),
    step='post', color=c1, alpha=0.55, edgecolor='none'
)
ax_b_hist.step(
    edges_b, np.append(heights_b, heights_b[-1]),
    where='post', color=c1, linewidth=1.0
)

ax_b_hist.set_xlim(-2.0, 1.8)
ax_b_hist.set_ylim(0, 1.10)
ax_b_hist.set_yticks([])
ax_b_hist.set_xticks([-1.5, -0.5, 0.5, 1.5])
ax_b_hist.set_xticklabels(['-1.5', '-0.5', '0.5', '1.5'], fontsize=8.5, color='#334155')
ax_b_hist.tick_params(axis='x', length=3.0, width=0.8, color='#64748b', pad=3)
ax_b_hist.set_xlabel('风向偏角 $\\Delta\\theta$（标准化）', fontsize=10, labelpad=5, color='#1e293b')

for sp in ['top', 'right', 'left', 'bottom']:
    ax_b_hist.spines[sp].set_visible(False)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')