import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from scipy.ndimage import gaussian_filter1d
from scipy.stats import gaussian_kde

from core.figures.plot_utils import get_palette, get_colormap

# =============================================================================
# 全局样式与动态配色接口
# =============================================================================
np.random.seed(42)
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 主色与辅助色（严格取自 PALETTE[0..5]）
COLOR_A = PALETTE[0]      # 蓝青色：协同响应组 / 第一组
COLOR_B = PALETTE[3]      # 灰褐色/中性色：非协同响应组 / 第二组
if COLOR_A == COLOR_B:
    COLOR_B = '#8C8C8C'

# =============================================================================
# 原创科研数据生成：异质车队配送成本与时效灵敏度
# =============================================================================
N_SAMPLES = 200
x_rank = np.arange(1, N_SAMPLES + 1)

# 按 ΔZ 升序排列后的配对指标：车组时效灵敏度指数 (Sensitivity Index)
# 组 A：协同增强工况（随排序显著上升）
# 组 B：非协同基线工况（随排序显著下降）
x_norm = (x_rank - N_SAMPLES / 2.0) / (N_SAMPLES / 2.0)

trend_A = -1.15 + 2.05 * (x_rank / N_SAMPLES) + 1.85 * (x_norm**2) * 0.25
trend_B = 1.05 - 1.15 * (x_rank / N_SAMPLES) - 0.95 * (x_norm**2) * 0.22

# 添加符合配送系统的异方差扰动
noise_A = np.random.normal(0, 0.26, N_SAMPLES) * (0.85 + 0.35 * (x_rank / N_SAMPLES))
noise_B = np.random.normal(0, 0.24, N_SAMPLES) * (1.10 - 0.25 * (x_rank / N_SAMPLES))

y_A = trend_A + noise_A
y_B = trend_B + noise_B

# 排序与平滑趋势曲线
poly_A = np.poly1d(np.polyfit(x_rank, y_A, 3))
poly_B = np.poly1d(np.polyfit(x_rank, y_B, 2))

x_smooth = np.linspace(1, N_SAMPLES, 300)
y_A_smooth = poly_A(x_smooth)
y_B_smooth = poly_B(x_smooth)

# =============================================================================
# 画布与 GridSpec 布局（主图 + 右侧边际密度面板）
# =============================================================================
fig = plt.figure(figsize=(9.2, 6.4), facecolor='#FFFFFF')
gs = GridSpec(
    1, 2,
    width_ratios=[5.2, 1.05],
    wspace=0.06,
    left=0.10, right=0.95, bottom=0.13, top=0.94
)

ax_main = fig.add_subplot(gs[0, 0])
ax_marg = fig.add_subplot(gs[0, 1], sharey=ax_main)

# =============================================================================
# 主面板：配对散点、趋势线、连接竖线与背景网格
# =============================================================================
# 配对连接竖线（浅灰细线，增强配对对应感）
for xi, ya, yb in zip(x_rank, y_A, y_B):
    ax_main.plot(
        [xi, xi], [ya, yb],
        color='#D9D9D9', linewidth=0.55, alpha=0.55, zorder=1
    )

# 浅色辅助水平网格
ax_main.grid(axis='y', color='#EAEAEA', linestyle='-', linewidth=0.6, zorder=0)

# 散点：组 A（实心圆带白边）与组 B（空心圆带浅灰填充）
ax_main.scatter(
    x_rank, y_A,
    s=22, facecolor=COLOR_A, edgecolor='#FFFFFF', linewidth=0.5,
    alpha=0.82, zorder=3
)
ax_main.scatter(
    x_rank, y_B,
    s=22, facecolor='#D8D8D8', edgecolor='#666666', linewidth=0.6,
    alpha=0.80, zorder=2
)

# 平滑主趋势线
ax_main.plot(
    x_smooth, y_A_smooth,
    color=COLOR_A, linewidth=3.0, alpha=0.92, zorder=4
)
ax_main.plot(
    x_smooth, y_B_smooth,
    color='#7A7A7A', linewidth=3.0, alpha=0.90, zorder=4
)

# 轴范围与刻度
ax_main.set_xlim(-5, N_SAMPLES + 6)
ax_main.set_ylim(-2.45, 3.55)
ax_main.set_xticks([0, 25, 50, 75, 100, 125, 150, 175])
ax_main.set_yticks([-2, -1, 0, 1, 2, 3])

ax_main.set_xlabel('三元组序号 (按 ΔZ 升序)', fontsize=12, labelpad=6, color='#222222')
ax_main.set_ylabel('BC 协同度', fontsize=12, labelpad=6, color='#222222')
ax_main.tick_params(axis='both', which='major', labelsize=10.5, length=4, width=0.8, colors='#222222')

# 去除上、右框线
ax_main.spines['top'].set_visible(False)
ax_main.spines['right'].set_visible(False)

# =============================================================================
# 图例设计（左上安全空白区，无边框柔化）
# =============================================================================
legend_handles = [
    Patch(facecolor=COLOR_A, edgecolor='none', alpha=0.82, label='AB 协同时的 BC'),
    Patch(facecolor='#D8D8D8', edgecolor='#888888', linewidth=0.6, alpha=0.85, label='AB 不协同时的 BC')
]
leg = ax_main.legend(
    handles=legend_handles,
    loc='upper left',
    bbox_to_anchor=(0.015, 0.985),
    frameon=False,
    fontsize=10.5,
    handlelength=1.2,
    handleheight=0.8,
    labelspacing=0.45
)
for text in leg.get_texts():
    text.set_color('#222222')

# =============================================================================
# 右下方向标注：协同增强箭头
# =============================================================================
ax_main.annotate(
    '',
    xy=(172, -1.82),
    xytext=(132, -1.82),
    arrowprops=dict(
        arrowstyle='->',
        color='#222222',
        lw=1.4,
        shrinkA=0,
        shrinkB=0
    ),
    zorder=5
)
ax_main.text(
    177, -1.85, '协同增强',
    fontsize=10.5, color='#222222',
    va='center', ha='left'
)

# =============================================================================
# 右侧边际核密度分布面板（垂直对齐主图 Y 轴）
# =============================================================================
y_grid = np.linspace(-2.45, 3.55, 400)

kde_A = gaussian_kde(y_A, bw_method=0.35)
dens_A = kde_A(y_grid)
dens_A = dens_A / dens_A.max() * 0.88

kde_B = gaussian_kde(y_B, bw_method=0.35)
dens_B = kde_B(y_grid)
dens_B = dens_B / dens_B.max() * 0.88

# 绘制半透明填充密度曲线（左侧基线为 0，向右延伸）
ax_marg.fill_betweenx(
    y_grid, 0, dens_B,
    color='#BDBDBD', alpha=0.45, edgecolor='none', zorder=1
)
ax_marg.plot(
    dens_B, y_grid,
    color='#666666', linewidth=1.2, alpha=0.9, zorder=2
)

ax_marg.fill_betweenx(
    y_grid, 0, dens_A,
    color=COLOR_A, alpha=0.42, edgecolor='none', zorder=3
)
ax_marg.plot(
    dens_A, y_grid,
    color=COLOR_A, linewidth=1.2, alpha=0.95, zorder=4
)

# 边际面板样式清理：仅保留左侧竖直轴线，隐藏其他框线与刻度
ax_marg.set_xlim(0, 1.08)
ax_marg.set_xticks([])
ax_marg.tick_params(axis='y', left=False, labelleft=False, right=False)
ax_marg.spines['top'].set_visible(False)
ax_marg.spines['right'].set_visible(False)
ax_marg.spines['bottom'].set_visible(False)
ax_marg.spines['left'].set_linewidth(0.8)
ax_marg.spines['left'].set_color('#333333')

# =============================================================================
# 保存出版级图像
# =============================================================================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()