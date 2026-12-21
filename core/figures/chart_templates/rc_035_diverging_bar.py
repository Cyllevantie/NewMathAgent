import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from core.figures.plot_utils import get_palette

# -----------------------------------------------------------------------------
# Deterministic synthetic data for "Urban Heat Island Spatial-Temporal Evolution
# & Vegetation Coupling"
# -----------------------------------------------------------------------------
np.random.seed(20240611)

PALETTE = get_palette('auto')

# Drivers of surface urban heat island (SUHI) anomaly change relative to a
# regional baseline (in normalized intensity units, ΔSUHI_norm)
drivers = [
    "完整耦合模型 (Full)",
    "去除景观格局项",
    "去除夜间地表温度",
    "单季节均值模型",
    "去除植被覆盖项",
    "年度粗分辨率",
    "仅光学遥感"
]
y_pos = np.arange(len(drivers))[::-1]

# Bar intervals: (x_start, x_end) — negative = cooling bias, positive = warming bias
intervals = [
    (0.0,  0.62),
    (0.0,  0.54),
    (0.0,  0.21),
    (-0.06, 0.11),
    (-0.24, 0.0),
    (-0.18, 0.0),
    (-0.44, 0.0),
]

# Confidence intervals (low, high)
ci = [
    (0.41, 0.78),
    (0.36, 0.71),
    (0.09, 0.33),
    (-0.11, 0.24),
    (-0.35, -0.13),
    (-0.27, -0.08),
    (-0.58, -0.31),
]

# Scatter points per driver (spatial sub-region deviations)
scatter_data = [
    np.array([0.28, 0.44, 0.58, 0.67, 0.80, 0.43, 0.52, 0.61, 0.74]),
    np.array([0.22, 0.39, 0.49, 0.58, 0.66, 0.37, 0.47, 0.55, 0.63]),
    np.array([0.02, 0.13, 0.18, 0.27, 0.34, -0.04, 0.10]),
    np.array([-0.18, -0.09, 0.01, 0.09, 0.16, 0.21, -0.13]),
    np.array([-0.07, -0.19, -0.27, -0.35, -0.21, -0.31, -0.09]),
    np.array([-0.05, -0.15, -0.23, -0.28, -0.11]),
    np.array([-0.12, -0.31, -0.39, -0.48, -0.56, -0.44]),
]

# -----------------------------------------------------------------------------
# Figure setup
# -----------------------------------------------------------------------------
fig, (ax1, ax2) = plt.subplots(
    1, 2, figsize=(7.4, 4.4),
    gridspec_kw={'width_ratios': [2.4, 1.0], 'wspace': 0.06}
)
fig.patch.set_facecolor('#FFFFFF')

# -----------------------------------------------------------------------------
# LEFT PANEL: Diverging anomaly bars
# -----------------------------------------------------------------------------
# Subtle highlight band on top row
ax1.add_patch(patches.Rectangle(
    (-0.75, y_pos[0] - 0.45), 1.55, 0.90,
    facecolor=PALETTE[5], edgecolor='none', alpha=0.06, zorder=0
))

ax1.axvline(0, color='#334155', linewidth=0.8, zorder=1)
ax1.grid(axis='x', linestyle='--', linewidth=0.5, color='#94A3B8',
         alpha=0.28, zorder=0)
ax1.set_axisbelow(True)

for i, ((x0, x1), (lo, hi), pts) in enumerate(zip(intervals, ci, scatter_data)):
    y = y_pos[i]
    width = abs(x1 - x0)
    left = min(x0, x1)

    # Coloring by sign: warming → PALETTE[0], cooling → PALETTE[1],
    # mixed/near-zero → PALETTE[3]
    if x1 > 0.05 and x0 >= 0:
        bar_color = PALETTE[0]
    elif x1 <= 0.02 and x0 < 0:
        bar_color = PALETTE[1]
    else:
        bar_color = PALETTE[3]

    ax1.barh(y, width, left=left, height=0.52,
             color=bar_color, edgecolor='#334155',
             linewidth=0.7, alpha=0.85, zorder=2)

    # Confidence interval whisker
    ax1.plot([lo, hi], [y, y], color='#1E293B', linewidth=1.1, zorder=4)
    ax1.plot([lo, lo], [y - 0.11, y + 0.11], color='#1E293B',
             linewidth=1.1, zorder=4)
    ax1.plot([hi, hi], [y - 0.11, y + 0.11], color='#1E293B',
             linewidth=1.1, zorder=4)

    # Sub-region scatter points
    ax1.scatter(pts, [y] * len(pts), s=13,
                color=PALETTE[2], alpha=0.78,
                edgecolors='none', zorder=5)

# Styling
ax1.set_xlim(-0.78, 0.92)
ax1.set_ylim(-0.6, len(drivers) - 0.4)
ax1.set_xticks([-0.6, -0.3, 0.0, 0.3, 0.6, 0.9])
ax1.set_xticklabels(["-0.6", "-0.3", "0.0", "0.3", "0.6", "0.9"],
                    fontsize=8.5, color='#334155')
ax1.set_yticks(y_pos)
ax1.set_yticklabels(drivers, fontsize=9.2, color='#1E293B')
ax1.tick_params(axis='y', length=0, pad=6)
ax1.tick_params(axis='x', length=3, color='#334155', labelsize=8.5)
ax1.set_xlabel("ΔSUHI 归一化强度 (相对基准)", fontsize=9.5,
               color='#1E293B', labelpad=6)

for spine in ['top', 'right', 'left']:
    ax1.spines[spine].set_visible(False)
ax1.spines['bottom'].set_color('#334155')
ax1.spines['bottom'].set_linewidth(0.8)

# Directional annotations
ax1.text(-0.52, len(drivers) - 0.05, "← 冷偏差",
         ha='center', va='bottom', fontsize=8.8, color=PALETTE[1],
         fontweight='bold')
ax1.text(0.55, len(drivers) - 0.05, "热偏差 →",
         ha='center', va='bottom', fontsize=8.8, color=PALETTE[0],
         fontweight='bold')

# -----------------------------------------------------------------------------
# RIGHT PANEL: Warm / cool pixel proportion (100% diverging stacked)
# -----------------------------------------------------------------------------
ax2.add_patch(patches.Rectangle(
    (-0.06, y_pos[0] - 0.45), 1.02, 0.90,
    facecolor=PALETTE[5], edgecolor='none', alpha=0.06, zorder=0
))

ax2.axvline(0, color='#334155', linewidth=0.8, zorder=1)
ax2.grid(axis='x', linestyle='--', linewidth=0.5, color='#94A3B8',
         alpha=0.28, zorder=0)
ax2.set_axisbelow(True)

# Proportions (cooling fraction left, warming fraction right)
cool_frac   = [0.0, 0.0, 0.14, 0.46, 0.62, 0.58, 0.74]
warm_frac   = [1.0, 1.0, 0.86, 0.54, 0.38, 0.42, 0.26]

for i, (c, w) in enumerate(zip(cool_frac, warm_frac)):
    y = y_pos[i]
    if c > 0:
        ax2.barh(y, c, left=-c, height=0.46,
                 color=PALETTE[1], edgecolor='#334155',
                 linewidth=0.7, alpha=0.85, zorder=2)
    if w > 0:
        ax2.barh(y, w, left=0, height=0.46,
                 color=PALETTE[0], edgecolor='#334155',
                 linewidth=0.7, alpha=0.85, zorder=3)

ax2.set_xlim(-1.05, 1.05)
ax2.set_ylim(-0.6, len(drivers) - 0.4)
ax2.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0])
ax2.set_xticklabels(["1.0", "0.5", "0.0", "0.5", "1.0"],
                    fontsize=8.5, color='#334155')
ax2.set_yticks([])
ax2.set_xlabel("像元比例 (冷 / 暖)", fontsize=9.0,
               color='#1E293B', labelpad=6)
ax2.tick_params(axis='x', length=3, color='#334155', labelsize=8.5)

for spine in ['top', 'right', 'left']:
    ax2.spines[spine].set_visible(False)
ax2.spines['bottom'].set_color('#334155')
ax2.spines['bottom'].set_linewidth(0.8)

# Directional labels
ax2.text(-0.55, len(drivers) - 0.05, "冷像元",
         ha='center', va='bottom', fontsize=8.8, color=PALETTE[1],
         fontweight='bold')
ax2.text(0.55, len(drivers) - 0.05, "暖像元",
         ha='center', va='bottom', fontsize=8.8, color=PALETTE[0],
         fontweight='bold')

# -----------------------------------------------------------------------------
# Clean frameless legend (shared semantics)
# -----------------------------------------------------------------------------
legend_handles = [
    plt.Line2D([0], [0], color=PALETTE[0], linewidth=6,
               label='暖偏差 (Warming)'),
    plt.Line2D([0], [0], color=PALETTE[1], linewidth=6,
               label='冷偏差 (Cooling)'),
    plt.Line2D([0], [0], marker='o', linestyle='none', markersize=5,
               color=PALETTE[2], label='亚区散点'),
    plt.Line2D([0], [0], color='#1E293B', linewidth=1.1,
               label='95% 置信区间'),
]
fig.legend(handles=legend_handles, loc='lower center',
           ncol=4, frameon=False, fontsize=8.2,
           bbox_to_anchor=(0.5, -0.02),
           handlelength=1.6, columnspacing=1.6)

plt.subplots_adjust(top=0.93, bottom=0.20, left=0.20, right=0.98)
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')