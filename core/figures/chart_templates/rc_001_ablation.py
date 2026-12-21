import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.colors import to_rgba
from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')
np.random.seed(2025)

plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC',
    'PingFang SC', 'WenQuanYi Micro Hei', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

# ---------------------------------------------------------------
# Synthetic ablation dataset: 城市微电网储能优化与碳排对比
# ---------------------------------------------------------------
categories = [
    "完整模型",
    "去除光伏\n预测",
    "去除负荷\n预测",
    "去除电池\n衰减",
    "去除碳价\n机制",
    "贪心\n基线",
]

means = np.array([34.8, 31.2, 32.5, 30.1, 27.6, 21.4])
errs  = np.array([0.55, 0.48, 0.42, 0.50, 0.40, 0.55])

replicates = [
    np.array([34.1, 34.8, 35.4]),
    np.array([30.7, 31.2, 31.8]),
    np.array([32.0, 32.5, 33.0]),
    np.array([29.6, 30.1, 30.7]),
    np.array([27.1, 27.6, 28.2]),
    np.array([20.8, 21.4, 22.1]),
]

# Δ relative to full model (percentage points) + significance
deltas = ["参照", "−3.6**", "−2.3**", "−4.7***", "−7.2***", "−13.4***"]

# ---------------------------------------------------------------
# Color & typography tokens
# ---------------------------------------------------------------
spine_color = '#334155'
text_color  = '#1e293b'
muted_color = '#475569'
grid_color  = '#cbd5e1'

c_full     = PALETTE[0]
c_forecast = PALETTE[1]
c_mechan   = PALETTE[2]
c_baseline = PALETTE[3]

edge_colors = [c_full, c_forecast, c_forecast, c_mechan, c_mechan, c_baseline]
face_colors = [
    to_rgba(c_full, 0.20),
    'white', 'white', 'white', 'white', 'white',
]

# ---------------------------------------------------------------
# Figure & axis
# ---------------------------------------------------------------
bar_width = 0.62
x = np.arange(len(categories))

fig, ax = plt.subplots(figsize=(7.0, 4.3), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')

# ---------------------------------------------------------------
# Bars
# ---------------------------------------------------------------
bars = ax.bar(
    x, means, width=bar_width,
    edgecolor=edge_colors, facecolor=face_colors,
    linewidth=1.6, zorder=3
)
bars[0].set_hatch('///')

# Reference line (full model performance)
ax.axhline(means[0], color=muted_color, linestyle=(0, (4, 3)),
           linewidth=0.9, zorder=2, alpha=0.9)

# ---------------------------------------------------------------
# Error bars + replicate scatter
# ---------------------------------------------------------------
jitter = np.array([-0.075, 0.0, 0.075])
for i, (val, err, pts) in enumerate(zip(means, errs, replicates)):
    ax.errorbar(
        i, val, yerr=err,
        fmt='none', ecolor=spine_color,
        elinewidth=1.0, capsize=4.5, capthick=1.0, zorder=4
    )
    ax.scatter(
        i + jitter, pts,
        s=16, color=spine_color,
        edgecolors='white', linewidths=0.35, zorder=5
    )

# ---------------------------------------------------------------
# Δ annotations above bars
# ---------------------------------------------------------------
for i, d in enumerate(deltas):
    y_pos = means[i] + errs[i] + 1.3
    ax.text(
        i, y_pos, d,
        ha='center', va='bottom',
        fontsize=9.2,
        color=muted_color if i == 0 else text_color,
        style='italic' if i == 0 else 'normal'
    )

# ---------------------------------------------------------------
# Axes styling
# ---------------------------------------------------------------
ax.set_xlim(-0.58, len(categories) - 0.42)
ax.set_ylim(0, 42)
ax.set_yticks(np.arange(0, 41, 10))
ax.set_xticks(x)
ax.set_xticklabels(categories, fontsize=9.5, color=text_color,
                   linespacing=1.3)
ax.tick_params(axis='x', length=0, pad=6)
ax.tick_params(axis='y', direction='out', length=3.5, width=0.8,
               colors=spine_color, labelsize=9.5)

ax.set_ylabel('碳减排率 (%)', fontsize=10.5, color=text_color, labelpad=8)

for side in ('top', 'right'):
    ax.spines[side].set_visible(False)
for side in ('left', 'bottom'):
    ax.spines[side].set_color(spine_color)
    ax.spines[side].set_linewidth(0.8)

ax.grid(axis='y', linestyle='--', linewidth=0.6,
        color=grid_color, alpha=0.28, zorder=1)
ax.set_axisbelow(True)

# ---------------------------------------------------------------
# Legend (frameless)
# ---------------------------------------------------------------
legend_handles = [
    mpatches.Patch(facecolor=to_rgba(c_full, 0.20), edgecolor=c_full,
                   hatch='///', linewidth=1.4, label='完整模型'),
    mpatches.Patch(facecolor='white', edgecolor=c_forecast,
                   linewidth=1.4, label='去除预测模块'),
    mpatches.Patch(facecolor='white', edgecolor=c_mechan,
                   linewidth=1.4, label='去除机理模块'),
    mpatches.Patch(facecolor='white', edgecolor=c_baseline,
                   linewidth=1.4, label='贪心基线'),
]
ax.legend(
    handles=legend_handles,
    loc='lower center', bbox_to_anchor=(0.5, 1.03),
    ncol=4, frameon=False, fontsize=9.5,
    handlelength=1.3, handleheight=0.85,
    columnspacing=1.4, handletextpad=0.55,
    borderaxespad=0.0,
)

plt.subplots_adjust(left=0.11, right=0.98, bottom=0.19, top=0.85)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')