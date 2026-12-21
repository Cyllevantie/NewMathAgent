import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Circle
from matplotlib.lines import Line2D

# 顶刊配色与字体配置
from core.figures.plot_utils import get_palette, get_colormap

PALETTE = get_palette('auto')
CMAP = get_colormap()

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

np.random.seed(42)

# ==============================================================================
# 1. 原创科研数据构建：供应链韧性恢复与应急库存权衡
# ==============================================================================
# 中心饼图：四大区域供应链应急库存分布占比 (合计 100.0%)
pie_labels = ['亚洲', '北美', '欧洲', '南美']
pie_values = [44.7, 19.9, 18.9, 16.5]

# 外围环状柱形图：44 个代表性国家/地区的供应链韧性恢复指数 (顺时针递减排列)
countries = [
    '中国', '美国', '印度', '巴西', '墨西哥', '俄罗斯', '日本', '法国',
    '越南', '南非', '泰国', '伊朗', '印尼', '德国', '加拿大', '土耳其',
    '意大利', '埃及', '韩国', '澳大利亚', '巴基斯坦', '沙特', '西班牙',
    '阿根廷', '波兰', '英国', '马来西亚', '加纳', '荷兰', '智利', '乌克兰',
    '秘鲁', '新西兰', '希腊', '瑞典', '肯尼亚', '葡萄牙', '哥伦比亚',
    '瑞士', '挪威', '芬兰', '丹麦', '冰岛', '奥地利'
]

n_bars = len(countries)

# 构造平滑递减且具科研分布特征的柱高数据 (范围 0.22 ~ 4.18)
raw_heights = np.array([
    4.18, 3.55, 2.92, 2.46, 2.18, 1.96, 1.83, 1.74, 1.68, 1.62,
    1.56, 1.50, 1.45, 1.41, 1.37, 1.33, 1.29, 1.25, 1.21, 1.17,
    1.13, 1.09, 1.05, 1.01, 0.97, 0.93, 0.89, 0.85, 0.81, 0.77,
    0.73, 0.69, 0.65, 0.61, 0.57, 0.53, 0.49, 0.45, 0.41, 0.37,
    0.33, 0.29, 0.25, 0.22
])
noise = np.linspace(0.012, -0.008, n_bars)
bar_heights = np.clip(raw_heights + noise, 0.20, 4.15)

# ==============================================================================
# 2. 画布与极坐标版式规划 (大画幅正圆比例 + 充足径向通道防文字重叠)
# ==============================================================================
fig = plt.figure(figsize=(13.0, 13.0), dpi=200, facecolor='#FFFFFF')
ax = fig.add_axes([0.04, 0.04, 0.92, 0.92], projection='polar')
ax.set_facecolor('#FFFFFF')
ax.set_aspect('equal')

# 极角配置：0° 指向正北，顺时针旋转
ax.set_theta_zero_location('N')
ax.set_theta_direction(-1)

# 径向几何分层比例（彻底解除饼图与环状柱间距压缩问题）
pie_radius = 0.62          # 中心饼图半径
bar_base_r = 0.88          # 柱条起始基准半径（与饼图保留 0.26 的充裕标签环带）
bar_scale = 0.075          # 每单位刻度对应的径向长度（0~4 刻度总高 0.30，与饼图协调）
max_tick = 4.0

# ==============================================================================
# 3. 绘制中心饼图 (精确 Wedge 扇区 + 居中无重叠标签)
# ==============================================================================
pie_colors = [
    '#DDD9EE',  # 亚洲：淡雅紫灰主色
    '#CECAE5',  # 北美
    '#C2BDDD',  # 欧洲
    '#B6B0D4'   # 南美
]

# 极坐标中 Wedge 的 theta 以标准数学角度（0°在右，逆时针）计；
# 由于 ax 已设 N 为 0 且顺时针，需将顺时针累积角度转为数学弧度
cur_pie_clock_deg = 0.0

for i, (label, val) in enumerate(zip(pie_labels, pie_values)):
    span_deg = 360.0 * val / 100.0
    start_clock = cur_pie_clock_deg
    end_clock = cur_pie_clock_deg + span_deg

    # 转换为 Cartesian 数学角度：Clock 0°(北) -> Math 90°，顺时针减角
    theta1_math = 90.0 - end_clock
    theta2_math = 90.0 - start_clock

    wedge = Wedge(
        center=(0.0, 0.0),
        r=pie_radius,
        theta1=theta1_math,
        theta2=theta2_math,
        facecolor=pie_colors[i % len(pie_colors)],
        edgecolor='#FFFFFF',
        linewidth=2.0,
        zorder=3
    )
    ax.add_patch(wedge)

    # 扇区标签极坐标定位
    mid_clock_deg = (start_clock + end_clock) / 2.0
    mid_clock_rad = np.deg2rad(mid_clock_deg)
    # 亚洲占比最大，居中；其余三块按各自扇区重心微调，确保零重叠
    if label == '亚洲':
        r_text = pie_radius * 0.62
        r = mid_clock_rad + np.deg2rad(8.0)
    else:
        r_text = pie_radius * 0.63
        r = mid_clock_rad

    ax.text(
        r, r_text,
        f"{label}\n{val:.1f}%",
        ha='center', va='center',
        fontsize=13.5, fontweight='medium',
        color='#1F1F24', linespacing=1.25,
        zorder=6
    )
    cur_pie_clock_deg = end_clock

# ==============================================================================
# 4. 绘制外围环状柱形图 (44 根径向柱，均匀环绕 360°)
# ==============================================================================
bar_color_main = '#9690BE'  # 取自 PALETTE 紫灰主色系

total_slot = 2.0 * np.pi / n_bars
bar_width_rad = total_slot * 0.68  # 柱宽占槽宽 68%，分离清晰
bar_angles_rad = np.arange(n_bars) * total_slot + total_slot * 0.5

for idx, (c_name, h_val, ang_rad) in enumerate(zip(countries, bar_heights, bar_angles_rad)):
    ax.bar(
        ang_rad,
        height=h_val * bar_scale,
        width=bar_width_rad,
        bottom=bar_base_r,
        color=bar_color_main,
        edgecolor='#FFFFFF',
        linewidth=0.8,
        align='center',
        zorder=2
    )

# 内环基准细白圈分隔
ring_theta = np.linspace(0, 2 * np.pi, 360)
ax.plot(
    ring_theta,
    np.full_like(ring_theta, pie_radius + 0.015),
    color='#FFFFFF',
    lw=1.5,
    zorder=4
)

# ==============================================================================
# 5. 外围国家/地区标签与底部虚线装饰弧 (独立径向通道，零重叠)
# ==============================================================================
# 标签安放在饼图外侧与柱底内侧之间的专属环形带 (r = 0.75，距饼外缘0.13、距柱底0.13)
label_r = 0.75

for c_name, ang_rad in zip(countries, bar_angles_rad):
    ang_deg = np.rad2deg(ang_rad) % 360.0
    # 极坐标切向旋转角：沿圆周切向排布，下半圆自动翻转防倒置
    rot_deg = -ang_deg
    if 90.0 < (rot_deg % 360.0) < 270.0:
        rot_deg += 180.0
        ha = 'right'
    else:
        ha = 'left'

    ax.text(
        ang_rad,
        label_r,
        c_name,
        ha=ha, va='center',
        rotation=rot_deg,
        rotation_mode='anchor',
        fontsize=9.0,
        color='#26262C',
        zorder=7
    )

# 绘制左下半环紫灰色虚线装饰弧（还原参考图虚线分隔特征）
dash_deg = np.linspace(75.0, 360.0, 200)
dash_rad = np.deg2rad(dash_deg)
ax.plot(
    dash_rad,
    np.full_like(dash_rad, bar_base_r - 0.09),
    color='#8D88B5',
    lw=2.2,
    ls=(0, (3.5, 2.8)),
    zorder=5
)

# ==============================================================================
# 6. 径向坐标轴刻度 (0, 1, 2, 3, 4) 置于顶部偏左安全区
# ==============================================================================
# 刻度轴置于中国柱逆时针侧的空隙处（约 356.5°）
scale_theta_deg = 356.5
scale_theta = np.deg2rad(scale_theta_deg)

# 径向主轴线
ax.plot(
    [scale_theta, scale_theta],
    [bar_base_r, bar_base_r + max_tick * bar_scale],
    color='#3A3A42',
    lw=1.1,
    zorder=8
)

for tick_val in range(0, int(max_tick) + 1):
    r_tick = bar_base_r + tick_val * bar_scale
    # 刻度短横线
    ax.plot(
        [scale_theta - 0.015, scale_theta + 0.015],
        [r_tick, r_tick],
        color='#3A3A42',
        lw=1.1,
        zorder=8
    )
    # 刻度数字置于轴线左侧空白区，垂直对齐不遮挡柱条
    ax.text(
        scale_theta - 0.032,
        r_tick,
        f"{tick_val}",
        ha='right', va='center',
        fontsize=11.0, fontweight='medium',
        color='#1F1F24',
        zorder=9
    )

# ==============================================================================
# 7. 隐藏默认极坐标网格与外框，锁定极径上限留足安全边距
# ==============================================================================
max_r = bar_base_r + (max_tick + 0.55) * bar_scale
ax.set_ylim(0, max_r)
ax.grid(False)
ax.spines['polar'].set_visible(False)
ax.set_xticks([])
ax.set_yticks([])

# 导出出版级图像
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)