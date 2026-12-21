import sys
import os
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
from matplotlib.patches import Polygon
from matplotlib.lines import Line2D

# 原生动态配色接口，若环境缺失则提供安全回退
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = [
        '#1f77b4', '#ff7f0e', '#2ca02c',
        '#d62728', '#9467bd', '#8c564b'
    ]
    CMAP = plt.get_cmap('viridis')

np.random.seed(42)

# 全局字体与出版级样式设置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

# ==============================================================================
# 辅助函数：三元坐标转换 (A, B, C 均归一化至 [0, 1]，且 A + B + C = 1)
# 顶部顶点为 C 型 (100%)，左下角为 A 型 (100%)，右下角为 B 型 (100%)
# ==============================================================================
def ternary_to_cartesian(a, b, c):
    """将 [0, 1] 归一化的三元组分 (a, b, c) 转换为等边三角形笛卡尔坐标 (x, y)."""
    x = 0.5 * (2.0 * b + c)
    y = (np.sqrt(3.0) / 2.0) * c
    return x, y


def cartesian_to_ternary(x, y):
    """将等边三角形笛卡尔坐标还原为归一化三元组分 (a, b, c)."""
    c = y / (np.sqrt(3.0) / 2.0)
    b = x - 0.5 * c
    a = 1.0 - b - c
    return a, b, c


def normalize_ternary(a, b, c):
    total = a + b + c
    return a / total, b / total, c / total


# ==============================================================================
# 合成原创科研数据：公共卫生传播干预政策效应分析（第 3 天）
# A型：社区网格化宣教资源占比
# B型：大众媒体高频警示传播占比
# C型：数字化精准追踪干预占比
# ==============================================================================
n_group = 180

# 三个政策干预聚集簇（贴近三个顶点区域，模拟三类主导传播干预策略群）
# 簇 1：A型主导（左下）
a1 = np.clip(np.random.normal(0.74, 0.11, n_group), 0.05, 0.94)
b1 = np.clip(np.random.normal(0.14, 0.07, n_group), 0.02, 0.35)
c1 = np.clip(1.0 - a1 - b1, 0.03, 0.30)

# 簇 2：B型主导（右下）
b2 = np.clip(np.random.normal(0.73, 0.11, n_group), 0.05, 0.94)
c2 = np.clip(np.random.normal(0.13, 0.06, n_group), 0.02, 0.32)
a2 = np.clip(1.0 - b2 - c2, 0.03, 0.30)

# 簇 3：C型主导（顶部）
c3 = np.clip(np.random.normal(0.75, 0.11, n_group), 0.05, 0.95)
a3 = np.clip(np.random.normal(0.13, 0.06, n_group), 0.02, 0.30)
b3 = np.clip(1.0 - c3 - a3, 0.03, 0.30)

a1, b1, c1 = normalize_ternary(a1, b1, c1)
a2, b2, c2 = normalize_ternary(a2, b2, c2)
a3, b3, c3 = normalize_ternary(a3, b3, c3)

a_all = np.concatenate([a1, a2, a3])
b_all = np.concatenate([b1, b2, b3])
c_all = np.concatenate([c1, c2, c3])
x_all, y_all = ternary_to_cartesian(a_all, b_all, c_all)

# 生成平滑密度场用于半透明分区等值填充与细致等值线
grid_res = 140
g_b, g_c = np.meshgrid(
    np.linspace(0.0, 1.0, grid_res),
    np.linspace(0.0, 1.0, grid_res)
)
g_a = 1.0 - g_b - g_c
mask = (g_a >= -1e-9) & (g_b >= -1e-9) & (g_c >= -1e-9)

gx = 0.5 * (2.0 * g_b + g_c)
gy = (np.sqrt(3.0) / 2.0) * g_c

# 计算高斯核密度估计场，刻画三元健康传播干预重心
density = np.zeros_like(gx)
coords = np.vstack([x_all, y_all])
sigma_kde = 0.085
for i in range(coords.shape[1]):
    dist2 = (gx - coords[0, i])**2 + (gy - coords[1, i])**2
    density += np.exp(-dist2 / (2.0 * sigma_kde**2))
density = np.where(mask, density / np.max(density), np.nan)

# ==============================================================================
# 画布与主坐标系初始化（双画布排版或单画布高规格三元相图）
# 此处构建完整出版级三元相图，包含精细网格背景、平滑等值面与图例安全区
# ==============================================================================
fig = plt.figure(figsize=(11.5, 8.8), dpi=200)
fig.patch.set_facecolor('#FFFFFF')

# 使用 GridSpec 留足右侧图例安全区与底部/顶部边距
gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 0.34], wspace=0.04)
ax = fig.add_subplot(gs[0, 0])
ax_leg = fig.add_subplot(gs[0, 1])
ax.set_facecolor('#FFFFFF')
ax_leg.axis('off')

sqrt3_2 = np.sqrt(3.0) / 2.0

# 背景等边三角形底色（柔和微灰白底）
tri_vertices = np.array([
    [0.0, 0.0],
    [1.0, 0.0],
    [0.5, sqrt3_2]
])
bg_poly = Polygon(
    tri_vertices, closed=True,
    facecolor='#F6F8FA', edgecolor='none', zorder=0
)
ax.add_patch(bg_poly)

# ------------------------------------------------------------------------------
# 1. 绘制平滑等值面半透明填充 + 细腻等值线层次
# ------------------------------------------------------------------------------
levels_fill = np.linspace(0.05, 0.98, 10)
cf = ax.tricontourf(
    gx[mask], gy[mask], density[mask],
    levels=levels_fill, cmap=CMAP, alpha=0.16, zorder=1
)
# 叠加极浅等值线，增强平滑流线/等值面层次
ax.tricontour(
    gx[mask], gy[mask], density[mask],
    levels=levels_fill[::2], colors='#B0C4DE',
    linewidths=0.45, alpha=0.38, zorder=1.2
)

# ------------------------------------------------------------------------------
# 2. 绘制连续三维网格线背景（10% 步长细实线 + 20% 步长主虚线）
# 严格对齐三个轴向：C恒定(水平)、B恒定(平行左边)、A恒定(平行右边)
# ------------------------------------------------------------------------------
# 10% 细网格背景线（含 10, 20, ..., 90 细分线，营造左侧精致网格风格）
sub_ticks = np.linspace(0.1, 0.9, 9)
for idx, t in enumerate(sub_ticks):
    is_major = (idx % 2 == 1)  # 0.2, 0.4, 0.6, 0.8 为主网格线
    if not is_major:
        # 水平细分线 (C = t)
        x1, y1 = ternary_to_cartesian(1.0 - t, 0.0, t)
        x2, y2 = ternary_to_cartesian(0.0, 1.0 - t, t)
        ax.plot([x1, x2], [y1, y2], color='#DCE4EA', lw=0.55, ls='-', zorder=1.8)

        # 沿左斜细分线 (B = t)
        x1, y1 = ternary_to_cartesian(1.0 - t, t, 0.0)
        x2, y2 = ternary_to_cartesian(0.0, t, 1.0 - t)
        ax.plot([x1, x2], [y1, y2], color='#DCE4EA', lw=0.55, ls='-', zorder=1.8)

        # 沿右斜细分线 (A = t)
        x1, y1 = ternary_to_cartesian(t, 1.0 - t, 0.0)
        x2, y2 = ternary_to_cartesian(t, 0.0, 1.0 - t)
        ax.plot([x1, x2], [y1, y2], color='#DCE4EA', lw=0.55, ls='-', zorder=1.8)

# 20% 主网格虚线
major_ticks = [0.2, 0.4, 0.6, 0.8]
for t in major_ticks:
    # 水平主线 (C 恒定)
    x1, y1 = ternary_to_cartesian(1.0 - t, 0.0, t)
    x2, y2 = ternary_to_cartesian(0.0, 1.0 - t, t)
    ax.plot([x1, x2], [y1, y2], color='#6B7B8C', lw=0.85, ls=(0, (5, 4)), zorder=2.2)

    # 左斜主线 (B 恒定)
    x1, y1 = ternary_to_cartesian(1.0 - t, t, 0.0)
    x2, y2 = ternary_to_cartesian(0.0, t, 1.0 - t)
    ax.plot([x1, x2], [y1, y2], color='#6B7B8C', lw=0.85, ls=(0, (5, 4)), zorder=2.2)

    # 右斜主线 (A 恒定)
    x1, y1 = ternary_to_cartesian(t, 1.0 - t, 0.0)
    x2, y2 = ternary_to_cartesian(t, 0.0, 1.0 - t)
    ax.plot([x1, x2], [y1, y2], color='#6B7B8C', lw=0.85, ls=(0, (5, 4)), zorder=2.2)

# ------------------------------------------------------------------------------
# 3. 绘制分组散点数据（严格取自 PALETTE[0..2]）
# ------------------------------------------------------------------------------
colors_group = [
    PALETTE[0],                                       # A 型主导：科技蓝
    PALETTE[1] if len(PALETTE) > 1 else '#E67E22',    # B 型主导：暖琥珀橙
    PALETTE[2] if len(PALETTE) > 2 else '#2CA02C'     # C 型主导：翡翠绿
]

x1, y1 = ternary_to_cartesian(a1, b1, c1)
x2, y2 = ternary_to_cartesian(a2, b2, c2)
x3, y3 = ternary_to_cartesian(a3, b3, c3)

sc1 = ax.scatter(
    x1, y1, s=32, c=colors_group[0], alpha=0.70,
    edgecolors='#FFFFFF', linewidths=0.45, zorder=4,
    label='社区网格化宣教主导 (A 型簇)'
)
sc2 = ax.scatter(
    x2, y2, s=32, c=colors_group[1], alpha=0.70,
    edgecolors='#FFFFFF', linewidths=0.45, zorder=4,
    label='大众媒体高频警示主导 (B 型簇)'
)
sc3 = ax.scatter(
    x3, y3, s=32, c=colors_group[2], alpha=0.70,
    edgecolors='#FFFFFF', linewidths=0.45, zorder=4,
    label='数字化精准追踪主导 (C 型簇)'
)

# ------------------------------------------------------------------------------
# 4. 绘制等边三角形三边彩色外框与顶点圆标
# ------------------------------------------------------------------------------
# 底边 (A-B 边)
ax.plot([0.0, 1.0], [0.0, 0.0], color='#8C6D46', lw=1.8, zorder=5)
# 左边 (A-C 边)
ax.plot([0.0, 0.5], [0.0, sqrt3_2], color='#2F4F4F', lw=1.8, zorder=5)
# 右边 (B-C 边)
ax.plot([1.0, 0.5], [0.0, sqrt3_2], color='#2F4F4F', lw=1.8, zorder=5)

# ------------------------------------------------------------------------------
# 5. 三边清晰刻度与轴标题排版（彻底修复右下角 B 型与 100 刻度重叠缺陷）
# ------------------------------------------------------------------------------
# (1) 右侧边：20, 40, 60, 80, 100 刻度（C 型方向）
for val in [20, 40, 60, 80, 100]:
    t = val / 100.0
    px, py = ternary_to_cartesian(0.0, 1.0 - t, t)
    # 刻度短线水平向右伸出
    ax.plot([px, px + 0.020], [py, py], color='#2F4F4F', lw=1.0, zorder=6)
    # 100 刻度位于顶部顶点右侧，略微向右偏移避让 C 型顶点标签
    if val == 100:
        ax.text(
            px + 0.038, py - 0.008, f'{val}',
            fontsize=11, color='#2F2F2F', va='center', ha='left',
            fontweight='medium', zorder=6
        )
    else:
        ax.text(
            px + 0.032, py, f'{val}',
            fontsize=11, color='#2F2F2F', va='center', ha='left',
            fontweight='medium', zorder=6
        )

# 右侧边外侧 C 型长箭头与旋转标题
arrow_c_start = np.array([0.88, 0.25])
arrow_c_end = np.array([0.70, 0.57])
ax.annotate(
    '', xy=arrow_c_end, xytext=arrow_c_start,
    arrowprops=dict(arrowstyle='-|>', color='#4A5D5E', lw=1.2, mutation_scale=12),
    zorder=6
)
ax.text(
    0.825, 0.435, 'C 型', fontsize=12.5, color='#4A5D5E',
    rotation=60, ha='center', va='center', fontweight='bold'
)

# 顶部顶点标签 C 型
ax.text(
    0.50, sqrt3_2 + 0.062, 'C 型', fontsize=14.5,
    color='#2F4F4F', ha='center', va='center', fontweight='bold'
)

# (2) 左侧边：20, 40, 60, 80, 100 刻度（A 型方向）
for val in [20, 40, 60, 80, 100]:
    t = val / 100.0
    px, py = ternary_to_cartesian(t, 0.0, 1.0 - t)
    dx_tick = -0.020
    dy_tick = 0.0115
    ax.plot([px, px + dx_tick], [py, py + dy_tick], color='#2F4F4F', lw=1.0, zorder=6)
    ax.text(
        px - 0.030, py + 0.018, f'{val}',
        fontsize=11, color='#2F2F2F', va='center', ha='right',
        rotation=-60, fontweight='medium', zorder=6
    )

# 左侧边外侧 A 型长箭头与旋转标题
arrow_a_start = np.array([0.12, 0.58])
arrow_a_end = np.array([0.30, 0.27])
ax.annotate(
    '', xy=arrow_a_end, xytext=arrow_a_start,
    arrowprops=dict(arrowstyle='-|>', color='#4A5D5E', lw=1.2, mutation_scale=12),
    zorder=6
)
ax.text(
    0.185, 0.455, 'A 型', fontsize=12.5, color='#4A5D5E',
    rotation=-60, ha='center', va='center', fontweight='bold'
)

# 左下角顶点标签 A 型
ax.text(
    -0.045, -0.052, 'A 型', fontsize=14.5,
    color='#2F4F4F', ha='center', va='top', fontweight='bold'
)

# (3) 底边：20, 40, 60, 80, 100 刻度（B 型方向）
for val in [20, 40, 60, 80, 100]:
    t = val / 100.0
    px, py = ternary_to_cartesian(1.0 - t, t, 0.0)
    # 刻度引线沿右下斜向伸出（与内部网格方向衔接）
    dx_tick = 0.011
    dy_tick = -0.019
    ax.plot([px, px + dx_tick], [py, py + dy_tick], color='#8C6D46', lw=1.0, zorder=6)
    # 刻度数字斜排旋转 -60 度，避开底边水平轴箭头
    ax.text(
        px + 0.018, py - 0.025, f'{val}',
        fontsize=11, color='#2F2F2F', va='top', ha='right',
        rotation=-60, fontweight='medium', zorder=6
    )

# 底边外侧 B 型长箭头
arrow_b_start = np.array([0.34, -0.105])
arrow_b_end = np.array([0.66, -0.105])
ax.annotate(
    '', xy=arrow_b_end, xytext=arrow_b_start,
    arrowprops=dict(arrowstyle='-|>', color='#4A5D5E', lw=1.2, mutation_scale=12),
    zorder=6
)
ax.text(
    0.50, -0.142, 'B 型', fontsize=12.5, color='#4A5D5E',
    ha='center', va='top', fontweight='bold'
)

# 右下角顶点标签 B 型（严格向下、向右双向外移避让 100 刻度，彻底消除重叠）
ax.text(
    1.065, -0.058, 'B 型', fontsize=14.5,
    color='#2F4F4F', ha='left', va='top', fontweight='bold'
)

# 左上角面板角标与时间说明（非大标题，符合出版规范）
ax.text(
    -0.08, 0.98, '(a) 第 3 天', transform=ax.transAxes,
    fontsize=13, color='#2F2F2F', fontweight='bold', ha='left', va='top'
)

# ------------------------------------------------------------------------------
# 6. 图例放画布右侧独立安全区（bbox_to_anchor 外部锚定，零遮挡）
# ------------------------------------------------------------------------------
legend_handles = [
    Line2D([0], [0], marker='o', color='none', label='社区网格化宣教主导 (A 型簇)',
           markerfacecolor=colors_group[0], markeredgecolor='#FFFFFF',
           markersize=8.5, markeredgewidth=0.6),
    Line2D([0], [0], marker='o', color='none', label='大众媒体高频警示主导 (B 型簇)',
           markerfacecolor=colors_group[1], markeredgecolor='#FFFFFF',
           markersize=8.5, markeredgewidth=0.6),
    Line2D([0], [0], marker='o', color='none', label='数字化精准追踪主导 (C 型簇)',
           markerfacecolor=colors_group[2], markeredgecolor='#FFFFFF',
           markersize=8.5, markeredgewidth=0.6),
]

leg = ax_leg.legend(
    handles=legend_handles,
    title='公共卫生传播干预策略群',
    loc='upper left',
    bbox_to_anchor=(0.05, 0.86),
    frameon=True,
    facecolor='#FFFFFF',
    edgecolor='#D0D7DE',
    framealpha=0.95,
    fontsize=10.5,
    title_fontsize=11,
    handletextpad=0.8,
    borderpad=0.9
)
leg.get_title().set_fontweight('bold')

# 调整主坐标轴范围与比例，确保完全对称且所有标签不裁切
ax.set_xlim(-0.14, 1.18)
ax.set_ylim(-0.20, sqrt3_2 + 0.14)
ax.set_aspect('equal')
ax.axis('off')

# 保存高分辨率出版级图像
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()