import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.colors import to_rgb, LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
from scipy.stats import norm

from core.figures.plot_utils import get_palette, get_colormap

# ==================== 全局样式与配色接口 ====================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#666666'
plt.rcParams['axes.linewidth'] = 0.8
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

np.random.seed(42)
PALETTE = get_palette('auto')
CMAP = get_colormap()

# 提取离散主色并构建渐变基色
c_pos = np.array(to_rgb(PALETTE[0]))   # 正向/低碳达标主色
c_neg = np.array(to_rgb(PALETTE[1]))   # 负向/待优化主色
c_mid = np.array(to_rgb(PALETTE[2]))   # 过渡辅助色

# ==================== 原创科研数据：城市微电网储能优化与碳排对比 ====================
# 16类典型城市微电网储能优化场景（自上而下：低碳正效应 -> 高碳负效应）
scenarios = [
    "商业光储微网",
    "园区冷热电联",
    "地铁站储能网",
    "医院高可靠网",
    "数据中心氢储",
    "港口岸电储能",
    "高校楼宇群网",
    "机场航站微网",
    "社区共享储能",
    "钢铁余热储能",
    "污水沼气微网",
    "场馆应急储能",
    "备电混合储能",
    "超充站配储网",
    "海岛淡水光储",
    "农光互补配储"
]

n_rows = len(scenarios)

# 高斯混合分布参数：(权重, 均值, 标准差)，用于合成效应值 β1 核密度山脊分布
gmm_params = [
    [(0.68,  0.028, 0.0038), (0.32,  0.035, 0.0035)],
    [(0.62,  0.027, 0.0042), (0.38,  0.033, 0.0038)],
    [(0.58,  0.024, 0.0045), (0.42,  0.032, 0.0048)],
    [(0.65,  0.011, 0.0052), (0.35,  0.020, 0.0048)],
    [(0.22, -0.002, 0.0110), (0.50,  0.008, 0.0065), (0.28,  0.016, 0.0045)],
    [(0.55,  0.008, 0.0048), (0.45,  0.016, 0.0055)],
    [(0.52, -0.005, 0.0045), (0.48,  0.010, 0.0055)],
    [(0.52,  0.008, 0.0048), (0.48,  0.016, 0.0048)],
    [(0.30, -0.004, 0.0075), (0.42,  0.010, 0.0055), (0.28,  0.018, 0.0040)],
    [(0.55, -0.008, 0.0035), (0.45,  0.004, 0.0055)],
    [(0.72, -0.012, 0.0065), (0.28,  0.002, 0.0055)],
    [(0.68, -0.018, 0.0068), (0.32, -0.003, 0.0080)],
    [(0.88, -0.021, 0.0065), (0.12, -0.009, 0.0050)],
    [(0.55, -0.020, 0.0062), (0.45, -0.013, 0.0048)],
    [(0.52, -0.024, 0.0055), (0.48, -0.016, 0.0058)],
    [(1.00, -0.026, 0.0068)]
]

ridge_heights = [
    0.88, 0.82, 0.80, 0.75, 0.78, 0.73, 0.71, 0.72,
    0.69, 0.68, 0.66, 0.68, 0.70, 0.68, 0.74, 0.81
]

# 双向柱形图数据：左侧(待优化高碳配置数) 与 右侧(低碳达标配置数)
left_counts =  [0.0, 0.0, 0.0, 0.0, 2.0, 0.0, 2.5, 0.0, 2.0, 8.0, 5.0, 7.0, 10.0, 13.0, 5.0, 5.0]
right_counts = [9.0, 14.0, 16.0, 18.0, 18.0, 12.0, 8.0, 11.0, 15.0, 12.0, 0.0, 2.0, 1.0, 0.0, 0.0, 0.0]

# ==================== 画布与双面板网格布局 ====================
fig = plt.figure(figsize=(11.2, 8.2), facecolor='#FFFFFF')
gs = GridSpec(
    1, 2,
    figure=fig,
    width_ratios=[2.42, 1.00],
    wspace=0.08,
    left=0.15, right=0.96, top=0.92, bottom=0.10
)

ax_ridge = fig.add_subplot(gs[0, 0])
ax_bar = fig.add_subplot(gs[0, 1])

# 行纵坐标：自上而下 15 -> 0
y_pos = np.arange(n_rows - 1, -1, -1, dtype=float)
x_min, x_max = -0.055, 0.062


def gmm_pdf(x, params):
    y = np.zeros_like(x)
    for w, mu, sigma in params:
        y += w * norm.pdf(x, mu, sigma)
    return y


def ridge_color(value, vmin=-0.04, vmax=0.05):
    """根据效应值在负向与正向主色间线性插值。"""
    t = np.clip((value - vmin) / (vmax - vmin), 0.0, 1.0)
    return tuple((1 - t) * c_neg + t * c_pos)


# ==================== 左侧：核密度山脊图 ====================
x_grid = np.linspace(x_min, x_max, 600)
ridge_scale = 0.55
ridge_overlap = 0.95

for i in range(n_rows):
    params = gmm_params[i]
    density = gmm_pdf(x_grid, params)
    if density.max() > 0:
        density = density / density.max() * ridge_heights[i] * ridge_scale

    baseline = y_pos[i] - ridge_overlap
    weights_ = [p[0] for p in params]
    means = [p[1] for p in params]
    center = float(np.sum(np.array(weights_) * np.array(means)))
    face_rgb = ridge_color(center)
    edge_rgb = tuple(np.clip(np.array(face_rgb) * 0.72, 0, 1))

    # 填充山脊
    ax_ridge.fill_between(
        x_grid,
        baseline,
        baseline + density,
        facecolor=face_rgb,
        edgecolor='none',
        alpha=0.88,
        zorder=2 + (n_rows - i)
    )
    # 山脊轮廓线
    ax_ridge.plot(
        x_grid,
        baseline + density,
        color=edge_rgb,
        linewidth=1.15,
        zorder=3 + (n_rows - i)
    )
    # 基线
    ax_ridge.plot(
        [x_min, x_max],
        [baseline, baseline],
        color='#B8B8B8',
        linewidth=0.6,
        zorder=1
    )

# 零参考线
ax_ridge.axvline(0.0, color='#8C8C8C', linestyle='--', linewidth=0.9, zorder=0.5)

# 坐标轴与标签
ax_ridge.set_xlim(x_min, x_max)
ax_ridge.set_ylim(-ridge_overlap - 0.1, n_rows - ridge_overlap + 0.65)

ax_ridge.set_yticks(y_pos - ridge_overlap)
ax_ridge.set_yticklabels(scenarios, fontsize=10.5, color='#333333')
ax_ridge.tick_params(axis='y', length=0, pad=6, labelsize=10.5)

ax_ridge.set_xlabel('储能优化效应值 β₁（kT · MWh⁻¹）', fontsize=11.5, color='#333333', labelpad=8)
ax_ridge.set_xticks([-0.03, 0.00, 0.03, 0.06])
ax_ridge.tick_params(axis='x', labelsize=10, colors='#555555', width=0.8)

ax_ridge.spines['top'].set_visible(False)
ax_ridge.spines['right'].set_visible(False)
ax_ridge.spines['left'].set_visible(False)
ax_ridge.spines['bottom'].set_color('#666666')

ax_ridge.text(0.0, 1.03, '(a)', transform=ax_ridge.transAxes,
              fontsize=12.0, fontweight='bold', ha='left', va='bottom', color='#222222')

# 渐变图例色条
cmap_ridge = LinearSegmentedColormap.from_list(
    'ridge_cmap', [tuple(c_neg), tuple(c_mid), tuple(c_pos)]
)
sm = ScalarMappable(cmap=cmap_ridge, norm=Normalize(vmin=-0.04, vmax=0.05))
cax = ax_ridge.inset_axes([0.66, 0.975, 0.24, 0.016])
cb = plt.colorbar(sm, cax=cax, orientation='horizontal')
cb.outline.set_visible(False)
cb.ax.tick_params(labelsize=8.5, colors='#555555', length=2)
cb.set_ticks([-0.04, 0.0, 0.05])
cb.set_ticklabels(['-0.04', '0.00', '0.05'])

# ==================== 右侧：双向水平条形图 ====================
left_counts_arr = np.array(left_counts)
right_counts_arr = np.array(right_counts)

bar_height = 0.66

for i in range(n_rows):
    y = y_pos[i]

    # 左侧条：高碳待优化配置（负向）
    lc = left_counts_arr[i]
    if lc > 0:
        ax_bar.barh(
            y, -lc, height=bar_height,
            color=tuple(c_neg), edgecolor='none',
            alpha=0.86, zorder=3
        )

    # 右侧条：低碳达标配置（正向）
    rc = right_counts_arr[i]
    if rc > 0:
        ax_bar.barh(
            y, rc, height=bar_height,
            color=tuple(c_pos), edgecolor='none',
            alpha=0.86, zorder=3
        )

    # 条内数值标注
    if lc > 0:
        ax_bar.text(-lc - 0.4, y, f'{int(lc)}' if lc == int(lc) else f'{lc:.1f}',
                    va='center', ha='right', fontsize=8.8, color='#4A4A4A')
    if rc > 0:
        ax_bar.text(rc + 0.4, y, f'{int(rc)}' if rc == int(rc) else f'{rc:.1f}',
                    va='center', ha='left', fontsize=8.8, color='#4A4A4A')

# 零线
ax_bar.axvline(0.0, color='#7F7F7F', linewidth=1.0, zorder=2)

bar_max = max(left_counts_arr.max(), right_counts_arr.max())
ax_bar.set_xlim(-bar_max * 1.35, bar_max * 1.35)
ax_bar.set_ylim(-0.75, n_rows - 0.25)

ax_bar.set_yticks([])
ax_bar.spines['top'].set_visible(False)
ax_bar.spines['right'].set_visible(False)
ax_bar.spines['left'].set_visible(False)
ax_bar.spines['bottom'].set_color('#666666')

ax_bar.set_xlabel('配置数量（项）', fontsize=11.5, color='#333333', labelpad=8)
ax_bar.tick_params(axis='x', labelsize=10, colors='#555555', width=0.8)

# 绝对值刻度标签
top_ticks = ax_bar.get_xticks()
ax_bar.set_xticks(top_ticks)
ax_bar.set_xticklabels([f'{abs(int(t))}' for t in top_ticks])

ax_bar.text(0.0, 1.03, '(b)', transform=ax_bar.transAxes,
            fontsize=12.0, fontweight='bold', ha='left', va='bottom', color='#222222')

# 左右方向文字提示
ax_bar.text(-bar_max * 0.62, n_rows - 0.55, '◀ 待优化', ha='center', va='center',
            fontsize=9.5, color=tuple(c_neg), fontweight='bold')
ax_bar.text(bar_max * 0.62, n_rows - 0.55, '低碳达标 ▶', ha='center', va='center',
            fontsize=9.5, color=tuple(c_pos), fontweight='bold')

# ==================== 输出保存 ====================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()