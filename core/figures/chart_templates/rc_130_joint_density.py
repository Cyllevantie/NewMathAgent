import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.patches import Rectangle
from matplotlib.gridspec import GridSpec
from scipy.stats import gaussian_kde

from core.figures.plot_utils import get_palette, get_colormap

# -------------------- 全局字体与出版级样式 --------------------
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#4A4A4A'
plt.rcParams['axes.linewidth'] = 0.85
plt.rcParams['xtick.color'] = '#333333'
plt.rcParams['ytick.color'] = '#333333'
plt.rcParams['xtick.major.width'] = 0.75
plt.rcParams['ytick.major.width'] = 0.75
plt.rcParams['xtick.major.size'] = 3.2
plt.rcParams['ytick.major.size'] = 3.2

# -------------------- 原生动态配色接口 --------------------
PALETTE = get_palette('auto')
CMAP = get_colormap()


def derive_group_cmap(base_cmap, start_pos, end_pos, name):
    """从全局 CMAP 截取连续渐变色段，生成组内密度渐变映射。"""
    colors = base_cmap(np.linspace(start_pos, end_pos, 256))
    return LinearSegmentedColormap.from_list(name, colors)


# 冷色段（A组：低成本-高时效敏感群）与暖色段（B组：高成本-高时效容忍群）均由 CMAP 派生
cmap_A = derive_group_cmap(CMAP, 0.50, 0.06, 'group_A_cold')
cmap_B = derive_group_cmap(CMAP, 0.50, 0.94, 'group_B_warm')

# -------------------- 固定随机种子与原创合成数据 --------------------
np.random.seed(42)

# 原创科研场景：异质车队配送成本与时效灵敏度
# A组（传统燃油重卡车队）：单位里程配送成本偏低，但时效灵敏度高
n_a = 1350
mean_a = [49.8, 62.2]
cov_a = [[20.5, -3.2],
         [-3.2, 24.0]]
data_a = np.random.multivariate_normal(mean_a, cov_a, n_a)
data_a = np.clip(data_a, 32.5, 76.5)

# B组（新能源混动轻卡车队）：单位里程配送成本偏高，时效灵敏度相对偏低/容许度高
n_b = 1450
mean_b = [61.0, 48.2]
cov_b = [[24.8, 2.8],
         [2.8, 26.5]]
data_b = np.random.multivariate_normal(mean_b, cov_b, n_b)
data_b = np.clip(data_b, 33.0, 75.5)

x_a, y_a = data_a[:, 0], data_a[:, 1]
x_b, y_b = data_b[:, 0], data_b[:, 1]

# -------------------- 网格与二维核密度估计 --------------------
grid_n = 140
x_grid = np.linspace(30, 80, grid_n)
y_grid = np.linspace(30, 80, grid_n)
XX, YY = np.meshgrid(x_grid, y_grid)
positions = np.vstack([XX.ravel(), YY.ravel()])

kde_a = gaussian_kde(data_a.T, bw_method=0.32)
kde_b = gaussian_kde(data_b.T, bw_method=0.32)

ZZ_a = kde_a(positions).reshape(XX.shape)
ZZ_b = kde_b(positions).reshape(XX.shape)
ZZ_total = 0.52 * ZZ_a + 0.48 * ZZ_b

# -------------------- 画布与 GridSpec 布局 --------------------
fig = plt.figure(figsize=(9.8, 9.2), dpi=200, facecolor='#FFFFFF')
gs = GridSpec(
    2, 2,
    figure=fig,
    width_ratios=[4.15, 1.18],
    height_ratios=[1.22, 4.15],
    wspace=0.10,
    hspace=0.09,
    left=0.09,
    right=0.965,
    bottom=0.085,
    top=0.955
)

ax_marg_x = fig.add_subplot(gs[0, 0])
ax_joint = fig.add_subplot(gs[1, 0])
ax_marg_y = fig.add_subplot(gs[1, 1])
ax_side = fig.add_subplot(gs[0, 1])

# -------------------- 主联合密度图（双层填充等高线 + 总密度底层） --------------------
# 底层总密度使用全局 CMAP 渲染，并与 colorbar 映射体系绑定
total_levels = np.linspace(ZZ_total.min() * 0.85, ZZ_total.max() * 0.92, 10)
ax_joint.contourf(
    XX, YY, ZZ_total,
    levels=total_levels,
    cmap=CMAP,
    alpha=0.16,
    antialiased=True,
    zorder=1
)

# A组层叠等高线（由浅至深 11 层）
max_a = ZZ_a.max()
levels_a = np.linspace(max_a * 0.085, max_a * 0.88, 11)
levels_a = np.append(levels_a, max_a * 1.02)
ax_joint.contourf(
    XX, YY, ZZ_a,
    levels=levels_a,
    cmap=cmap_A,
    alpha=0.92,
    antialiased=True,
    zorder=2
)

# B组层叠等高线（由浅至深 11 层）
max_b = ZZ_b.max()
levels_b = np.linspace(max_b * 0.085, max_b * 0.88, 11)
levels_b = np.append(levels_b, max_b * 1.02)
ax_joint.contourf(
    XX, YY, ZZ_b,
    levels=levels_b,
    cmap=cmap_B,
    alpha=0.88,
    antialiased=True,
    zorder=3
)

# 主图坐标范围与刻度
ax_joint.set_xlim(30, 80)
ax_joint.set_ylim(30, 80)
ax_joint.set_xticks(np.arange(30, 81, 10))
ax_joint.set_yticks(np.arange(30, 81, 10))
ax_joint.set_aspect('equal', adjustable='box')

ax_joint.set_xlabel('配送成本指数 X', fontsize=11, labelpad=6, color='#222222')
ax_joint.set_ylabel('时效灵敏度 Y', fontsize=11, labelpad=6, color='#222222')
ax_joint.tick_params(axis='both', labelsize=9.5, pad=3)

# 主图四周边框保持细腻统一，去除冗余粗边
for spine in ax_joint.spines.values():
    spine.set_color('#555555')
    spine.set_linewidth(0.85)

# -------------------- 上方边缘直方图（X 分布） --------------------
bins_x = np.arange(30, 82, 2.0)
color_a_fill = cmap_A(0.55)
color_a_edge = cmap_A(0.30)
color_b_fill = cmap_B(0.55)
color_b_edge = cmap_B(0.30)

ax_marg_x.hist(
    x_a, bins=bins_x, density=True,
    color=color_a_fill, edgecolor=color_a_edge,
    linewidth=0.8, alpha=0.58, zorder=2
)
ax_marg_x.hist(
    x_b, bins=bins_x, density=True,
    color=color_b_fill, edgecolor=color_b_edge,
    linewidth=0.8, alpha=0.58, zorder=3
)

ax_marg_x.set_xlim(30, 80)
ax_marg_x.set_ylim(0.0, 0.118)
ax_marg_x.set_xticks(np.arange(30, 81, 10))
ax_marg_x.set_yticks([0.00, 0.05, 0.10])
ax_marg_x.set_yticklabels(['0.00', '0.05', '0.10'])
ax_marg_x.set_ylabel('密度', fontsize=10, labelpad=4, color='#222222')
ax_marg_x.tick_params(axis='both', labelsize=9, pad=2)

ax_marg_x.spines['top'].set_visible(False)
ax_marg_x.spines['right'].set_visible(False)
ax_marg_x.spines['left'].set_linewidth(0.8)
ax_marg_x.spines['bottom'].set_linewidth(0.8)
ax_marg_x.tick_params(axis='x', direction='out')

# -------------------- 右侧边缘直方图（Y 分布） --------------------
bins_y = np.arange(30, 82, 2.0)
ax_marg_y.hist(
    y_a, bins=bins_y, orientation='horizontal', density=True,
    color=color_a_fill, edgecolor=color_a_edge,
    linewidth=0.8, alpha=0.58, zorder=2
)
ax_marg_y.hist(
    y_b, bins=bins_y, orientation='horizontal', density=True,
    color=color_b_fill, edgecolor=color_b_edge,
    linewidth=0.8, alpha=0.58, zorder=3
)

ax_marg_y.set_ylim(30, 80)
ax_marg_y.set_xlim(0.0, 0.118)
ax_marg_y.set_yticks(np.arange(30, 81, 10))
ax_marg_y.set_xticks([0.0, 0.1])
ax_marg_y.set_xticklabels(['0.0', '0.1'])
ax_marg_y.set_xlabel('密度', fontsize=10, labelpad=4, color='#222222')
ax_marg_y.tick_params(axis='both', labelsize=9, pad=2)

ax_marg_y.spines['top'].set_visible(False)
ax_marg_y.spines['right'].set_visible(False)
ax_marg_y.spines['left'].set_linewidth(0.8)
ax_marg_y.spines['bottom'].set_linewidth(0.8)

# -------------------- 右上角：图例与双色阶渐变条面板 --------------------
ax_side.set_facecolor('#FFFFFF')
ax_side.axis('off')

# 1) 图例色块与文字
legend_specs = [
    (0.86, color_a_fill, color_a_edge, 'A 组'),
    (0.76, color_b_fill, color_b_edge, 'B 组')
]
for y_pos, fill_c, edge_c, label in legend_specs:
    rect = Rectangle(
        (0.14, y_pos), 0.22, 0.075,
        facecolor=fill_c, edgecolor=edge_c,
        linewidth=0.9, alpha=0.75,
        transform=ax_side.transAxes, clip_on=False
    )
    ax_side.add_patch(rect)
    ax_side.text(
        0.40, y_pos + 0.037, label,
        transform=ax_side.transAxes,
        fontsize=10, va='center', ha='left', color='#222222'
    )

# 2) 水平渐变色标（绑定派生自 CMAP 的平滑渐变，同时标注全局 CMAP 归一化标尺）
grad_x = np.linspace(0.0, 1.0, 34)
grad_y = np.linspace(0.0, 1.0, 2)
GX, GY = np.meshgrid(grad_x, grad_y)

# 上方冷色渐变色条（A 组）
cbar_a_left, cbar_a_bottom, cbar_w, cbar_h = 0.13, 0.48, 0.78, 0.085
ax_side.pcolormesh(
    np.linspace(cbar_a_left, cbar_a_left + cbar_w, 34),
    np.linspace(cbar_a_bottom, cbar_a_bottom + cbar_h, 2),
    GX,
    cmap=cmap_A,
    shading='auto',
    transform=ax_side.transAxes,
    clip_on=False
)
# 色条外框
ax_side.add_patch(Rectangle(
    (cbar_a_left, cbar_a_bottom), cbar_w, cbar_h,
    facecolor='none', edgecolor='#666666', linewidth=0.75,
    transform=ax_side.transAxes, clip_on=False
))

# 下方暖色渐变色条（B 组）
cbar_b_left, cbar_b_bottom, cbar_w, cbar_h = 0.13, 0.32, 0.78, 0.085
ax_side.pcolormesh(
    np.linspace(cbar_b_left, cbar_b_left + cbar_w, 34),
    np.linspace(cbar_b_bottom, cbar_b_bottom + cbar_h, 2),
    GX,
    cmap=cmap_B,
    shading='auto',
    transform=ax_side.transAxes,
    clip_on=False
)
ax_side.add_patch(Rectangle(
    (cbar_b_left, cbar_b_bottom), cbar_w, cbar_h,
    facecolor='none', edgecolor='#666666', linewidth=0.75,
    transform=ax_side.transAxes, clip_on=False
))

# 色标刻度文字（0.0 / 0.5 / 1.0），与参考图一致
for tick_val, tick_rel in [(0.0, 0.0), (0.5, 0.5), (1.0, 1.0)]:
    tx = cbar_a_left + cbar_w * tick_rel
    ax_side.text(
        tx, cbar_a_bottom - 0.045,
        f'{tick_val:.1f}',
        transform=ax_side.transAxes,
        fontsize=8.5, ha='center', va='top', color='#333333'
    )

# 为了明确主密度场与全局 CMAP 的标尺关联，添加一个极简代理 ScalarMappable（不占空间）
_global_mappable = ScalarMappable(norm=Normalize(vmin=0.0, vmax=1.0), cmap=CMAP)
_global_mappable.set_array([])

# -------------------- 保存输出 --------------------
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()