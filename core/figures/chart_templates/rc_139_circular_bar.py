import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Patch
from matplotlib.collections import PatchCollection

from core.figures.plot_utils import get_palette, get_colormap

# =============================================================================
# 1. 全局样式与色彩接口配置
# =============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')
CMAP = get_colormap()

np.random.seed(42)

# 主系列色彩取自 PALETTE[0..5] 及协调衍生色
base_palette = [
    PALETTE[0 % len(PALETTE)],
    PALETTE[1 % len(PALETTE)],
    PALETTE[2 % len(PALETTE)],
    PALETTE[3 % len(PALETTE)],
    PALETTE[4 % len(PALETTE)],
    PALETTE[5 % len(PALETTE)],
]

# 扇区9分类（从顶部偏右顺时针排列）+ 顶部左侧延伸第10小扇区，严格还原参考图10扇区结构
group_colors = [
    base_palette[0],  # 中心城区 / 脑（钢蓝）
    base_palette[1],  # 高密核心 / 肝（暖橙）
    base_palette[2],  # 近郊过渡 / 脾（翠绿）
    PALETTE[3 % len(PALETTE)],  # 工业片区 / 肌肉（玫紫）
    base_palette[4],  # 滨水绿廊 / 动脉（柔红）
    base_palette[5],  # 远郊农林 / 胰腺（明黄）
    '#6E8CA8',        # 交通廊道 / 心脏（灰蓝）
    '#9DB4C8',        # 湿地缓冲 / 食管（浅蓝灰）
    '#B88B78',        # 城市绿心 / 皮肤（褐棕）
    '#D98F5E',        # 边缘新城 / 结肠（橘棕）
]

# 城市热岛效应时空演化与植被关联分区名称
zones = [
    '中心城区',
    '高密核心',
    '近郊过渡',
    '工业片区',
    '滨水绿廊',
    '远郊农林',
    '交通廊道',
    '湿地缓冲',
    '城市绿心',
    '边缘新城',
]

# =============================================================================
# 2. 原始科研数据构建：城市热岛效应时空演化与植被关联
# =============================================================================
n_radial_bins = 88
n_zones = len(zones)

# 径向分布矩阵：0.0~1.0，数值越大表示向内延伸越深
raw_profiles = np.zeros((n_zones, n_radial_bins))
zone_params = [
    # (基座深度, 波峰1位置, 宽度1, 波峰2位置, 宽度2, 锯齿振幅)
    (0.78, 0.18, 0.052, 0.62, 0.068, 0.15),
    (0.88, 0.20, 0.042, 0.66, 0.072, 0.18),
    (0.60, 0.28, 0.058, 0.72, 0.064, 0.14),
    (0.90, 0.16, 0.042, 0.56, 0.078, 0.16),
    (0.74, 0.24, 0.052, 0.64, 0.068, 0.13),
    (0.56, 0.34, 0.058, 0.76, 0.054, 0.12),
    (0.82, 0.19, 0.042, 0.60, 0.072, 0.15),
    (0.66, 0.27, 0.052, 0.70, 0.064, 0.14),
    (0.92, 0.14, 0.042, 0.52, 0.082, 0.16),
    (0.72, 0.23, 0.052, 0.63, 0.068, 0.14),
]

x_grid = np.linspace(0, 1, n_radial_bins)
for z_idx, (base, p1, w1, p2, w2, noise_amp) in enumerate(zone_params):
    profile = np.full(n_radial_bins, base * 0.40)
    profile += base * 0.54 * np.exp(-0.5 * ((x_grid - p1) / w1) ** 2)
    profile += base * 0.46 * np.exp(-0.5 * ((x_grid - p2) / w2) ** 2)

    rng_local = np.random.RandomState(200 + z_idx)
    spikes = rng_local.uniform(0.0, noise_amp, size=n_radial_bins)
    mask_spike = rng_local.rand(n_radial_bins) > 0.42
    profile += spikes * mask_spike

    # 构建局部内凹裂谷，形成高识别度锯齿楔形
    profile -= 0.28 * np.exp(-0.5 * ((x_grid - 0.45) / 0.072) ** 2)
    profile = (profile - profile.min()) / (profile.max() - profile.min() + 1e-6)
    edge_env = np.sin(np.linspace(0, np.pi, n_radial_bins)) ** 0.35
    profile = 0.18 + 0.78 * np.power(profile, 0.84) * (0.82 + 0.18 * edge_env)
    raw_profiles[z_idx] = np.clip(profile, 0.16, 0.96)

# 外环多段式1~4级分级条带
zone_outer_segments = [
    [(4, 0.18), (2, 0.54), (2, 0.28)],  # 中心城区
    [(3, 0.28), (1, 0.26), (1, 0.46)],  # 高密核心
    [(3, 0.55), (2, 0.45)],             # 近郊过渡
    [(4, 0.35), (3, 0.45), (2, 0.20)],  # 工业片区
    [(3, 0.48), (1, 0.52)],             # 滨水绿廊
    [(2, 0.60), (1, 0.40)],             # 远郊农林
    [(4, 0.26), (2, 0.50), (1, 0.24)],  # 交通廊道
    [(3, 0.50), (2, 0.50)],             # 湿地缓冲
    [(4, 0.42), (1, 0.58)],             # 城市绿心
    [(4, 0.35), (3, 0.65)],             # 边缘新城
]

level_shades = {
    1: '#E6E6E6',
    2: '#B5B5B5',
    3: '#6A6A6A',
    4: '#1A1A1A',
}

# =============================================================================
# 3. 画布与单主体几何布局（100% 还原单幅内向环形柱图版式）
# =============================================================================
fig = plt.figure(figsize=(11.2, 10.6), dpi=200, facecolor='#FFFFFF')
ax = fig.add_axes([0.08, 0.05, 0.84, 0.86])
ax.set_facecolor('#FFFFFF')
ax.set_aspect('equal')
ax.axis('off')

# 几何半径定义
r_inner_core = 1.00    # 中心空白圆半径（对应刻度 1.0）
r_outer_data = 2.28    # 主数据区外径（对应刻度 0.0）
radial_span = r_outer_data - r_inner_core
r_ring_inner = 2.33    # 外环等级条带内径
r_ring_outer = 2.47    # 外环等级条带外径

lim = 2.98
ax.set_xlim(-lim, lim)
ax.set_ylim(-lim, lim)

# =============================================================================
# 4. 扇区角度分配（严格对应参考图：顶部刻度轴位于 90° 左侧，顺时针9大扇区+左上第10小扇区）
# =============================================================================
gap_deg = 2.2
# 参考图中顶部主轴左侧为窄小扇区，其余9个大扇区顺时针完整环绕
sector_fracs = [0.42, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]
total_frac = sum(sector_fracs)
avail_deg = 360.0 - n_zones * gap_deg
sector_spans_deg = [avail_deg * f / total_frac for f in sector_fracs]

# 刻度轴位于 90° 左侧边缘（即 94.5°~90° 之间无扇区，刻度轴在 90° 处）
# 扇区按顺时针从 93.8° 开始：
# 扇区0（左上小扇区/结肠）位于 93.8° -> 78.0°；随后扇区1（脑/中心城区）位于 ~75.8° 顺时针向下延伸
sector_bounds = []
cur_angle = 94.5  # 从顶部刻度轴左侧起，顺时针递减角度
for i in range(n_zones):
    th_end = cur_angle
    th_start = cur_angle - sector_spans_deg[i]
    sector_bounds.append((th_start, th_end))
    cur_angle = th_start - gap_deg

# 中心空白圆（黑色清晰描边）
center_circle = plt.Circle(
    (0, 0), r_inner_core, facecolor='#FFFFFF',
    edgecolor='#1A1A1A', linewidth=1.6, zorder=12
)
ax.add_patch(center_circle)

# 外数据区与等级环之间的基准圆线
sep_circle = plt.Circle(
    (0, 0), r_outer_data + 0.018, facecolor='none',
    edgecolor='#999999', linewidth=0.65, zorder=8
)
ax.add_patch(sep_circle)

# =============================================================================
# 5. 逐扇区绘制内向环形柱带、外环分级条带与径向分类标签
# =============================================================================
for z_idx in range(n_zones):
    theta_start_deg, theta_end_deg = sector_bounds[z_idx]
    sector_span_deg = theta_end_deg - theta_start_deg
    center_angle_deg = 0.5 * (theta_start_deg + theta_end_deg)

    # 修正扇区0与扇区1的对应标签顺序，确保视觉顺时针序列完全对齐参考图
    label_idx = (z_idx + 1) % n_zones if z_idx == 0 else z_idx
    # 使用原参考图扇区顺序映射（顶部最左小扇区为结肠/边缘新城，顺时针依次展开）
    ordered_zones = [
        '边缘新城', '中心城区', '高密核心', '近郊过渡', '工业片区',
        '滨水绿廊', '远郊农林', '交通廊道', '湿地缓冲', '城市绿心'
    ]
    ordered_colors = [
        group_colors[9], group_colors[0], group_colors[1], group_colors[2],
        group_colors[3], group_colors[4], group_colors[5], group_colors[6],
        group_colors[7], group_colors[8]
    ]
    ordered_segs = [
        zone_outer_segments[9], zone_outer_segments[0], zone_outer_segments[1],
        zone_outer_segments[2], zone_outer_segments[3], zone_outer_segments[4],
        zone_outer_segments[5], zone_outer_segments[6], zone_outer_segments[7],
        zone_outer_segments[8]
    ]
    ordered_profiles = [
        raw_profiles[9], raw_profiles[0], raw_profiles[1], raw_profiles[2],
        raw_profiles[3], raw_profiles[4], raw_profiles[5], raw_profiles[6],
        raw_profiles[7], raw_profiles[8]
    ]

    label_text = ordered_zones[z_idx]
    sector_color = ordered_colors[z_idx]
    profile = ordered_profiles[z_idx]
    segs = ordered_segs[z_idx]

    # 1) 绘制扇区外侧类别标签（沿径向倾斜/水平排布，零重叠）
    label_rad = np.deg2rad(center_angle_deg)
    r_label = r_ring_outer + 0.16
    lx = r_label * np.cos(label_rad)
    ly = r_label * np.sin(label_rad)

    cos_v = np.cos(label_rad)
    sin_v = np.sin(label_rad)
    ha = 'center' if abs(cos_v) < 0.16 else ('left' if cos_v > 0 else 'right')
    va = 'center' if abs(sin_v) < 0.16 else ('bottom' if sin_v > 0 else 'top')

    # 根据扇区位置微调标签外推半径，防止与相邻标签或刻度冲突
    if z_idx == 0:
        lx = -0.10
        ly = r_ring_outer + 0.34
        ha, va = 'right', 'bottom'
    elif z_idx == 9:
        lx = r_label * np.cos(label_rad) - 0.05
        ly = r_label * np.sin(label_rad) + 0.05
        ha, va = 'right', 'bottom'

    ax.text(
        lx, ly, label_text,
        fontsize=11.5, fontweight='medium', color='#1A1A1A',
        ha=ha, va=va, zorder=20
    )

    # 2) 绘制内向环形细密柱带
    dtheta = np.deg2rad(sector_span_deg) / n_radial_bins
    theta_start_rad = np.deg2rad(theta_start_deg)

    patches = []
    for b_idx in range(n_radial_bins):
        fill_frac = profile[b_idx]
        if fill_frac <= 0.03:
            continue
        bar_outer = r_outer_data
        bar_inner = r_outer_data - fill_frac * radial_span

        cell_scale = 0.88
        cell_gap = (1.0 - cell_scale) * dtheta / 2.0
        th1 = theta_start_rad + b_idx * dtheta + cell_gap
        th2 = theta_start_rad + (b_idx + 1) * dtheta - cell_gap

        wedge = Wedge(
            (0, 0), bar_outer, np.rad2deg(th1), np.rad2deg(th2),
            width=bar_outer - bar_inner
        )
        patches.append(wedge)

    if patches:
        pc = PatchCollection(
            patches, facecolor=sector_color,
            edgecolor='#FFFFFF', linewidth=0.12, alpha=1.0, zorder=5
        )
        ax.add_collection(pc)

    # 扇区外缘顶部细帽边
    rim_wedge = Wedge(
        (0, 0), r_outer_data, theta_start_deg, theta_end_deg,
        width=0.025, facecolor=sector_color,
        edgecolor='#FFFFFF', linewidth=0.15, zorder=6
    )
    ax.add_patch(rim_wedge)

    # 扇形边界微细分割白线（从外环内径延伸至外径）
    ax.plot(
        [r_outer_data * np.cos(np.deg2rad(theta_start_deg)), r_ring_outer * np.cos(np.deg2rad(theta_start_deg))],
        [r_outer_data * np.sin(np.deg2rad(theta_start_deg)), r_ring_outer * np.sin(np.deg2rad(theta_start_deg))],
        color='#FFFFFF', linewidth=0.8, zorder=9
    )

    # 3) 绘制外环分级分段条带
    cur_deg = theta_end_deg
    for seg_idx, (lvl, frac) in enumerate(segs):
        seg_span = sector_span_deg * frac
        seg_th_high = cur_deg
        seg_th_low = cur_deg - seg_span
        inner_pad = 0.30 if seg_idx > 0 else 0.0
        outer_pad = 0.30 if seg_idx < len(segs) - 1 else 0.0

        band = Wedge(
            (0, 0), r_ring_outer,
            seg_th_low + inner_pad, seg_th_high - outer_pad,
            width=r_ring_outer - r_ring_inner,
            facecolor=level_shades[lvl],
            edgecolor='#333333', linewidth=0.50, zorder=9
        )
        ax.add_patch(band)
        cur_deg = seg_th_low

# =============================================================================
# 6. 径向刻度轴精确复刻（顶部中心圆 1.0 至 外环 0.0，紧邻左上窄扇区右侧）
# =============================================================================
axis_deg = 88.5  # 位于顶部偏左垂直位置
axis_rad = np.deg2rad(axis_deg)
ux, uy = np.cos(axis_rad), np.sin(axis_rad)  # 单位径向方向向量

# 主刻度轴线（从中心空白圆边缘 1.0 延伸至外环内缘 0.0）
ax.plot(
    [r_inner_core * ux, r_outer_data * ux],
    [r_inner_core * uy, r_outer_data * uy],
    color='#333333', linewidth=1.0, zorder=15
)

# 上下端延伸连接短线
ax.plot(
    [r_outer_data * ux, (r_ring_outer + 0.06) * ux],
    [r_outer_data * uy, (r_ring_outer + 0.06) * uy],
    color='#333333', linewidth=0.8, zorder=15
)

# 径向刻度：0.0, 0.2, 0.4, 0.6, 0.8, 1.0
tick_vals = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
# 刻度垂直于径向轴（切向向左偏移）
tx, ty = -uy, ux

for tv in tick_vals:
    r_pos = r_outer_data - tv * radial_span
    px, py = r_pos * ux, r_pos * uy
    # 刻度短线
    tick_len = 0.055
    ax.plot(
        [px - tick_len * tx, px + tick_len * tx],
        [py - tick_len * ty, py + tick_len * ty],
        color='#222222', linewidth=0.95, zorder=16
    )
    # 刻度数值标签（排在轴线右侧偏下，与扇区数据留出清晰空白）
    lbl_x = px - 0.13 * tx + 0.02 * ux
    lbl_y = py - 0.13 * ty - 0.02 * uy
    ax.text(
        lbl_x, lbl_y, f'{tv:.1f}',
        fontsize=10.5, color='#222222', ha='center', va='center', zorder=20
    )

# =============================================================================
# 7. 外环分级图例（右上角安全区，纯白背景无遮挡）
# =============================================================================
legend_handles = [
    Patch(facecolor=level_shades[4], edgecolor='#333333', linewidth=0.6, label='4级'),
    Patch(facecolor=level_shades[3], edgecolor='#333333', linewidth=0.6, label='3级'),
    Patch(facecolor=level_shades[2], edgecolor='#333333', linewidth=0.6, label='2级'),
    Patch(facecolor=level_shades[1], edgecolor='#333333', linewidth=0.6, label='1级'),
]

leg = ax.legend(
    handles=legend_handles,
    loc='upper right',
    bbox_to_anchor=(1.02, 1.03),
    frameon=False,
    fontsize=10.5,
    handlelength=1.2,
    handleheight=1.1,
    labelspacing=0.45,
    borderpad=0.2
)

# 保存高分辨率图像
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")