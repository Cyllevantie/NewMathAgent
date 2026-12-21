import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.lines import Line2D
from core.figures.plot_utils import get_palette

PALETTE = get_palette('auto')

np.random.seed(42)

# ----------------------------------------------------------------------
# Synthetic data: 海上风电场尾流损失与发电增益 — 控制策略组合出现频次
# Rows: 10 个控制/运行模式（上下两组：尾流损失抑制 vs. 发电增益提升）
# ----------------------------------------------------------------------
row_labels = [
    '偏航尾流舵偏-基础',
    '偏航尾流舵偏-协同',
    '轴诱导因子-基础',
    '轴诱导因子-协同',
    '桨距解耦-基础',
    '阵列重构-基础',
    '阵列重构-协同',
    '尾流叠加修正',
    '协方差约束-基础',
    '协方差约束-协同',
]

# 交集柱高度（出现频次），已降序排列
bar_values = np.array([
    312, 287, 198, 174, 163, 151, 149, 142, 136, 128,
    121, 118, 104, 97, 88, 84, 79, 73, 68, 61,
    55, 49, 44, 41, 38, 34,
])

n_bars = len(bar_values)
x = np.arange(n_bars)
n_rows = len(row_labels)
y = np.arange(n_rows)[::-1]  # 0 在上，9 在下

# 每个交集包含的行索引
active_cols = [
    [0, 5], [1, 6], [0, 1, 5], [2], [3, 7], [1],
    [5, 9], [6, 8], [4, 9], [0, 6],
    [2, 5], [1, 4, 7], [7, 9], [8],
    [3, 8], [5, 8], [0, 9], [6, 7], [1, 5, 9], [2, 6],
    [4, 8], [7], [0, 5, 8], [1, 7], [3], [5],
]

# 分组颜色类型：'loss'（仅尾流损失抑制组）、'gain'（仅发电增益组）、'cross'（跨组）
type_map = {
    'loss': PALETTE[0],
    'gain': PALETTE[1],
    'cross': PALETTE[2],
}
bar_types = []
for rows in active_cols:
    has_loss = any(r < 5 for r in rows)
    has_gain = any(r >= 5 for r in rows)
    if has_loss and has_gain:
        bar_types.append('cross')
    elif has_loss:
        bar_types.append('loss')
    else:
        bar_types.append('gain')
bar_colors = [type_map[t] for t in bar_types]

# ----------------------------------------------------------------------
# 图形与网格
# ----------------------------------------------------------------------
fig = plt.figure(figsize=(7.2, 4.5), facecolor='white')
gs = fig.add_gridspec(
    2, 2,
    width_ratios=[1.05, 5.6],
    height_ratios=[1.4, 2.3],
    wspace=0.015,
    hspace=0.06,
)

ax_top = fig.add_subplot(gs[0, 1])
ax_left = fig.add_subplot(gs[1, 0])
ax_matrix = fig.add_subplot(gs[1, 1])

# ----------------------------------------------------------------------
# 1. 顶部交集柱状图
# ----------------------------------------------------------------------
bars = ax_top.bar(x, bar_values, color=bar_colors, width=0.68,
                  edgecolor='white', linewidth=0.4)
ax_top.set_xlim(-0.6, n_bars - 0.4)
ax_top.set_ylim(0, bar_values.max() * 1.22)
ax_top.set_yticks([0, 100, 200, 300])
ax_top.tick_params(axis='y', labelsize=8.5, length=2.5, pad=2, colors='#334155')
ax_top.set_xticks([])
ax_top.set_ylabel('交集频次', fontsize=9.5, labelpad=5, color='#1e293b')
ax_top.spines['top'].set_visible(False)
ax_top.spines['right'].set_visible(False)
ax_top.spines['left'].set_color('#334155')
ax_top.spines['left'].set_linewidth(0.8)
ax_top.spines['bottom'].set_color('#334155')
ax_top.spines['bottom'].set_linewidth(0.8)
ax_top.grid(axis='y', linestyle='--', linewidth=0.5, color='#94a3b8', alpha=0.28)
ax_top.set_axisbelow(True)

for i, v in enumerate(bar_values):
    ax_top.text(i, v + bar_values.max() * 0.015, str(int(v)),
                rotation=90, ha='center', va='bottom',
                fontsize=7.0, color='#334155')

legend_handles = [
    patches.Patch(facecolor=type_map['loss'], label='仅尾流损失抑制组'),
    patches.Patch(facecolor=type_map['gain'], label='仅发电增益组'),
    patches.Patch(facecolor=type_map['cross'], label='跨组联合'),
]
ax_top.legend(handles=legend_handles, loc='upper right', frameon=False,
              fontsize=8.0, handlelength=1.2, handleheight=1.0,
              labelspacing=0.25, borderaxespad=0.2,
              bbox_to_anchor=(1.0, 1.06))

# ----------------------------------------------------------------------
# 2. 交集矩阵
# ----------------------------------------------------------------------
# 行背景轻微分组条带
ax_matrix.axhspan(y[5] - 0.5, y[0] + 0.5, color='#ffffff', zorder=0)
ax_matrix.axhspan(y[9] - 0.5, y[5] - 0.5, color=PALETTE[3], alpha=0.06, zorder=0)

# 空位：小圆点
for col in range(n_bars):
    for row in range(n_rows):
        if row not in active_cols[col]:
            ax_matrix.plot(col, y[row], marker='o', markersize=5.8,
                           markerfacecolor='none',
                           markeredgecolor='#cbd5e1',
                           markeredgewidth=0.55, zorder=2)

# 实心点与连接线
for col in range(n_bars):
    rows = active_cols[col]
    if len(rows) > 1:
        y_vals = [y[r] for r in rows]
        ax_matrix.plot([col, col], [min(y_vals), max(y_vals)],
                       color='#475569', linewidth=1.25, zorder=3, solid_capstyle='round')
    for r in rows:
        if r < 5:
            fc = PALETTE[0]
            ec = '#1e293b'
        else:
            fc = PALETTE[1]
            ec = '#1e293b'
        ax_matrix.plot(col, y[r], marker='o', markersize=6.2,
                       markerfacecolor=fc, markeredgecolor=ec,
                       markeredgewidth=0.85, zorder=4)

ax_matrix.set_xlim(-0.6, n_bars - 0.4)
ax_matrix.set_ylim(n_rows - 0.5, -0.5)
ax_matrix.set_xticks([])
ax_matrix.set_yticks([])
for sp in ax_matrix.spines.values():
    sp.set_visible(False)

# ----------------------------------------------------------------------
# 3. 左侧边际条（集合大小）
# ----------------------------------------------------------------------
left_bar_vals = np.array([620, 590, 710, 540, 480, 580, 560, 670, 500, 450])
left_bar_colors = [PALETTE[0]] * 5 + [PALETTE[1]] * 5

ax_left.axhspan(y[5] - 0.5, y[0] + 0.5, color='#ffffff', zorder=0)
ax_left.axhspan(y[9] - 0.5, y[5] - 0.5, color=PALETTE[3], alpha=0.06, zorder=0)

ax_left.barh(y, left_bar_vals, height=0.42, color=left_bar_colors,
             edgecolor='white', linewidth=0.4, zorder=3)
ax_left.set_xlim(left_bar_vals.max() * 1.12, 0)
ax_left.set_ylim(n_rows - 0.5, -0.5)
ax_left.set_yticks(y)
ax_left.set_yticklabels(row_labels, fontsize=8.2, color='#1e293b')
ax_left.tick_params(axis='y', length=0, pad=4)
ax_left.set_xticks([0, 300, 600])
ax_left.tick_params(axis='x', labelsize=8.0, length=2.5, pad=2, colors='#334155')
ax_left.set_xlabel('集合规模', fontsize=9.0, labelpad=5, color='#1e293b')
ax_left.spines['top'].set_visible(False)
ax_left.spines['right'].set_visible(False)
ax_left.spines['left'].set_visible(False)
ax_left.spines['bottom'].set_color('#334155')
ax_left.spines['bottom'].set_linewidth(0.8)
ax_left.grid(axis='x', linestyle='--', linewidth=0.5, color='#94a3b8', alpha=0.28)
ax_left.set_axisbelow(True)

fig.subplots_adjust(left=0.10, right=0.985, top=0.96, bottom=0.13)
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')