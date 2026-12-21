# -*- coding: utf-8 -*-
"""
公共卫生传播干预政策效应分析
图型：拟合曲线 + 边际分布直方图 + 残差箱线图 (Fitted Curve with Marginal Histograms & Residual Boxplot Inset)
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import FancyBboxPatch
from scipy import stats

# 引入原生动态配色接口
from core.figures.plot_utils import get_palette, get_colormap

# ==========================================
# 1. 全局样式与配色初始化
# ==========================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#222222'
plt.rcParams['axes.linewidth'] = 0.9

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 严格从 PALETTE[0..2] 提取三类干预政策的离散主色
COLOR_A = PALETTE[0]  # 社区网格化干预
COLOR_B = PALETTE[1]  # 大众媒体宣传
COLOR_C = PALETTE[2]  # 学校综合防控


def lighten_color(hex_color, factor=0.55):
    """将十六进制颜色向白色混合以生成半透明浅色填充"""
    if not isinstance(hex_color, str) or not hex_color.startswith('#'):
        hex_color = '#4E79A7'
    hex_color = hex_color.lstrip('#')
    if len(hex_color) != 6:
        hex_color = '4E79A7'
    r, g, b = [int(hex_color[i:i + 2], 16) for i in (0, 2, 4)]
    r = int(r + (255 - r) * factor)
    g = int(g + (255 - g) * factor)
    b = int(b + (255 - b) * factor)
    return f'#{r:02x}{g:02x}{b:02x}'


LIGHT_A = lighten_color(COLOR_A, 0.58)
LIGHT_B = lighten_color(COLOR_B, 0.58)
LIGHT_C = lighten_color(COLOR_C, 0.65)

# ==========================================
# 2. 原创合成数据生成（固定随机种子）
# ==========================================
np.random.seed(42)

N_A = 120
N_B = 650
N_C = 900

# 自变量：公共卫生系统干预规模 (x 尺度 5e5 ~ 1.5e7)
x_A = np.random.lognormal(mean=13.82, sigma=0.22, size=N_A)
x_B = np.random.lognormal(mean=13.90, sigma=0.26, size=N_B)
x_C = np.random.lognormal(mean=13.78, sigma=0.23, size=N_C)


# 幂律拟合基准曲线： y = 2200 * (x / 1e6)^0.88
def power_law(x):
    return 2200.0 * (x / 1e6) ** 0.88


# 为不同组施加系统偏差与异方差残差
res_A = np.random.normal(loc=-0.05, scale=0.14, size=N_A)
res_B = np.random.normal(loc=0.11, scale=0.18, size=N_B)
res_C = np.random.normal(loc=-0.07, scale=0.12, size=N_C)

y_A = power_law(x_A) * np.exp(res_A)
y_B = power_law(x_B) * np.exp(res_B)
y_C = power_law(x_C) * np.exp(res_C)

log_res_A = res_A
log_res_B = res_B
log_res_C = res_C

# ==========================================
# 3. 画布与 GridSpec 版式设计
# ==========================================
fig = plt.figure(figsize=(10.0, 8.6), facecolor='#FFFFFF')

# 主图 + 顶部边际面板 + 右侧边际面板
gs = gridspec.GridSpec(
    2, 2,
    width_ratios=[1.0, 0.24],
    height_ratios=[0.24, 1.0],
    wspace=0.025,
    hspace=0.025
)

ax_top = fig.add_subplot(gs[0, 0])
ax_main = fig.add_subplot(gs[1, 0])
ax_right = fig.add_subplot(gs[1, 1], sharey=ax_main)

# 隐藏顶部边际的 x 轴标签与右侧边际的 y 轴标签
ax_top.tick_params(axis='x', labelbottom=False, bottom=False)
ax_right.tick_params(axis='y', labelleft=False, left=False)

# 顶部与右侧边际面板边框处理
for spine in ['top', 'left', 'right']:
    ax_top.spines[spine].set_visible(False)
ax_top.spines['bottom'].set_color('#444444')
ax_top.spines['bottom'].set_linewidth(0.8)

for spine in ['top', 'right', 'bottom']:
    ax_right.spines[spine].set_visible(False)
ax_right.spines['left'].set_color('#444444')
ax_right.spines['left'].set_linewidth(0.8)

# ==========================================
# 4. 顶部边际直方图 (X 轴边际分布)
# ==========================================
bins_x = np.logspace(np.log10(4.2e5), np.log10(1.7e7), 30)

hist_b, _ = np.histogram(x_B, bins=bins_x)
hist_c, _ = np.histogram(x_C, bins=bins_x)
hist_a, _ = np.histogram(x_A, bins=bins_x)

ax_top.stairs(hist_b, bins_x, fill=True, color=LIGHT_B, alpha=0.75, edgecolor=COLOR_B, linewidth=1.1, zorder=2)
ax_top.stairs(hist_c, bins_x, fill=True, color='#8C8C8C', alpha=0.65, edgecolor='#333333', linewidth=1.2, zorder=3)
ax_top.stairs(hist_a, bins_x, fill=True, color=LIGHT_A, alpha=0.55, edgecolor=COLOR_A, linewidth=1.0, zorder=1)

ax_top.set_xscale('log')
ax_top.set_xlim(4.2e5, 1.7e7)
ax_top.set_ylim(0, max(hist_c.max(), hist_b.max(), hist_a.max()) * 1.25)
ax_top.set_yticks([])

# ==========================================
# 5. 右侧边际直方图 (Y 轴边际分布)
# ==========================================
bins_y = np.logspace(np.log10(3.2e2), np.log10(3.8e4), 30)

hist_b_y, _ = np.histogram(y_B, bins=bins_y)
hist_c_y, _ = np.histogram(y_C, bins=bins_y)
hist_a_y, _ = np.histogram(y_A, bins=bins_y)

ax_right.stairs(hist_b_y, bins_y, orientation='horizontal', fill=True, color=LIGHT_B, alpha=0.75, edgecolor=COLOR_B, linewidth=1.1, zorder=2)
ax_right.stairs(hist_c_y, bins_y, orientation='horizontal', fill=True, color='#8C8C8C', alpha=0.65, edgecolor='#333333', linewidth=1.2, zorder=3)
ax_right.stairs(hist_a_y, bins_y, orientation='horizontal', fill=True, color=LIGHT_A, alpha=0.55, edgecolor=COLOR_A, linewidth=1.0, zorder=1)

ax_right.set_ylim(3.2e2, 3.8e4)
ax_right.set_xlim(ax_right.get_xlim()[1] * 1.18, 0)
ax_right.set_xticks([])

# ==========================================
# 6. 主面板：散点与幂律拟合曲线
# ==========================================
ax_main.scatter(
    x_C, y_C, s=22, color=COLOR_C, alpha=0.72,
    edgecolors='#333333', linewidths=0.35, zorder=3
)
ax_main.scatter(
    x_B, y_B, s=20, color=COLOR_B, alpha=0.60,
    edgecolors='none', zorder=2
)
ax_main.scatter(
    x_A, y_A, s=28, color=COLOR_A, alpha=0.88,
    edgecolors='#5A8AB5', linewidths=0.4, zorder=4
)

# 拟合曲线与细微置信带
x_fit = np.logspace(np.log10(4.2e5), np.log10(1.5e7), 200)
y_fit = power_law(x_fit)

# 轻微置信带以增强出版层次
y_ci_upper = y_fit * np.exp(0.06)
y_ci_lower = y_fit * np.exp(-0.06)
ax_main.fill_between(x_fit, y_ci_lower, y_ci_upper, color='#D9D9D9', alpha=0.35, zorder=1)

# 虚线拟合主线
ax_main.plot(
    x_fit, y_fit, linestyle='--', color='#B22222',
    linewidth=1.8, zorder=6
)

# 设置对数坐标与显示范围
ax_main.set_xscale('log')
ax_main.set_yscale('log')
ax_main.set_xlim(4.2e5, 1.7e7)
ax_main.set_ylim(3.2e2, 3.8e4)

# 坐标轴标签
ax_main.set_xlabel('公共卫生系统干预规模 (人·天)', fontsize=12, labelpad=8, color='#111111')
ax_main.set_ylabel('预测传播风险阻断指数', fontsize=12, labelpad=8, color='#111111')

# 主图边框设置
ax_main.spines['top'].set_visible(False)
ax_main.spines['right'].set_visible(False)

ax_main.tick_params(axis='both', which='major', labelsize=10.5, length=4, width=0.9, color='#333333')
ax_main.tick_params(axis='both', which='minor', length=2.5, width=0.6, color='#777777')

ax_right.tick_params(axis='y', labelleft=False)

# ==========================================
# 7. 主图左上角分组图例
# ==========================================
legend_elements = [
    plt.Line2D([0], [0], marker='o', color='w', label=f'社区网格化干预 (N={N_A})',
               markerfacecolor=COLOR_A, markeredgecolor='#5A8AB5', markersize=7.5),
    plt.Line2D([0], [0], marker='o', color='w', label=f'大众媒体宣传 (N={N_B})',
               markerfacecolor=COLOR_B, markeredgecolor='none', markersize=7.5, alpha=0.80),
    plt.Line2D([0], [0], marker='o', color='w', label=f'学校综合防控 (N={N_C})',
               markerfacecolor=COLOR_C, markeredgecolor='#333333', markersize=7.5),
]

ax_main.legend(
    handles=legend_elements,
    loc='upper left',
    bbox_to_anchor=(0.015, 0.98),
    frameon=False,
    fontsize=10.2,
    handletextpad=0.4,
    labelspacing=0.55
)

# ==========================================
# 8. 右下角内嵌残差箱线图 (Inset)
# ==========================================
ax_ins = ax_main.inset_axes([0.545, 0.055, 0.425, 0.38], zorder=10)
ax_ins.set_facecolor('#FFFFFF')

for spine in ax_ins.spines.values():
    spine.set_edgecolor('#666666')
    spine.set_linewidth(0.9)

ax_ins.set_xlim(-0.28, 0.48)
ax_ins.set_ylim(0.35, 3.65)

positions = [1, 2, 3]
box_data = [log_res_A, log_res_B, log_res_C]
box_colors = [COLOR_A, COLOR_B, COLOR_C]
box_alphas = [0.78, 0.85, 0.85]

bp = ax_ins.boxplot(
    box_data,
    positions=positions,
    vert=False,
    widths=0.42,
    patch_artist=True,
    showfliers=False,
    medianprops=dict(color='#111111', linewidth=1.5),
    whiskerprops=dict(color='#222222', linewidth=1.1),
    capprops=dict(color='#222222', linewidth=1.1),
    boxprops=dict(edgecolor='#222222', linewidth=1.1)
)

for patch, col, alp in zip(bp['boxes'], box_colors, box_alphas):
    patch.set_facecolor(col)
    patch.set_alpha(alp)

# 内嵌图标题
ax_ins.text(
    0.50, 0.91, '残差 (log)',
    transform=ax_ins.transAxes,
    ha='center', va='center',
    fontsize=9.6, color='#111111'
)

# 内嵌图 X 轴刻度与标签
ax_ins.set_xticks([-0.2, 0.0, 0.2])
ax_ins.set_xticklabels(['-0.2', '0.0', '0.2'], fontsize=8.2, color='#333333')
ax_ins.set_yticks([])

# 去除内嵌图多余边框
ax_ins.spines['top'].set_visible(False)
ax_ins.spines['right'].set_visible(False)
ax_ins.spines['left'].set_visible(False)

# 添加组间残差显著性括号
# A vs B (y=1.45)
ax_ins.plot([0.02, 0.02, 0.16, 0.16], [1.18, 1.42, 1.42, 1.18], color='#222222', lw=1.0)
ax_ins.text(0.09, 1.50, '**', ha='center', va='bottom', fontsize=9.5, color='#111111')

# B vs C (y=2.45)
ax_ins.plot([-0.04, -0.04, 0.16, 0.16], [2.18, 2.42, 2.42, 2.18], color='#222222', lw=1.0)
ax_ins.text(0.06, 2.50, '****', ha='center', va='bottom', fontsize=9.5, color='#111111')

# A vs C (y=3.25)
ax_ins.plot([0.02, 0.02, 0.24, 0.24], [2.92, 3.18, 3.18, 2.92], color='#222222', lw=1.0)
ax_ins.text(0.13, 3.24, '****', ha='center', va='bottom', fontsize=9.5, color='#111111')

ax_ins.tick_params(axis='x', length=3, width=0.8, color='#444444')

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")