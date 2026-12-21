import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import matplotlib.colors as mcolors

# 调用平台原生动态配色接口，缺失时提供出版级回退方案
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = [
        '#2B7BBA',  # 0 港航蓝
        '#D49B2A',  # 1 琥珀黄
        '#C64B4B',  # 2 珊瑚红
        '#3A9E63',  # 3 翡翠绿
        '#7567B8',  # 4 靛紫
        '#CF6E2E',  # 5 橙棕
        '#4C8BB5',  # 6 钢蓝
        '#7399B5',  # 7 灰蓝
    ]
    CMAP = 'viridis'

# 全局字体与渲染参数配置（纯白背景）
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

np.random.seed(42)


def blend_color(c, target='#000000', ratio=0.25):
    """将颜色与目标色混合，生成边框或浅色填充"""
    c1 = np.array(mcolors.to_rgb(c))
    c2 = np.array(mcolors.to_rgb(target))
    return mcolors.to_hex(np.clip(c1 * (1.0 - ratio) + c2 * ratio, 0.0, 1.0))


def polar_to_cart(r, theta_rad, t_offset=0.0, cx=0.0, cy=0.0):
    """极坐标 + 切向偏移转笛卡尔坐标"""
    er_x, er_y = np.cos(theta_rad), np.sin(theta_rad)
    et_x, et_y = -np.sin(theta_rad), np.cos(theta_rad)
    x = cx + r * er_x + t_offset * et_x
    y = cy + r * er_y + t_offset * et_y
    return np.array([x, y])


def r_mapper(val):
    """将港口装卸效率指数 (10~90) 映射到扇形径向半径"""
    # 内弧半径 20，外弧半径 100；数值 10~90 严格线性映射到 27~92
    return 27.0 + (val - 10.0) * 0.80


# ==================== 1. 合成原创港口集装箱数据 ====================
categories = ['A类', 'B类', 'C类', 'D类', 'E类', 'F类', 'G类', 'H类']

# 8个泊位群的中位数指标
target_vals = [42.6, 56.4, 59.6, 48.8, 69.1, 60.8, 67.7, 52.2]
iqr_widths = [9.2, 8.6, 8.2, 8.8, 9.5, 8.8, 9.0, 8.5]
skews = [-0.05, 0.04, -0.04, 0.05, -0.03, 0.04, -0.02, 0.03]

n_samples = 34
datasets = []
for idx in range(8):
    center = target_vals[idx]
    scale = iqr_widths[idx] * 0.62
    raw = np.random.normal(loc=center, scale=scale, size=n_samples)
    raw = raw + skews[idx] * 1.5
    raw = np.clip(raw, center - 1.8 * iqr_widths[idx], center + 1.8 * iqr_widths[idx])
    # 严格校准中位数至目标值，保证标注与箱线图一致
    raw = raw + (center - np.median(raw))
    # 构造稳定的双侧须线边界，避免极端离群点失真
    raw = np.clip(raw, center - 0.92 * iqr_widths[idx], center + 0.92 * iqr_widths[idx])
    datasets.append(np.sort(raw))

# ==================== 2. 扇形几何参数与画布 ====================
cx, cy = 0.0, 0.0
R_in = 20.0
R_out = 100.0
theta_min_deg = 16.0
theta_max_deg = 164.0
theta_min = np.deg2rad(theta_min_deg)
theta_max = np.deg2rad(theta_max_deg)

# 8类沿扇形弧度均匀排布（由左至右 A类 -> H类）
cat_thetas_deg = np.linspace(150.0, 30.0, 8)
cat_thetas = np.deg2rad(cat_thetas_deg)

# 文字倾斜角（与扇形切线方向一致，确保阅读流畅无颠倒）
label_rots = [26, 52, 72, 90, 90, 72, 52, 26]
value_rots = [26, 52, 72, 90, 90, 72, 52, 26]

# 主系列色彩严格取自 PALETTE[0..5] 并衍生2组
base_colors = [
    PALETTE[0],                                  # A类
    PALETTE[1],                                  # B类
    PALETTE[2],                                  # C类
    PALETTE[3],                                  # D类
    PALETTE[4],                                  # E类
    PALETTE[5],                                  # F类
    blend_color(PALETTE[0], '#1B4F8A', 0.30),    # G类
    blend_color(PALETTE[0], '#FFFFFF', 0.25),    # H类
]
if len(PALETTE) >= 8:
    base_colors = list(PALETTE[:6]) + [
        blend_color(PALETTE[0], '#1B4F8A', 0.30),
        blend_color(PALETTE[0], '#FFFFFF', 0.25),
    ]

fig, ax = plt.subplots(figsize=(10.5, 5.4), dpi=200)
ax.set_xlim(-112, 108)
ax.set_ylim(-6, 108)
ax.set_aspect('equal')
ax.axis('off')

# ==================== 3. 绘制扇形外框与内弧 ====================
arc_thetas = np.linspace(theta_min, theta_max, 260)
outer_arc_x = cx + R_out * np.cos(arc_thetas)
outer_arc_y = cy + R_out * np.sin(arc_thetas)
inner_arc_x = cx + R_in * np.cos(arc_thetas)
inner_arc_y = cy + R_in * np.sin(arc_thetas)

# 外弧与内弧
ax.plot(outer_arc_x, outer_arc_y, color='#8A8A8A', lw=1.15, zorder=1)
ax.plot(inner_arc_x, inner_arc_y, color='#8A8A8A', lw=1.15, zorder=1)

# 左右径向封边
left_in = polar_to_cart(R_in, theta_max, 0, cx, cy)
left_out = polar_to_cart(R_out, theta_max, 0, cx, cy)
right_in = polar_to_cart(R_in, theta_min, 0, cx, cy)
right_out = polar_to_cart(R_out, theta_min, 0, cx, cy)

ax.plot([left_in[0], left_out[0]], [left_in[1], left_out[1]], color='#8A8A8A', lw=1.15, zorder=1)
ax.plot([right_in[0], right_out[0]], [right_in[1], right_out[1]], color='#8A8A8A', lw=1.15, zorder=1)

# ==================== 4. 左侧径向刻度标尺 (10, 30, 50, 70, 90) ====================
tick_vals = [90, 70, 50, 30, 10]
et_max = np.array([-np.sin(theta_max), np.cos(theta_max)])
for tv in tick_vals:
    r_t = r_mapper(tv)
    pt_edge = polar_to_cart(r_t, theta_max, 0, cx, cy)
    tick_len = 2.4
    pt_tick_out = pt_edge - et_max * tick_len
    ax.plot([pt_edge[0], pt_tick_out[0]], [pt_edge[1], pt_tick_out[1]],
            color='#7A7A7A', lw=1.0, zorder=2)
    # 刻度数字沿外法向安全排布于左侧外缘
    label_pos = polar_to_cart(r_t - 1.5, theta_max, 7.2, cx, cy)
    ax.text(label_pos[0] - 1.2, label_pos[1] - 1.2, str(tv),
            fontsize=9.5, color='#555555', ha='center', va='center',
            fontfamily='DejaVu Sans', zorder=5)

# ==================== 5. 逐类别绘制扇形箱线图 ====================
box_half_w = 5.6     # 箱体切向半宽（弧度单位）
cap_half_w = 2.8     # 须线端帽半宽
r_label_arc = 95.5   # 类别标签所在外围圆弧半径
r_val_arc = 108.5    # 数值标签位于箱体上方（外圈侧）半径

for i in range(8):
    theta_rad = cat_thetas[i]
    data = datasets[i]
    color_main = base_colors[i]
    color_border = blend_color(color_main, '#1A1A1A', 0.35)
    color_fill = blend_color(color_main, '#FFFFFF', 0.62)
    color_med = blend_color(color_main, '#111111', 0.45)

    # 计算五数概括
    q1, med, q3 = np.percentile(data, [25, 50, 75])
    iqr = q3 - q1
    low_fence = q1 - 1.5 * iqr
    high_fence = q3 + 1.5 * iqr
    inliers = data[(data >= low_fence) & (data <= high_fence)]
    if len(inliers) < 5:
        inliers = data[2:-2]
    whis_lo = min(inliers)
    whis_hi = max(inliers)

    r_q1 = r_mapper(q1)
    r_med = r_mapper(med)
    r_q3 = r_mapper(q3)
    r_wlo = r_mapper(whis_lo)
    r_whi = r_mapper(whis_hi)

    # 1) 径向须线（由内向外沿半径方向延伸）
    p_hi_box = polar_to_cart(r_q3, theta_rad, 0, cx, cy)
    p_hi_cap = polar_to_cart(r_whi, theta_rad, 0, cx, cy)
    p_lo_box = polar_to_cart(r_q1, theta_rad, 0, cx, cy)
    p_lo_cap = polar_to_cart(r_wlo, theta_rad, 0, cx, cy)

    ax.plot([p_hi_box[0], p_hi_cap[0]], [p_hi_box[1], p_hi_cap[1]],
            color=color_border, lw=1.45, zorder=3)
    ax.plot([p_lo_box[0], p_lo_cap[0]], [p_lo_box[1], p_lo_cap[1]],
            color=color_border, lw=1.45, zorder=3)

    # 端帽（沿同心弧切向方向）
    cap_hi_l = polar_to_cart(r_whi, theta_rad, -cap_half_w, cx, cy)
    cap_hi_r = polar_to_cart(r_whi, theta_rad, cap_half_w, cx, cy)
    cap_lo_l = polar_to_cart(r_wlo, theta_rad, -cap_half_w, cx, cy)
    cap_lo_r = polar_to_cart(r_wlo, theta_rad, cap_half_w, cx, cy)
    ax.plot([cap_hi_l[0], cap_hi_r[0]], [cap_hi_l[1], cap_hi_r[1]],
            color=color_border, lw=1.45, zorder=3)
    ax.plot([cap_lo_l[0], cap_lo_r[0]], [cap_lo_l[1], cap_lo_r[1]],
            color=color_border, lw=1.45, zorder=3)

    # 2) 同心弧排布箱体多边形
    n_arc_seg = 14
    t_lo = np.linspace(-box_half_w, box_half_w, n_arc_seg)
    t_hi = np.linspace(box_half_w, -box_half_w, n_arc_seg)
    pts = [polar_to_cart(r_q1, theta_rad, t, cx, cy) for t in t_lo]
    pts += [polar_to_cart(r_q3, theta_rad, t, cx, cy) for t in t_hi]
    box_poly = Polygon(pts, closed=True, facecolor=color_fill,
                       edgecolor=color_border, lw=1.45, zorder=4)
    ax.add_patch(box_poly)

    # 3) 中位数弧线
    n_med_seg = 12
    t_med = np.linspace(-box_half_w, box_half_w, n_med_seg)
    med_pts = np.array([polar_to_cart(r_med, theta_rad, t, cx, cy) for t in t_med])
    ax.plot(med_pts[:, 0], med_pts[:, 1], color=color_med, lw=2.2, zorder=5)

    # 4) 抖动散点（沿弧向与径向微量抖动的空心点）
    jitter_t = np.random.uniform(-box_half_w * 1.15, box_half_w * 1.15, size=len(data))
    jitter_r = np.random.uniform(-1.1, 1.1, size=len(data))
    for val, jt, jr in zip(data, jitter_t, jitter_r):
        r_val = np.clip(r_mapper(val) + jr, R_in + 3.0, R_out + 2.0)
        p_sc = polar_to_cart(r_val, theta_rad, jt, cx, cy)
        ax.scatter([p_sc[0]], [p_sc[1]], s=11,
                   facecolor='none', edgecolor=blend_color(color_main, '#FFFFFF', 0.25),
                   lw=0.85, alpha=0.75, zorder=3)

    # 5) 类别标签（外弧内侧同心分布，带色彩区分）
    p_lbl = polar_to_cart(r_label_arc, theta_rad, 0, cx, cy)
    ax.text(p_lbl[0], p_lbl[1], categories[i],
            fontsize=11.5, fontweight='bold', color=color_border,
            ha='center', va='center', rotation=label_rots[i],
            rotation_mode='anchor', zorder=7)

    # 6) 数值标签（严格位于箱体外侧上方，沿径向同心弧排布）
    p_val = polar_to_cart(r_val_arc, theta_rad, 0, cx, cy)
    ax.text(p_val[0], p_val[1], f'{med:.1f}',
            fontsize=10.5, fontweight='bold', color='#333333',
            ha='center', va='center', rotation=value_rots[i],
            rotation_mode='anchor', zorder=7)

plt.tight_layout(pad=0.3)
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()