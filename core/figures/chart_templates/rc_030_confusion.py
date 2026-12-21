import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.lines import Line2D

from core.figures.plot_utils import get_colormap, get_palette

# ---------------------------------------------------------------- setup
plt.rcParams['font.sans-serif'] = [
    'Noto Sans CJK SC', 'SimHei', 'Microsoft YaHei', 'Arial Unicode MS', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
np.random.seed(20240517)

CMAP = get_colormap()
PALETTE = get_palette('auto')

# ---------------------------------------------------------------- data
# Domain: 公共卫生传播干预政策效应分析
# 4-level policy-response classification task
class_labels = ['强响应', '中等响应', '弱响应', '无响应']
n_cls = len(class_labels)

# Row-normalized confusion matrix (%), row = 真实, col = 预测
conf = np.array([
    [88.4,  7.1,  3.2,  1.3],
    [ 6.8, 82.5,  8.9,  1.8],
    [ 2.7, 10.4, 78.6,  8.3],
    [ 1.1,  2.9,  9.7, 86.3],
])

# Per-class precision / recall / F1 with bootstrap half-widths
n_samples = [412, 358, 241, 187]
metrics = np.array([
    # precision,           recall,              f1
    [(0.879, 0.021), (0.884, 0.020), (0.881, 0.020)],
    [(0.822, 0.026), (0.825, 0.025), (0.823, 0.025)],
    [(0.786, 0.034), (0.786, 0.035), (0.786, 0.034)],
    [(0.842, 0.038), (0.863, 0.036), (0.852, 0.037)],
], dtype=float)

# Macro-level summary
macro_f1 = 0.835
overall_acc = 0.847

# ---------------------------------------------------------------- cmap
# Diagonal = recall (cool sequential), off-diagonal = error (warm sequential)
diag_cmap = LinearSegmentedColormap.from_list(
    'diag_cool', ['#f2f7fb', '#cfe1ee', '#9dc1da', '#5f96bd', '#2f6b96']
)
err_cmap = LinearSegmentedColormap.from_list(
    'off_warm', ['#fdf7f1', '#f8e3cc', '#efc294', '#e09a5c', '#c97430']
)

# ---------------------------------------------------------------- figure
fig = plt.figure(figsize=(7.2, 4.3), facecolor='white')

# ================================================================ panel A: matrix
ax_cm = fig.add_axes([0.135, 0.285, 0.415, 0.605])
ax_cm.set_xlim(0, n_cls)
ax_cm.set_ylim(n_cls, 0)
ax_cm.set_aspect('equal')

for i in range(n_cls):
    for j in range(n_cls):
        v = conf[i, j]
        if i == j:
            fc = diag_cmap(np.clip((v - 60.0) / 40.0, 0.0, 1.0))
            txt_color = '#0f172a' if v < 80 else '#ffffff'
        else:
            fc = err_cmap(np.clip(v / 12.0, 0.0, 1.0))
            txt_color = '#334155' if v < 6 else '#ffffff'
        ax_cm.add_patch(patches.Rectangle(
            (j, i), 1, 1, facecolor=fc, edgecolor='white', linewidth=1.4, zorder=1
        ))
        ax_cm.text(j + 0.5, i + 0.5, f'{v:.1f}', ha='center', va='center',
                   fontsize=10.0, color=txt_color, zorder=2)

# Outer frame
ax_cm.add_patch(patches.Rectangle(
    (0, 0), n_cls, n_cls, facecolor='none', edgecolor='#334155', linewidth=0.8, zorder=3
))
ax_cm.set_xticks(np.arange(n_cls) + 0.5)
ax_cm.set_yticks(np.arange(n_cls) + 0.5)
ax_cm.set_xticklabels(class_labels, fontsize=8.5, color='#334155')
ax_cm.set_yticklabels(class_labels, fontsize=8.5, color='#334155')
ax_cm.tick_params(axis='both', length=0, pad=4)
for s in ax_cm.spines.values():
    s.set_visible(False)

ax_cm.set_xlabel('预测政策响应等级', fontsize=9.5, color='#1e293b', labelpad=6)
ax_cm.set_ylabel('真实政策响应等级', fontsize=9.5, color='#1e293b', labelpad=6)

# small panel label
fig.text(0.045, 0.905, '(a)', fontsize=10, fontweight='bold', color='#0f172a')

# ---------------------------------------------------------------- colorbars
ax_cb1 = fig.add_axes([0.135, 0.180, 0.180, 0.016])
grad1 = np.linspace(0, 1, 200).reshape(1, -1)
ax_cb1.imshow(grad1, aspect='auto', cmap=diag_cmap, extent=[60, 100, 0, 1])
ax_cb1.set_yticks([])
ax_cb1.set_xticks([60, 80, 100])
ax_cb1.set_xticklabels(['60', '80', '100'], fontsize=8, color='#475569')
ax_cb1.tick_params(axis='x', length=2, pad=2, color='#64748b')
for s in ax_cb1.spines.values():
    s.set_edgecolor('#94a3b8'); s.set_linewidth(0.6)
ax_cb1.text(0.5, -1.05, '对角：正确召回 (%)', ha='center', va='top',
            transform=ax_cb1.transAxes, fontsize=8.2, color='#334155')

ax_cb2 = fig.add_axes([0.370, 0.180, 0.180, 0.016])
grad2 = np.linspace(0, 1, 200).reshape(1, -1)
ax_cb2.imshow(grad2, aspect='auto', cmap=err_cmap, extent=[0, 12, 0, 1])
ax_cb2.set_yticks([])
ax_cb2.set_xticks([0, 6, 12])
ax_cb2.set_xticklabels(['0', '6', '12'], fontsize=8, color='#475569')
ax_cb2.tick_params(axis='x', length=2, pad=2, color='#64748b')
for s in ax_cb2.spines.values():
    s.set_edgecolor('#94a3b8'); s.set_linewidth(0.6)
ax_cb2.text(0.5, -1.05, '非对角：误判比例 (%)', ha='center', va='top',
            transform=ax_cb2.transAxes, fontsize=8.2, color='#334155')

# ================================================================ panel B: metrics
ax_m = fig.add_axes([0.635, 0.285, 0.325, 0.605])
ax_m.set_xlim(0.60, 1.02)
ax_m.set_ylim(n_cls, 0)
ax_m.set_axisbelow(True)
ax_m.grid(axis='x', linestyle='--', linewidth=0.5, color='#cbd5e1', alpha=0.28)

# alternating subtle row bands
for i in range(n_cls):
    if i % 2 == 0:
        ax_m.add_patch(patches.Rectangle(
            (0.60, i), 0.42, 1.0, facecolor='#f8fafc', edgecolor='none', zorder=0
        ))

metric_names = ['Precision', 'Recall', 'F1']
metric_colors = [PALETTE[0], PALETTE[2], PALETTE[4]] if len(PALETTE) >= 5 else \
                [PALETTE[0], PALETTE[1], PALETTE[2]]
offsets = [-0.24, 0.0, 0.24]

for i in range(n_cls):
    yc = i + 0.5
    for k in range(3):
        val, err = metrics[i, k]
        c = metric_colors[k]
        ax_m.plot([val - err, val + err], [yc + offsets[k]] * 2,
                  color=c, linewidth=1.6, solid_capstyle='round', zorder=3)
        ax_m.plot([val], [yc + offsets[k]], marker='o', markersize=4.6,
                  markerfacecolor=c, markeredgecolor='white', markeredgewidth=0.7,
                  zorder=4)

ax_m.set_yticks(np.arange(n_cls) + 0.5)
ax_m.set_yticklabels([f'{c}\n(n={n})' for c, n in zip(class_labels, n_samples)],
                     fontsize=8.0, color='#334155')
ax_m.tick_params(axis='y', length=0, pad=6)
ax_m.set_xticks([0.65, 0.75, 0.85, 0.95])
ax_m.set_xticklabels(['0.65', '0.75', '0.85', '0.95'], fontsize=8, color='#475569')
ax_m.tick_params(axis='x', length=2.5, pad=3, color='#64748b')
ax_m.set_xlabel('分类性能指标（含 95% 区间）', fontsize=9.5, color='#1e293b', labelpad=6)
ax_m.spines['top'].set_visible(False)
ax_m.spines['right'].set_visible(False)
ax_m.spines['left'].set_color('#334155'); ax_m.spines['left'].set_linewidth(0.8)
ax_m.spines['bottom'].set_color('#334155'); ax_m.spines['bottom'].set_linewidth(0.8)

# frameless legend
handles = [Line2D([0], [0], color=metric_colors[k], lw=1.8, marker='o',
                  markersize=4.6, markerfacecolor=metric_colors[k],
                  markeredgecolor='white', markeredgewidth=0.7,
                  label=metric_names[k]) for k in range(3)]
ax_m.legend(handles=handles, loc='lower center', bbox_to_anchor=(0.5, -0.26),
            ncol=3, frameon=False, fontsize=8.5, handletextpad=0.4, columnspacing=1.4)

fig.text(0.575, 0.905, '(b)', fontsize=10, fontweight='bold', color='#0f172a')

# ---------------------------------------------------------------- annotation footer
fig.text(0.135, 0.035,
         f'样本量 N = {sum(n_samples)}    总体准确率 = {overall_acc:.1%}    '
         f'宏平均 F1 = {macro_f1:.3f}',
         fontsize=8.2, color='#475569')

# ---------------------------------------------------------------- save
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')