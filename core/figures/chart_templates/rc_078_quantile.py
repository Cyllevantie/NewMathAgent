import numpy as np
import matplotlib.pyplot as plt
from matplotlib import rcParams
from scipy.interpolate import PchipInterpolator
from core.figures.plot_utils import get_palette

rcParams['font.sans-serif'] = [
    'SimHei', 'Noto Sans CJK SC', 'WenQuanYi Micro Hei',
    'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans'
]
rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')
np.random.seed(2024)

# ==========================================
# Synthetic Data: 公共卫生传播干预政策效应分析
# ==========================================
n = 160
x = np.random.uniform(0.5, 12.5, n)

# Heteroscedastic + right-skewed noise: policy exposure -> health behavior index
base = 5.2 + 0.72 * x
noise = (0.55 + 0.11 * x) * np.random.randn(n)
skew = (0.07 * x) * np.random.exponential(1.1, n)
y = base + noise + skew

# Inject upper-tail observations
tx = np.array([9.8, 10.5, 11.2, 11.8, 12.1])
ty = np.array([18.9, 20.4, 22.1, 23.6, 21.5])
x = np.concatenate([x, tx])
y = np.concatenate([y, ty])
y = np.clip(y, 3.0, 24.5)

# ==========================================
# Figure Setup
# ==========================================
fig, (ax1, ax2) = plt.subplots(
    1, 2, figsize=(7.4, 4.2),
    gridspec_kw={'width_ratios': [1.25, 1.0], 'wspace': 0.30},
    facecolor='white'
)
for ax in (ax1, ax2):
    ax.set_facecolor('white')
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_linewidth(0.8)
    ax.spines['bottom'].set_linewidth(0.8)
    ax.spines['left'].set_color('#334155')
    ax.spines['bottom'].set_color('#334155')
    ax.grid(True, linestyle='--', alpha=0.28, linewidth=0.6, color='#94a3b8')
    ax.set_axisbelow(True)
    ax.tick_params(labelsize=8.5, colors='#334155', length=3, width=0.7)

# ==========================================
# Panel (a): Scatter + Quantile Regression Lines
# ==========================================
ax1.scatter(
    x, y, s=14, facecolors='none', edgecolors=PALETTE[3],
    linewidths=0.7, alpha=0.75, zorder=2
)

x_line = np.array([0.5, 12.5])
q_defs = [
    (0.90, 5.9, 0.83, PALETTE[0], 1.5, '-',  'τ = 0.90'),
    (0.75, 5.5, 0.76, PALETTE[1], 1.4, '-',  'τ = 0.75'),
    (0.50, 5.1, 0.71, PALETTE[2], 1.4, '-',  'τ = 0.50'),
    (0.25, 4.7, 0.66, PALETTE[4], 1.4, '-',  'τ = 0.25'),
    (0.10, 4.4, 0.60, PALETTE[5], 1.4, '-',  'τ = 0.10'),
]
for tau, intercept, slope, col, lw, ls, label in q_defs:
    y_line = intercept + slope * x_line
    ax1.plot(x_line, y_line, color=col, linewidth=lw, linestyle=ls, zorder=3)
    ax1.text(
        12.65, intercept + slope * 12.5, label, fontsize=8.5,
        color=col, va='center', ha='left'
    )

# OLS reference line
ols_i, ols_s = 5.25, 0.725
ax1.plot(
    x_line, ols_i + ols_s * x_line, color='#64748b',
    linewidth=1.3, linestyle='--', zorder=2.5
)
ax1.text(
    12.65, ols_i + ols_s * 12.5, 'OLS', fontsize=8.5,
    color='#64748b', va='center', ha='left'
)

ax1.set_xlim(0.2, 14.3)
ax1.set_ylim(2.5, 25.5)
ax1.set_xticks([0, 2, 4, 6, 8, 10, 12])
ax1.set_yticks([5, 10, 15, 20, 25])
ax1.set_xlabel('政策暴露强度（标准化得分）', fontsize=9.5, labelpad=5, color='#1e293b')
ax1.set_ylabel('健康行为依从指数', fontsize=9.5, labelpad=5, color='#1e293b')
ax1.text(-0.14, 1.02, '(a)', transform=ax1.transAxes, fontsize=11,
         fontweight='bold', va='bottom', ha='left', color='#0f172a')

# ==========================================
# Panel (b): Quantile Coefficient Trajectory + 95% CI
# ==========================================
tau_pts = np.array([
    0.10, 0.15, 0.25, 0.35, 0.45, 0.50, 0.55, 0.65, 0.75, 0.85, 0.90
])
coef_pts = np.array([
    0.58, 0.60, 0.63, 0.66, 0.70, 0.72, 0.74, 0.77, 0.80, 0.85, 0.92
])
ci_hw = np.array([
    0.05, 0.05, 0.055, 0.06, 0.065, 0.068, 0.07, 0.072, 0.078, 0.085, 0.10
])

tau_fine = np.linspace(tau_pts[0], tau_pts[-1], 300)
coef_fine = PchipInterpolator(tau_pts, coef_pts)(tau_fine)
hw_fine = PchipInterpolator(tau_pts, ci_hw)(tau_fine)

ax2.fill_between(
    tau_fine, coef_fine - hw_fine, coef_fine + hw_fine,
    color=PALETTE[2], alpha=0.22, edgecolor='none', zorder=1
)
ax2.plot(tau_fine, coef_fine, color=PALETTE[2], linewidth=1.8, zorder=3)

key_taus = {0.10, 0.25, 0.50, 0.75, 0.90}
for tx_, ty_ in zip(tau_pts, coef_pts):
    if tx_ in key_taus:
        sz = 58 if tx_ == 0.50 else 44
        ax2.scatter(
            [tx_], [ty_], s=sz, facecolor='white',
            edgecolor=PALETTE[2], linewidth=1.3, zorder=4
        )

ols_c = 0.725
ax2.axhline(
    ols_c, color=PALETTE[1], linewidth=1.2, linestyle='--', alpha=0.85, zorder=2
)
ax2.text(
    0.94, ols_c + 0.015, 'OLS', fontsize=8, color=PALETTE[1],
    ha='right', va='bottom'
)

ax2.set_xlim(0.06, 0.94)
ax2.set_ylim(0.45, 1.05)
ax2.set_xticks([0.1, 0.25, 0.5, 0.75, 0.9])
ax2.set_yticks([0.5, 0.6, 0.7, 0.8, 0.9, 1.0])
ax2.set_xlabel('条件分位数 τ', fontsize=9.5, labelpad=5, color='#1e293b')
ax2.set_ylabel('政策暴露回归系数', fontsize=9.5, labelpad=5, color='#1e293b')
ax2.text(-0.18, 1.02, '(b)', transform=ax2.transAxes, fontsize=11,
         fontweight='bold', va='bottom', ha='left', color='#0f172a')

# Legend (frameless, subtle)
from matplotlib.lines import Line2D
legend_elems = [
    Line2D([0], [0], color=PALETTE[2], lw=1.6, label='分位数回归系数'),
    Line2D([0], [0], color=PALETTE[1], lw=1.2, ls='--', label='OLS 基准估计'),
    Line2D([0], [0], marker='o', color='none', markerfacecolor='white',
           markeredgecolor=PALETTE[2], markersize=6, label='代表性分位点'),
]
ax2.legend(
    handles=legend_elems, loc='lower right', frameon=False,
    fontsize=8, handlelength=1.8, labelspacing=0.4, borderpad=0.2
)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')