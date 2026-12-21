import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D

# 引入原生动态配色接口
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = [
        '#3B6E8C', '#4F8A6B', '#D99B26',
        '#C98A1A', '#7A7A7A', '#8C6BB1'
    ]
    CMAP = plt.cm.viridis

# 中文显示与负号修复
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

np.random.seed(42)

# ==================== 1. 原始数据生成（港口集装箱装卸效率与拥堵分布） ====================
# 1.1 非显著背景散点（U型底座分布）
n_bg = 260
u_bg = np.random.uniform(0.0, 1.0, n_bg) ** 1.35
sign_bg = np.random.choice([-1, 1], size=n_bg, p=[0.48, 0.52])
x_bg = sign_bg * (0.04 + 1.38 * u_bg) + np.random.normal(0, 0.12, n_bg)
y_bg = 0.05 + 0.25 * (x_bg ** 2) + np.random.gamma(1.5, 0.22, n_bg)
bg_mask = (np.abs(x_bg) < 1.18) & (y_bg < 1.25)
x_bg = np.clip(x_bg[bg_mask], -1.15, 1.15)
y_bg = np.clip(y_bg[bg_mask], 0.02, 1.22)

# 1.2 临界/高波动过渡散点（金黄色）
n_mid = 76
x_mid = np.concatenate([
    np.random.normal(-1.28, 0.36, 48),
    np.random.normal(-1.85, 0.28, 16),
    np.random.normal(1.18, 0.22, 12)
])
y_mid = np.concatenate([
    np.random.uniform(1.15, 2.25, 48),
    np.random.uniform(2.20, 3.95, 16),
    np.random.uniform(1.20, 2.55, 12)
])

# 1.3 左侧显著下调点（Top 39，包含3个代表核心指标）
x_down_core = np.array([-3.48, -2.68, -2.82])
y_down_core = np.array([6.82, 8.05, 6.95])

n_down_rest = 36
x_down_rest = np.concatenate([
    np.random.uniform(-2.85, -1.52, 24),
    np.random.normal(-1.92, 0.26, 12)
])
x_down_rest = np.clip(x_down_rest, -2.92, -1.48)
y_down_rest = np.concatenate([
    np.random.uniform(1.62, 3.30, 24),
    np.random.uniform(3.30, 4.85, 12)
])

x_down = np.concatenate([x_down_core, x_down_rest])
y_down = np.concatenate([y_down_core, y_down_rest])

# 1.4 右侧显著上调点（Top 42，淡绿空心/浅底散点）
n_up = 42
x_up = np.concatenate([
    np.random.uniform(1.20, 2.55, 33),
    np.random.normal(1.92, 0.42, 9)
])
x_up = np.clip(x_up, 1.18, 3.20)
y_up = np.concatenate([
    np.random.uniform(1.78, 2.95, 30),
    np.random.uniform(2.95, 6.35, 12)
])

# 1.5 底部双层 GSEA 富集条码数据（与参考图保持一致的分布密度）
# 通路上调集（金黄色，密集富集于负向调控区间 [-2.2, -0.5] 及少量分散位点）
bar_up_x_neg = np.random.uniform(-2.18, -0.42, 68)
bar_up_x_sparse = np.concatenate([
    np.random.uniform(-3.45, -2.35, 5),
    np.random.uniform(-0.32, 0.35, 7)
])
bar_up_x = np.sort(np.concatenate([bar_up_x_neg, bar_up_x_sparse]))

# 通路下调集（灰黑色，密集富集于正向区间 [-0.2, 2.35] 及局部位点）
bar_down_x_pos = np.random.uniform(-0.25, 2.35, 72)
bar_down_x_sparse = np.concatenate([
    np.random.uniform(-2.15, -1.35, 6),
    np.random.uniform(2.45, 2.82, 4)
])
bar_down_x = np.sort(np.concatenate([bar_down_x_pos, bar_down_x_sparse]))

# ==================== 2. 配色与视觉参数配置 ====================
c_down = PALETTE[0]          # 显著下调主色（蓝灰石板）
c_up = PALETTE[1]            # 显著上调主色（青绿）
c_mid = PALETTE[2]           # 临界高波动主色（琥珀金）
c_bar_up = PALETTE[3]        # 通路上调条码主色（深金）
c_bar_down = PALETTE[4]      # 通路下调条码主色（中性灰）

c_down_dark = '#2B4C63'
c_up_dark = '#2F6F5E'
c_shade_blue = '#D5E3F2'     # Top 39 浅蓝矩形底纹
c_shade_green = '#DCF0E4'    # Top 42 浅绿矩形底纹
c_up_fill = '#F4FAF7'
c_alpha_line = '#5B9A8B'     # alpha=0.05 阈值线颜色
c_neutral_edge = '#4A4A4A'

# ==================== 3. 画布与 GridSpec 布局 ====================
fig = plt.figure(figsize=(12.4, 9.4), facecolor='#FFFFFF')
gs = GridSpec(
    2, 1, figure=fig,
    height_ratios=[3.85, 1.35],
    hspace=0.05,
    left=0.09, right=0.97, top=0.91, bottom=0.09
)

ax_top = fig.add_subplot(gs[0])
ax_bot = fig.add_subplot(gs[1], sharex=ax_top)

# 统一坐标范围
xlim_main = (-4.15, 3.75)
ylim_top = (-0.35, 10.25)

# ==================== 4. 上部主图：火山散点 + 区域底纹 + 引出框 ====================
ax_top.set_facecolor('#FFFFFF')
ax_top.set_xlim(*xlim_main)
ax_top.set_ylim(*ylim_top)

# 边框与刻度设置
for spine in ['top', 'right', 'bottom']:
    ax_top.spines[spine].set_visible(False)
ax_top.spines['left'].set_color('#666666')
ax_top.spines['left'].set_linewidth(1.0)
ax_top.tick_params(axis='both', which='both', length=0)

# 阈值参考线
x_th_L, x_th_R = -1.22, 0.95
y_th = 1.30
ax_top.axvline(0.0, color='#A0A0A0', linestyle='-', linewidth=0.85, zorder=1.5)
ax_top.axhline(y_th, color=c_alpha_line, linestyle=':', linewidth=1.4, zorder=1.5)

# 左右显著区浅色底纹矩形（Top 39 浅蓝 / Top 42 浅绿）
rect_blue = Rectangle(
    (-3.85, y_th), 3.85 - (-3.85) * 0 - (0.0),
    ylim_top[1] - y_th,
    facecolor=c_shade_blue, edgecolor='none', alpha=0.82, zorder=0
)
rect_blue.set_x(-3.85)
rect_blue.set_width(2.68)  # 覆盖至 -1.17
rect_blue.set_y(y_th)
rect_blue.set_height(ylim_top[1] - y_th - 0.15)
ax_top.add_patch(rect_blue)

# Top 39 虚线内框
rect_blue_dash = Rectangle(
    (-3.78, y_th + 0.15), 2.55, ylim_top[1] - y_th - 0.55,
    facecolor='none', edgecolor='#5A7D9A', linestyle='--',
    linewidth=0.95, zorder=2
)
ax_top.add_patch(rect_blue_dash)

# Top 42 浅绿底纹矩形
rect_green = Rectangle(
    (1.02, y_th), 2.68,
    ylim_top[1] - y_th - 0.15,
    facecolor=c_shade_green, edgecolor='none', alpha=0.78, zorder=0
)
ax_top.add_patch(rect_green)

# Top 42 虚线内框
rect_green_dash = Rectangle(
    (1.12, y_th + 0.15), 2.48, ylim_top[1] - y_th - 0.55,
    facecolor='none', edgecolor='#5E8C75', linestyle='--',
    linewidth=0.95, zorder=2
)
ax_top.add_patch(rect_green_dash)

# 显著区标题文字与 Top 标注
ax_top.text(-2.52, 9.38, '显著下调', fontsize=11.0, color=c_down,
            fontweight='bold', ha='center', va='center', zorder=6)
ax_top.text(-3.70, 8.92, 'Top 39', fontsize=11.0, color='#1F2D3D',
            fontweight='bold', ha='left', va='center', zorder=6)

ax_top.text(2.35, 9.38, '显著上调', fontsize=11.0, color=c_up_dark,
            fontweight='bold', ha='center', va='center', zorder=6)
ax_top.text(3.58, 8.92, 'Top 42', fontsize=11.0, color='#1F2D3D',
            fontweight='bold', ha='right', va='center', zorder=6)

# 显著性水平标注
ax_top.text(3.62, 1.05, r'$\alpha=0.05$', fontsize=10.5,
            color='#5A8F7B', fontweight='bold', ha='right', va='center')

# 绘制背景散点
ax_top.scatter(
    x_bg, y_bg, s=24, color='#BDBDBD', alpha=0.78,
    edgecolors='#8E8E8E', linewidths=0.35, zorder=2
)

# 绘制临界点（金黄）
ax_top.scatter(
    x_mid, y_mid, s=42, color=c_mid, alpha=0.92,
    edgecolors='#8A620D', linewidths=0.6, zorder=3
)

# 绘制显著下调点（蓝灰实心）
ax_top.scatter(
    x_down_rest, y_down_rest, s=52, color=c_down, alpha=0.95,
    edgecolors=c_down_dark, linewidths=0.65, zorder=4
)

# 核心高亮下调点
ax_top.scatter(
    x_down_core, y_down_core, s=112, color=c_down, alpha=1.0,
    edgecolors=c_down_dark, linewidths=1.2, zorder=6
)

# 绘制显著上调点（浅绿空心/淡底）
ax_top.scatter(
    x_up, y_up, s=48, facecolors='#EDF7F2', alpha=0.95,
    edgecolors='#7BA896', linewidths=1.25, zorder=4
)

# 核心下调点引出标注框（完整还原 Gene4101 / Gene1826 / Gene2686 样式的圆角白框）
core_annotations = [
    {
        'xy': (x_down_core[1], y_down_core[1]),  # 最高点 (-2.68, 8.05)
        'text': '指标4101',
        'xytext': (-2.05, 8.42),
        'ha': 'center'
    },
    {
        'xy': (x_down_core[2], y_down_core[2]),  # 中右点 (-2.82, 6.95)
        'text': '指标1826',
        'xytext': (-1.42, 7.08),
        'ha': 'center'
    },
    {
        'xy': (x_down_core[0], y_down_core[0]),  # 最左点 (-3.48, 6.82)
        'text': '指标2686',
        'xytext': (-2.92, 5.72),
        'ha': 'center'
    },
]

for item in core_annotations:
    cx, cy = item['xy']
    tx, ty = item['xytext']
    ax_top.annotate(
        item['text'],
        xy=(cx, cy),
        xytext=(tx, ty),
        fontsize=9.2,
        color='#1F2D3D',
        fontweight='bold',
        ha=item['ha'], va='center',
        bbox=dict(
            boxstyle='round,pad=0.32',
            facecolor='#FFFFFF',
            edgecolor='#5A6B7C',
            linewidth=0.95,
            alpha=0.98
        ),
        arrowprops=dict(
            arrowstyle='-', color='#5A6B7C',
            linewidth=0.85, shrinkA=0, shrinkB=4
        ),
        zorder=8
    )

# 坐标轴标签与刻度
ax_top.set_ylabel(r'显著性 ($-\log_{10}$ 校正 P)', fontsize=11.5,
                  color='#222222', labelpad=10)
ax_top.set_yticks([0, 2, 4, 6, 8])
ax_top.tick_params(axis='y', labelsize=10.2, colors='#333333')
plt.setp(ax_top.get_xticklabels(), visible=False)

# 顶部外置图例（安全置于画布上方空白区，绝不遮挡 Y 轴与数据点）
legend_elements = [
    Line2D([0], [0], marker='o', color='w', label='非显著背景',
           markerfacecolor='#BDBDBD', markeredgecolor='#8E8E8E',
           markersize=7.2, markeredgewidth=0.6),
    Line2D([0], [0], marker='o', color='w', label='临界高波动',
           markerfacecolor=c_mid, markeredgecolor='#8A620D',
           markersize=7.6, markeredgewidth=0.6),
    Line2D([0], [0], marker='o', color='w', label='显著下调',
           markerfacecolor=c_down, markeredgecolor=c_down_dark,
           markersize=8.0, markeredgewidth=0.7),
    Line2D([0], [0], marker='o', color='w', label='显著上调',
           markerfacecolor='#EDF7F2', markeredgecolor='#7BA896',
           markersize=8.0, markeredgewidth=1.3),
]

ax_top.legend(
    handles=legend_elements,
    loc='lower center',
    bbox_to_anchor=(0.48, 1.015),
    ncol=4,
    frameon=False,
    fontsize=9.8,
    handletextpad=0.4,
    columnspacing=2.0
)

# ==================== 5. 下部 GSEA 双轨道富集条码图 ====================
ax_bot.set_facecolor('#FFFFFF')
ax_bot.set_ylim(-1.55, 2.25)
ax_bot.set_xlim(*xlim_main)

for spine in ['top', 'right']:
    ax_bot.spines[spine].set_visible(False)
ax_bot.spines['left'].set_color('#666666')
ax_bot.spines['left'].set_linewidth(1.0)
ax_bot.spines['bottom'].set_color('#444444')
ax_bot.spines['bottom'].set_linewidth(1.1)

# 阈值参考虚线（向下延伸对齐主图）
ax_bot.axvline(0.0, color='#B0B0B0', linestyle='-', linewidth=0.85, zorder=1)
ax_bot.axhline(0.0, color='#CCCCCC', linestyle='--', linewidth=1.0, zorder=1)

# 轨道 1：通路上调集条码（上部，y in [0.38, 0.95]）
for xi in bar_up_x:
    ax_bot.plot(
        [xi, xi], [0.38, 0.95],
        color=c_bar_up, linewidth=1.45, alpha=0.92,
        solid_capstyle='butt', zorder=3
    )

# 轨道 2：通路下调集条码（下部，y in [-0.95, -0.38]）
for xi in bar_down_x:
    ax_bot.plot(
        [xi, xi], [-0.95, -0.38],
        color=c_bar_down, linewidth=1.45, alpha=0.88,
        solid_capstyle='butt', zorder=3
    )

# 左侧轨道类别名称
ax_bot.text(-3.95, 0.68, '通路上调集', fontsize=10.4,
            color='#A67714', fontweight='bold', ha='left', va='center')
ax_bot.text(-3.95, -0.68, '通路下调集', fontsize=10.4,
            color='#666666', fontweight='bold', ha='left', va='center')

# 右侧 ES 与 p 统计量标注（与对应轨道严格水平对齐）
ax_bot.text(3.55, 0.68, 'ES=-0.75  p=0.002', fontsize=10.4,
            color='#A67714', fontweight='bold', ha='right', va='center')
ax_bot.text(3.55, -0.68, 'ES=0.56  p=0.002', fontsize=10.4,
            color='#666666', fontweight='bold', ha='right', va='center')

# X 轴刻度与标签
ax_bot.set_xticks([-3, -2, -1, 0, 1, 2, 3])
ax_bot.tick_params(axis='x', labelsize=10.5, colors='#333333')
ax_bot.set_xlabel(r'处理组 vs 对照组 ($\log_2\mathrm{FC}$)', fontsize=11.5,
                  color='#222222', labelpad=8)
ax_bot.set_yticks([])

# ==================== 6. 布局收紧与输出保存 ====================
plt.subplots_adjust(left=0.09, right=0.97, top=0.92, bottom=0.09, hspace=0.06)

output_dir = os.path.dirname(os.path.abspath(__file__))
out_path = os.path.join(output_dir, 'rc_118_volcano_r1.png')
plt.savefig(out_path, dpi=200, bbox_inches='tight', facecolor='white')
print(f'Saved figure to: {out_path}')