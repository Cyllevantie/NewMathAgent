import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D

from core.figures.plot_utils import get_palette

# ----- Global style -------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC', 'WenQuanYi Micro Hei',
    'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['hatch.linewidth'] = 0.85

PALETTE = get_palette('auto')
C_BAR_KEY = PALETTE[0]      # dominant contributor
C_BAR_OTHER = PALETTE[3]    # trailing contributors
C_LINE = PALETTE[1]         # cumulative curve
C_BAND = PALETTE[2]         # confidence band
C_REF = '#64748b'           # neutral reference line
C_SPINE = '#334155'
C_TEXT = '#1f2937'

# ----- Deterministic synthetic data --------------------------------------
np.random.seed(20240717)
rng = np.random.default_rng(20240717)

# Disruption drivers in a supply-chain resilience / emergency-inventory study
labels = [
    '上游断供', '港口滞港', '运力短缺', '需求突增',
    '库存错配', '信息延迟', '关税调整', '其他扰动'
]
x = np.arange(len(labels))

# Mean monthly loss-hours per driver (weighted, Pareto-shaped)
loss = np.array([41.6, 27.3, 18.9, 12.4, 8.7, 5.1, 3.2, 1.8])
# Uncertainty (1 s.d. across 12 simulated quarters)
sd = np.array([4.9, 3.6, 2.8, 2.1, 1.7, 1.2, 0.9, 0.6])

total_loss = loss.sum()
cum_loss = np.cumsum(loss)
cum_pct = cum_loss / total_loss * 100.0

# Bootstrap-style 95% CI half-widths (percentage points)
ci_pct = np.array([1.8, 2.2, 1.9, 1.5, 1.1, 0.8, 0.5, 0.25])

# Individual engine-level observations plotted as small dots
n_dots = np.array([22, 21, 20, 18, 16, 15, 12, 10])
sc_x, sc_y = [], []
for i, (m, s, n) in enumerate(zip(loss, sd, n_dots)):
    vals = rng.normal(loc=m, scale=s * 0.55, size=n)
    vals = np.clip(vals, 0.15, m + 2.0 * s)
    vals = vals - np.mean(vals) + m
    vals = np.clip(vals, 0.15, None)
    jitter = rng.uniform(-0.20, 0.20, size=n)
    sc_x.extend(i + jitter)
    sc_y.extend(vals)
sc_x = np.array(sc_x)
sc_y = np.array(sc_y)

# ----- Figure & axes ------------------------------------------------------
fig, ax_l = plt.subplots(figsize=(7.4, 4.5), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax_l.set_facecolor('#FFFFFF')
ax_r = ax_l.twinx()
ax_r.set_facecolor('none')

# Shade the "vital few" region
ax_l.axvspan(-0.72, 3.5, color=PALETTE[4], alpha=0.10, lw=0, zorder=0)

# Limits and ticks
max_left = 128.0
ax_l.set_xlim(-0.72, len(labels) - 0.28)
ax_l.set_ylim(0, max_left)
ax_l.set_yticks(np.arange(0, 121, 20))

ax_r.set_ylim(0, max_left / total_loss * 100.0)
ax_r.set_yticks(np.arange(0, 101, 20))

# Subtle dashed grid behind data
ax_l.grid(axis='y', linestyle=(0, (3, 3)), linewidth=0.6,
          color='#94a3b8', alpha=0.28, zorder=0)
ax_l.set_axisbelow(True)

# Reference lines: 80% cumulative threshold & "vital few" boundary
ax_r.axhline(80.0, color=C_REF, linestyle=(0, (5, 3)),
             linewidth=0.9, zorder=1)
ax_l.axvline(3.5, color=C_REF, linestyle=(0, (5, 3)),
             linewidth=0.9, zorder=1)

# ----- Bars (Pareto columns) ---------------------------------------------
bar_w = 0.62
for i in range(len(labels)):
    if i < 4:
        ax_l.bar(i, loss[i], width=bar_w,
                 facecolor='#FFFFFF', edgecolor=C_BAR_KEY,
                 hatch='///', linewidth=1.3, zorder=3)
    else:
        ax_l.bar(i, loss[i], width=bar_w,
                 facecolor='#FFFFFF', edgecolor=C_BAR_OTHER,
                 hatch=None, linewidth=1.4, zorder=3)

# Error bars over the columns
ax_l.errorbar(x, loss, yerr=sd, fmt='none',
              ecolor=C_TEXT, elinewidth=1.0,
              capsize=3.5, capthick=1.0, zorder=4)

# Individual observations
mask = sc_x < 3.5
ax_l.scatter(sc_x[mask], sc_y[mask], s=10, color=C_BAR_KEY,
             alpha=0.80, edgecolors='none', zorder=5)
ax_l.scatter(sc_x[~mask], sc_y[~mask], s=9, color=C_BAR_OTHER,
             alpha=0.80, edgecolors='none', zorder=5)

# ----- Cumulative curve + confidence band --------------------------------
ax_r.fill_between(x, cum_pct - ci_pct, cum_pct + ci_pct,
                  color=C_BAND, alpha=0.28, linewidth=0, zorder=4)
ax_r.plot(x, cum_pct, color=C_LINE, linewidth=1.9,
          marker='o', markersize=5.0,
          markerfacecolor='#FFFFFF', markeredgecolor=C_LINE,
          markeredgewidth=1.3, zorder=6)

# Annotate the 80% point for readability
idx_80 = int(np.argmax(cum_pct >= 80.0))
ax_r.annotate(f'{cum_pct[idx_80]:.1f}%',
              xy=(x[idx_80], cum_pct[idx_80]),
              xytext=(x[idx_80] + 0.35, cum_pct[idx_80] + 8),
              fontsize=8.5, color=C_LINE,
              arrowprops=dict(arrowstyle='-', color=C_LINE,
                              linewidth=0.7))

# ----- Axes formatting ---------------------------------------------------
ax_l.set_xticks(x)
ax_l.set_xticklabels(labels, fontsize=9.5, color=C_TEXT)
ax_l.tick_params(axis='x', length=2.5, color=C_SPINE, pad=4)
ax_l.tick_params(axis='y', labelsize=9.0, colors=C_TEXT,
                 length=3, color=C_SPINE)
ax_r.tick_params(axis='y', labelsize=9.0, colors=C_TEXT,
                 length=3, color=C_SPINE)

ax_l.set_ylabel('季度损失工时（千小时）', fontsize=10.5,
                color=C_TEXT, labelpad=6)
ax_r.set_ylabel('累计贡献（%）', fontsize=10.5,
                color=C_TEXT, labelpad=8)

# Spines: hide top/right, thin dark left/bottom
for s in ['left', 'bottom']:
    ax_l.spines[s].set_color(C_SPINE)
    ax_l.spines[s].set_linewidth(0.8)
ax_l.spines['top'].set_visible(False)
ax_l.spines['right'].set_visible(False)

for s in ['top', 'left', 'bottom']:
    ax_r.spines[s].set_visible(False)
ax_r.spines['right'].set_color(C_SPINE)
ax_r.spines['right'].set_linewidth(0.8)

# ----- Frameless legend --------------------------------------------------
handles = [
    mpatches.Patch(facecolor='#FFFFFF', edgecolor=C_BAR_KEY,
                   hatch='///', linewidth=1.2,
                   label='关键少数（前四项）'),
    mpatches.Patch(facecolor='#FFFFFF', edgecolor=C_BAR_OTHER,
                   linewidth=1.3,
                   label='其余扰动源'),
    Line2D([0], [0], color=C_LINE, linewidth=1.9,
           marker='o', markersize=5.0,
           markerfacecolor='#FFFFFF', markeredgecolor=C_LINE,
           markeredgewidth=1.2, label='累计贡献曲线'),
    mpatches.Patch(facecolor=C_BAND, edgecolor='none',
                   alpha=0.35, label='95% 置信带'),
]
ax_r.legend(handles=handles, loc='center right',
            bbox_to_anchor=(0.985, 0.58),
            frameon=False, fontsize=9.0,
            handlelength=1.6, labelspacing=0.42,
            borderaxespad=0.2)

plt.subplots_adjust(left=0.10, right=0.89, bottom=0.17, top=0.94)
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')