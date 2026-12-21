import numpy as np
import matplotlib.pyplot as plt
import matplotlib as mpl
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------
# Font configuration (Chinese + English fallbacks)
# ---------------------------------------------------------------
mpl.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'Microsoft YaHei', 'SimHei',
    'WenQuanYi Micro Hei', 'PingFang SC', 'Arial Unicode MS', 'DejaVu Sans'
]
mpl.rcParams['axes.unicode_minus'] = False
mpl.rcParams['figure.facecolor'] = '#FFFFFF'
mpl.rcParams['axes.facecolor'] = '#FFFFFF'

# ---------------------------------------------------------------
# Palette (live integration)
# ---------------------------------------------------------------
PALETTE = get_palette('auto')

# ---------------------------------------------------------------
# Deterministic synthetic data — port container handling
# efficiency (TEU/hour) vs congestion, event-study design.
# ---------------------------------------------------------------
np.random.seed(20240617)

quarters = np.arange(-6, 7)          # 13 event-time points
n_pre = quarters < 0
n_post = quarters >= 0

# Treated terminals: efficiency index (standardized, baseline ~ 0)
base_treat = np.array([
    -0.06, -0.04, -0.05, -0.03, -0.02,  0.00,   # pre: flat, slight noise
     0.14,  0.29,  0.41,  0.49,  0.55,  0.61,  0.68   # post: upward shift
])
se_treat = np.array([
    0.085, 0.080, 0.078, 0.075, 0.072, 0.070,
    0.074, 0.078, 0.082, 0.086, 0.090, 0.094, 0.098
])

# Control terminals: efficiency index (unchanged trajectory)
base_ctrl = np.array([
    -0.10, -0.08, -0.07, -0.06, -0.05, -0.04,
    -0.02,  0.01,  0.03,  0.04,  0.06,  0.07,  0.09
])
se_ctrl = np.array([
    0.075, 0.072, 0.070, 0.068, 0.066, 0.064,
    0.066, 0.068, 0.070, 0.072, 0.074, 0.076, 0.078
])

# Small stochastic perturbation so curves are not perfectly smooth
base_treat = base_treat + np.random.normal(0, 0.015, size=quarters.size)
base_ctrl  = base_ctrl  + np.random.normal(0, 0.012, size=quarters.size)

# ---------------------------------------------------------------
# Color assignments (all from PALETTE)
# ---------------------------------------------------------------
color_treat  = PALETTE[0]
color_ctrl   = PALETTE[1]
color_shade  = PALETTE[5]
color_ref    = '#64748B'
color_spine  = '#334155'
color_text   = '#1E293B'
color_muted  = '#475569'

# ---------------------------------------------------------------
# Figure & axes
# ---------------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.0, 4.4), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')
ax.set_axisbelow(True)

x_split = -0.5   # between quarter -1 and 0

# Post-treatment shaded window
ax.axvspan(x_split, quarters.max() + 0.45,
           color=color_shade, alpha=0.18, zorder=0, lw=0)

# Reference lines
ax.axhline(0.0, color=color_ref, linestyle='-', linewidth=0.9, zorder=1)
ax.axvline(x_split, color=color_ref, linestyle='--', linewidth=1.0, zorder=1)

# Dashed subtle grid
ax.grid(True, which='major', linestyle='--', linewidth=0.55,
        color='#94A3B8', alpha=0.28, zorder=0)

# ---------------------------------------------------------------
# Plot series with error bars
# ---------------------------------------------------------------
ax.errorbar(
    quarters, base_treat, yerr=se_treat,
    fmt='-o', color=color_treat,
    markerfacecolor=color_treat, markeredgecolor='#FFFFFF',
    markeredgewidth=0.6, markersize=6.5,
    linewidth=1.7, elinewidth=0.9, capsize=3.0, capthick=0.9,
    zorder=3, label='受干预港区 (n = 38)'
)

ax.errorbar(
    quarters, base_ctrl, yerr=se_ctrl,
    fmt='-s', color=color_ctrl,
    markerfacecolor=color_ctrl, markeredgecolor='#FFFFFF',
    markeredgewidth=0.6, markersize=5.8,
    linewidth=1.7, elinewidth=0.9, capsize=3.0, capthick=0.9,
    zorder=4, label='对照港区 (n = 52)'
)

# ---------------------------------------------------------------
# Axis limits & ticks
# ---------------------------------------------------------------
ax.set_xlim(quarters.min() - 0.55, quarters.max() + 0.45)
ax.set_ylim(-0.30, 0.85)

ax.set_xticks(quarters)
ax.set_xticklabels([str(q) for q in quarters], fontsize=9.0, color=color_text)

yticks = np.arange(-0.2, 0.9, 0.2)
ax.set_yticks(yticks)
ax.set_yticklabels([f'{v:.1f}' for v in yticks], fontsize=9.0, color=color_text)

ax.set_xlabel('距码头自动化改造的季度', fontsize=10.0, color=color_text, labelpad=7)
ax.set_ylabel('装卸效率指数 (标准化 TEU/h)', fontsize=10.0, color=color_text, labelpad=7)

# ---------------------------------------------------------------
# Spine & tick styling
# ---------------------------------------------------------------
for side in ('top', 'right'):
    ax.spines[side].set_visible(False)
for side in ('left', 'bottom'):
    ax.spines[side].set_color(color_spine)
    ax.spines[side].set_linewidth(0.8)

ax.spines['bottom'].set_bounds(quarters.min() - 0.4, quarters.max() + 0.35)

ax.tick_params(axis='both', which='major', direction='out',
               length=3.0, width=0.8, colors=color_spine, labelsize=9.0)

# ---------------------------------------------------------------
# Region headers (pre / post)
# ---------------------------------------------------------------
ax.text(-3.2, 0.855, '改 造 前', ha='center', va='bottom',
        fontsize=9.5, color=color_muted, clip_on=False)
ax.text(2.8, 0.855, '改 造 后', ha='center', va='bottom',
        fontsize=9.5, color=color_muted, clip_on=False)

# ---------------------------------------------------------------
# Statistical annotation (top-left, frameless)
# ---------------------------------------------------------------
ax.text(-5.9, 0.78,
        'DID = 0.34***',
        ha='left', va='center', fontsize=10.0, color=color_text,
        fontweight='semibold')
ax.text(-5.9, 0.68,
        '前期平行趋势检验  p = 0.87',
        ha='left', va='center', fontsize=9.2, color=color_muted)

# ---------------------------------------------------------------
# Frameless legend (lower right, inside axes)
# ---------------------------------------------------------------
leg = ax.legend(
    loc='lower right',
    bbox_to_anchor=(0.99, 0.02),
    frameon=False,
    fontsize=9.2,
    handlelength=1.9,
    handletextpad=0.7,
    labelspacing=0.5,
    borderaxespad=0.3,
)
for txt in leg.get_texts():
    txt.set_color(color_text)

# ---------------------------------------------------------------
# Tight layout & save
# ---------------------------------------------------------------
plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')