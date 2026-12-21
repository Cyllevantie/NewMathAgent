import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from core.figures.plot_utils import get_palette

# --- Global typography (CJK-safe, deterministic) ---
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'Noto Sans SC', 'WenQuanYi Micro Hei',
    'SimHei', 'Microsoft YaHei', 'PingFang SC', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

PALETTE = get_palette('auto')
SPINE = '#334155'
TEXT = '#1F2937'

# ------------------------------------------------------------------
# Synthetic but realistic data: high-speed railway passenger-flow
# forecast variance decomposition across forecast horizons.
# ------------------------------------------------------------------
np.random.seed(20240617)

horizons = ['1天', '2天', '3天', '5天', '7天', '10天', '14天']
n = len(horizons)
y_pos = np.arange(n)[::-1]  # top → bottom

# Stacked variance shares (%) — must sum to 100 per horizon
schedule_own = np.array([100.0, 100.0, 94.2, 84.6, 80.9, 79.4, 78.7])   # 列车运行图自身冲击
weather      = np.array([  0.0,   0.0,  3.1,  8.4, 10.3, 11.2, 11.8])   # 气象扰动
holiday      = np.array([  0.0,   0.0,  2.7,  7.0,  8.8,  9.4,  9.5])   # 节假日与出行需求

# Zoom-in means with asymmetric CI half-widths for the two external shocks
weather_mean = np.array([0.05, 0.08, 3.10, 8.40, 10.30, 11.20, 11.80])
weather_lo   = np.array([0.00, 0.00, 1.20, 4.10,  5.60,  6.10,  6.40])
weather_hi   = np.array([0.15, 0.22, 5.20, 12.90, 15.30, 16.50, 17.60])

holiday_mean = np.array([0.04, 0.07, 2.70, 7.00, 8.80, 9.40, 9.50])
holiday_lo   = np.array([0.00, 0.00, 1.00, 3.30, 4.70, 5.00, 5.10])
holiday_hi   = np.array([0.13, 0.20, 4.70, 10.90, 13.10, 14.00, 14.20])

# ------------------------------------------------------------------
# Figure layout
# ------------------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(
    1, 2, figsize=(7.2, 4.1),
    gridspec_kw={'width_ratios': [2.15, 1.0], 'wspace': 0.10}
)
fig.patch.set_facecolor('#FFFFFF')

bar_h = 0.66

# ---------- Panel (a): full decomposition ----------
ax1.set_axisbelow(True)
ax1.grid(axis='x', linestyle='--', linewidth=0.6, color='#9CA3AF', alpha=0.28)

ax1.barh(y_pos, schedule_own, height=bar_h, color=PALETTE[0],
         edgecolor='#FFFFFF', linewidth=0.9, zorder=3, label='列车运行图自身冲击')
ax1.barh(y_pos, weather, left=schedule_own, height=bar_h, color=PALETTE[1],
         edgecolor='#FFFFFF', linewidth=0.9, zorder=3, label='气象扰动')
ax1.barh(y_pos, holiday, left=schedule_own + weather, height=bar_h,
         color=PALETTE[2], edgecolor='#FFFFFF', linewidth=0.9, zorder=3,
         label='节假日与出行需求')

# Inventory labels on wide segments only
for i, y in enumerate(y_pos):
    if schedule_own[i] >= 60:
        ax1.text(schedule_own[i] / 2.0, y, f'{schedule_own[i]:.0f}%',
                 ha='center', va='center', fontsize=8.5, color=TEXT, zorder=5)
    if weather[i] >= 6:
        ax1.text(schedule_own[i] + weather[i] / 2.0, y, f'{weather[i]:.0f}%',
                 ha='center', va='center', fontsize=8.0, color=TEXT, zorder=5)
    if holiday[i] >= 6:
        ax1.text(schedule_own[i] + weather[i] + holiday[i] / 2.0, y,
                 f'{holiday[i]:.0f}%', ha='center', va='center',
                 fontsize=8.0, color=TEXT, zorder=5)

ax1.set_xlim(-1.5, 103)
ax1.set_xticks([0, 20, 40, 60, 80, 100])
ax1.set_ylim(-0.62, n - 0.38)
ax1.set_yticks(y_pos)
ax1.set_yticklabels(horizons, fontsize=9.5, color=TEXT)
ax1.set_xlabel('方差贡献占比 (%)', fontsize=10, color=TEXT, labelpad=6)
ax1.set_ylabel('预测提前期', fontsize=10, color=TEXT, labelpad=7)
ax1.tick_params(axis='both', colors=TEXT, labelsize=9, length=3, width=0.8)

for s in ('top', 'right'):
    ax1.spines[s].set_visible(False)
for s in ('left', 'bottom'):
    ax1.spines[s].set_color(SPINE)
    ax1.spines[s].set_linewidth(0.8)

ax1.text(-0.16, 1.06, '(a) 全量方差分解', transform=ax1.transAxes,
         fontsize=10.5, fontweight='bold', color=TEXT, ha='left', va='bottom')

# ---------- Panel (b): zoom on external shocks ----------
ax2.set_axisbelow(True)
ax2.grid(axis='x', linestyle='--', linewidth=0.6, color='#9CA3AF', alpha=0.28)

dodge = 0.15

for i, y in enumerate(y_pos):
    w_err = [[weather_mean[i] - weather_lo[i]], [weather_hi[i] - weather_mean[i]]]
    ax2.errorbar(weather_mean[i], y + dodge, xerr=w_err, fmt='o',
                 color=PALETTE[1], ecolor=PALETTE[1],
                 elinewidth=1.2, capsize=2.2, capthick=1.0,
                 markersize=5.0, markerfacecolor=PALETTE[1],
                 markeredgecolor='#FFFFFF', markeredgewidth=0.8, zorder=4)

    h_err = [[holiday_mean[i] - holiday_lo[i]], [holiday_hi[i] - holiday_mean[i]]]
    ax2.errorbar(holiday_mean[i], y - dodge, xerr=h_err, fmt='o',
                 color=PALETTE[2], ecolor=PALETTE[2],
                 elinewidth=1.2, capsize=2.2, capthick=1.0,
                 markersize=5.0, markerfacecolor=PALETTE[2],
                 markeredgecolor='#FFFFFF', markeredgewidth=0.8, zorder=4)

ax2.set_xlim(-0.5, 20)
ax2.set_xticks([0, 5, 10, 15, 20])
ax2.set_ylim(-0.62, n - 0.38)
ax2.set_yticks([])
ax2.set_xlabel('非自身扰动贡献 (%)', fontsize=10, color=TEXT, labelpad=6)
ax2.tick_params(axis='both', colors=TEXT, labelsize=9, length=3, width=0.8)

for s in ('top', 'right', 'left'):
    ax2.spines[s].set_visible(False)
ax2.spines['bottom'].set_color(SPINE)
ax2.spines['bottom'].set_linewidth(0.8)

ax2.text(-0.14, 1.06, '(b) 外生冲击放大', transform=ax2.transAxes,
         fontsize=10.5, fontweight='bold', color=TEXT, ha='left', va='bottom')

# ---------- Frameless legend ----------
handles = [
    Line2D([0], [0], marker='s', linestyle='none', markersize=7,
           markerfacecolor=PALETTE[0], markeredgecolor='#FFFFFF',
           markeredgewidth=0.6, label='列车运行图自身冲击'),
    Line2D([0], [0], marker='s', linestyle='none', markersize=7,
           markerfacecolor=PALETTE[1], markeredgecolor='#FFFFFF',
           markeredgewidth=0.6, label='气象扰动'),
    Line2D([0], [0], marker='s', linestyle='none', markersize=7,
           markerfacecolor=PALETTE[2], markeredgecolor='#FFFFFF',
           markeredgewidth=0.6, label='节假日与出行需求'),
]
fig.legend(handles=handles, loc='lower center', ncol=3,
           frameon=False, fontsize=8.8, handletextpad=0.6,
           columnspacing=1.6, bbox_to_anchor=(0.5, -0.02),
           labelcolor=TEXT)

fig.subplots_adjust(left=0.10, right=0.98, top=0.88, bottom=0.20)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')