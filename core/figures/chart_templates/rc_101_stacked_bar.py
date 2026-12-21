import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from core.figures.plot_utils import get_palette

# CJK-safe font configuration
plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'PingFang SC',
    'Noto Sans CJK SC', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

np.random.seed(20240617)

PALETTE = get_palette('auto')

# ---- Synthetic scientific data: 智能制造车间多目标调度性能 ----
# Stacked components (bottom -> top) of makespan per scheduling policy group
components = [
    '装夹准备', '换刀停机', '物料搬运', '空载行程',
    '并行等待', '质检返工'
]
comp_colors = [PALETTE[i] for i in range(len(components))]

# Group axis: 3 workshop lines x 4 policy scenarios
policy_labels = ['FIFO', 'SPT', 'GA', 'RL-DQN']
line_labels = ['L1 装配线', 'L2 焊接线', 'L3 总装线']

# Baseline component contributions (minutes), per (line, policy, component)
base_mean = np.array([
    # L1
    [
        [52.0, 18.0, 22.0, 12.0, 9.0, 15.0],   # FIFO
        [44.0, 15.0, 20.0, 10.0, 7.0, 11.0],   # SPT
        [36.0, 12.0, 16.0,  8.0, 5.0,  8.0],   # GA
        [28.0,  9.0, 13.0,  6.0, 4.0,  6.0],   # RL-DQN
    ],
    # L2
    [
        [61.0, 21.0, 27.0, 14.0, 11.0, 17.0],
        [50.0, 17.0, 23.0, 11.0,  8.0, 13.0],
        [41.0, 14.0, 19.0,  9.0,  6.0,  9.0],
        [33.0, 11.0, 15.0,  7.0,  5.0,  7.0],
    ],
    # L3
    [
        [70.0, 25.0, 31.0, 16.0, 13.0, 20.0],
        [58.0, 20.0, 26.0, 13.0, 10.0, 15.0],
        [47.0, 16.0, 21.0, 10.0,  7.0, 11.0],
        [38.0, 12.0, 17.0,  8.0,  6.0,  8.0],
    ],
])

# Deterministic noise to make each bar visually distinct
noise = np.random.normal(0.0, 1.6, size=base_mean.shape)
data = np.clip(base_mean + noise, 2.0, None)

# Error magnitudes per component
base_err = np.array([3.2, 1.5, 2.0, 1.1, 0.9, 1.4])
errors = np.abs(np.random.normal(base_err, 0.4, size=data.shape))

# ---- Layout geometry ----
n_lines, n_pol, n_comp = data.shape  # 3, 4, 6
group_pitch = 5.0
sub_offsets = np.linspace(-1.05, 1.05, n_pol)

x_positions = []
group_centers = []
bar_data = []
bar_errors = []
bar_colors_by_slot = []  # keep consistent coloring by policy? no -> stacked by component

for g in range(n_lines):
    center = g * group_pitch + 1.5
    group_centers.append(center)
    for p in range(n_pol):
        x_positions.append(center + sub_offsets[p])
        bar_data.append(data[g, p])
        bar_errors.append(errors[g, p])

x_positions = np.array(x_positions)
bar_data = np.array(bar_data)
bar_errors = np.array(bar_errors)
n_bars = len(x_positions)

# ---- Figure ----
fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=140)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

bar_width = 0.42
bottom = np.zeros(n_bars)

for c_idx in range(n_comp):
    vals = bar_data[:, c_idx]
    errs = bar_errors[:, c_idx]
    ax.bar(
        x_positions,
        vals,
        width=bar_width,
        bottom=bottom,
        color=comp_colors[c_idx],
        edgecolor='#334155',
        linewidth=0.55,
        yerr=errs,
        error_kw=dict(ecolor='#475569', elinewidth=0.7, capsize=2.0, capthick=0.7),
        zorder=3,
        clip_on=False,
    )
    bottom += vals

# Vertical dashed separators between workshop lines
for k in range(n_lines - 1):
    xd = group_centers[k] + group_pitch / 2.0
    ax.axvline(xd, linestyle=(0, (3, 3)), color='#94a3b8', linewidth=0.8, zorder=1)

# Line labels above each group (allowed: small panel-style annotations)
for center, lab in zip(group_centers, line_labels):
    ax.text(center, bottom.max() * 1.045, lab, ha='center', va='bottom',
            fontsize=9.5, color='#1e293b', fontweight='semibold')

# Policy tick labels
ax.set_xticks(x_positions)
ax.set_xticklabels(policy_labels * n_lines, fontsize=8.6, color='#1e293b')
ax.tick_params(axis='x', length=3, width=0.8, colors='#334155', direction='out', pad=2)

# Y-axis
y_top = bottom.max() * 1.12
ax.set_ylim(0, y_top)
ax.set_yticks(np.arange(0, y_top, 25))
ax.set_ylabel('平均完工时间构成 (min)', fontsize=9.8, color='#1e293b', labelpad=6)
ax.tick_params(axis='y', labelsize=8.8, length=3.5, width=0.8,
               colors='#334155', direction='out')

# Grid behind data
ax.yaxis.grid(True, linestyle=(0, (3, 3)), linewidth=0.6,
              color='#94a3b8', alpha=0.28, zorder=0)
ax.set_axisbelow(True)

# Spines
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#334155')
ax.spines['left'].set_linewidth(0.8)
ax.spines['bottom'].set_color('#334155')
ax.spines['bottom'].set_linewidth(0.8)

ax.set_xlim(-0.6, group_centers[-1] + group_pitch / 2.0 + 0.4)

# Frameless legend, reversed for top-down reading matching stack
legend_handles = [
    mpatches.Patch(facecolor=comp_colors[i], edgecolor='#334155',
                   linewidth=0.55, label=components[i])
    for i in range(n_comp - 1, -1, -1)
]
ax.legend(
    handles=legend_handles,
    loc='center left',
    bbox_to_anchor=(1.012, 0.5),
    frameon=False,
    fontsize=8.8,
    handlelength=1.5,
    handleheight=0.85,
    labelspacing=0.5,
    borderaxespad=0.0,
)

plt.tight_layout(pad=0.5)
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')