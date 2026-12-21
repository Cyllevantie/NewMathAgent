import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from core.figures.plot_utils import get_palette

# ---------------------------------------------------------------
# Global style
# ---------------------------------------------------------------
plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC', 'PingFang SC',
    'WenQuanYi Micro Hei', 'Heiti SC', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['mathtext.default'] = 'regular'

PALETTE = get_palette('auto')

np.random.seed(20250817)

# ---------------------------------------------------------------
# Synthetic data  —  流域水库防洪与生态流量评估
# ---------------------------------------------------------------
# Feature groups
GROUP_META = {
    'hydro':  {'label': '水文气象', 'color': PALETTE[0]},
    'reserv': {'label': '水库调度', 'color': PALETTE[1]},
    'ecol':   {'label': '生态需求', 'color': PALETTE[2]},
    'soil':   {'label': '下垫面',   'color': PALETTE[3]},
}

features = [
    # name,                          point,  lo,    hi,    group,   effect
    ('前期流域平均降雨量',            0.286, 0.211, 0.361, 'hydro',  +1),
    ('水库汛限水位动态调整幅度',      0.241, 0.168, 0.298, 'reserv', +1),
    ('生态基流保证率阈值',            0.187, 0.122, 0.243, 'ecol',   +1),
    ('土壤饱和导水率',                0.149, 0.089, 0.201, 'soil',   +1),
    ('上游来水预报误差',              0.121, 0.062, 0.175, 'hydro',  -1),
    ('水库预泄流量比例',              0.098, 0.044, 0.148, 'reserv', +1),
    ('植被覆盖度变化率',              0.074, 0.021, 0.112, 'soil',   -1),
    ('鱼类产卵敏感期水位',            0.052, 0.011, 0.088, 'ecol',   -1),
    ('水面蒸发折算系数',              0.031, 0.003, 0.058, 'hydro',  +1),
    ('库区淤积系数',                  0.012, 0.000, 0.026, 'soil',   -1),
]

n_rows = len(features)

# ---------------------------------------------------------------
# Figure
# ---------------------------------------------------------------
fig, ax = plt.subplots(figsize=(6.8, 4.3), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')
ax.set_axisbelow(True)

y_positions = np.arange(n_rows, 0, -1)  # top row = n_rows

# Vertical reference & grid
ax.axvline(0.0, color='#475569', linestyle='--', linewidth=0.9, zorder=1)
for gx in np.arange(0.05, 0.45, 0.05):
    ax.axvline(gx, color='#CBD5E1', linewidth=0.5, alpha=0.28, zorder=0)

# ---------------------------------------------------------------
# Plot each feature row
# ---------------------------------------------------------------
for i, (name, pt, lo, hi, grp, effect) in enumerate(features):
    y = y_positions[i]
    col = GROUP_META[grp]['color']

    # Permutation interval as thin horizontal band (whisker-like)
    ax.plot([lo, hi], [y, y], color=col, linewidth=4.2,
            solid_capstyle='round', alpha=0.22, zorder=2)
    ax.plot([lo, hi], [y, y], color=col, linewidth=1.15,
            solid_capstyle='round', alpha=0.85, zorder=2)
    # End caps
    ax.plot([lo, lo], [y - 0.12, y + 0.12], color=col,
            linewidth=1.0, alpha=0.75, zorder=2)
    ax.plot([hi, hi], [y - 0.12, y + 0.12], color=col,
            linewidth=1.0, alpha=0.75, zorder=2)

    # Stem from 0 to point estimate
    ax.plot([0.0, pt], [y, y], color=col, linewidth=1.6,
            alpha=0.65, zorder=3)

    # Lollipop head — filled for positive, open for negative
    if effect > 0:
        ax.plot(pt, y, marker='o', markersize=8.2,
                markerfacecolor=col, markeredgecolor=col,
                markeredgewidth=0.9, zorder=5)
    else:
        ax.plot(pt, y, marker='o', markersize=7.8,
                markerfacecolor='#FFFFFF', markeredgecolor=col,
                markeredgewidth=1.9, zorder=5)

    # Numeric annotation at right
    ax.text(0.395, y, f'{pt:.3f}',
            ha='right', va='center', fontsize=9.0,
            color='#475569', zorder=6)

# ---------------------------------------------------------------
# Axis cosmetics
# ---------------------------------------------------------------
ax.set_yticks(y_positions)
ax.set_yticklabels([f'{name}' for name, _, _, _, _, _ in features],
                   fontsize=9.0, color='#1E293B')
ax.tick_params(axis='y', length=0, pad=6)
ax.tick_params(axis='x', direction='out', length=3.5, width=0.7,
               colors='#475569', pad=4, labelsize=9.0)

ax.set_xlim(-0.025, 0.40)
ax.set_ylim(0.35, n_rows + 0.85)

ax.set_xlabel('置换重要性  ΔR² (留出集)', fontsize=9.8,
              color='#1E293B', labelpad=7)

# Spines
for sp in ['top', 'right']:
    ax.spines[sp].set_visible(False)
for sp in ['left', 'bottom']:
    ax.spines[sp].set_color('#334155')
    ax.spines[sp].set_linewidth(0.8)

# ---------------------------------------------------------------
# Frameless legend
# ---------------------------------------------------------------
group_handles = [
    Line2D([0], [0], color=GROUP_META[g]['color'], linewidth=3.0,
           alpha=0.85, label=GROUP_META[g]['label'])
    for g in ['hydro', 'reserv', 'ecol', 'soil']
]
effect_handles = [
    Line2D([0], [0], marker='o', markersize=7.2, linestyle='none',
           markerfacecolor='#334155', markeredgecolor='#334155',
           markeredgewidth=0.9, label='正向响应'),
    Line2D([0], [0], marker='o', markersize=6.8, linestyle='none',
           markerfacecolor='#FFFFFF', markeredgecolor='#334155',
           markeredgewidth=1.7, label='负向响应'),
    Line2D([0], [0], color='#475569', linestyle='--', linewidth=0.9,
           label='零效应基准'),
]

leg1 = ax.legend(handles=group_handles, loc='lower right',
                 bbox_to_anchor=(0.995, 0.135), ncol=2,
                 frameon=False, fontsize=8.6, handlelength=1.5,
                 handletextpad=0.5, columnspacing=1.0,
                 labelspacing=0.45)
leg1.set_zorder(10)

leg2 = ax.legend(handles=effect_handles, loc='lower right',
                 bbox_to_anchor=(0.995, 0.005), ncol=1,
                 frameon=False, fontsize=8.6, handlelength=1.5,
                 handletextpad=0.5, labelspacing=0.45)
leg2.set_zorder(10)
ax.add_artist(leg1)

for lg in (leg1, leg2):
    for txt in lg.get_texts():
        txt.set_color('#1E293B')

plt.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')