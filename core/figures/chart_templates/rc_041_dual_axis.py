import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------------------
# Fonts & global style
# ---------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'PingFang SC',
    'Noto Sans CJK SC', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['figure.facecolor'] = '#FFFFFF'

PALETTE = get_palette('auto')

# ---------------------------------------------------------------------------
# Deterministic synthetic data — multi-objective scheduling performance
# ---------------------------------------------------------------------------
np.random.seed(20240617)

shifts = np.array(['S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7', 'S8', 'S9', 'S10'])
x = np.arange(len(shifts))

# Left axis: throughput (units per shift)
throughput = np.array([412, 438, 455, 471, 489, 503, 521, 536, 548, 561])
throughput_sd = np.array([12, 11, 13, 12, 14, 13, 15, 14, 13, 12])

# Right axis: energy consumption per unit (kWh/unit) with SD
energy = np.array([1.92, 1.86, 1.81, 1.74, 1.69, 1.65, 1.60, 1.57, 1.53, 1.50])
energy_sd = np.array([0.07, 0.06, 0.06, 0.05, 0.05, 0.05, 0.04, 0.04, 0.04, 0.03])

# ---------------------------------------------------------------------------
# Figure & axes
# ---------------------------------------------------------------------------
fig, ax1 = plt.subplots(figsize=(7.2, 4.3), dpi=150)
ax2 = ax1.twinx()

# ---- Left axis: bars (throughput) -----------------------------------------
bars = ax1.bar(
    x, throughput, width=0.58,
    color=PALETTE[0], edgecolor=PALETTE[0], linewidth=0.9,
    alpha=0.88, zorder=2, label='平均产出 (件/班次)'
)
ax1.errorbar(
    x, throughput, yerr=throughput_sd, fmt='none',
    ecolor='#334155', elinewidth=0.9, capsize=2.6, capthick=0.9, zorder=3
)

# ---- Right axis: line (energy) --------------------------------------------
ax2.plot(
    x, energy, linestyle='-', linewidth=1.6, color=PALETTE[1],
    marker='o', markersize=5.5, markerfacecolor=PALETTE[1],
    markeredgecolor='#FFFFFF', markeredgewidth=0.9, zorder=4,
    label='单位能耗 (kWh/件)'
)
ax2.errorbar(
    x, energy, yerr=energy_sd, fmt='none',
    ecolor=PALETTE[1], elinewidth=0.9, capsize=2.6, capthick=0.9, zorder=3
)

# ---- Axis limits & ticks ---------------------------------------------------
ax1.set_xlim(-0.7, len(x) - 0.3)
ax1.set_ylim(0, 660)
ax1.set_yticks([0, 150, 300, 450, 600])
ax2.set_ylim(1.35, 2.10)
ax2.set_yticks([1.4, 1.6, 1.8, 2.0])

ax1.set_xticks(x)
ax1.set_xticklabels(shifts, fontsize=9.0)
ax1.set_xlabel('调度班次', fontsize=9.5, color='#334155', labelpad=5)

# ---- Spines & ticks --------------------------------------------------------
for ax in (ax1, ax2):
    ax.spines['top'].set_visible(False)
    ax.spines['bottom'].set_color('#334155')
    ax.spines['bottom'].set_linewidth(0.8)
    ax.tick_params(axis='both', colors='#334155', labelsize=8.5,
                   length=3.0, width=0.8)

ax1.spines['left'].set_color(PALETTE[0])
ax1.spines['left'].set_linewidth(0.9)
ax1.spines['right'].set_visible(False)
ax2.spines['left'].set_visible(False)
ax2.spines['right'].set_color(PALETTE[1])
ax2.spines['right'].set_linewidth(0.9)
ax2.spines['bottom'].set_visible(False)
ax2.patch.set_visible(False)

ax1.set_ylabel('平均产出 (件/班次)', color=PALETTE[0], fontsize=9.5, labelpad=6)
ax2.set_ylabel('单位能耗 (kWh/件)', color=PALETTE[1], fontsize=9.5, labelpad=8)

# ---- Subtle grid behind data ----------------------------------------------
ax1.grid(axis='y', linestyle='--', linewidth=0.6, alpha=0.28, color='#64748B', zorder=0)
ax1.set_axisbelow(True)

# ---- Frameless legend ------------------------------------------------------
handles = [
    mpatches.Patch(facecolor=PALETTE[0], edgecolor=PALETTE[0], alpha=0.88,
                   label='平均产出 (件/班次)'),
    plt.Line2D([0], [0], color=PALETTE[1], linestyle='-', linewidth=1.6,
               marker='o', markersize=5.5, markerfacecolor=PALETTE[1],
               markeredgecolor='#FFFFFF', markeredgewidth=0.9,
               label='单位能耗 (kWh/件)'),
]
ax1.legend(
    handles=handles, loc='upper center', bbox_to_anchor=(0.5, 1.10),
    ncol=2, frameon=False, fontsize=8.8, handlelength=2.0,
    columnspacing=1.6, handletextpad=0.6
)

plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')