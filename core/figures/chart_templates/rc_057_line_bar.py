import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from core.figures.plot_utils import get_palette

# ---------- deterministic setup ----------
np.random.seed(20240617)

PALETTE = get_palette('auto')

plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

SPINE_C = '#334155'
INK = '#1F2937'

# ---------- synthetic data ----------
# Observation window (hours of a tidal cycle) vs. terminal throughput index
hours = np.array([0, 4, 8, 12, 16, 20, 24], dtype=float)

# Four operational regimes (terminal configurations)
series = {
    '自动化岸桥 · 双箱作业': np.array([18.4, 26.1, 33.7, 39.2, 36.5, 29.8, 22.6]),
    '自动化岸桥 · 单箱作业': np.array([14.2, 21.0, 27.4, 31.8, 29.1, 23.4, 17.9]),
    '人工岸桥 · 双箱作业':   np.array([11.6, 16.3, 21.5, 24.9, 22.7, 18.2, 13.5]),
    '人工岸桥 · 单箱作业':   np.array([ 8.1, 11.4, 15.2, 17.8, 16.1, 12.9,  9.4]),
}
colors = [PALETTE[0], PALETTE[1], PALETTE[2], PALETTE[3]]
keys = list(series.keys())

# ---------- figure ----------
fig = plt.figure(figsize=(7.2, 4.3), dpi=150)
ax = fig.add_axes([0.095, 0.115, 0.875, 0.845])
ax.set_facecolor('#FFFFFF')

ax.set_axisbelow(True)
ax.grid(True, linestyle='--', linewidth=0.7, color='#94A3B8', alpha=0.28)

# ---------- main line chart ----------
for k, c in zip(keys, colors):
    y = series[k]
    ax.plot(hours, y, color=c, linewidth=1.9, marker='o', markersize=4.6,
            markerfacecolor=c, markeredgecolor='white', markeredgewidth=0.9,
            label=k, zorder=4, solid_capstyle='round')

ax.set_xlim(-0.8, 24.8)
ax.set_ylim(4, 46)
ax.set_xticks([0, 4, 8, 12, 16, 20, 24])
ax.set_yticks([10, 20, 30, 40])
ax.set_xlabel('潮汐周期时间 (小时)', fontsize=10, labelpad=5, color=INK)
ax.set_ylabel('装卸效率指数 (TEU·h$^{-1}$)', fontsize=10, labelpad=6, color=INK)
ax.tick_params(axis='both', labelsize=9, direction='out', length=3.2, width=0.8, colors=INK)

for s in ('top', 'right'):
    ax.spines[s].set_visible(False)
for s in ('left', 'bottom'):
    ax.spines[s].set_linewidth(0.8)
    ax.spines[s].set_color(SPINE_C)

# peak annotation on the leading regime
ax.annotate('峰值时段', xy=(12, 39.2), xytext=(13.6, 43.2),
            fontsize=8.5, color=INK,
            arrowprops=dict(arrowstyle='-', linewidth=0.8, color=SPINE_C))

# ---------- nested bar inset: 拥堵集中度分解 ----------
ax_in = ax.inset_axes([0.045, 0.535, 0.44, 0.415], zorder=10)
ax_in.set_facecolor('#FFFFFF')
ax_in.set_axisbelow(True)
ax_in.grid(True, axis='x', linestyle='--', linewidth=0.6, color='#94A3B8', alpha=0.26)

# congestion share (%) per terminal regime — paired so bars line up with line series
congestion = np.array([34.2, 27.6, 19.4, 8.8])
bar_cols = colors
y_bar = np.arange(4)[::-1]
bar_h = 0.58

for idx, (yp, col, val) in enumerate(zip(y_bar, bar_cols, congestion)):
    ax_in.barh(yp, val, height=bar_h, color=col, edgecolor='white',
               linewidth=0.7, alpha=0.92, zorder=11)
    ax_in.text(val + 0.9, yp, f'{val:.1f}', fontsize=7.4, va='center',
               ha='left', color=INK, zorder=12)

ax_in.set_xlim(0, 44)
ax_in.set_ylim(-0.65, 3.65)
ax_in.set_yticks([])
ax_in.set_xticks([0, 15, 30])
ax_in.tick_params(axis='x', labelsize=7.6, length=2.4, width=0.7, pad=2, colors=INK)
ax_in.set_xlabel('拥堵时间占比 (%)', fontsize=8.2, labelpad=3, color=INK)
ax_in.text(0.0, 1.06, '拥堵构成分解', transform=ax_in.transAxes,
           fontsize=8.8, fontweight='bold', color=INK)

for s in ('top', 'right', 'left'):
    ax_in.spines[s].set_visible(False)
ax_in.spines['bottom'].set_linewidth(0.7)
ax_in.spines['bottom'].set_color(SPINE_C)

# ---------- frameless legend ----------
handles = [Line2D([0], [0], color=c, lw=1.9, marker='o', markersize=4.6,
                  markerfacecolor=c, markeredgecolor='white', markeredgewidth=0.9,
                  label=k) for k, c in zip(keys, colors)]
leg = ax.legend(handles=handles, loc='upper right', frameon=False,
                fontsize=8.2, handlelength=1.9, labelspacing=0.45,
                borderaxespad=0.4)
for t in leg.get_texts():
    t.set_color(INK)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')