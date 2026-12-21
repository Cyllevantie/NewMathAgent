import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter
from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

plt.rcParams['font.family'] = 'serif'
plt.rcParams['font.serif'] = [
    'Times New Roman', 'SimSun', 'Songti SC', 'STSong',
    'Noto Serif CJK SC', 'Microsoft YaHei', 'DejaVu Serif'
]
plt.rcParams['axes.unicode_minus'] = False

np.random.seed(2025)

# Horizontal axis: forecast lead periods (hours)
h = np.arange(0, 13)

# Synthetic impulse response functions for forecast skill metrics
# Panel (a): 辐照度冲击 -> 短期出力RMSE
irf_a = np.array([0.212, 0.148, 0.103, 0.074, 0.055, 0.041,
                  0.031, 0.024, 0.019, 0.015, 0.012, 0.010, 0.008])
ci_a = np.array([0.020, 0.018, 0.016, 0.014, 0.012, 0.011,
                 0.010, 0.009, 0.008, 0.007, 0.006, 0.006, 0.005])
sig_a = h <= 9

# Panel (b): 风速冲击 -> 短期出力RMSE
irf_b = np.array([0.006, 0.138, 0.126, 0.101, 0.079, 0.062,
                  0.048, 0.038, 0.030, 0.024, 0.019, 0.015, 0.012])
ci_b = np.array([0.008, 0.021, 0.023, 0.021, 0.018, 0.016,
                 0.013, 0.011, 0.010, 0.008, 0.007, 0.006, 0.005])
sig_b = (h >= 1) & (h <= 10)

# Panel (c): 辐照度冲击 -> 超短期出力RMSE
irf_c = np.array([0.048, 0.071, 0.062, 0.050, 0.040, 0.032,
                  0.026, 0.021, 0.017, 0.014, 0.011, 0.009, 0.007])
ci_c = np.array([0.011, 0.014, 0.013, 0.012, 0.010, 0.009,
                 0.008, 0.007, 0.006, 0.005, 0.005, 0.004, 0.004])
sig_c = (h >= 1) & (h <= 8)

# Panel (d): 风速冲击 -> 超短期出力RMSE
irf_d = np.array([0.196, 0.124, 0.091, 0.068, 0.051, 0.038,
                  0.028, 0.021, 0.016, 0.012, 0.009, 0.007, 0.005])
ci_d = np.array([0.019, 0.017, 0.015, 0.013, 0.011, 0.010,
                 0.009, 0.008, 0.007, 0.006, 0.005, 0.005, 0.004])
sig_d = h <= 9

fig, axes = plt.subplots(2, 2, figsize=(7.2, 4.5), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
plt.subplots_adjust(left=0.09, right=0.98, top=0.91, bottom=0.12,
                    wspace=0.22, hspace=0.34)

panels = [
    dict(ax=axes[0, 0], y=irf_a, ci=ci_a, sig=sig_a,
         label='(a) 辐照度冲击 → 短期RMSE',
         cum='累计 0.642***', ylabel='响应幅度',
         ylim=(-0.030, 0.268), yticks=[0.00, 0.07, 0.14, 0.21],
         color=PALETTE[0], show_xtick=False),
    dict(ax=axes[0, 1], y=irf_b, ci=ci_b, sig=sig_b,
         label='(b) 风速冲击 → 短期RMSE',
         cum='累计 0.511***', ylabel=None,
         ylim=(-0.030, 0.190), yticks=[0.00, 0.05, 0.10, 0.15],
         color=PALETTE[1], show_xtick=False),
    dict(ax=axes[1, 0], y=irf_c, ci=ci_c, sig=sig_c,
         label='(c) 辐照度冲击 → 超短期RMSE',
         cum='累计 0.273**', ylabel='响应幅度',
         ylim=(-0.018, 0.102), yticks=[0.00, 0.03, 0.06, 0.09],
         color=PALETTE[2], show_xtick=True),
    dict(ax=axes[1, 1], y=irf_d, ci=ci_d, sig=sig_d,
         label='(d) 风速冲击 → 超短期RMSE',
         cum='累计 0.618***', ylabel=None,
         ylim=(-0.028, 0.248), yticks=[0.00, 0.06, 0.12, 0.18],
         color=PALETTE[3], show_xtick=True),
]

for p in panels:
    ax = p['ax']
    y, ci, sig, col = p['y'], p['ci'], p['sig'], p['color']

    ax.set_facecolor('#FFFFFF')
    ax.axhline(0.0, color='#64748B', linestyle=(0, (4, 3)),
               linewidth=0.7, zorder=1)

    ax.fill_between(h, y - ci, y + ci, color=col, alpha=0.16,
                    edgecolor=col, linewidth=0.6, zorder=2)

    ax.plot(h, y, color=col, linewidth=1.35, zorder=3)

    ax.scatter(h[sig], y[sig], s=20, marker='o',
               facecolor=col, edgecolor=col, linewidth=0.9, zorder=4)
    ax.scatter(h[~sig], y[~sig], s=20, marker='o',
               facecolor='#FFFFFF', edgecolor=col, linewidth=0.9, zorder=4)

    ax.set_xlim(-0.5, 12.6)
    ax.set_ylim(p['ylim'])
    ax.set_xticks([0, 3, 6, 9, 12])
    if not p['show_xtick']:
        ax.set_xticklabels([])
    else:
        ax.set_xticklabels(['0', '3', '6', '9', '12'], fontsize=8.8)
        ax.set_xlabel('预测提前期 / h', fontsize=9.2, labelpad=3,
                      color='#1E293B')
    ax.set_yticks(p['yticks'])
    ax.set_yticklabels([f'{v:.2f}' for v in p['yticks']], fontsize=8.8)
    if p['ylabel']:
        ax.set_ylabel(p['ylabel'], fontsize=9.2, labelpad=2,
                      color='#1E293B')

    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#334155')
    ax.spines['bottom'].set_color('#334155')
    ax.spines['left'].set_linewidth(0.8)
    ax.spines['bottom'].set_linewidth(0.8)

    ax.tick_params(axis='both', direction='out', length=2.8,
                   width=0.75, colors='#334155', pad=2.5)
    ax.grid(True, axis='y', linestyle=(0, (3, 3)),
            linewidth=0.55, color='#94A3B8', alpha=0.28)
    ax.set_axisbelow(True)

    ax.text(-0.015, 1.035, p['label'], transform=ax.transAxes,
            fontsize=9.0, fontweight='bold', color='#0F172A',
            ha='left', va='bottom')

    ax.text(0.985, 0.94, p['cum'], transform=ax.transAxes,
            fontsize=8.8, color='#1E293B', ha='right', va='top')

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')