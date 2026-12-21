import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import norm
import matplotlib.ticker as ticker

from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

# -------------------------------------------------------------------------
# Font & spine configuration (top-journal white-ground aesthetics)
# -------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei',
    'Noto Sans CJK SC', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['font.size'] = 9.0

# -------------------------------------------------------------------------
# 1. Synthetic data: 供应链韧性恢复与应急库存权衡
#    Residuals of a supply-chain resilience recovery model vs. fitted
#    recovery capacity index (应急库存覆盖能力指数)
# -------------------------------------------------------------------------
np.random.seed(20240517)
N = 240

# Fitted values: recovery capacity index (dimensionless, ~[0.35, 1.15])
x_fit = np.random.normal(0.72, 0.14, N - 4)
x_fit = np.clip(x_fit, 0.38, 1.12)
x_fit = np.concatenate([x_fit, [0.44, 0.63, 0.92, 1.09]])

# Base residuals: slightly heavy-tailed, mild heteroscedastic bump
r_base = np.random.normal(0.0, 0.085, N - 4)
# Inject a light heteroscedastic flare at the upper capacity range
flare = (x_fit[:-4] > 0.85) & (x_fit[:-4] <= 1.12)
r_base[flare] *= 1.35
r_base = np.clip(r_base, -0.22, 0.24)

# Add 4 extreme observations (edge cases in emergency inventory stress tests)
residuals = np.concatenate([r_base, [0.355, -0.272, 0.298, -0.251]])

# -------------------------------------------------------------------------
# 2. Figure layout: 2x2 residual diagnostics grid
# -------------------------------------------------------------------------
fig, axes = plt.subplots(2, 2, figsize=(7.2, 5.1))
fig.subplots_adjust(hspace=0.42, wspace=0.30)

ax_a, ax_b = axes[0, 0], axes[0, 1]
ax_c, ax_d = axes[1, 0], axes[1, 1]

# -------------------------------------------------------------------------
# (a) Residuals vs. Fitted (恢复能力拟合残差散点)
# -------------------------------------------------------------------------
ax_a.axhline(0.0, color=PALETTE[2], lw=0.9, ls='--', alpha=0.85, zorder=1)
ax_a.scatter(
    x_fit, residuals, s=16, color=PALETTE[0], alpha=0.72,
    edgecolors='white', linewidths=0.35, zorder=3, label='观测残差'
)
# Highlight large residuals
outlier_mask = np.abs(residuals) > 0.24
ax_a.scatter(
    x_fit[outlier_mask], residuals[outlier_mask], s=34,
    facecolors='none', edgecolors=PALETTE[4], linewidths=1.1,
    zorder=4, label='|残差| > 0.24'
)
ax_a.set_xlabel('拟合恢复能力指数  (Fitted recovery index)', fontsize=9)
ax_a.set_ylabel('残差  (Residual)', fontsize=9)
ax_a.set_xlim(0.35, 1.15)
ax_a.set_ylim(-0.42, 0.42)
ax_a.xaxis.set_major_locator(ticker.MultipleLocator(0.2))
ax_a.yaxis.set_major_locator(ticker.MultipleLocator(0.15))
ax_a.grid(True, ls='--', lw=0.55, color='#94A3B8', alpha=0.28)
ax_a.set_axisbelow(True)
ax_a.spines['top'].set_visible(False)
ax_a.spines['right'].set_visible(False)
ax_a.legend(loc='upper right', frameon=False, fontsize=8.2, handletextpad=0.4)
ax_a.text(-0.16, 1.04, '(a) 残差-拟合诊断', transform=ax_a.transAxes,
          fontsize=9.5, fontweight='bold', va='bottom')

# -------------------------------------------------------------------------
# (b) Normal Q-Q plot (正态 Q-Q 检验)
# -------------------------------------------------------------------------
r_sorted = np.sort(residuals)
theoretical = norm.ppf((np.arange(1, N + 1) - 0.5) / N)
slope, intercept = np.polyfit(theoretical, r_sorted, 1)
line_x = np.array([theoretical.min() - 0.15, theoretical.max() + 0.15])

ax_b.plot(line_x, slope * line_x + intercept,
          color=PALETTE[2], lw=1.1, ls='--', alpha=0.9, zorder=1,
          label='正态参考线')
ax_b.scatter(theoretical, r_sorted, s=14, color=PALETTE[1], alpha=0.75,
             edgecolors='white', linewidths=0.35, zorder=3, label='样本分位数')
ax_b.set_xlabel('理论分位数  (Theoretical quantile)', fontsize=9)
ax_b.set_ylabel('样本分位数  (Sample quantile)', fontsize=9)
ax_b.set_xlim(line_x[0], line_x[1])
ax_b.set_ylim(-0.42, 0.42)
ax_b.xaxis.set_major_locator(ticker.MultipleLocator(1.0))
ax_b.yaxis.set_major_locator(ticker.MultipleLocator(0.15))
ax_b.grid(True, ls='--', lw=0.55, color='#94A3B8', alpha=0.28)
ax_b.set_axisbelow(True)
ax_b.spines['top'].set_visible(False)
ax_b.spines['right'].set_visible(False)
ax_b.legend(loc='upper left', frameon=False, fontsize=8.2, handletextpad=0.4)
ax_b.text(-0.16, 1.04, '(b) 正态分位数检验', transform=ax_b.transAxes,
          fontsize=9.5, fontweight='bold', va='bottom')

# -------------------------------------------------------------------------
# (c) Residual histogram + normal density (残差分布直方图)
# -------------------------------------------------------------------------
bin_edges = np.linspace(-0.40, 0.40, 24)
counts, bins, _ = ax_c.hist(
    residuals, bins=bin_edges, color=PALETTE[3], alpha=0.55,
    edgecolor='white', linewidth=0.5, zorder=2, label='残差频率'
)
mu_hat, sd_hat = residuals.mean(), residuals.std(ddof=0)
x_dens = np.linspace(-0.40, 0.40, 400)
pdf = norm.pdf(x_dens, mu_hat, sd_hat)
bin_width = bins[1] - bins[0]
ax_c.plot(x_dens, pdf * N * bin_width, color=PALETTE[0], lw=1.3, zorder=3,
          label=f'正态拟合 (σ={sd_hat:.3f})')
ax_c.set_xlabel('标准化残差  (Standardized residual)', fontsize=9)
ax_c.set_ylabel('频数  (Frequency)', fontsize=9)
ax_c.set_xlim(-0.40, 0.40)
ax_c.xaxis.set_major_locator(ticker.MultipleLocator(0.2))
ax_c.grid(True, ls='--', lw=0.55, color='#94A3B8', alpha=0.28)
ax_c.set_axisbelow(True)
ax_c.spines['top'].set_visible(False)
ax_c.spines['right'].set_visible(False)
ax_c.legend(loc='upper right', frameon=False, fontsize=8.2, handletextpad=0.4)
ax_c.text(-0.16, 1.04, '(c) 残差分布特征', transform=ax_c.transAxes,
          fontsize=9.5, fontweight='bold', va='bottom')

# -------------------------------------------------------------------------
# (d) Scale-Location (√|残差| vs. 拟合值)
# -------------------------------------------------------------------------
sqrt_abs = np.sqrt(np.abs(residuals))
ax_d.scatter(
    x_fit, sqrt_abs, s=15, color=PALETTE[5], alpha=0.72,
    edgecolors='white', linewidths=0.35, zorder=3, label='√|残差|'
)
# Local smoothing (binned mean) for reference trend
order = np.argsort(x_fit)
x_sorted_fit = x_fit[order]
y_sorted_sqrt = sqrt_abs[order]
win = max(8, N // 16)
kernel = np.ones(win) / win
trend = np.convolve(y_sorted_sqrt, kernel, mode='same')
ax_d.plot(x_sorted_fit, trend, color=PALETTE[2], lw=1.3, ls='-',
          alpha=0.9, zorder=4, label='局部滑动均值')
ax_d.set_xlabel('拟合恢复能力指数  (Fitted recovery index)', fontsize=9)
ax_d.set_ylabel('√|残差|  (√|Residual|)', fontsize=9)
ax_d.set_xlim(0.35, 1.15)
ax_d.set_ylim(0.0, 0.65)
ax_d.xaxis.set_major_locator(ticker.MultipleLocator(0.2))
ax_d.yaxis.set_major_locator(ticker.MultipleLocator(0.15))
ax_d.grid(True, ls='--', lw=0.55, color='#94A3B8', alpha=0.28)
ax_d.set_axisbelow(True)
ax_d.spines['top'].set_visible(False)
ax_d.spines['right'].set_visible(False)
ax_d.legend(loc='upper left', frameon=False, fontsize=8.2, handletextpad=0.4)
ax_d.text(-0.16, 1.04, '(d) 尺度-位置诊断', transform=ax_d.transAxes,
          fontsize=9.5, fontweight='bold', va='bottom')

# -------------------------------------------------------------------------
# Save
# -------------------------------------------------------------------------
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')