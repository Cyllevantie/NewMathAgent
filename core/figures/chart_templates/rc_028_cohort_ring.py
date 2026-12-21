import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from core.figures.plot_utils import get_palette, get_colormap

# ==========================================
# 全局样式与字体配置
# ==========================================
np.random.seed(42)
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

PALETTE = get_palette('auto')
CMAP = get_colormap()

C0 = PALETTE[0]
C1 = PALETTE[1]
C2 = PALETTE[2]
C3 = PALETTE[3]
C4 = PALETTE[4]
C5 = PALETTE[5]

# 高对比定制色（贴合三层暖色内环 + 蓝红灰外环棒棒糖规范）
COL_INNER_LOL = '#D95F02'   # 内圈棒棒糖（暖橙棕）
COL_OUTER_LOL = '#5E5A8A'   # 外圈棒棒糖（靛紫灰）
COL_OUTER_DOT = '#383460'   # 外圈棒棒糖端点
COL_BOX_EDGE = '#4A5060'
COL_GRID_ARC = '#D8DCE3'

# 内环三层热图色块：暖琥珀阶梯 (黄/橙/棕)
COL_AMBER_LAYERS = [
    ['#FDE68A', '#F59E0B', '#B45309'],
    ['#FEF3C7', '#FCD34D', '#D97706', '#92400E'],
    ['#FFEDD5', '#FDBA74', '#F97316', '#9A3412']
]

# 外环两层热图色块：多色分类离散
COL_MULTI_LAYERS = [
    ['#3B82F6', '#DC2626', '#F59E0B', '#10B981', '#64748B'],
    ['#93C5FD', '#FCA5A5', '#FCD34D', '#A7F3D0', '#CBD5E1']
]

# 外圈底部装裱流带配色
COL_STRIP = ['#DC2626', '#2563EB', '#CBD5E1']

# 统计概览面板配色
COL_GENDER = ['#DC2626', '#FDE047', '#F59E0B']  # 红/黄/浅灰蓝三联或二联
COL_ETHNIC = ['#948E86', '#F5C242']              # 灰/黄二联
COL_SMOKE = ['#8A9099', '#C92A2A', '#2B6CB0']   # 灰/红/蓝三联
COL_NUM_BAR = ['#F59E0B', '#D97706', '#B45309', '#FCD34D']

# ==========================================
# 合成数据生成：城市微电网储能优化与碳排对比 (N=89, S01-S89)
# ==========================================
N = 89
rng = np.random.default_rng(42)
sample_ids = [f"S{i+1:02d}" for i in range(N)]
perm = rng.permutation(N)
sample_ids = [sample_ids[i] for i in perm]

# 3/4 开口环形队列角度范围：从顶部偏左(-1°)顺时针绕至左上角(268°)，留出左上角约 93° 开口
theta_start = np.deg2rad(-2.0)
theta_end = np.deg2rad(268.0)
theta = np.linspace(theta_start, theta_end, N)
dtheta = (theta_end - theta_start) / N

# 外圈棒棒糖（综合碳减排率 15~80）与内圈棒棒糖（储能套利指数 15~72）
x_phase = np.linspace(0, 2 * np.pi, N)
v_outer = 46 + 20 * np.sin(x_phase * 1.3 + 0.4) + 7 * np.cos(x_phase * 2.7) + rng.normal(0, 4.0, N)
v_outer = np.clip(v_outer, 16, 79)

v_inner = 42 + 17 * np.cos(x_phase * 1.1 - 0.5) + 7 * np.sin(x_phase * 2.5) + rng.normal(0, 3.8, N)
v_inner = np.clip(v_inner, 16, 72)

# 5 层热图分类数据（内3层暖琥珀 + 外2层多色）
layer0_cat = rng.choice([0, 1, 2], size=N, p=[0.45, 0.35, 0.20])
layer1_cat = rng.choice([0, 1, 2, 3], size=N, p=[0.25, 0.35, 0.25, 0.15])
layer2_cat = rng.choice([0, 1, 2, 3], size=N, p=[0.20, 0.30, 0.30, 0.20])
layer3_cat = rng.choice([0, 1, 2, 3, 4], size=N, p=[0.30, 0.20, 0.20, 0.20, 0.10])
layer4_cat = rng.choice([0, 1, 2, 3, 4], size=N, p=[0.25, 0.25, 0.20, 0.20, 0.10])

heat_layers_data = [
    (layer0_cat, COL_AMBER_LAYERS[0]),
    (layer1_cat, COL_AMBER_LAYERS[1]),
    (layer2_cat, COL_AMBER_LAYERS[2]),
    (layer3_cat, COL_MULTI_LAYERS[0]),
    (layer4_cat, COL_MULTI_LAYERS[1]),
]

# 左上角统计面板数据
age_data = np.clip(rng.normal(56, 9.0, N), 25, 82)
bmi_data = np.clip(rng.normal(25.2, 3.1, N), 16.5, 34.0)
jitter_age = rng.uniform(-0.24, 0.24, N)
jitter_bmi = rng.uniform(-0.24, 0.24, N)

# 分类百分比堆叠数据
# 1. 性别 (三段比例: 27.0%, 17.0%, 56.0%)
gender_segs = [(27.0, '#94A3B8', '27'), (17.0, '#F59E0B', ''), (56.0, '#FDE047', '56')]
# 2. 民族 (两段比例: 42.0%, 58.0%)
ethnic_segs = [(42.0, '#FDE047', '42'), (58.0, '#D97706', '58')]
# 3. 吸烟层 (三段比例: 27.0%, 41.0%, 33.0%)
smoke_segs = [(27.0, '#94A3B8', '27'), (41.0, '#DC2626', '41'), (33.0, '#60A5FA', '33')]

# ==========================================
# 画布与主极坐标布局
# ==========================================
fig = plt.figure(figsize=(16.5, 14.5), dpi=150, facecolor='#FFFFFF')

# 主极坐标环形图轴：偏右下放置，确保左上角留出充足紧凑面板空间且无碰撞
ax_polar = fig.add_axes([0.25, 0.02, 0.72, 0.90], projection='polar')
ax_polar.set_theta_zero_location('N')
ax_polar.set_theta_direction(-1)
ax_polar.set_ylim(0, 1.45)
ax_polar.set_axis_off()

# 半径结构参数
R_HEAT_BASE = [0.25, 0.296, 0.342, 0.388, 0.434]
HEAT_HEIGHT = 0.040
R_STRIP_BASE = 0.480
STRIP_HEIGHT = 0.022
R_INNER_BASE = 0.525
R_INNER_LEN = 0.235
R_OUTER_BASE = 0.855
R_OUTER_LEN = 0.235

r_inner_tip = R_INNER_BASE + (v_inner / 100.0) * R_INNER_LEN
r_outer_tip = R_OUTER_BASE + (v_outer / 100.0) * R_OUTER_LEN

# ==========================================
# 1. 绘制内圈 5 层分类热图环
# ==========================================
for idx, (cat_arr, col_list) in enumerate(heat_layers_data):
    colors_mapped = [col_list[int(c) % len(col_list)] for c in cat_arr]
    ax_polar.bar(
        theta,
        HEAT_HEIGHT,
        width=dtheta * 0.92,
        bottom=R_HEAT_BASE[idx],
        color=colors_mapped,
        edgecolor='white',
        linewidth=0.22,
        align='center',
        zorder=2
    )

# 热图外缘细分段流带
for i in range(N):
    if i % 9 in (0, 1, 2):
        col_s = COL_STRIP[0]
    elif i % 9 in (3, 4, 5, 6):
        col_s = COL_STRIP[1]
    else:
        col_s = COL_STRIP[2]
    ax_polar.bar(
        theta[i],
        STRIP_HEIGHT,
        width=dtheta * 0.88,
        bottom=R_STRIP_BASE,
        color=col_s,
        edgecolor='white',
        linewidth=0.15,
        align='center',
        zorder=2
    )

# ==========================================
# 2. 同心辅助参考圆弧与径向标尺
# ==========================================
ring_specs = [
    (0.242, 0.9, '#CBD5E1'),
    (0.475, 0.7, '#E2E8F0'),
    (R_INNER_BASE, 1.1, '#CBD5E1'),
    (R_INNER_BASE + 0.065, 0.7, '#E2E8F0'),
    (R_INNER_BASE + 0.135, 0.7, '#E2E8F0'),
    (R_OUTER_BASE, 1.1, '#CBD5E1'),
    (R_OUTER_BASE + 0.065, 0.7, '#E2E8F0'),
    (R_OUTER_BASE + 0.135, 0.7, '#E2E8F0'),
    (1.205, 0.9, '#CBD5E1')
]
for r_arc, lw_arc, col_arc in ring_specs:
    ax_polar.plot(
        [theta_start, theta_end],
        [r_arc, r_arc],
        color=col_arc,
        lw=lw_arc,
        zorder=1
    )

# 径向标尺（置于开口上缘外侧，清晰标示 15 / 25 / 35 / 50 / 80）
ruler_theta = np.deg2rad(271.5)
ruler_positions = [
    (R_OUTER_BASE, '15'),
    (R_OUTER_BASE + 0.095, '25'),
    (R_OUTER_BASE + 0.165, '35'),
    (R_OUTER_BASE + 0.235, '50'),
    (R_OUTER_BASE + 0.305, '80')
]
ax_polar.plot(
    [ruler_theta, ruler_theta],
    [R_OUTER_BASE - 0.01, R_OUTER_BASE + 0.32],
    color='#64748B',
    lw=0.85,
    zorder=4
)
for r_val, r_txt in ruler_positions:
    ax_polar.plot(
        [ruler_theta - np.deg2rad(1.0), ruler_theta + np.deg2rad(1.0)],
        [r_val, r_val],
        color='#475569',
        lw=0.9,
        zorder=5
    )
    ax_polar.text(
        ruler_theta + np.deg2rad(1.6),
        r_val,
        r_txt,
        fontsize=8.2,
        fontweight='bold',
        color='#1F2937',
        ha='left',
        va='center',
        zorder=6
    )

# ==========================================
# 3. 绘制外圈双层棒棒糖柱
# ==========================================
# 内圈棒棒糖（暖橙红 + 节点）
for i in range(N):
    ax_polar.plot(
        [theta[i], theta[i]],
        [R_INNER_BASE, r_inner_tip[i]],
        color=COL_INNER_LOL,
        lw=1.15,
        solid_capstyle='round',
        zorder=3
    )
    ax_polar.scatter(
        [theta[i]],
        [r_inner_tip[i]],
        s=14,
        color='#991B1B' if i % 4 == 0 else COL_INNER_LOL,
        edgecolors='white',
        linewidths=0.35,
        zorder=4
    )

# 外圈棒棒糖（深靛紫 + 节点）
for i in range(N):
    ax_polar.plot(
        [theta[i], theta[i]],
        [R_OUTER_BASE, r_outer_tip[i]],
        color=COL_OUTER_LOL,
        lw=1.15,
        solid_capstyle='round',
        zorder=3
    )
    ax_polar.scatter(
        [theta[i]],
        [r_outer_tip[i]],
        s=15,
        color=COL_OUTER_DOT,
        edgecolors='white',
        linewidths=0.35,
        zorder=4
    )

# ==========================================
# 4. 放射状样本编号（S01-S89，留足径向间距与旋转防倒置）
# ==========================================
R_LABEL = 1.265
for i in range(N):
    deg = np.rad2deg(theta[i])
    rot = 90.0 - deg
    if deg > 180.0:
        rot += 180.0
        ha_align = 'right'
    else:
        ha_align = 'left'
    ax_polar.text(
        theta[i],
        R_LABEL,
        sample_ids[i],
        fontsize=8.0,
        fontweight='medium',
        color='#1E293B',
        rotation=rot,
        rotation_mode='anchor',
        ha=ha_align,
        va='center',
        zorder=6
    )

# ==========================================
# 5. 左上角缺口区：紧凑统计概览面板（完全还原左侧参考图排布）
# ==========================================
# 整体放在左上缺口安全区 [0.045, 0.62, 0.40, 0.32]
P_LEFT = 0.048
P_BOT = 0.615
P_W = 0.405
P_H = 0.315

# 左侧垂直总标签“样本编号”
fig.text(
    P_LEFT - 0.008,
    P_BOT + P_H * 0.48,
    "样本编号",
    fontsize=10.0,
    fontweight='bold',
    color='#1F2330',
    rotation=90,
    ha='center',
    va='center'
)

# ---------- 列 1：年龄 (箱线 + 紫色散点) ----------
w_box = P_W * 0.145
ax_age = fig.add_axes([P_LEFT + 0.015, P_BOT, w_box, P_H])
ax_age.set_title("年龄", fontsize=10.0, fontweight='bold', color='#1F2330', pad=10)
ax_age.boxplot(
    age_data,
    positions=[0],
    widths=0.52,
    patch_artist=True,
    showfliers=False,
    boxprops=dict(facecolor='#FFFFFF', edgecolor=COL_BOX_EDGE, lw=1.1),
    medianprops=dict(color='#1F2330', lw=1.4),
    whiskerprops=dict(color=COL_BOX_EDGE, lw=1.0),
    capprops=dict(color=COL_BOX_EDGE, lw=1.0)
)
ax_age.scatter(
    jitter_age,
    age_data,
    s=14,
    color=C0,
    alpha=0.85,
    edgecolors='white',
    linewidths=0.25,
    zorder=4
)
ax_age.set_xlim(-0.55, 0.55)
ax_age.set_ylim(15, 88)
ax_age.set_xticks([])
ax_age.set_yticks([20, 40, 60, 80])
ax_age.spines['top'].set_visible(False)
ax_age.spines['right'].set_visible(False)
ax_age.spines['bottom'].set_visible(False)
ax_age.spines['left'].set_color('#CBD5E1')
ax_age.tick_params(axis='y', labelsize=7.8, colors='#4B5563', length=2.5, pad=2)
ax_age.set_facecolor('#FFFFFF')

# ---------- 列 2：BMI (箱线 + 橙红散点) ----------
ax_bmi = fig.add_axes([P_LEFT + 0.015 + w_box + 0.014, P_BOT, w_box, P_H])
ax_bmi.set_title("BMI", fontsize=10.0, fontweight='bold', color='#1F2330', pad=10)
ax_bmi.boxplot(
    bmi_data,
    positions=[0],
    widths=0.52,
    patch_artist=True,
    showfliers=False,
    boxprops=dict(facecolor='#FFFFFF', edgecolor=COL_BOX_EDGE, lw=1.1),
    medianprops=dict(color='#1F2330', lw=1.4),
    whiskerprops=dict(color=COL_BOX_EDGE, lw=1.0),
    capprops=dict(color=COL_BOX_EDGE, lw=1.0)
)
ax_bmi.scatter(
    jitter_bmi,
    bmi_data,
    s=14,
    color=C1,
    alpha=0.85,
    edgecolors='white',
    linewidths=0.25,
    zorder=4
)
ax_bmi.set_xlim(-0.55, 0.55)
ax_bmi.set_ylim(14, 37)
ax_bmi.set_xticks([])
ax_bmi.set_yticks([15, 20, 25, 30, 35])
ax_bmi.spines['top'].set_visible(False)
ax_bmi.spines['right'].set_visible(False)
ax_bmi.spines['bottom'].set_visible(False)
ax_bmi.spines['left'].set_color('#CBD5E1')
ax_bmi.tick_params(axis='y', labelsize=7.8, colors='#4B5563', length=2.5, pad=2)
ax_bmi.set_facecolor('#FFFFFF')

# ---------- 列 3：性别 百分比堆叠条 ----------
w_bar = P_W * 0.095
x_cat_starts = [
    P_LEFT + 0.015 + 2 * w_box + 0.042,
    P_LEFT + 0.015 + 2 * w_box + 0.042 + w_bar + 0.032,
    P_LEFT + 0.015 + 2 * w_box + 0.042 + 2 * (w_bar + 0.032)
]

def draw_stacked_bar(ax, segs, title_text):
    ax.set_title(title_text, fontsize=10.0, fontweight='bold', color='#1F2330', pad=10)
    y_pos = 0.0
    total = sum(s[0] for s in segs)
    for val, col, label_txt in segs:
        h = val / total * 100.0
        ax.bar(
            0.5, h, bottom=y_pos, width=0.82,
            color=col, edgecolor='white', linewidth=0.8, zorder=3
        )
        if label_txt:
            ax.text(
                0.5, y_pos + h / 2.0, label_txt,
                ha='center', va='center',
                fontsize=8.5, fontweight='bold', color='#1F2937', zorder=4
            )
        y_pos += h
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 102)
    ax.set_xticks([])
    ax.set_yticks([])
    for sp in ax.spines.values():
        sp.set_visible(False)
    ax.set_facecolor('#FFFFFF')

ax_gender = fig.add_axes([x_cat_starts[0], P_BOT, w_bar, P_H])
draw_stacked_bar(ax_gender, gender_segs, "性别")

ax_ethnic = fig.add_axes([x_cat_starts[1], P_BOT, w_bar, P_H])
draw_stacked_bar(ax_ethnic, ethnic_segs, "民族")

ax_smoke = fig.add_axes([x_cat_starts[2], P_BOT, w_bar, P_H])
draw_stacked_bar(ax_smoke, smoke_segs, "吸烟量")

# 确保画布纯白与安全输出
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")