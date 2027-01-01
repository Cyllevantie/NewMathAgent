import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from core.figures.plot_utils import get_palette, get_colormap

# =============================================================================
# 全局样式与动态配色接口
# =============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')
CMAP = get_colormap()
np.random.seed(42)

# =============================================================================
# 原创科研题材与合成数据：港口集装箱装卸效率与拥堵分布
# 环形风玫瑰柱形图（12 个扇区面板，4 个作业工况分组，各扇区独立径向刻度）
# =============================================================================
group_names = ['基准工况', '高峰重载', '调度优化', '协同联控']
# 主色严格取自 PALETTE[0..3]，并搭配协调的中性浅灰
group_colors = [
    PALETTE[0],
    PALETTE[1],
    PALETTE[2],
    '#EEF2F6' if len(PALETTE) < 4 else PALETTE[3]
]

# 12 个扇区面板定义（顺时针排列，自顶部微偏右开始）
# 每个扇区包含：名称、径向最大刻度、刻度步长、4 组均值、4 组误差、显著性字母标记
sectors = [
    {
        'name': '岸桥单机效率\n(自然箱/h)', 'r_max': 36, 'r_ticks': [12, 24, 36],
        'bg': '#E3F2EF',
        'means': [28.5, 25.2, 31.8, 22.4], 'errs': [2.1, 1.9, 2.5, 1.6],
        'sig': ['a', 'ab', 'a', 'c']
    },
    {
        'name': '场桥作业循环\n(自然箱/h)', 'r_max': 30, 'r_ticks': [10, 20, 30],
        'bg': '#E8EEF5',
        'means': [22.0, 19.5, 25.8, 18.2], 'errs': [1.6, 1.4, 2.0, 1.2],
        'sig': ['b', 'c', 'a', 'd']
    },
    {
        'name': '闸口通行吞吐\n(辆/h)', 'r_max': 120, 'r_ticks': [40, 80, 120],
        'bg': '#F5EEE6',
        'means': [92.0, 78.5, 108.0, 74.0], 'errs': [6.5, 5.8, 7.2, 5.1],
        'sig': ['b', 'c', 'a', 'c']
    },
    {
        'name': '港区集卡周转\n(标箱/h)', 'r_max': 90, 'r_ticks': [30, 60, 90],
        'bg': '#EDEAF5',
        'means': [68.0, 56.5, 79.5, 52.0], 'errs': [4.8, 4.2, 5.5, 3.9],
        'sig': ['b', 'c', 'a', 'd']
    },
    {
        'name': '泊位平均等泊\n(min)', 'r_max': 45, 'r_ticks': [15, 30, 45],
        'bg': '#F7ECEC',
        'means': [18.5, 26.4, 14.2, 29.8], 'errs': [1.4, 2.1, 1.1, 2.3],
        'sig': ['c', 'b', 'd', 'a']
    },
    {
        'name': '堆场翻箱率\n(%)', 'r_max': 18, 'r_ticks': [6, 12, 18],
        'bg': '#F3F0E4',
        'means': [8.4, 11.8, 6.2, 12.6], 'errs': [0.7, 0.9, 0.5, 1.0],
        'sig': ['c', 'b', 'd', 'a']
    },
    {
        'name': '设备综合完好率\n(%)', 'r_max': 100, 'r_ticks': [30, 60, 100],
        'bg': '#E6F3EB',
        'means': [91.5, 84.2, 95.8, 82.0], 'errs': [2.4, 3.1, 1.8, 2.9],
        'sig': ['b', 'c', 'a', 'd']
    },
    {
        'name': '船舶翻卸准点率\n(%)', 'r_max': 100, 'r_ticks': [30, 60, 100],
        'bg': '#EDF1F7',
        'means': [88.0, 79.5, 94.2, 76.8], 'errs': [2.8, 3.5, 2.0, 3.2],
        'sig': ['b', 'c', 'a', 'd']
    },
    {
        'name': '拥堵延误指数\n(点)', 'r_max': 60, 'r_ticks': [20, 40, 60],
        'bg': '#FAF0E6',
        'means': [24.5, 38.2, 17.6, 41.5], 'errs': [1.8, 2.6, 1.3, 2.8],
        'sig': ['c', 'b', 'd', 'a']
    },
    {
        'name': '能耗强度指标\n(kWh/TEU)', 'r_max': 300, 'r_ticks': [100, 200, 300],
        'bg': '#F2ECE8',
        'means': [185.0, 224.0, 162.0, 232.0], 'errs': [12.0, 15.0, 10.5, 16.0],
        'sig': ['c', 'b', 'd', 'a']
    },
    {
        'name': '全流程综合作业率\n(%)', 'r_max': 100, 'r_ticks': [35, 70, 100],
        'bg': '#E9F1EC',
        'means': [86.5, 75.0, 92.4, 72.2], 'errs': [2.5, 3.2, 1.9, 3.0],
        'sig': ['b', 'c', 'a', 'd']
    },
    {
        'name': '一次理货通过率\n(%)', 'r_max': 100, 'r_ticks': [35, 70, 100],
        'bg': '#ECEEF5',
        'means': [93.2, 86.8, 96.5, 84.5], 'errs': [1.7, 2.4, 1.3, 2.5],
        'sig': ['b', 'c', 'a', 'd']
    }
]

N = len(sectors)
angle_step = 2 * np.pi / N
bar_step = 0.036          # 相邻柱圆心角间距
bar_width = 0.030         # 柱宽（弧度）

r_inner = 1.32            # 中心留白半径（保持纯白清爽中心圆）
r_outer_base = 2.78       # 扇区基底外沿半径
r_text_tick = 1.62        # 径向刻度标签半径
r_panel_label = 3.02      # 外圈面板名称半径
r_arc_radius = 2.86       # 外圈彩色弧线半径

fig = plt.figure(figsize=(14, 14), dpi=200, facecolor='#FFFFFF')
ax = fig.add_subplot(111, projection='polar', facecolor='#FFFFFF')
ax.set_theta_zero_location('N')
ax.set_theta_direction(-1)

# 隐藏默认极坐标装饰，完全由手工定制确保出版级精度与零重叠
ax.set_axis_off()

# 中心纯白安全留白圆（禁止粗黑红实心圆）
theta_full = np.linspace(0, 2 * np.pi, 400)
ax.fill(theta_full, np.full_like(theta_full, r_inner), color='#FFFFFF', zorder=10)
ax.plot(theta_full, np.full_like(theta_full, r_inner), color='#D5DCE4', lw=1.0, zorder=11)

# =============================================================================
# 逐个扇区绘制背景花瓣、径向刻度与同心圆虚线、分组柱形、误差线、显著性标记
# =============================================================================
for idx, sec in enumerate(sectors):
    theta_c = idx * angle_step
    # 扇区跨度设为角步长的 86%，留出清爽间隙
    half_span = angle_step * 0.43
    t_left = theta_c - half_span
    t_right = theta_c + half_span

    # 1. 扇区浅色背景花瓣（单矢量扇形柱，极简高效）
    ax.bar(theta_c, r_outer_base - r_inner, width=(t_right - t_left), bottom=r_inner,
           color=sec['bg'], alpha=0.72, edgecolor='none', zorder=1)

    # 2. 扇区内径向同心参考弧线（虚线）
    for rt in sec['r_ticks']:
        frac = rt / sec['r_max']
        r_val = r_inner + frac * (r_outer_base - r_inner)
        ax.plot([t_left + 0.015, t_right - 0.015], [r_val, r_val],
                color='#B8C4D0', ls='--', lw=0.65, alpha=0.85, zorder=2)

    # 3. 径向刻度数字（放置于柱群左侧安全角区，沿半径切线方向）
    for rt in sec['r_ticks']:
        frac = rt / sec['r_max']
        r_val = r_inner + frac * (r_outer_base - r_inner)
        tick_label = f"{rt}" if rt < 1000 else f"{rt}"
        ax.text(t_left + 0.032, r_val - 0.03, tick_label,
                fontsize=7.8, color='#4A5568', ha='left', va='center',
                rotation=0, zorder=5)

    # 4. 扇区最外沿彩色弧条（对应原图上方的花瓣色带）
    t_arc = np.linspace(t_left + 0.015, t_right - 0.015, 60)
    arc_color = [PALETTE[0], PALETTE[1], PALETTE[3 % len(PALETTE)], PALETTE[2],
                 PALETTE[4 % len(PALETTE)], PALETTE[5 % len(PALETTE)]][idx % 6]
    ax.plot(t_arc, np.full_like(t_arc, r_arc_radius), color=arc_color,
            lw=3.8, solid_capstyle='round', alpha=0.82, zorder=8)

    # 5. 外圈扇区名称标签
    ax.text(theta_c, r_panel_label, sec['name'],
            fontsize=9.5, fontweight='bold', color='#2D3748',
            ha='center', va='center', linespacing=1.18, zorder=12)

    # 6. 4 组柱形与误差线
    # 将 4 根柱子略微偏向扇区中心排布，左侧留出刻度区
    offsets = np.linspace(-1.5, 1.5, 4) * bar_step + 0.012
    for g_idx in range(4):
        t_bar = theta_c + offsets[g_idx]
        val = sec['means'][g_idx]
        err = sec['errs'][g_idx]

        frac_val = min(val / sec['r_max'], 0.96)
        frac_err_top = min((val + err) / sec['r_max'], 0.99)
        frac_err_bot = max((val - err) / sec['r_max'], 0.02)

        r_bot = r_inner + 0.015
        r_top = r_inner + frac_val * (r_outer_base - r_inner) - 0.015
        r_e_top = r_inner + frac_err_top * (r_outer_base - r_inner)
        r_e_bot = r_inner + frac_err_bot * (r_outer_base - r_inner)

        # 柱体绘制（使用 bar 的极坐标模式，注意 width 为弧度）
        ax.bar(t_bar, r_top - r_bot, width=bar_width, bottom=r_bot,
               color=group_colors[g_idx], edgecolor='#3B4754',
               linewidth=0.72, alpha=0.92, zorder=6)

        # 误差线（带顶帽与底帽）
        cap_half = bar_width * 0.32
        ax.plot([t_bar, t_bar], [r_e_top, r_e_bot],
                color='#2D3748', lw=0.95, zorder=7)
        ax.plot([t_bar - cap_half, t_bar + cap_half], [r_e_top, r_e_top],
                color='#2D3748', lw=0.95, zorder=7)
        ax.plot([t_bar - cap_half, t_bar + cap_half], [r_e_bot, r_e_bot],
                color='#2D3748', lw=0.95, zorder=7)

        # 显著性字母（位于误差线顶帽上方安全距离，绝不压线）
        ax.text(t_bar, r_e_top + 0.055, sec['sig'][g_idx],
                fontsize=7.8, fontweight='medium', color='#1A202C',
                ha='center', va='bottom', zorder=9)

# =============================================================================
# 外侧总范围设定与图例布局（置于画布右下空白安全区，绝不压图）
# =============================================================================
ax.set_ylim(0, 3.55)

legend_handles = [
    Patch(facecolor=group_colors[i], edgecolor='#3B4754', linewidth=0.8,
          label=group_names[i])
    for i in range(4)
]

leg = fig.legend(
    handles=legend_handles,
    loc='lower right',
    bbox_to_anchor=(0.93, 0.08),
    frameon=True,
    facecolor='#FFFFFF',
    edgecolor='#CBD5E0',
    framealpha=0.95,
    fontsize=10.5,
    title='港口作业工况分组',
    title_fontsize=11,
    borderpad=0.8,
    labelspacing=0.65
)
leg.get_title().set_fontweight('bold')
leg.get_title().set_color('#2D3748')

plt.subplots_adjust(left=0.04, right=0.96, top=0.96, bottom=0.04)
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()