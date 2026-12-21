import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl
from matplotlib.patches import Patch
from core.figures.plot_utils import get_colormap, get_palette

# ---------------- Global style ----------------
plt.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC',
                                   'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['savefig.facecolor'] = '#FFFFFF'
plt.rcParams['font.size'] = 9.0

CMAP = get_colormap()
PALETTE = get_palette('auto')

# ---------------- Synthetic data: OEE (%) across a quarter ----------------
np.random.seed(20240617)

n_weeks = 26
n_days = 7

# Baseline seasonal ramp-up then plateau, plus weekday/weekend structure
week_profile = np.concatenate([
    np.linspace(58, 72, 6),
    np.linspace(74, 86, 8),
    np.linspace(88, 92, 6),
    np.linspace(90, 84, 6)
])
day_offsets = np.array([2.5, 3.2, 3.6, 2.9, 1.8, -6.5, -9.0])  # Mon..Sun

grid = np.zeros((n_days, n_weeks))
for w in range(n_weeks):
    for d in range(n_days):
        grid[d, w] = week_profile[w] + day_offsets[d] + np.random.normal(0, 2.6)

# Realistic scheduled maintenance windows (low OEE blocks)
grid[0:5, 8:10] -= 14.0
grid[0:5, 17:19] -= 11.0
grid[5:7, 12:15] -= 4.0
# Peak campaign weeks
grid[0:5, 21:24] += 4.5
grid[0:5, 3:5] += 3.0
# End-of-quarter dip
grid[:, 24:26] -= 6.0

grid = np.clip(grid, 35.0, 99.0)
vmin, vmax = 35.0, 100.0

# ---------------- Figure ----------------
fig, (ax_top, ax_bot) = plt.subplots(
    2, 1, figsize=(7.4, 4.35), dpi=150,
    gridspec_kw=dict(height_ratios=[1, 1], hspace=0.30)
)
fig.patch.set_facecolor('#FFFFFF')

day_labels = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
week_ticks = np.arange(0, n_weeks, 4)

norm = mpl.colors.Normalize(vmin=vmin, vmax=vmax)

for ax, label, half in [(ax_top, '(a) 第一季度 OEE 日历', 0),
                        (ax_bot, '(b) 第二季度 OEE 日历', 1)]:
    data = grid + (2.0 if half == 0 else -1.5)
    data = np.clip(data, vmin, vmax)

    mesh = ax.pcolormesh(
        np.arange(n_weeks + 1) - 0.5, np.arange(n_days + 1) - 0.5,
        data, cmap=CMAP, norm=norm, edgecolors='#FFFFFF', linewidth=0.55
    )

    # Axis cosmetic
    ax.set_xlim(-0.5, n_weeks - 0.5)
    ax.set_ylim(n_days - 0.5, -0.5)
    ax.set_xticks(week_ticks)
    ax.set_xticklabels([f'W{w + 1:02d}' for w in week_ticks], fontsize=8.2,
                       color='#334155')
    ax.set_yticks(np.arange(n_days))
    ax.set_yticklabels(day_labels, fontsize=8.2, color='#334155')
    ax.set_xlabel('周次（周一开始）', fontsize=9, color='#1e293b', labelpad=3)
    ax.set_ylabel('星期', fontsize=9, color='#1e293b', labelpad=3)

    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0, pad=2.5)

    # Light dashed grid
    ax.set_axisbelow(True)
    for wk in week_ticks:
        ax.axvline(wk, color='#94a3b8', linewidth=0.5, alpha=0.28,
                   linestyle=(0, (3, 2.5)), zorder=1)

    # Panel label
    ax.text(-0.095, 1.18, label, transform=ax.transAxes,
            ha='left', va='bottom', fontsize=9.6, fontweight='bold',
            color='#0f172a')

# ---------------- Colorbar (shared, right side) ----------------
cbar_ax = fig.add_axes([0.865, 0.16, 0.016, 0.66])
cb = mpl.colorbar.ColorbarBase(
    cbar_ax, cmap=CMAP, norm=norm,
    orientation='vertical',
    ticks=[40, 55, 70, 85, 100]
)
cb.outline.set_visible(False)
cb.ax.tick_params(labelsize=8.0, length=0, pad=3, colors='#334155')
cb.set_label('设备综合效率 OEE (%)', fontsize=8.8, color='#1e293b',
             labelpad=6)

# ---------------- Frameless legend ----------------
legend_handles = [
    Patch(facecolor=CMAP(0.90), edgecolor='none', label='高效区间 ≥ 85%'),
    Patch(facecolor=CMAP(0.45), edgecolor='none', label='正常区间 70–85%'),
    Patch(facecolor=CMAP(0.12), edgecolor='none', label='低效 / 维护窗口'),
]
leg = fig.legend(
    handles=legend_handles, loc='lower center',
    bbox_to_anchor=(0.47, -0.015), ncol=3,
    frameon=False, fontsize=8.3, handlelength=1.4,
    columnspacing=1.6, handletextpad=0.5
)
for t in leg.get_texts():
    t.set_color('#1e293b')

# ---------------- Footer note ----------------
fig.text(0.075, 0.955,
         '智能制造车间多目标调度 · 日历热力图（50 周 × 7 天，OEE 日聚合）',
         fontsize=8.6, color='#475569', ha='left', va='center')

fig.subplots_adjust(left=0.085, right=0.845, top=0.90, bottom=0.135)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')