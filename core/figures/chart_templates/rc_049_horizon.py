import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FormatStrFormatter, MultipleLocator
from matplotlib.lines import Line2D
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------
# Global style: white ground, CJK-capable sans, crisp small fonts
# ---------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'WenQuanYi Micro Hei', 'SimHei',
    'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')

# ---------------------------------------------------------------
# Deterministic synthetic data: micro-grid storage optimization
# Multi-step forecast horizon vs. skill metric (MAPE-based
# retention index, dimensionless, 0-1 where 1 = perfect)
# ---------------------------------------------------------------
np.random.seed(20240517)

HORIZON = np.arange(1, 13, dtype=float)          # forecast lead steps [1..12]

# Retention / skill index after degradation (higher is better)
skill_ours = np.array([0.931, 0.874, 0.826, 0.782, 0.741, 0.703,
                       0.668, 0.634, 0.601, 0.571, 0.542, 0.516])
skill_gru = np.array([0.862, 0.795, 0.741, 0.694, 0.648, 0.605,
                      0.564, 0.524, 0.487, 0.452, 0.419, 0.389])
skill_svr = np.array([0.784, 0.701, 0.628, 0.563, 0.504, 0.451,
                      0.402, 0.358, 0.318, 0.283, 0.251, 0.223])

# Propagated 1-sigma uncertainty envelopes (fan widen with horizon)
sigma_ours = 0.006 + 0.0018 * HORIZON
sigma_gru = 0.007 + 0.0021 * HORIZON
sigma_svr = 0.009 + 0.0026 * HORIZON

# Operational acceptability threshold (e.g. required skill for dispatch)
SKILL_FLOOR = 0.55

# ---------------------------------------------------------------
# Figure / axes — pure white, modest size
# ---------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.9, 4.35), dpi=200)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')
ax.set_axisbelow(True)

# ---------------------------------------------------------------
# Subtle grid behind the data
# ---------------------------------------------------------------
ax.grid(True, which='major', axis='both', linestyle=(0, (3, 3)),
        linewidth=0.55, color='#94a3b8', alpha=0.28, zorder=0)

# ---------------------------------------------------------------
# Infeasible-horizon shading (below skill floor)
# ---------------------------------------------------------------
ax.axhspan(0.0, SKILL_FLOOR, color='#e2e8f0', alpha=0.55, zorder=0.5,
           linewidth=0)

# Skill floor reference line
ax.axhline(SKILL_FLOOR, color='#475569', linestyle='--', linewidth=1.05,
           zorder=2)

# ---------------------------------------------------------------
# Series plotting: shaded uncertainty band + line + markers
# ---------------------------------------------------------------
series_specs = [
    (skill_ours, sigma_ours, PALETTE[0], 'o', '本文模型 (本文储能调度)'),
    (skill_gru,  sigma_gru,  PALETTE[1], 's', 'GRU 基线'),
    (skill_svr,  sigma_svr,  PALETTE[2], 'D', 'SVR-ARX 基线'),
]

handles = []
for y, sig, col, mk, lab in series_specs:
    ax.fill_between(HORIZON, y - sig, y + sig, color=col, alpha=0.14,
                    linewidth=0, zorder=1.5)
    ax.plot(HORIZON, y, color=col, linewidth=1.9, zorder=3,
            marker=mk, markersize=5.6, markerfacecolor='#FFFFFF',
            markeredgecolor=col, markeredgewidth=1.25,
            solid_capstyle='round')
    handles.append(Line2D([0], [0], color=col, linewidth=1.9, marker=mk,
                          markersize=5.6, markerfacecolor='#FFFFFF',
                          markeredgecolor=col, markeredgewidth=1.25,
                          label=lab))

# ---------------------------------------------------------------
# Crossing-point markers where each curve pierces the floor
# ---------------------------------------------------------------
for y, col in [(skill_ours, PALETTE[0]),
               (skill_gru,  PALETTE[1]),
               (skill_svr,  PALETTE[2])]:
    # linear interpolation between bracketing horizon steps
    idx = np.where(y < SKILL_FLOOR)[0]
    if idx.size and idx[0] > 0:
        i1 = idx[0]
        i0 = i1 - 1
        x0, x1 = HORIZON[i0], HORIZON[i1]
        y0, y1 = y[i0], y[i1]
        xc = x0 + (SKILL_FLOOR - y0) * (x1 - x0) / (y1 - y0)
        ax.plot([xc, xc], [0.0, SKILL_FLOOR], linestyle=(0, (1.2, 2.0)),
                linewidth=1.0, color=col, alpha=0.85, zorder=2)
        ax.plot(xc, SKILL_FLOOR, marker='v', markersize=7.2, color=col,
                markerfacecolor=col, markeredgecolor='#FFFFFF',
                markeredgewidth=0.6, zorder=4.5)

# ---------------------------------------------------------------
# Axes limits, ticks, labels (no in-figure title)
# ---------------------------------------------------------------
ax.set_xlim(0.55, 12.45)
ax.set_ylim(0.0, 1.0)

ax.set_xticks(HORIZON)
ax.set_xticklabels([f'{int(h)}' for h in HORIZON], fontsize=8.8,
                   color='#334155')
ax.xaxis.set_minor_locator(MultipleLocator(0.5))

ax.yaxis.set_major_locator(MultipleLocator(0.2))
ax.yaxis.set_major_formatter(FormatStrFormatter('%.1f'))

ax.tick_params(axis='both', which='major', labelsize=8.8, colors='#334155',
               length=3.5, width=0.8, pad=4, direction='out')
ax.tick_params(axis='x', which='minor', length=0)

ax.set_xlabel('多步预测提前期（步 / horizon）', fontsize=9.8, color='#1e293b',
              labelpad=6)
ax.set_ylabel('预测技能指数（越接近 1 越优）', fontsize=9.8, color='#1e293b',
              labelpad=8)

# ---------------------------------------------------------------
# Spines: hide top/right, thin dark remaining
# ---------------------------------------------------------------
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
for s in ('left', 'bottom'):
    ax.spines[s].set_color('#334155')
    ax.spines[s].set_linewidth(0.8)

# ---------------------------------------------------------------
# Frameless legend at upper right (no borderpadding kwarg)
# ---------------------------------------------------------------
ax.legend(handles=handles, loc='upper right', frameon=False,
          fontsize=8.6, handlelength=1.9, labelspacing=0.45,
          borderaxespad=0.6)

# Minimal in-axes annotation for the floor level
ax.text(12.35, SKILL_FLOOR + 0.018, '可调度下限 0.55',
        ha='right', va='bottom', fontsize=8.1, color='#475569',
        style='italic')

plt.subplots_adjust(left=0.105, right=0.985, bottom=0.155, top=0.965)
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')