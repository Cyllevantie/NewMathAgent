import numpy as np
import matplotlib.pyplot as plt
from core.figures.plot_utils import get_palette

plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC',
    'PingFang SC', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')

# ---------------------------------------------------------------
# Synthetic data: High-speed railway passenger flow forecasting
# & punctuality diagnosis across 14 line segments / service windows
# ---------------------------------------------------------------
np.random.seed(20240517)

categories = [
    '京沪-早高峰', '京沪-平峰', '京广-早高峰', '京广-晚高峰',
    '沪昆-周末', '沪昆-节假日', '徐兰-早高峰', '徐兰-平峰',
    '哈大-冬季', '哈大-夏季', '广深-通勤', '广深-夜间',
    '成渝-节假日', '成渝-平峰'
]
N = len(categories)
y = np.arange(N)

# Stacked bar segments (composition of causal drivers, 0-1 normalized)
svc_base = np.random.uniform(0.38, 0.58, N)      # 基础客流
svc_event = np.random.uniform(0.12, 0.25, N)     # 事件诱发
svc_weather = np.random.uniform(0.06, 0.16, N)   # 气象扰动
svc_delay = 1.0 - (svc_base + svc_event + svc_weather)
svc_delay = np.clip(svc_delay, 0.04, 0.22)       # 运行调整

# Dumbbell data: observed punctuality dev. vs. null expectation
obs_dev = np.random.normal(0.0, 1.35, N)
exp_dev = np.random.normal(0.0, 0.55, N)
ci_half = np.random.uniform(0.45, 1.15, N)
ci_low = exp_dev - ci_half
ci_high = exp_dev + ci_half

# Highlight categories with large |obs - exp|
highlight = np.abs(obs_dev - exp_dev) > 1.35
hl_idx = np.where(highlight)[0]

# ---------------------------------------------------------------
# Figure layout
# ---------------------------------------------------------------
fig, (ax_bar, ax_dumb) = plt.subplots(
    1, 2, figsize=(7.2, 4.4),
    gridspec_kw={'width_ratios': [1.0, 1.15], 'wspace': 0.10},
    sharey=True
)

# ============ Left panel: stacked horizontal bars ============
bar_h = 0.68
left = np.zeros(N)
segments = [
    (svc_base, PALETTE[0], '基础客流'),
    (svc_event, PALETTE[1], '事件诱发'),
    (svc_weather, PALETTE[2], '气象扰动'),
    (svc_delay, PALETTE[3], '运行调整'),
]
for vals, color, label in segments:
    ax_bar.barh(y, vals, left=left, height=bar_h,
                color=color, edgecolor='white', linewidth=0.6,
                label=label, zorder=3)
    left += vals

ax_bar.set_xlim(0, 1.02)
ax_bar.set_xticks([0, 0.25, 0.5, 0.75, 1.0])
ax_bar.set_xticklabels(['0', '25%', '50%', '75%', '100%'], fontsize=8.5)
ax_bar.set_yticks(y)
ax_bar.set_yticklabels(categories, fontsize=8.8)
ax_bar.set_xlabel('客流构成占比', fontsize=9.5, labelpad=4)

for sp in ['top', 'right']:
    ax_bar.spines[sp].set_visible(False)
for sp in ['left', 'bottom']:
    ax_bar.spines[sp].set_linewidth(0.8)
    ax_bar.spines[sp].set_color('#334155')

ax_bar.grid(axis='x', linestyle='--', linewidth=0.5,
            color='#94a3b8', alpha=0.28, zorder=0)
ax_bar.set_axisbelow(True)
ax_bar.tick_params(axis='both', length=2.5, width=0.7, colors='#334155')

# Panel label
ax_bar.text(-0.02, 1.03, '(a)', transform=ax_bar.transAxes,
            fontsize=10.5, fontweight='bold', ha='left', va='bottom',
            color='#1e293b')

# ============ Right panel: dumbbell vs null expectation ============
for i in range(N):
    c = PALETTE[4] if highlight[i] else PALETTE[0]
    # connecting line
    ax_dumb.plot([ci_low[i], ci_high[i]], [y[i], y[i]],
                 color=c, linewidth=1.6, solid_capstyle='round',
                 alpha=0.55 if not highlight[i] else 0.85, zorder=2)
    # CI caps
    cap = 0.11
    ax_dumb.plot([ci_low[i], ci_low[i]], [y[i]-cap, y[i]+cap],
                 color=c, linewidth=1.3, alpha=0.85, zorder=2)
    ax_dumb.plot([ci_high[i], ci_high[i]], [y[i]-cap, y[i]+cap],
                 color=c, linewidth=1.3, alpha=0.85, zorder=2)
    # expected (open circle)
    ax_dumb.scatter(exp_dev[i], y[i], s=34, facecolor='white',
                    edgecolor=c, linewidth=1.4, zorder=4)
    # observed (filled dot)
    ax_dumb.scatter(obs_dev[i], y[i], s=46, facecolor=c,
                    edgecolor='white', linewidth=0.8, zorder=5)

ax_dumb.axvline(0.0, color='#64748b', linestyle=':', linewidth=0.9,
                alpha=0.7, zorder=1)

ax_dumb.set_xlim(-3.0, 3.0)
ax_dumb.set_xticks([-3, -2, -1, 0, 1, 2, 3])
ax_dumb.set_xticklabels(['−3σ', '−2σ', '−1σ', '0', '+1σ', '+2σ', '+3σ'],
                        fontsize=8.5)
ax_dumb.set_xlabel('准点率偏差（观测值 vs. 零假设期望）', fontsize=9.5, labelpad=4)

for sp in ['top', 'right']:
    ax_dumb.spines[sp].set_visible(False)
for sp in ['left', 'bottom']:
    ax_dumb.spines[sp].set_linewidth(0.8)
    ax_dumb.spines[sp].set_color('#334155')

ax_dumb.grid(axis='x', linestyle='--', linewidth=0.5,
             color='#94a3b8', alpha=0.28, zorder=0)
ax_dumb.set_axisbelow(True)
ax_dumb.tick_params(axis='both', length=2.5, width=0.7, colors='#334155')
ax_dumb.tick_params(axis='y', left=False)

ax_dumb.text(-0.02, 1.03, '(b)', transform=ax_dumb.transAxes,
             fontsize=10.5, fontweight='bold', ha='left', va='bottom',
             color='#1e293b')

# ============ Legend (frameless, clean) ============
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

bar_handles = [Patch(facecolor=c, edgecolor='white', linewidth=0.5, label=l)
               for _, c, l in segments]
dumb_handles = [
    Line2D([0], [0], marker='o', color='none', markerfacecolor=PALETTE[4],
           markeredgecolor='white', markersize=7, label='显著偏离段'),
    Line2D([0], [0], marker='o', color='none', markerfacecolor=PALETTE[0],
           markeredgecolor='white', markersize=7, label='观测偏差'),
    Line2D([0], [0], marker='o', color='none', markerfacecolor='white',
           markeredgecolor='#475569', markeredgewidth=1.3, markersize=6,
           label='零假设期望'),
    Line2D([0], [0], color='#64748b', linewidth=1.2, label='95% 置信区间'),
]

leg1 = ax_bar.legend(handles=bar_handles, loc='lower left',
                     bbox_to_anchor=(-0.02, -0.38), ncol=2,
                     frameon=False, fontsize=8.0, handletextpad=0.5,
                     columnspacing=1.0, handlelength=1.6)
ax_bar.add_artist(leg1)

ax_dumb.legend(handles=dumb_handles, loc='lower left',
               bbox_to_anchor=(-0.02, -0.38), ncol=2,
               frameon=False, fontsize=8.0, handletextpad=0.5,
               columnspacing=1.0, handlelength=1.6)

plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')