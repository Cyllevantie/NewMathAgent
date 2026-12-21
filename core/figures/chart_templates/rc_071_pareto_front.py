import numpy as np
import matplotlib.pyplot as plt
from matplotlib import gridspec
from matplotlib.lines import Line2D
from matplotlib.colors import Normalize
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

from core.figures.plot_utils import get_palette, get_colormap

# =============================================================================
# 全局出版级配置
# =============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['xtick.color'] = '#222222'
plt.rcParams['ytick.color'] = '#222222'
plt.rcParams['text.color'] = '#111111'

np.random.seed(42)

PALETTE = get_palette('auto')
CMAP = get_colormap()

# =============================================================================
# 原创合成数据：公共卫生传播干预政策效应分析
# =============================================================================
grid_res = 42
f1_vals = np.linspace(50, 130, grid_res)
f2_vals = np.linspace(20, 110, grid_res)
F1_grid, F2_grid = np.meshgrid(f1_vals, f2_vals)

u1 = (F1_grid - 50.0) / 80.0
u2 = (F2_grid - 20.0) / 90.0

# 构造具有明显脊线/穹顶特征的帕累托前沿曲面，与底面嵌套颜色梯度一致
F3_base = (
    1.85
    + 3.60 * (0.28 + 0.72 * (1.0 - u1)) ** 1.18
    + 2.70 * (0.26 + 0.74 * (1.0 - u2)) ** 1.18
    + 1.55 * np.exp(-((u1 - 0.22) ** 2 / 0.085 + (u2 - 0.18) ** 2 / 0.11))
)
valid_mask = (u1 * 0.56 + u2 * 0.44) <= 1.38
F3_surface = np.where(valid_mask, F3_base, np.nan)

# 生成非支配解散点 (258) 与被支配解散点 (342)
n_nondom = 258
f1_nd_list, f2_nd_list = [], []
while len(f1_nd_list) < n_nondom:
    need = n_nondom - len(f1_nd_list)
    c1 = np.random.uniform(51.5, 129.0, need * 2)
    c2 = np.random.uniform(21.0, 109.0, need * 2)
    bar = ((c1 - 50.0) / 80.0) * 0.56 + ((c2 - 20.0) / 90.0) * 0.44
    ok = bar <= 1.36
    f1_nd_list.extend(c1[ok][:need])
    f2_nd_list.extend(c2[ok][:need])

f1_nd = np.array(f1_nd_list[:n_nondom])
f2_nd = np.array(f2_nd_list[:n_nondom])
u1_nd = (f1_nd - 50.0) / 80.0
u2_nd = (f2_nd - 20.0) / 90.0

f3_nd = (
    2.05
    + 3.45 * (0.28 + 0.72 * (1.0 - u1_nd)) ** 1.18
    + 2.60 * (0.26 + 0.74 * (1.0 - u2_nd)) ** 1.18
    + 1.40 * np.exp(-((u1_nd - 0.22) ** 2 / 0.085 + (u2_nd - 0.18) ** 2 / 0.11))
    + np.random.normal(0.0, 0.28, n_nondom)
)
f3_nd = np.clip(f3_nd, 1.85, 8.40)

n_dom = 342
f1_dom = np.random.uniform(46.0, 136.0, n_dom)
f2_dom = np.random.uniform(18.0, 125.0, n_dom)
dist_factor = np.random.exponential(1.55, n_dom)
f3_dom = np.clip(
    3.25 + 1.85 * (f1_dom / 100.0) + 1.75 * (f2_dom / 100.0) + dist_factor,
    2.60,
    9.50,
)

# 极端解与折中解
extremes_f1 = np.array([52.0, 69.0, 105.0, 84.0])
extremes_f2 = np.array([74.0, 23.0, 39.0, 90.0])
extremes_f3 = np.array([7.55, 1.95, 3.85, 6.35])

knee_f1 = 69.5
knee_f2 = 36.0
knee_f3 = 4.45

# =============================================================================
# 画布与紧凑双面板 GridSpec 均衡排版
# =============================================================================
fig = plt.figure(figsize=(14.8, 6.9), facecolor='#FFFFFF')
gs = gridspec.GridSpec(
    1,
    2,
    width_ratios=[1.28, 1.0],
    wspace=0.20,
    left=0.045,
    right=0.915,
    bottom=0.125,
    top=0.875,
)

norm_f3 = Normalize(vmin=1.8, vmax=7.6)

# =============================================================================
# 面板 (a): 3D 帕累托最优曲面 + 散点 + 阴影投影
# =============================================================================
ax3d = fig.add_subplot(gs[0, 0], projection='3d', facecolor='#FFFFFF')

ax3d.view_init(elev=24, azim=-42)
ax3d.set_box_aspect((1.25, 1.15, 0.88))

ax3d.plot_surface(
    F1_grid,
    F2_grid,
    F3_surface,
    cmap=CMAP,
    norm=norm_f3,
    alpha=0.80,
    rstride=1,
    cstride=1,
    linewidth=0.12,
    edgecolor='#5C7F9A',
    antialiased=True,
    shade=False,
    zorder=2,
)

F3_floor = np.where(valid_mask, 0.0, np.nan)
ax3d.plot_surface(
    F1_grid,
    F2_grid,
    F3_floor,
    cmap=CMAP,
    norm=norm_f3,
    alpha=0.52,
    rstride=1,
    cstride=1,
    linewidth=0.0,
    antialiased=True,
    shade=False,
    zorder=1,
)

ax3d.scatter(
    f1_dom,
    f2_dom,
    f3_dom,
    c='#C4CAD1',
    s=9,
    alpha=0.70,
    edgecolors='none',
    depthshade=True,
    zorder=3,
)

ax3d.scatter(
    f1_nd,
    f2_nd,
    f3_nd,
    c='#2E6E8E',
    s=13,
    alpha=0.88,
    edgecolors='#1B4965',
    linewidths=0.25,
    depthshade=False,
    zorder=4,
)

ax3d.scatter(
    extremes_f1,
    extremes_f2,
    extremes_f3,
    c='#1B8A5A',
    marker='D',
    s=50,
    edgecolors='#0E5336',
    linewidths=0.7,
    depthshade=False,
    zorder=6,
)

ax3d.scatter(
    [knee_f1],
    [knee_f2],
    [knee_f3],
    c='#E67E22',
    marker='*',
    s=140,
    edgecolors='#9C4A0A',
    linewidths=0.8,
    depthshade=False,
    zorder=7,
)
ax3d.plot(
    [knee_f1, knee_f1],
    [knee_f2, knee_f2],
    [0.0, knee_f3],
    color='#D35400',
    linestyle='--',
    linewidth=1.45,
    zorder=5,
)
ax3d.scatter(
    [knee_f1],
    [knee_f2],
    [0.0],
    c='#E67E22',
    marker='*',
    s=75,
    edgecolors='#9C4A0A',
    linewidths=0.6,
    zorder=5,
)

ax3d.set_xlim(45, 135)
ax3d.set_ylim(15, 115)
ax3d.set_zlim(0, 10.2)

ax3d.set_xticks([60, 90, 120])
ax3d.set_yticks([40, 60, 80])
ax3d.set_zticks([3, 6, 9])

ax3d.set_xlabel('f₁ 成本 (万元)', fontsize=10.0, labelpad=9)
ax3d.set_ylabel('f₂ 感染负荷 (万人·日)', fontsize=9.8, labelpad=10)
ax3d.set_zlabel('f₃ 医疗缺口率 (%)', fontsize=10.0, labelpad=9)

ax3d.tick_params(axis='x', labelsize=8.5, pad=3)
ax3d.tick_params(axis='y', labelsize=8.5, pad=3)
ax3d.tick_params(axis='z', labelsize=8.5, pad=4)

for axis in [ax3d.xaxis, ax3d.yaxis, ax3d.zaxis]:
    axis.pane.fill = False
    axis.pane.set_edgecolor('#E0E4E8')
    axis._axinfo['grid']['color'] = '#E2E6EA'
    axis._axinfo['grid']['linestyle'] = '--'
    axis._axinfo['grid']['linewidth'] = 0.55

ax3d.text2D(
    0.01,
    0.96,
    '(a) 三维帕累托前沿曲面',
    transform=ax3d.transAxes,
    fontsize=11.2,
    fontweight='bold',
    color='#111111',
    va='top',
    ha='left',
)

# =============================================================================
# 面板 (b): 底面 2D 展开投影图（带颜色编码第三维 + 等值线 + 色标）
# =============================================================================
ax2d = fig.add_subplot(gs[0, 1], facecolor='#FFFFFF')

levels_fill = np.linspace(1.8, 7.6, 24)
cf = ax2d.contourf(
    F1_grid,
    F2_grid,
    F3_surface,
    levels=levels_fill,
    cmap=CMAP,
    norm=norm_f3,
    alpha=0.84,
    extend='both',
)

levels_line = [2, 3, 4, 5, 6, 7]
cs = ax2d.contour(
    F1_grid,
    F2_grid,
    F3_surface,
    levels=levels_line,
    colors='#2C3E50',
    linewidths=0.85,
    linestyles='-',
)
ax2d.clabel(
    cs,
    levels=levels_line,
    inline=True,
    inline_spacing=4,
    fontsize=8.4,
    fmt='%.0f',
    colors='#1A252F',
)

mask_inside_2d = (u1_nd * 0.55 + u2_nd * 0.45 <= 1.35)
ax2d.scatter(
    f1_nd[mask_inside_2d],
    f2_nd[mask_inside_2d],
    c='#1F5A78',
    s=8.5,
    alpha=0.26,
    edgecolors='none',
    zorder=3,
)

ax2d.scatter(
    extremes_f1,
    extremes_f2,
    c='#1B8A5A',
    marker='D',
    s=52,
    edgecolors='#0E5336',
    linewidths=0.8,
    zorder=6,
)

ax2d.scatter(
    [knee_f1],
    [knee_f2],
    c='#E67E22',
    marker='*',
    s=160,
    edgecolors='#9C4A0A',
    linewidths=0.85,
    zorder=7,
)

ax2d.set_xlim(48, 130)
ax2d.set_ylim(17, 88)
ax2d.set_xticks([50, 75, 100, 125])
ax2d.set_yticks([20, 40, 60, 80])

ax2d.set_xlabel('f₁ 成本 (万元)', fontsize=10.5, labelpad=6)
ax2d.set_ylabel('f₂ 感染负荷 (万人·日)', fontsize=10.5, labelpad=6)
ax2d.tick_params(axis='both', labelsize=9.0)

ax2d.spines['top'].set_visible(False)
ax2d.spines['right'].set_visible(False)

ax2d.text(
    0.02,
    0.97,
    '(b) 底面投影与等值线',
    transform=ax2d.transAxes,
    fontsize=11.2,
    fontweight='bold',
    color='#111111',
    va='top',
    ha='left',
)

# 图例（置于画布顶部右侧安全区，横排展开避免任何重叠与裁切）
legend_handles = [
    Line2D([0], [0], marker='o', color='w', label=f'非支配解 ({n_nondom})',
           markerfacecolor='#2E6E8E', markeredgecolor='#1B4965', markersize=6.5),
    Line2D([0], [0], marker='o', color='w', label=f'被支配解 ({n_dom})',
           markerfacecolor='#C4CAD1', markeredgecolor='#8C96A0', markersize=6.5),
    Line2D([0], [0], marker='D', color='w', label='极端解',
           markerfacecolor='#1B8A5A', markeredgecolor='#0E5336', markersize=7.0),
    Line2D([0], [0], marker='*', color='w', label='折中解',
           markerfacecolor='#E67E22', markeredgecolor='#9C4A0A', markersize=10.5),
]
fig.legend(
    handles=legend_handles,
    loc='upper right',
    bbox_to_anchor=(0.945, 0.975),
    ncol=4,
    frameon=False,
    fontsize=9.0,
    columnspacing=1.2,
    handletextpad=0.4,
)

# 色标（紧贴面板 (b) 右侧，留足画布边距防裁切）
cbar_ax = fig.add_axes([0.932, 0.145, 0.015, 0.72])
cbar = fig.colorbar(
    cf,
    cax=cbar_ax,
    orientation='vertical',
)
cbar.set_label('f₃ 医疗缺口率 (%)', fontsize=9.8, labelpad=8)
cbar.set_ticks([2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 7.6])
cbar.ax.tick_params(labelsize=8.6, length=3.5, pad=3)
cbar.outline.set_linewidth(0.7)
cbar.outline.set_edgecolor('#333333')

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")