import matplotlib.pyplot as plt
import numpy as np
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
from scipy.optimize import minimize

from core.figures.plot_utils import get_colormap, get_palette

np.random.seed(42)

plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 9

CMAP = get_colormap()
PALETTE = get_palette('auto')

# ---------------------------------------------------------------------------
# 1. 合成数据：高速铁路客流预测与准点率诊断 —— 可行域建模
#    x1: 高峰时段开行列数 (列/小时)
#    x2: 站台占用冗余度 (%) —— 作为准点率保障裕量的逆指标代理
# ---------------------------------------------------------------------------
x1_grid = np.linspace(0, 32, 420)
x2_grid = np.linspace(0, 44, 420)
X1, X2 = np.meshgrid(x1_grid, x2_grid)

# 约束 (all <= 0 means violated, i.e. feasible = all constraints satisfied)
# C1: 线路通过能力上限:  0.9*x1 + 0.55*x2 <= 28.5
# C2: 供电分区负荷约束:  0.35*x1 + 0.85*x2 <= 30.0
# C3: 折返作业时间约束(非线性, 越接近饱和越紧): 0.05*x1**1.6 + 0.6*x2 <= 22.0
# C4: 准点率诊断下限 (必须满足):  0.18*x1 + 0.12*x2 <= 7.2  -> 这是"不可违背"的准点冗余
g1 = 0.90 * X1 + 0.55 * X2 - 28.5
g2 = 0.35 * X1 + 0.85 * X2 - 30.0
g3 = 0.05 * X1 ** 1.6 + 0.60 * X2 - 22.0
g4 = 0.18 * X1 + 0.12 * X2 - 7.2

G_stack = np.stack([g1, g2, g3, g4], axis=0)
violation = np.max(G_stack, axis=0)  # >0 表示违反某约束
feasible = violation <= 0

# 目标函数(用于着色): 客流周转量综合得分 (越大越好) —— 线性 + 轻微凹性
objective = 1.35 * X1 + 1.05 * X2 - 0.012 * (X1 ** 2) - 0.008 * (X2 ** 2)

# 在可行域内寻找约束最优
mask_eval = feasible
X1_feas = X1[mask_eval]
X2_feas = X2[mask_eval]
obj_feas = objective[mask_eval]
idx_best = np.argmax(obj_feas)
x1_opt, x2_opt = X1_feas[idx_best], X2_feas[idx_best]
obj_opt = obj_feas[idx_best]

# 无约束最优 (解析: d/dx1=1.35-0.024*x1=0 -> x1=56.25, 但超出范围, 取边界附近)
x1_uncon, x2_uncon = 32.0, 44.0
obj_uncon = (1.35 * x1_uncon + 1.05 * x2_uncon
             - 0.012 * x1_uncon ** 2 - 0.008 * x2_uncon ** 2)

# 计算活跃约束余量 (用于右侧面板)
slack_values = {
    'Line capacity': max(0.0, -g1[np.unravel_index(idx_best, X1.shape)]) if mask_eval.any() else 0.0,
    'Power load':    max(0.0, -g2[np.unravel_index(idx_best, X1.shape)]) if mask_eval.any() else 0.0,
    'Turnaround':    max(0.0, -g3[np.unravel_index(idx_best, X1.shape)]) if mask_eval.any() else 0.0,
    'Punctuality':   max(0.0, -g4[np.unravel_index(idx_best, X1.shape)]) if mask_eval.any() else 0.0,
}
# 重新计算真实 slack（被选点在网格上, 用连续函数取值更准确）
slack_exact = {
    'Line capacity': 28.5 - (0.90 * x1_opt + 0.55 * x2_opt),
    'Power load':    30.0 - (0.35 * x1_opt + 0.85 * x2_opt),
    'Turnaround':    22.0 - (0.05 * x1_opt ** 1.6 + 0.60 * x2_opt),
    'Punctuality':   7.2 - (0.18 * x1_opt + 0.12 * x2_opt),
}

# ---------------------------------------------------------------------------
# 2. 图形布局
# ---------------------------------------------------------------------------
fig = plt.figure(figsize=(7.3, 4.4), facecolor='white')
gs = fig.add_gridspec(2, 2, width_ratios=[2.65, 1.0],
                      height_ratios=[1, 1], wspace=0.16, hspace=0.40,
                      left=0.085, right=0.975, top=0.93, bottom=0.13)

ax_main = fig.add_subplot(gs[:, 0])
ax_top = fig.add_subplot(gs[0, 1])
ax_bot = fig.add_subplot(gs[1, 1])

# ---------------------------------------------------------------------------
# 3. 主面板：可行域图
# ---------------------------------------------------------------------------
ax_main.set_facecolor('white')
for spine in ['top', 'right']:
    ax_main.spines[spine].set_visible(False)
for spine in ['left', 'bottom']:
    ax_main.spines[spine].set_color('#334155')
    ax_main.spines[spine].set_linewidth(0.8)

# 违反约束区域：轻微浅灰背景 (只显示未可行区)
ax_main.contourf(X1, X2, (~feasible).astype(float),
                 levels=[0.5, 1.5], colors=['#F4F5F7'], alpha=0.85, zorder=0)

# 可行域着色：用 CMAP 映射目标函数
obj_masked = np.where(feasible, objective, np.nan)
vmin, vmax = np.nanmin(obj_masked), np.nanmax(obj_masked)
cf = ax_main.contourf(X1, X2, obj_masked, levels=22, cmap=CMAP,
                      vmin=vmin, vmax=vmax, alpha=0.92, zorder=2)
cbar = fig.colorbar(cf, ax=ax_main, fraction=0.045, pad=0.02, aspect=26)
cbar.set_label('客流周转综合得分', fontsize=8.5, color='#334155', labelpad=5)
cbar.ax.tick_params(labelsize=7.5, colors='#475569', length=2.5, width=0.6)
cbar.outline.set_edgecolor('#94A3B8')
cbar.outline.set_linewidth(0.6)

# 可行域边界
ax_main.contour(X1, X2, feasible.astype(float), levels=[0.5],
                colors=['#0F172A'], linewidths=1.15, zorder=4)

# 约束曲线 (用于清晰标注)
# 将可行边界单独画出：g1、g2、g3 中起约束作用的线段
mask_surface = (feasible & (violation > -0.05))
ax_main.contour(X1, X2, g1, levels=[0], colors=[PALETTE[0]],
                linewidths=0.85, linestyles='--', alpha=0.85, zorder=3)
ax_main.contour(X1, X2, g2, levels=[0], colors=[PALETTE[1]],
                linewidths=0.85, linestyles='--', alpha=0.85, zorder=3)
ax_main.contour(X1, X2, g3, levels=[0], colors=[PALETTE[2]],
                linewidths=0.85, linestyles='--', alpha=0.85, zorder=3)
ax_main.contour(X1, X2, g4, levels=[0], colors=[PALETTE[3]],
                linewidths=0.85, linestyles=':', alpha=0.85, zorder=3)

# 最优解标记
ax_main.scatter([x1_opt], [x2_opt], marker='*', s=200,
                facecolor=PALETTE[3], edgecolor='#0F172A',
                linewidth=0.9, zorder=8, label='约束最优解')
# 仅标出无约束方向（不画在界外, 用一个箭头指向外）
ax_main.annotate('', xy=(x1_uncon - 1.0, x2_uncon - 1.0),
                 xytext=(x1_opt + 0.5, x2_opt + 0.6),
                 arrowprops=dict(arrowstyle='->', color='#64748B',
                                 lw=0.9, ls='--', shrinkA=0, shrinkB=0),
                 zorder=6)
ax_main.text(29.6, 41.2, '无约束极值方向', fontsize=7.4,
             color='#475569', ha='right', va='center', style='italic')

# 可行域文字标注（放在内部空白处）
ax_main.text(5.2, 6.0, '可行域', fontsize=9.0, color='#0F172A',
             ha='left', va='bottom', fontweight='bold',
             bbox=dict(boxstyle='round,pad=0.20', fc='white',
                       ec='#94A3B8', lw=0.5, alpha=0.82))

ax_main.text(24.0, 35.5, '不可行·约束冲突区', fontsize=8.0,
             color='#64748B', ha='center', va='center', style='italic')

# 坐标轴标签
ax_main.set_xlabel('高峰时段开行列数 $x_1$ (列·h$^{-1}$)', fontsize=9.5, color='#1E293B')
ax_main.set_ylabel('站台占用冗余度 $x_2$ (%)', fontsize=9.5, color='#1E293B')
ax_main.set_xlim(0, 32)
ax_main.set_ylim(0, 44)
ax_main.set_xticks(np.arange(0, 33, 4))
ax_main.set_yticks(np.arange(0, 45, 8))
ax_main.tick_params(labelsize=8.0, colors='#334155', length=2.5, width=0.6)
ax_main.grid(True, linestyle='--', linewidth=0.5, color='#CBD5E1',
             alpha=0.28, zorder=0)
ax_main.set_axisbelow(True)

# 图例（frameless, 放在右下空白处）
legend_handles = [
    mpatches.Patch(facecolor=CMAP(0.55), edgecolor='none', alpha=0.9,
                   label='可行域·目标值'),
    Line2D([0], [0], color='#475569', lw=0.85, ls='--', label='线路通过能力'),
    Line2D([0], [0], color=PALETTE[1], lw=0.85, ls='--', label='供电分区负荷'),
    Line2D([0], [0], color=PALETTE[2], lw=0.85, ls='--', label='折返作业时间'),
    Line2D([0], [0], color=PALETTE[3], lw=0.85, ls=':', label='准点率诊断下限'),
    Line2D([0], [0], marker='*', color='none', markerfacecolor=PALETTE[3],
           markeredgecolor='#0F172A', markersize=9.5, label='约束最优解'),
]
ax_main.legend(handles=legend_handles, loc='upper right',
               bbox_to_anchor=(0.985, 0.975), frameon=False,
               fontsize=7.4, handlelength=1.6, handletextpad=0.55,
               labelspacing=0.45, borderaxespad=0.2)

# ---------------------------------------------------------------------------
# 4. 右上面板：活跃约束余量排序
# ---------------------------------------------------------------------------
ax_top.set_facecolor('white')
for spine in ['top', 'right']:
    ax_top.spines[spine].set_visible(False)
for spine in ['left', 'bottom']:
    ax_top.spines[spine].set_color('#334155')
    ax_top.spines[spine].set_linewidth(0.8)

labels_slack = ['线路通过\n能力', '供电分区\n负荷', '折返作业\n时间', '准点率\n诊断下限']
values_slack = [slack_exact['Line capacity'], slack_exact['Power load'],
                slack_exact['Turnaround'], slack_exact['Punctuality']]
y_pos = np.arange(len(labels_slack))
bar_colors = [PALETTE[0], PALETTE[1], PALETTE[2], PALETTE[3]]

bars = ax_top.barh(y_pos, values_slack, height=0.56,
                   color=bar_colors, edgecolor='none', alpha=0.88, zorder=3)
ax_top.set_yticks(y_pos)
ax_top.set_yticklabels(labels_slack, fontsize=7.6, color='#334155')
ax_top.invert_yaxis()
ax_top.set_xlabel('最优解处约束余量', fontsize=8.2, color='#1E293B', labelpad=3)
ax_top.set_xlim(0, max(values_slack) * 1.32 + 0.6)
ax_top.tick_params(axis='x', labelsize=7.4, colors='#334155', length=2.2, width=0.55)
ax_top.tick_params(axis='y', length=0)
ax_top.grid(True, axis='x', linestyle='--', linewidth=0.5,
            color='#CBD5E1', alpha=0.28, zorder=0)
ax_top.set_axisbelow(True)

for bar, val in zip(bars, values_slack):
    ax_top.text(val + max(values_slack) * 0.035, bar.get_y() + bar.get_height() / 2,
                f'{val:.1f}', va='center', ha='left',
                fontsize=7.4, color='#0F172A')

ax_top.set_title('(a) 约束紧致度诊断', fontsize=8.8, loc='left',
                 color='#0F172A', fontweight='bold', pad=5)

# ---------------------------------------------------------------------------
# 5. 右下面板：目标函数等值线与最优点位置
# ---------------------------------------------------------------------------
ax_bot.set_facecolor('white')
for spine in ['top', 'right']:
    ax_bot.spines[spine].set_visible(False)
for spine in ['left', 'bottom']:
    ax_bot.spines[spine].set_color('#334155')
    ax_bot.spines[spine].set_linewidth(0.8)

# 在可行域内取样本, 绘制目标投影散点
sample_idx = np.random.choice(X1_feas.size, size=min(1400, X1_feas.size), replace=False)
x1_s = X1_feas[sample_idx]
x2_s = X2_feas[sample_idx]
obj_s = obj_feas[sample_idx]

sc = ax_bot.scatter(x1_s, x2_s, c=obj_s, cmap=CMAP,
                    s=9, alpha=0.70, linewidths=0, zorder=3)
ax_bot.scatter([x1_opt], [x2_opt], marker='*', s=150,
               facecolor=PALETTE[3], edgecolor='#0F172A',
               linewidth=0.85, zorder=6)

ax_bot.set_xlabel('$x_1$ 开行列数', fontsize=8.2, color='#1E293B', labelpad=2)
ax_bot.set_ylabel('$x_2$ 冗余度', fontsize=8.2, color='#1E293B', labelpad=2)
ax_bot.set_xlim(0, 32)
ax_bot.set_ylim(0, 44)
ax_bot.set_xticks(np.arange(0, 33, 8))
ax_bot.set_yticks(np.arange(0, 45, 12))
ax_bot.tick_params(labelsize=7.4, colors='#334155', length=2.2, width=0.55)
ax_bot.grid(True, linestyle='--', linewidth=0.5, color='#CBD5E1',
            alpha=0.28, zorder=0)
ax_bot.set_axisbelow(True)

cbar2 = fig.colorbar(sc, ax=ax_bot, fraction=0.055, pad=0.04, aspect=22)
cbar2.set_label('目标得分', fontsize=7.4, color='#334155', labelpad=4)
cbar2.ax.tick_params(labelsize=6.8, colors='#475569', length=2.0, width=0.5)
cbar2.outline.set_edgecolor('#94A3B8')
cbar2.outline.set_linewidth(0.55)

ax_bot.set_title('(b) 可行域内目标投影', fontsize=8.8, loc='left',
                 color='#0F172A', fontweight='bold', pad=5)

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')