import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Wedge, Rectangle
from core.figures.plot_utils import get_palette, get_colormap

# =====================================================================
# 全局出版级样式配置
# =====================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['savefig.facecolor'] = '#FFFFFF'

np.random.seed(42)

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 4个离散分组主色严格取自 PALETTE[0..3]
GROUP_COLORS = [PALETTE[0], PALETTE[1], PALETTE[2], PALETTE[3]]

# =====================================================================
# 原创科研数据：流域水库防洪与生态流量评估
# =====================================================================
groups = [
    ("防洪优先型 (n=60)", GROUP_COLORS[0]),
    ("生态均衡型 (n=60)", GROUP_COLORS[1]),
    ("控泄削峰型 (n=60)", GROUP_COLORS[2]),
    ("枯水保障型 (n=60)", GROUP_COLORS[3]),
]

# 圆周指标列表（顺时针排布，覆盖降水汇流、防洪响应、生态流量、综合调度全流程）
metrics = [
    # 右上象限：降水汇流特征
    "降雨频次*", "短历时暴雨*", "峰值雨强", "产流响应", "预报精度*",
    "入库洪峰", "洪量偏差", "左岸支流", "右岸支流", "库区面雨",
    # 右下象限：防洪工程响应
    "防洪库容*", "起调水位*", "预泄能力", "削峰比例*", "滞洪历时",
    "坝体渗压*", "泄洪设施*", "淤积态势", "防洪安全*", "超额风险*",
    # 左下象限：生态流量表现
    "生态基流*", "最小流量*", "脉冲流量", "水温分层", "溶解氧*",
    "浊度削减", "浮游生境", "鱼类产卵*", "河岸湿地*", "底质稳定",
    # 左上象限：综合调度韧性
    "梯级联调", "汛限控制*", "水量利用*", "供水保障*", "发电效益",
    "耗水率*", "植被覆盖", "碳汇潜力", "综合效益*", "生态韧性",
]

n_metrics = len(metrics)

# 顶部预留缺口给显著性标尺 (+1 / 0 / -1)，顺时针排布
gap_deg = 16.0
start_deg = 90.0 - gap_deg / 2.0
angles_deg = np.linspace(start_deg, start_deg - (360.0 - gap_deg), n_metrics, endpoint=True)
angles_rad = np.deg2rad(angles_deg)

# 径向基准参数：r=1.45 为零基准环，r_scale 对应 ±1 标尺
r_inner_circle = 0.92
r_zero = 1.42
r_scale = 0.42

# 合成4组标准化得分（涵盖 [-0.90, +0.92]）
raw_profiles = np.zeros((4, n_metrics))
for g_idx in range(4):
    base_wave = 0.22 * np.sin(np.linspace(0, 6 * np.pi, n_metrics) + g_idx * 1.35)
    noise = np.random.normal(0, 0.14, n_metrics)
    raw_profiles[g_idx] = base_wave + noise

# 注入流域水库调度规律特征
raw_profiles[0, 0:10] += 0.32
raw_profiles[0, 10:20] += 0.42
raw_profiles[0, 20:30] -= 0.32
raw_profiles[0, 30:40] += 0.14

raw_profiles[1, 0:10] += 0.12
raw_profiles[1, 10:20] += 0.10
raw_profiles[1, 20:30] += 0.44
raw_profiles[1, 30:40] += 0.26

raw_profiles[2, 0:10] -= 0.14
raw_profiles[2, 10:20] += 0.28
raw_profiles[2, 20:30] += 0.06
raw_profiles[2, 30:40] -= 0.10

raw_profiles[3, 0:10] -= 0.34
raw_profiles[3, 10:20] -= 0.26
raw_profiles[3, 20:30] += 0.32
raw_profiles[3, 30:40] += 0.36

profiles = np.clip(raw_profiles, -0.88, 0.90)

# =====================================================================
# 画布构建：主环状图 + 左侧独立双轴显著性标尺面板 + 右侧图例区
# =====================================================================
fig = plt.figure(figsize=(18.0, 13.2), dpi=200)
fig.patch.set_facecolor('#FFFFFF')

# 显式布局：左面板 [left, bottom, width, height]
ax_scale = fig.add_axes([0.025, 0.25, 0.075, 0.52])
# 主环状图面板
ax = fig.add_axes([0.105, 0.06, 0.72, 0.88])
ax.set_aspect('equal')
ax.axis('off')


def polar_to_xy(r, theta):
    r_arr = np.asarray(r, dtype=float)
    theta_arr = np.asarray(theta, dtype=float)
    return r_arr * np.cos(theta_arr), r_arr * np.sin(theta_arr)


# =====================================================================
# 1. 左侧独立垂直标尺面板（严格还原 -1 / 0 / +1 同心环双轴标尺）
# =====================================================================
ax_scale.set_facecolor('#FFFFFF')
ax_scale.set_xlim(0.0, 1.0)
ax_scale.set_ylim(-1.25, 1.25)
ax_scale.axis('off')

# 标尺主竖轴与中心零基准线
ax_scale.plot([0.22, 0.22], [-1.12, 1.12], color='#374151', linewidth=1.4, zorder=3)
ax_scale.plot([0.14, 0.42], [0.0, 0.0], color='#9CA3AF', linestyle='--', linewidth=1.1, zorder=2)
ax_scale.plot([0.14, 0.42], [0.82, 0.82], color='#9CA3AF', linestyle=':', linewidth=1.1, zorder=2)
ax_scale.plot([0.14, 0.42], [-0.82, -0.82], color='#9CA3AF', linestyle=':', linewidth=1.1, zorder=2)

# 水平误差/跨度示意双横轴端帽
for y_pos, lbl in [(0.82, "+1"), (0.0, "0"), (-0.82, "-1")]:
    ax_scale.plot([0.13, 0.31], [y_pos, y_pos], color='#4B5563', linewidth=1.1, zorder=4)
    ax_scale.plot([0.13, 0.13], [y_pos - 0.05, y_pos + 0.05], color='#4B5563', linewidth=1.2, zorder=4)
    ax_scale.plot([0.31, 0.31], [y_pos - 0.05, y_pos + 0.05], color='#4B5563', linewidth=1.2, zorder=4)
    ax_scale.text(
        0.42, y_pos, lbl, fontsize=11.0, fontweight='bold', color='#1F2937',
        ha='left', va='center', zorder=5,
        bbox=dict(boxstyle='round,pad=0.10', facecolor='#FFFFFF', edgecolor='none')
    )

# 标尺背景三色刻度条带（对应负向-零-正向）
ax_scale.add_patch(Rectangle((0.06, -0.82), 0.06, 0.82, facecolor='#E5E7EB', edgecolor='none', zorder=1))
ax_scale.add_patch(Rectangle((0.06, 0.0), 0.06, 0.82, facecolor='#CBD5E1', edgecolor='none', zorder=1))
ax_scale.text(0.22, 1.11, "显著性\n标尺", fontsize=10.5, fontweight='bold', color='#374151',
              ha='center', va='bottom', linespacing=1.25)
ax_scale.text(0.22, -1.12, "标准化得分", fontsize=9.8, color='#4B5563',
              ha='center', va='top', rotation=0)

# =====================================================================
# 2. 中央内圆与四大维度象限分区
# =====================================================================
theta_full = np.linspace(0, 2 * np.pi, 400)
inner_x, inner_y = polar_to_xy(r_inner_circle, theta_full)

ax.fill(inner_x, inner_y, color='#FFFFFF', zorder=4)
ax.plot(inner_x, inner_y, color='#1F2937', linewidth=1.7, zorder=6)

# 左侧粗黑弧线强调（对应目标版式层次）
arc_theta = np.deg2rad(np.linspace(115, 245, 100))
arc_x, arc_y = polar_to_xy(r_inner_circle, arc_theta)
ax.plot(arc_x, arc_y, color='#111827', linewidth=2.6, zorder=7)

# 四条象限分割虚线
for deg in [45.0, 135.0, 225.0, 315.0]:
    rad = np.deg2rad(deg)
    x0, y0 = polar_to_xy(0.08, rad)
    x1, y1 = polar_to_xy(r_inner_circle + 0.03, rad)
    ax.plot([x0, x1], [y0, y1], color='#9CA3AF', linestyle='--', linewidth=1.0, zorder=5)

# 内圆四大维度文字（居中排布，绝对不与外部折线交错）
quadrant_labels = [
    ("降水汇流\n特征", 0.45, 0.45),
    ("防洪工程\n响应", 0.45, -0.45),
    ("生态流量\n表现", -0.45, -0.45),
    ("综合调度\n韧性", -0.45, 0.45),
]
for text, qx, qy in quadrant_labels:
    ax.text(qx, qy, text, fontsize=13.0, fontweight='bold', color='#1F2937',
            ha='center', va='center', linespacing=1.35, zorder=8)

# =====================================================================
# 3. 同心参考环与顶部缺口刻度 (+1 / 0 / -1)
# =====================================================================
for r_ring, ls in [(r_zero, '--'), (r_zero + r_scale, ':'), (r_zero - r_scale, ':')]:
    rx, ry = polar_to_xy(r_ring, theta_full)
    ax.plot(rx, ry, color='#CBD5E1', linestyle=ls, linewidth=0.85, alpha=0.75, zorder=2)

# 顶部缺口处的双垂直标尺轴与 ±1 / 0 刻度
gap_rad_right = np.deg2rad(90.0 - gap_deg / 2.0 + 1.0)
gap_rad_left = np.deg2rad(90.0 + gap_deg / 2.0 - 1.0)

for r_val, lbl in [(r_zero + r_scale, "+1"), (r_zero, "0"), (r_zero - r_scale, "-1")]:
    ax.text(0.0, r_val, lbl, fontsize=11.0, fontweight='bold', color='#374151',
            ha='center', va='center', zorder=15,
            bbox=dict(boxstyle='round,pad=0.08', facecolor='#FFFFFF', edgecolor='none', alpha=0.92))

# 顶部两条平行的竖向虚线轴
for rad_side in [gap_rad_right, gap_rad_left]:
    xs, ys = polar_to_xy([r_zero - r_scale - 0.04, r_zero + r_scale + 0.04], rad_side)
    ax.plot(xs, ys, color='#6B7280', linestyle=':', linewidth=1.1, zorder=1)

# =====================================================================
# 4. 绘制4条环状分组折线及数据点
# =====================================================================
closed_angles = np.append(angles_rad, angles_rad[0])

for g_idx, (g_name, g_color) in enumerate(groups):
    prof = profiles[g_idx]
    r_vals = r_zero + r_scale * prof
    closed_r = np.append(r_vals, r_vals[0])

    px, py = polar_to_xy(closed_r, closed_angles)
    ax.plot(px, py, color=g_color, linewidth=1.75, alpha=0.92,
            marker='o', markersize=3.6, markerfacecolor=g_color,
            markeredgecolor='#FFFFFF', markeredgewidth=0.55, zorder=10 + g_idx)

# =====================================================================
# 5. 环周40个指标标签（优化半径与旋转对齐，彻底消除堆叠碰撞）
# =====================================================================
label_radius = 2.55
for idx, (m_label, rad) in enumerate(zip(metrics, angles_rad)):
    deg = np.rad2deg(rad) % 360.0
    r_dyn = label_radius
    if 10 < deg < 80 or 280 < deg < 350:
        r_dyn = label_radius + 0.08

    lx, ly = polar_to_xy(r_dyn, rad)

    if 0.0 <= deg < 90.0:
        rot = deg
        ha = 'left'
        va = 'center'
    elif 90.0 <= deg < 180.0:
        rot = deg - 180.0
        ha = 'right'
        va = 'center'
    elif 180.0 <= deg < 270.0:
        rot = deg - 180.0
        ha = 'right'
        va = 'center'
    else:
        rot = deg
        ha = 'left'
        va = 'center'

    # 引导短刻度线
    x_in, y_in = polar_to_xy(r_dyn - 0.14, rad)
    x_out, y_out = polar_to_xy(r_dyn - 0.04, rad)
    ax.plot([x_in, x_out], [y_in, y_out], color='#9CA3AF', linewidth=0.75, zorder=3)

    # 显著指标加粗强调（带 * 号）
    is_sig = m_label.endswith('*')
    ax.text(
        lx, ly, m_label, fontsize=8.4 if not is_sig else 8.9,
        fontweight='bold' if is_sig else 'normal',
        color='#1F2937' if is_sig else '#4B5563',
        ha=ha, va=va, rotation=rot, rotation_mode='anchor',
        zorder=12,
        bbox=dict(boxstyle='round,pad=0.12', facecolor='#FFFFFF',
                  edgecolor='none', alpha=0.0)
    )

# =====================================================================
# 6. 右侧图例区（独立面板，清晰排列4组）
# =====================================================================
ax_leg = fig.add_axes([0.845, 0.60, 0.145, 0.28])
ax_leg.axis('off')
ax_leg.set_xlim(0, 1)
ax_leg.set_ylim(0, 1)

ax_leg.text(0.0, 0.98, "调度类型分组", fontsize=11.5, fontweight='bold',
            color='#1F2937', ha='left', va='top')

legend_handles = []
for g_name, g_color in groups:
    legend_handles.append(Line2D([0], [0], color=g_color, linewidth=2.0,
                                 marker='o', markersize=5.2,
                                 markerfacecolor=g_color,
                                 markeredgecolor='#FFFFFF', markeredgewidth=0.6,
                                 label=g_name))

ax_leg.legend(handles=legend_handles, loc='upper left',
              bbox_to_anchor=(0.0, 0.88), frameon=False,
              fontsize=9.6, handlelength=1.8, labelspacing=0.85,
              borderaxespad=0.0)

# 显著性说明
ax_leg.text(0.0, 0.22, "* 表示 p < 0.05 的\n   显著差异指标",
            fontsize=8.6, color='#4B5563', ha='left', va='top', linespacing=1.4)

# =====================================================================
# 7. 标题与整体定稿
# =====================================================================
fig.text(0.50, 0.965, "流域水库群防洪—生态多目标调度绩效环状评估", 
         fontsize=18.0, fontweight='bold', color='#111827', ha='center', va='top')
fig.text(0.50, 0.935, "四类调度情景 × 40项水文—工程—生态—调度指标（标准化得分）",
         fontsize=11.0, color='#6B7280', ha='center', va='top')

fig.subplots_adjust(left=0.02, right=0.99, top=0.90, bottom=0.03)

plt.savefig('rc_143_radar_r1.png', dpi=200, bbox_inches='tight', facecolor='#FFFFFF')
plt.show()