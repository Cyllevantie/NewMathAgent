import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
import matplotlib.lines as mlines
import numpy as np
from core.figures.plot_utils import get_palette

# ------------------------------------------------------------------
# Global style
# ------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = ['SimHei', 'WenQuanYi Micro Hei',
                                   'AR PL UMing CN', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#334155'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')
C0, C1, C2, C3, C4, C5 = [PALETTE[i] for i in range(6)]

np.random.seed(20240517)

# ------------------------------------------------------------------
# Synthetic data — 港口集装箱装卸效率与拥堵分布 (34 个泊位)
# ------------------------------------------------------------------
N = 34

# 第一作业阶段（主装卸窗口）时长：小时
stage1 = np.sort(np.clip(np.linspace(3.0, 21.0, N) +
                         np.random.normal(0, 1.4, N), 2.5, 22.0))
# 空闲/等待间隔
idle = np.where(np.random.rand(N) > 0.35,
                np.random.uniform(0.5, 6.0, N), 0.0)
# 第二作业阶段（补装卸/缓解窗口）
stage2 = np.random.uniform(4.0, 18.0, N)

start2 = stage1 + idle + np.random.uniform(0.4, 2.0, N)
end_total = start2 + stage2
max_h = 62.0
for i in range(N):
    if end_total[i] > max_h:
        avail = max_h - start2[i] - 1.5
        stage2[i] = max(2.0, avail)
        end_total[i] = start2[i] + stage2[i]

# 注解列 1：岸桥类型（1=自动化，0=常规）
crane = np.array([1, 0, 1, 1, 0, 1, 0, 0, 1, 1, 0, 1, 1, 0, 0, 1,
                  0, 1, 1, 0, 1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 0, 1, 0, 1])
# 注解列 2：堆场策略（0=混堆，1=分区）
yard = np.array([0, 0, 1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 0, 0, 1, 0,
                 1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 0])
# 注解列 3：拥堵等级（0=畅通，1=缓行，2=拥堵）
cong = np.array([0, 1, 2, 0, 1, 2, 1, 0, 2, 1, 0, 1, 2, 2, 1, 0,
                 1, 2, 0, 1, 2, 1, 0, 2, 1, 0, 1, 2, 0, 1, 2, 1, 0, 1])
# 注解列 4：交接班次数（1/2/3）
shift = np.array([1, 1, 2, 2, 3, 1, 2, 1, 3, 2, 1, 2, 1, 3, 2, 1,
                  2, 1, 3, 2, 1, 1, 2, 3, 1, 2, 1, 2, 3, 1, 2, 1, 2, 1])

# 终点类型：0=完成装卸（方块/菱形），1=仍在作业（箭头）
finish = np.where(np.random.rand(N) < 0.58, 0, 1)
# 效率标记：0=基线（实心圆），1=提升（空心圆）
eff = np.where(np.random.rand(N) < 0.55, 1, 0)

# ------------------------------------------------------------------
# Figure
# ------------------------------------------------------------------
fig = plt.figure(figsize=(7.4, 4.6), dpi=150, facecolor='white')
gs = gridspec.GridSpec(1, 2, width_ratios=[1.0, 7.6], wspace=0.06,
                       left=0.045, right=0.985, top=0.82, bottom=0.255)

# ---------- 左侧注解列 ----------
ax_ann = fig.add_subplot(gs[0])
ax_ann.set_xlim(0, 4)
ax_ann.set_ylim(N - 0.5, -0.5)
ax_ann.set_facecolor('white')

crane_map = {1: C0, 0: '#E2E8F0'}
yard_map = {0: C2, 1: C1}
cong_map = {0: C3, 1: C2, 2: C4}
shift_map = {1: C5, 2: C5, 3: C3}

for i in range(N):
    ax_ann.add_patch(mpatches.Rectangle((0, i - 0.40), 1, 0.80,
                                        facecolor=crane_map[crane[i]],
                                        edgecolor='white', lw=0.6, zorder=2))
    ax_ann.add_patch(mpatches.Rectangle((1, i - 0.40), 1, 0.80,
                                        facecolor=yard_map[yard[i]],
                                        edgecolor='white', lw=0.6, zorder=2))
    ax_ann.add_patch(mpatches.Rectangle((2, i - 0.40), 1, 0.80,
                                        facecolor=cong_map[cong[i]],
                                        edgecolor='white', lw=0.6, zorder=2))
    ax_ann.add_patch(mpatches.Rectangle((3, i - 0.40), 1, 0.80,
                                        facecolor=shift_map[shift[i]],
                                        edgecolor='white', lw=0.6, zorder=2))

for x, lab in zip([0.5, 1.5, 2.5, 3.5],
                  ['岸桥', '堆场', '拥堵', '班次']):
    ax_ann.text(x, -1.05, lab, ha='center', va='bottom',
                fontsize=8.5, color='#1F2937')

ax_ann.set_xticks([])
ax_ann.set_yticks([])
for s in ax_ann.spines.values():
    s.set_visible(False)

# ---------- 主泳道图 ----------
ax = fig.add_subplot(gs[1])
ax.set_facecolor('white')
ax.set_xlim(0, 64)
ax.set_ylim(N - 0.5, -0.5)

ax.grid(axis='x', color='#94A3B8', linestyle='--',
        linewidth=0.55, alpha=0.28, zorder=0)
ax.set_axisbelow(True)

for i in range(N):
    s1 = stage1[i]
    idl = idle[i]
    s2_start = start2[i]
    s2 = stage2[i]

    # 第一作业阶段
    ax.barh(i, s1, height=0.44, left=0, color=C0,
            edgecolor='none', zorder=2)
    # 等待/空闲
    if idl > 0:
        ax.barh(i, idl, height=0.44, left=s1 + 0.3,
                color='#CBD5E1', edgecolor='none', zorder=1)
    # 第二作业阶段
    ax.barh(i, s2, height=0.44, left=s2_start,
            color=C1, edgecolor='none', zorder=3)

    # 效率标记（圆）
    if np.random.rand() < 0.8:
        xr = s2_start + s2 * np.random.uniform(0.15, 0.75)
    else:
        xr = s1 * np.random.uniform(0.3, 0.75)
    xr = min(xr, 60.0)
    if eff[i] == 1:
        ax.plot(xr, i, marker='o', markersize=4.6,
                markerfacecolor='white', markeredgecolor=C5,
                markeredgewidth=1.1, zorder=5)
    else:
        ax.plot(xr, i, marker='o', markersize=4.2,
                color=C5, zorder=5)

    # 终点标记
    if finish[i] == 0:
        pos = min(s2_start + s2 + np.random.uniform(0.2, 1.2), 62.0)
        ax.plot(pos, i, marker='D', markersize=4.8,
                color='#1F2937', zorder=6)
    else:
        pos = min(s2_start + s2 + np.random.uniform(0.8, 2.2), 63.0)
        ax.annotate('', xy=(pos, i), xytext=(pos - 2.6, i),
                    arrowprops=dict(arrowstyle='-|>',
                                    color='#1F2937',
                                    lw=1.3, mutation_scale=9),
                    zorder=6)

# 轴样式
ax.set_xlabel('泊位作业时长 (小时)', fontsize=9.5, labelpad=6, color='#1F2937')
ax.set_yticks([])
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_visible(False)
ax.spines['bottom'].set_linewidth(0.8)
ax.spines['bottom'].set_color('#334155')
ax.tick_params(axis='x', labelsize=8.5, colors='#334155',
               length=3, width=0.7)
ax.set_xticks(np.arange(0, 65, 8))

# ---------- 图例（底部无框） ----------
legend_handles = [
    mlines.Line2D([], [], color=C0, lw=5, solid_capstyle='butt',
                  label='主装卸窗口'),
    mlines.Line2D([], [], color='#CBD5E1', lw=5, solid_capstyle='butt',
                  label='等待/空闲'),
    mlines.Line2D([], [], color=C1, lw=5, solid_capstyle='butt',
                  label='补装卸窗口'),
    mlines.Line2D([], [], marker='o', linestyle='none',
                  markersize=4.6, markerfacecolor='white',
                  markeredgecolor=C5, markeredgewidth=1.1,
                  label='效率提升'),
    mlines.Line2D([], [], marker='o', linestyle='none',
                  markersize=4.2, color=C5,
                  label='效率基线'),
    mlines.Line2D([], [], marker='D', linestyle='none',
                  markersize=4.8, color='#1F2937',
                  label='完成装卸'),
    mlines.Line2D([], [], marker=r'$\rightarrow$', linestyle='none',
                  markersize=9, color='#1F2937',
                  label='仍在作业'),
]
leg1 = fig.legend(handles=legend_handles[:4], loc='lower left',
                  bbox_to_anchor=(0.045, 0.005), ncol=4,
                  frameon=False, fontsize=8.0,
                  handlelength=1.6, columnspacing=1.1,
                  labelcolor='#1F2937')
leg2 = fig.legend(handles=legend_handles[4:], loc='lower left',
                  bbox_to_anchor=(0.045, 0.055), ncol=3,
                  frameon=False, fontsize=8.0,
                  handlelength=1.4, columnspacing=1.1,
                  labelcolor='#1F2937')

fig.savefig('out.svg', bbox_inches='tight', facecolor='white')