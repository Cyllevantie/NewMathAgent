import matplotlib.pyplot as plt
import numpy as np
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------------------
# Font & style configuration
# ---------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC', 'PingFang SC',
    'Heiti TC', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')

np.random.seed(2025)

# ---------------------------------------------------------------------------
# Synthetic data: dynamic event-study coefficients on supply-chain resilience
# ---------------------------------------------------------------------------
# Event time t = -6 ... +8 (t = 0 is the emergency-inventory policy shock)
t_pre = np.arange(-6, 0)
t_post = np.arange(0, 9)

# Pre-shock coefficients: flat, statistically indistinguishable from zero
beta_pre = np.array([0.012, -0.019, 0.008, -0.024, 0.011, -0.006])
se_pre = np.array([0.041, 0.044, 0.039, 0.043, 0.040, 0.038])

# Post-shock coefficients: gradual resilience build-up then plateau
beta_post = np.array([0.071, 0.158, 0.263, 0.318, 0.352, 0.371, 0.365, 0.358, 0.349])
se_post = np.array([0.037, 0.040, 0.042, 0.045, 0.047, 0.048, 0.049, 0.050, 0.051])

# ---------------------------------------------------------------------------
# Figure setup
# ---------------------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 4.3), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

x_min, x_max = -6.8, 9.6
y_min, y_max = -0.20, 0.56

# Subtle background bands marking pre / post windows
ax.axvspan(x_min, -0.5, color=PALETTE[0], alpha=0.05, lw=0, zorder=0)
ax.axvspan(-0.5, x_max, color=PALETTE[1], alpha=0.05, lw=0, zorder=0)

# Reference lines
ax.axhline(0.0, color='#475569', lw=0.9, ls='--', zorder=1)
ax.axvline(-0.5, color='#64748B', lw=1.0, ls='--', zorder=1)

# Horizontal post-shock average band + mean line
post_mean = float(np.average(beta_post, weights=1.0 / (se_post ** 2)))
band_low, band_high = 0.912 * post_mean, 1.088 * post_mean
ax.fill_between(
    [-0.5, x_max], band_low, band_high,
    color=PALETTE[1], alpha=0.14, lw=0, zorder=1
)
ax.plot([-0.5, x_max], [post_mean, post_mean],
        color=PALETTE[1], lw=1.3, ls=':', zorder=2)

# ---------------------------------------------------------------------------
# Plot pre-shock points (hollow markers)
# ---------------------------------------------------------------------------
for xi, yi, ei in zip(t_pre, beta_pre, se_pre):
    ax.errorbar(
        xi, yi, yerr=1.96 * ei, fmt='o',
        mfc='white', mec=PALETTE[0], mew=1.3, ms=6.0,
        ecolor=PALETTE[0], elinewidth=1.1, capsize=2.8, capthick=0.9,
        zorder=4
    )

# ---------------------------------------------------------------------------
# Plot post-shock points (filled markers)
# ---------------------------------------------------------------------------
for xi, yi, ei in zip(t_post, beta_post, se_post):
    ax.errorbar(
        xi, yi, yerr=1.96 * ei, fmt='o',
        mfc=PALETTE[1], mec=PALETTE[1], mew=1.2, ms=6.4,
        ecolor=PALETTE[1], elinewidth=1.2, capsize=2.8, capthick=0.9,
        zorder=4
    )

# ---------------------------------------------------------------------------
# Significance stars above post-shock estimates (z = beta / se)
# ---------------------------------------------------------------------------
for xi, yi, ei in zip(t_post, beta_post, se_post):
    z = yi / ei
    if z >= 2.58:
        sym = '***'
    elif z >= 1.96:
        sym = '**'
    elif z >= 1.645:
        sym = '*'
    else:
        continue
    ax.text(xi, yi + 1.96 * ei + 0.022, sym,
            ha='center', va='bottom', fontsize=9.5,
            color='#1E293B', zorder=5)

# ---------------------------------------------------------------------------
# Upper region annotations
# ---------------------------------------------------------------------------
ax.text(-3.5, y_max - 0.045, '中断前', ha='center', va='center',
        fontsize=9.5, color='#475569')
ax.text(4.5, y_max - 0.045, '中断后', ha='center', va='center',
        fontsize=9.5, color='#475569')

ax.text(x_min + 0.25, y_max - 0.115,
        '联合检验  P = 0.73',
        ha='left', va='center', fontsize=9.2, color='#334155')

# Right-edge mean label (outside plotting region)
ax.text(x_max + 0.18, post_mean,
        f'均值 {post_mean:.2f}',
        ha='left', va='center', fontsize=9.0,
        color=PALETTE[1], clip_on=False)

# ---------------------------------------------------------------------------
# Axes cosmetics
# ---------------------------------------------------------------------------
ax.set_xlim(x_min, x_max)
ax.set_ylim(y_min, y_max)

ax.set_xticks(np.arange(-6, 10, 2))
ax.set_yticks(np.arange(-0.2, 0.61, 0.2))

ax.tick_params(axis='both', colors='#475569', labelsize=9.0,
               length=3.0, width=0.8)

ax.set_xlabel('相对中断时点的期数 (月)', fontsize=10.0,
              color='#1E293B', labelpad=6)
ax.set_ylabel('韧性恢复效应 (回归系数)', fontsize=10.0,
              color='#1E293B', labelpad=6)

ax.grid(True, which='major', axis='y',
        linestyle='--', linewidth=0.6, alpha=0.28, color='#94A3B8')
ax.set_axisbelow(True)

for side in ('top', 'right'):
    ax.spines[side].set_visible(False)
for side in ('left', 'bottom'):
    ax.spines[side].set_color('#334155')
    ax.spines[side].set_linewidth(0.8)

# Frameless legend
from matplotlib.lines import Line2D
legend_handles = [
    Line2D([0], [0], marker='o', linestyle='none',
           mfc='white', mec=PALETTE[0], mew=1.3, ms=6.0,
           label='中断前估计值'),
    Line2D([0], [0], marker='o', linestyle='none',
           mfc=PALETTE[1], mec=PALETTE[1], mew=1.2, ms=6.4,
           label='中断后估计值'),
    Line2D([0], [0], linestyle=':', color=PALETTE[1], lw=1.3,
           label='中断后加权均值'),
]
ax.legend(handles=legend_handles, loc='upper left',
          bbox_to_anchor=(0.0, 0.99), frameon=False,
          fontsize=8.5, labelcolor='#1E293B',
          handlelength=1.6, borderaxespad=0.2)

plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')