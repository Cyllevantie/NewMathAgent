import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from core.figures.plot_utils import get_palette, get_colormap

# ==============================================================================
# 0. 全局配置与原生配色接口
# ==============================================================================
np.random.seed(42)

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 主系列色彩取自 PALETTE[0..5] 构建蓝-青-浅冰梯度
GROUP_COLORS = [
    PALETTE[0] if len(PALETTE) > 0 else '#739bc2',  # CK: 沉静钢蓝
    PALETTE[1] if len(PALETTE) > 1 else '#9ed0d8',  # T1: 清透青瓷
    '#e6eef5',                                       # T2: 极浅冰白
]
GROUP_EDGES = [
    '#3b5b7d',
    '#4d7a83',
    '#6b7c8e',
]

# ==============================================================================
# 1. 科研数据定义（完整 7 个宽阔花瓣扇区 × 3 组柱）
# ==============================================================================
METRICS = [
    "分叉数",    # 右上
    "交叉数",    # 右中
    "总根长",    # 右下
    "表面积",    # 正下
    "平均直径",  # 左下
    "根体积",    # 左中
    "根尖数",    # 左上
]

# 扇区外环装饰弧线配色
SECTOR_ARC_COLORS = [
    "#df8a4e",  # 分叉数 (暖琥珀橙)
    "#68b586",  # 交叉数 (翠竹绿)
    "#807fba",  # 总根长 (暮山紫)
    "#de7878",  # 表面积 (珊瑚红)
    "#e3b249",  # 平均直径 (暖金黄)
    "#759ebc",  # 根体积 (雾霭蓝)
    "#9cb6d2",  # 根尖数 (晴空蓝)
]

# 扇区中心角度（逆时针，0°在正右，90°在正上）
# 7 个扇区均匀围绕 360° 分布：间隔 360/7 ≈ 51.43°
SECTOR_CENTERS_DEG = [51.4, 0.0, -51.4, -102.8, -154.3, -205.7, -257.1]

# 刻度轴定义：(最大值, 刻度步长, 刻度文本列表)
SCALE_CONFIGS = [
    (450, 150, ["150", "300", "450"]),               # 分叉数
    (45000, 15000, ["15000", "30000", "45000"]),     # 交叉数
    (7500, 2500, ["2500", "5000", "7500"]),          # 总根长
    (0.9, 0.3, ["0.3", "0.6", "0.9"]),               # 表面积
    (750000, 250000, ["250000", "500000", "750000"]),# 平均直径
    (12000, 4000, ["4000", "8000", "12000"]),        # 根体积
    (3600, 1200, ["1200", "2400", "3600"]),          # 根尖数
]

# 每组数据：[CK, T1, T2] 对应 7 个扇区
RAW_DATA = {
    "分叉数":   [135, 255, 415],
    "交叉数":   [85, 190, 425],
    "总根长":   [3150, 4520, 6950],
    "表面积":   [0.68, 0.32, 0.86],
    "平均直径": [420000, 180000, 640000],
    "根体积":   [3100, 1400, 6200],
    "根尖数":   [850, 1850, 3380],
}

# 显著性字母标注
SIG_LETTERS = {
    "分叉数":   ["c", "b", "a"],
    "交叉数":   ["c", "b", "a"],
    "总根长":   ["c", "b", "a"],
    "表面积":   ["b", "c", "a"],
    "平均直径": ["b", "c", "a"],
    "根体积":   ["b", "c", "a"],
    "根尖数":   ["c", "b", "a"],
}

# ==============================================================================
# 2. 极坐标画布与饱满几何参数
# ==============================================================================
fig = plt.figure(figsize=(12.5, 12.5), dpi=200, facecolor='#FFFFFF')
ax = fig.add_axes([0.05, 0.05, 0.86, 0.86], projection='polar')
ax.set_facecolor('#FFFFFF')
ax.axis('off')

# 径向坐标系：内空白半径 R_INNER，最大绘图半径 R_MAX
R_INNER = 0.30
R_MAX = 1.08
SCALE_SPAN = R_MAX - R_INNER

# 单扇区张角与柱宽（7 扇区铺满全圆，每扇区 42° 宽，间隙 9.4°）
SECTOR_ANGLE_DEG = 42.0
SECTOR_ANGLE_RAD = np.deg2rad(SECTOR_ANGLE_DEG)
BAR_WIDTH_RAD = np.deg2rad(10.5)          # 单柱宽 10.5°，宽厚饱满，绝不缩成针刺
BAR_OFFSETS_DEG = [-13.0, 0.0, 13.0]      # 3 根柱相对中心偏移

# 显著性字母径向预留
SIG_PAD_RAD = 0.032


def val_to_radius(val, max_val):
    """将数值线性映射到极坐标半径"""
    clipped = min(max(val, 0.0), max_val)
    return R_INNER + (clipped / max_val) * SCALE_SPAN


def draw_sector_background_and_ticks(center_deg, metric_name, max_val, step_val, tick_labels, arc_color):
    """绘制单个扇区的淡色背景、同心刻度弧、刻度文字及外圈装饰弧与分组名"""
    half_deg = SECTOR_ANGLE_DEG / 2.0
    theta1 = center_deg - half_deg
    theta2 = center_deg + half_deg

    # 1) 扇区淡色背景垫底
    ax.bar(
        np.deg2rad(center_deg),
        R_MAX - R_INNER,
        width=SECTOR_ANGLE_RAD,
        bottom=R_INNER,
        color=arc_color,
        alpha=0.11,
        edgecolor='none',
        zorder=1
    )

    # 2) 同心刻度弧线与刻度数值
    ticks = np.arange(step_val, max_val + step_val * 0.1, step_val)
    for t_val, t_label in zip(ticks, tick_labels):
        r_tick = val_to_radius(t_val, max_val)

        # 同心虚线刻度弧
        arc_thetas = np.deg2rad(np.linspace(theta1, theta2, 60))
        ax.plot(
            arc_thetas,
            np.full_like(arc_thetas, r_tick),
            color=arc_color,
            linestyle='--',
            linewidth=0.90,
            alpha=0.78,
            zorder=2
        )

        # 刻度数值沿扇区左边界对齐，与同心弧严格重合
        label_deg = theta1 + 1.2
        rot = label_deg - 90.0
        if 90.0 < (label_deg % 360.0) < 270.0:
            rot += 180.0

        ax.text(
            np.deg2rad(label_deg),
            r_tick,
            t_label,
            fontsize=8.0,
            color='#4a4a4a',
            ha='right',
            va='center',
            rotation=rot,
            rotation_mode='anchor',
            zorder=6
        )

    # 3) 扇区两侧径向边界线
    for bound_deg in [theta1, theta2]:
        ax.plot(
            np.deg2rad([bound_deg, bound_deg]),
            [R_INNER, R_MAX],
            color=arc_color,
            linestyle='-',
            linewidth=0.75,
            alpha=0.50,
            zorder=2
        )

    # 4) 外圈粗装饰弧线
    r_outer_arc = R_MAX + 0.075
    arc_thetas = np.deg2rad(np.linspace(theta1 + 1.5, theta2 - 1.5, 60))
    ax.plot(
        arc_thetas,
        np.full_like(arc_thetas, r_outer_arc),
        color=arc_color,
        linewidth=5.5,
        solid_capstyle='round',
        zorder=5
    )

    # 外圈分组名文字
    r_title = R_MAX + 0.155
    title_deg = center_deg
    rot = title_deg - 90.0
    norm_deg = title_deg % 360.0
    if 90.0 < norm_deg < 270.0:
        rot += 180.0

    ax.text(
        np.deg2rad(title_deg),
        r_title,
        metric_name,
        fontsize=12.5,
        fontweight='bold',
        color='#222222',
        ha='center',
        va='center',
        rotation=rot,
        rotation_mode='anchor',
        zorder=7
    )


# ==============================================================================
# 3. 循环绘制完整 7 个花瓣扇区、3 根饱满柱体与显著性字母
# ==============================================================================
for idx, (metric, center_deg) in enumerate(zip(METRICS, SECTOR_CENTERS_DEG)):
    max_val, step_val, tick_labels = SCALE_CONFIGS[idx]
    arc_color = SECTOR_ARC_COLORS[idx]
    values = RAW_DATA[metric]
    letters = SIG_LETTERS[metric]

    # 绘制扇区背景、同心刻度弧与外圈名
    draw_sector_background_and_ticks(
        center_deg, metric, max_val, step_val, tick_labels, arc_color
    )

    # 绘制 3 根饱满清晰的柱子 (CK, T1, T2)
    for g_idx in range(3):
        val = values[g_idx]
        bar_deg = center_deg + BAR_OFFSETS_DEG[g_idx]
        bar_rad = np.deg2rad(bar_deg)
        r_height = val_to_radius(val, max_val)

        ax.bar(
            bar_rad,
            r_height - R_INNER,
            width=BAR_WIDTH_RAD,
            bottom=R_INNER,
            color=GROUP_COLORS[g_idx],
            edgecolor=GROUP_EDGES[g_idx],
            linewidth=1.25,
            zorder=4
        )

        # 显著性字母标注 (a/b/c)
        r_sig = min(r_height + SIG_PAD_RAD, R_MAX + 0.025)
        ax.text(
            bar_rad,
            r_sig,
            letters[g_idx],
            fontsize=9.2,
            fontweight='bold',
            color='#222222',
            ha='center',
            va='center',
            zorder=8
        )

# ==============================================================================
# 4. 中心内圈整齐收口与右上角安全区图例
# ==============================================================================
inner_circle_theta = np.linspace(0, 2 * np.pi, 240)
ax.fill(
    inner_circle_theta,
    np.full_like(inner_circle_theta, R_INNER),
    color='#FFFFFF',
    zorder=3
)

legend_handles = [
    Rectangle((0, 0), 1, 1, facecolor=GROUP_COLORS[0], edgecolor=GROUP_EDGES[0], linewidth=1.25, label='CK'),
    Rectangle((0, 0), 1, 1, facecolor=GROUP_COLORS[1], edgecolor=GROUP_EDGES[1], linewidth=1.25, label='T1'),
    Rectangle((0, 0), 1, 1, facecolor=GROUP_COLORS[2], edgecolor=GROUP_EDGES[2], linewidth=1.25, label='T2'),
]

leg = fig.legend(
    handles=legend_handles,
    labels=['CK', 'T1', 'T2'],
    loc='upper right',
    bbox_to_anchor=(0.94, 0.93),
    frameon=False,
    fontsize=11.0,
    handlelength=1.9,
    handleheight=0.95,
    labelspacing=0.40,
    borderpad=0.3
)
for text in leg.get_texts():
    text.set_color('#222222')

# 极坐标正圆锁定与范围设置
ax.set_ylim(0, R_MAX + 0.22)
ax.set_aspect('equal')

# 保存最终成图
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")