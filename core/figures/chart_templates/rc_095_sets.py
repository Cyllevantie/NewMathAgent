import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from core.figures.plot_utils import get_palette

plt.rcParams['font.sans-serif'] = [
    'SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC', 'WenQuanYi Micro Hei',
    'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')
np.random.seed(20250001)

# ---------------- Synthetic data: urban heat island & vegetation intersection ----------------
# 7 environmental/layout indicators (rows, top->bottom)
row_labels = [
    '高植被覆盖 (NDVI>0.5)',
    '中植被覆盖 (0.3–0.5)',
    '低植被覆盖 (NDVI<0.3)',
    '水体邻近',
    '高密度建成区',
    '绿地斑块破碎化',
    '地表反照率偏低',
]
n_rows = len(row_labels)

# 20 intersection columns, sorted descending
values = np.array([412, 338, 271, 214, 198, 176, 145, 121, 108,
                   96, 84, 73, 61, 55, 47, 38, 31, 26, 22, 18])

# Active row membership per column (frozen deterministic semantics)
combinations = [
    [4],
    [0, 4],
    [0],
    [2, 4],
    [0, 2, 4],
    [1, 2, 4],
    [1, 4],
    [3, 4],
    [0, 1, 4],
    [0, 3],
    [2, 3],
    [0, 2, 3],
    [1, 6],
    [4, 5],
    [0, 5],
    [2, 5],
    [0, 6],
    [2, 6],
    [3, 6],
    [0, 3, 6],
]
n_cols = len(values)
x = np.arange(n_cols)

# Per-set marginal sizes (left bars)
set_sizes = np.array([1240, 610, 980, 470, 890, 320, 355])
# grey category coloring (single hue gradation using palette indices)
row_color_idx = [0, 0, 1, 1, 2, 2, 3]  # mapped onto PALETTE

# Column-level category coloring: 0=intersect with high-veg, 1=mid, 2=low-only, 3=other
def col_category(members):
    if 0 in members:
        return 0
    if 1 in members:
        return 1
    if 2 in members:
        return 2
    return 3

col_cat = [col_category(m) for m in combinations]
col_color_idx = [0, 0, 0, 2, 0, 1, 1, 3, 0, 2, 2, 0, 1, 2, 2, 2, 0, 2, 3, 0]
bar_colors = [PALETTE[i] for i in col_color_idx]

# ---------------- Figure & axes layout ----------------
fig = plt.figure(figsize=(7.4, 4.4), facecolor='white')
gs = GridSpec(2, 2, figure=fig,
              width_ratios=[0.24, 0.76],
              height_ratios=[0.95, 1.55],
              wspace=0.05, hspace=0.08,
              left=0.11, right=0.985, top=0.94, bottom=0.14)

ax_top = fig.add_subplot(gs[0, 1])
ax_mat = fig.add_subplot(gs[1, 1])
ax_set = fig.add_subplot(gs[1, 0])

# ---------------- Top bar chart ----------------
ax_top.bar(x, values, width=0.66, color=bar_colors,
           edgecolor='none', zorder=3)
ax_top.set_xlim(-0.7, n_cols - 0.3)
ax_top.set_ylim(0, values.max() * 1.18)
ax_top.set_xticks([])
ax_top.set_yticks([0, 100, 200, 300, 400])
ax_top.tick_params(axis='y', labelsize=8.5, length=2.5, width=0.7,
                   colors='#334155')
ax_top.set_ylabel('交集频次 (n)', fontsize=9.2, color='#334155')
ax_top.grid(axis='y', linestyle='--', linewidth=0.6,
            color='#94a3b8', alpha=0.28, zorder=0)
ax_top.set_axisbelow(True)
for s in ['top', 'right', 'bottom']:
    ax_top.spines[s].set_visible(False)
ax_top.spines['left'].set_linewidth(0.8)
ax_top.spines['left'].set_color('#334155')

for i, v in enumerate(values):
    ax_top.text(i, v + values.max() * 0.02, f'{v}',
                ha='center', va='bottom', fontsize=7.2,
                color='#334155', rotation=0)

# ---------------- Intersection matrix ----------------
ax_mat.set_xlim(-0.7, n_cols - 0.3)
ax_mat.set_ylim(n_rows - 0.5, -0.5)
ax_mat.set_xticks([])
ax_mat.set_yticks([])
for s in ['top', 'right', 'bottom', 'left']:
    ax_mat.spines[s].set_visible(False)

# Faint row guide lines
for r in range(n_rows):
    ax_mat.axhline(r, color='#cbd5e1', lw=0.5, alpha=0.55, zorder=1)

for i, members in enumerate(combinations):
    if members:
        ys = members
        ymin, ymax = min(ys), max(ys)
        ax_mat.plot([i, i], [ymin, ymax], color='#64748b',
                    lw=1.1, zorder=2)
    for r in range(n_rows):
        fill = r in members
        ax_mat.scatter(i, r,
                       s=46 if fill else 22,
                       color=PALETTE[col_color_idx[i]] if fill else '#e2e8f0',
                       edgecolor='#334155' if fill else '#cbd5e1',
                       linewidth=0.7,
                       zorder=3 if fill else 2)

# ---------------- Left marginal big set-size bars ----------------
y_pos = np.arange(n_rows)
col_set_colors = [PALETTE[row_color_idx[r]] for r in range(n_rows)]
ax_set.barh(y_pos, set_sizes, height=0.66,
            color=col_set_colors, edgecolor='none', zorder=3)

ax_set.set_ylim(n_rows - 0.5, -0.5)
ax_set.set_xlim(0, set_sizes.max() * 1.28)
ax_set.set_yticks(y_pos)
ax_set.set_yticklabels(row_labels, fontsize=8.6, color='#1e293b')
ax_set.tick_params(axis='y', length=0)
ax_set.tick_params(axis='x', labelsize=8.0, length=2.5,
                   width=0.7, colors='#334155')
ax_set.set_xlabel('涉及像元数 (×10³)', fontsize=9.0, color='#334155')
ax_set.set_xticks([0, 400, 800, 1200])
ax_set.set_xticklabels(['0', '400', '800', '1200'])
ax_set.grid(axis='x', linestyle='--', linewidth=0.55,
            color='#94a3b8', alpha=0.28, zorder=0)
ax_set.set_axisbelow(True)
for s in ['top', 'right']:
    ax_set.spines[s].set_visible(False)
ax_set.spines['left'].set_linewidth(0.8)
ax_set.spines['left'].set_color('#334155')
ax_set.spines['bottom'].set_linewidth(0.8)
ax_set.spines['bottom'].set_color('#334155')

for r, v in enumerate(set_sizes):
    ax_set.text(v + set_sizes.max() * 0.02, r, f'{v}',
                va='center', ha='left', fontsize=7.3, color='#334155')

# ---------------- Legend (frameless, subtle) ----------------
from matplotlib.lines import Line2D
legend_handles = [
    Line2D([0], [0], marker='s', color='none',
           markerfacecolor=PALETTE[0], markersize=7,
           label='高植被关联型'),
    Line2D([0], [0], marker='s', color='none',
           markerfacecolor=PALETTE[1], markersize=7,
           label='中植被关联型'),
    Line2D([0], [0], marker='s', color='none',
           markerfacecolor=PALETTE[2], markersize=7,
           label='低植被关联型'),
    Line2D([0], [0], marker='s', color='none',
           markerfacecolor=PALETTE[3], markersize=7,
           label='其他组合'),
]
ax_top.legend(handles=legend_handles, frameon=False,
              fontsize=7.8, loc='upper right',
              ncol=2, handletextpad=0.35, columnspacing=1.0,
              borderpad=0.2, labelcolor='#1e293b')

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')