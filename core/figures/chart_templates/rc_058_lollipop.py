import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Rectangle, FancyArrowPatch
from matplotlib.lines import Line2D
from core.figures.plot_utils import get_palette, get_colormap

# ==============================================================================
# 全局字体与原生配色初始化
# ==============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

PALETTE = get_palette('auto')
CMAP = get_colormap()

np.random.seed(42)

# ==============================================================================
# 原创科研数据：城市热岛效应时空演化与植被关联
# 12个环境分面 × 2~3个核心特征 = 28个特征节点，兼顾信息密度与放射零重叠
# ==============================================================================
categories = [
    "冠层郁闭度", "叶面积指数", "蒸腾降温率", "不透水地表",
    "建筑容积率", "通风廊道宽", "绿地斑块度", "水体冷源距",
    "地表反照率", "热岛强度级", "夜间热滞留", "局地湍流交换"
]

# 每个分面包含2个主特征 + 1个辅助边际分量，用于绘制双侧边际直方图条带
features_per_cat = [
    [("H081", 0.94, "primary"), ("H114", 0.79, "secondary")],
    [("H052", 0.87, "primary"), ("H129", 0.72, "secondary")],
    [("H067", 0.91, "primary"), ("H142", 0.66, "secondary")],
    [("H035", 0.84, "primary"), ("H108", 0.75, "secondary")],
    [("H096", 0.92, "primary"), ("H151", 0.64, "secondary")],
    [("H044", 0.78, "primary"), ("H119", 0.83, "secondary")],
    [("H073", 0.89, "primary"), ("H136", 0.70, "secondary")],
    [("H058", 0.82, "primary"), ("H125", 0.74, "secondary")],
    [("H088", 0.95, "primary"), ("H147", 0.68, "secondary")],
    [("H039", 0.86, "primary"), ("H112", 0.80, "secondary")],
    [("H064", 0.90, "primary"), ("H133", 0.69, "secondary")],
    [("H049", 0.77, "primary"), ("H102", 0.84, "secondary")]
]

# 内圈密集弦连线：源分面索引, 目标分面索引, 关联权重
chords_data = [
    (0, 3, 0.95), (0, 2, 0.85), (0, 6, 0.80), (0, 8, 0.76),
    (1, 0, 0.90), (1, 2, 0.88), (1, 7, 0.75), (1, 6, 0.72),
    (2, 10, 0.82), (2, 3, 0.78), (2, 7, 0.84), (2, 11, 0.70),
    (3, 4, 0.92), (3, 8, 0.86), (3, 10, 0.88), (3, 5, 0.74),
    (4, 10, 0.89), (4, 5, 0.72), (4, 8, 0.78), (4, 11, 0.73),
    (5, 11, 0.84), (5, 3, 0.76), (5, 2, 0.79), (5, 9, 0.71),
    (6, 7, 0.81), (6, 8, 0.74), (6, 1, 0.83), (6, 0, 0.77),
    (7, 2, 0.83), (7, 11, 0.79), (7, 3, 0.75), (7, 0, 0.72),
    (8, 9, 0.91), (8, 4, 0.77), (8, 0, 0.85), (8, 10, 0.80),
    (9, 10, 0.93), (9, 3, 0.87), (9, 0, 0.73), (9, 1, 0.79),
    (10, 11, 0.85), (10, 5, 0.80), (10, 2, 0.76), (10, 4, 0.82),
    (11, 2, 0.86), (11, 7, 0.71), (11, 5, 0.78), (11, 9, 0.81)
]

# ==============================================================================
# 画布构建 (大尺寸纯白背景 + 充足径向留白 + 底部安全区图例)
# ==============================================================================
fig = plt.figure(figsize=(14.5, 14.5), facecolor='#FFFFFF')
ax = fig.add_axes([0.08, 0.11, 0.84, 0.82], projection='polar')
ax.set_facecolor('#FFFFFF')

n_cats = len(categories)
cat_span = 2 * np.pi / n_cats
gap_angle = 0.032 * cat_span
effective_span = cat_span - gap_angle
start_offset = np.pi / 2 + 0.025

# 极坐标径向层级定义 (严格对标内圈留白弦图 + 径向边际条形 + 外圈灰底弧形带)
R_CHORD_MAX = 0.40
R_CHORD_MIN = 0.12
R_MARGINAL_BASE = 0.48    # 内圈径向直方图/条形边际分布基线半径
R_LOB_BASE = 0.66         # 棒棒糖茎部起点半径
R_LOB_MAX = 1.34          # 棒棒糖最高半径 (得分 1.0)
R_BAND_IN = 1.40          # 外圈灰底弧形标签带内径
R_BAND_OUT = 1.60         # 外圈灰底弧形标签带外径
R_TEXT_RADIAL = 1.65      # 放射状特征编号起始半径
R_MAX = 1.98              # 极坐标最大半径

ax.set_ylim(0, R_MAX)

# 主色取自 PALETTE[0..5]
COLOR_PRIMARY = PALETTE[0]     # 主热环境特征色 (蓝)
COLOR_SECONDARY = PALETTE[1]   # 辅助特征色 (橙红)
COLOR_MARGINAL_1 = PALETTE[0]  # 边际分布条 - 蓝
COLOR_MARGINAL_2 = PALETTE[1]  # 边际分布条 - 橙
COLOR_BAND = '#E3E6EC'         # 外圈弧形标签灰底
COLOR_BAND_EDGE = '#454A52'    # 外圈弧形标签边框
COLOR_CHORD = '#7B8088'        # 内圈弦线主色

# ==============================================================================
# 1. 遍历绘制12个分面：内圈边际分布条 + 棒棒糖节点 + 外圈灰带 + 放射编号
# ==============================================================================
for i, (cat_name, feat_pair) in enumerate(zip(categories, features_per_cat)):
    theta_start = start_offset + i * cat_span + gap_angle / 2
    theta_end = theta_start + effective_span
    theta_mid = 0.5 * (theta_start + theta_end)

    # --------------------------------------------------------------------------
    # 1.1 内圈径向边际直方图/条形分布 (对标左侧内圈双侧堆叠条形边际图)
    # --------------------------------------------------------------------------
    n_bins = 11
    edge_thetas = np.linspace(theta_start + 0.05 * effective_span,
                              theta_end - 0.05 * effective_span, n_bins + 1)
    bin_centers = 0.5 * (edge_thetas[:-1] + edge_thetas[1:])
    bin_width = (edge_thetas[1] - edge_thetas[0]) * 0.82

    # 生成与分面关联强度匹配的平滑边际分布
    base_profile = np.sin(np.linspace(0.18 * np.pi, 0.82 * np.pi, n_bins))
    profile_blue = base_profile * (0.68 + 0.28 * feat_pair[0][1]) * (
        0.88 + 0.12 * np.cos(np.linspace(0, 3.5 * np.pi, n_bins) + i * 0.5)
    )
    profile_orange = base_profile * (0.55 + 0.35 * feat_pair[1][1]) * (
        0.85 + 0.15 * np.sin(np.linspace(0, 4.0 * np.pi, n_bins) + i * 0.7)
    )

    # 堆叠条形边际图：蓝色条自基线向外，橙色条紧贴其外侧
    h_blue = 0.085 * np.clip(profile_blue, 0.12, 1.0)
    h_orange = 0.065 * np.clip(profile_orange, 0.10, 0.92)

    for b_idx in range(n_bins):
        th_c = bin_centers[b_idx]
        # 蓝色边际条
        ax.bar(
            th_c, h_blue[b_idx], width=bin_width,
            bottom=R_MARGINAL_BASE, color=COLOR_MARGINAL_1,
            edgecolor='#FFFFFF', linewidth=0.35, alpha=0.88, zorder=3
        )
        # 橙色边际条（堆叠于蓝色外端）
        ax.bar(
            th_c, h_orange[b_idx], width=bin_width,
            bottom=R_MARGINAL_BASE + h_blue[b_idx],
            color=COLOR_MARGINAL_2, edgecolor='#FFFFFF',
            linewidth=0.35, alpha=0.85, zorder=3
        )

    # --------------------------------------------------------------------------
    # 1.2 外圈灰色弧形分组标签带
    # --------------------------------------------------------------------------
    band_arc = np.linspace(theta_start, theta_end, 60)
    ax.fill_between(
        band_arc, R_BAND_IN, R_BAND_OUT,
        color=COLOR_BAND, edgecolor=COLOR_BAND_EDGE,
        linewidth=1.15, zorder=5
    )

    # 弧形带内分面名称：根据象限调整切向旋转，保证正立易读
    deg_mid = np.degrees(theta_mid) % 360
    if 90 < deg_mid < 270:
        band_rot = deg_mid - 180
    else:
        band_rot = deg_mid
    # 调整至切向切线方向，使文字沿弧形带平滑贴合
    band_rot = band_rot - 90
    if 90 < (np.degrees(theta_mid) % 360) < 270:
        band_rot += 180

    ax.text(
        theta_mid, 0.5 * (R_BAND_IN + R_BAND_OUT), cat_name,
        rotation=band_rot, rotation_mode='anchor',
        ha='center', va='center', fontsize=10.0, fontweight='bold',
        color='#20242A', zorder=10
    )

    # --------------------------------------------------------------------------
    # 1.3 扇区内棒棒糖节点与放射状双色特征编号
    # --------------------------------------------------------------------------
    sub_thetas = np.linspace(
        theta_start + 0.26 * effective_span,
        theta_end - 0.26 * effective_span, 2
    )

    for j, (feat_code, score, style_flag) in enumerate(feat_pair):
        th = sub_thetas[j]

        if style_flag == "primary":
            c_main = COLOR_PRIMARY
            c_edge = '#1B355C'
        else:
            c_main = COLOR_SECONDARY
            c_edge = '#6A2E14'

        r_top = R_LOB_BASE + score * (R_LOB_MAX - R_LOB_BASE)

        # 棒棒糖茎线
        ax.plot(
            [th, th], [R_LOB_BASE, r_top],
            color=c_main, linewidth=1.5, alpha=0.95, zorder=6
        )

        # 棒棒糖顶端圆点
        ax.scatter(
            [th], [r_top], s=34, color=c_main,
            edgecolor=c_edge, linewidth=0.85, zorder=7
        )

        # 径向引导细线连接至外圈文字
        ax.plot(
            [th, th], [r_top, R_TEXT_RADIAL - 0.025],
            color='#9DA3AD', linewidth=0.55, linestyle='-', zorder=2
        )

        # 放射状特征编号：自动朝向正立，绝不倒置重叠
        deg = np.degrees(th) % 360
        if 90 < deg < 270:
            rot_val = deg - 180
            ha = 'right'
        else:
            rot_val = deg
            ha = 'left'

        ax.text(
            th, R_TEXT_RADIAL + 0.055, feat_code,
            rotation=rot_val, rotation_mode='anchor',
            ha=ha, va='center', fontsize=8.6, fontweight='semibold',
            color=c_main, zorder=10
        )

        # 外圈延伸短刻度线
        ax.plot(
            [th, th], [R_TEXT_RADIAL - 0.025, R_TEXT_RADIAL + 0.015],
            color=c_main, linewidth=0.9, zorder=6
        )

# ==============================================================================
# 2. 扇区分隔放射基准虚线
# ==============================================================================
for i in range(n_cats):
    th_sep = start_offset + i * cat_span
    ax.plot(
        [th_sep, th_sep], [R_CHORD_MAX, R_BAND_IN],
        color='#D4D8DF', linewidth=0.85, linestyle='--', zorder=1
    )

# ==============================================================================
# 3. 内圈密集弦连线结构 (清晰留白 + 高密度穿插弦网络)
# ==============================================================================
th_full = np.linspace(0, 2 * np.pi, 360)
ax.plot(
    th_full, np.full_like(th_full, R_CHORD_MAX),
    color='#A8AEB8', linewidth=1.35, zorder=4
)
ax.plot(
    th_full, np.full_like(th_full, R_CHORD_MIN),
    color='#DCE0E6', linewidth=0.9, linestyle=':', zorder=2
)

# 计算每个分面内的弦挂载端点序列
cat_centers = [start_offset + i * cat_span + 0.5 * effective_span for i in range(n_cats)]

for idx_c, (src_idx, dst_idx, weight) in enumerate(chords_data):
    th1 = cat_centers[src_idx] + ((idx_c % 3) - 1) * 0.032 * effective_span
    th2 = cat_centers[dst_idx] + (((idx_c + 1) % 3) - 1) * 0.032 * effective_span

    delta = (th2 - th1 + np.pi) % (2 * np.pi) - np.pi
    t = np.linspace(0, 1, 120)
    th_curve = th1 + t * delta

    # 弦线内凹深度：延伸到内圈留白区域，形成高辨识度网状弦束
    sag_depth = (R_CHORD_MAX - R_CHORD_MIN) * (0.52 + 0.44 * weight)
    r_curve = R_CHORD_MAX - sag_depth * (np.sin(np.pi * t) ** 1.15)

    ax.plot(
        th_curve, r_curve,
        color=COLOR_CHORD, linewidth=0.55 + 0.95 * weight,
        alpha=0.38 + 0.30 * weight, zorder=3
    )

# ==============================================================================
# 4. 径向选择得分标尺 (0.0 - 1.0)
# ==============================================================================
axis_theta = np.radians(90 + 4.2)
ax.plot(
    [axis_theta, axis_theta], [R_LOB_BASE, R_LOB_MAX],
    color='#2F343B', linewidth=1.25, zorder=8
)

ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
for tk in ticks:
    r_tk = R_LOB_BASE + tk * (R_LOB_MAX - R_LOB_BASE)
    ax.plot(
        [axis_theta - 0.016, axis_theta + 0.016], [r_tk, r_tk],
        color='#2F343B', linewidth=1.2, zorder=8
    )
    ax.text(
        axis_theta + 0.042, r_tk, f"{tk:.1f}",
        ha='left', va='center', fontsize=8.2, fontweight='semibold',
        color='#22262C', zorder=9
    )

ax.text(
    axis_theta - 0.095, R_LOB_MAX + 0.14, "选择得分",
    rotation=-90, ha='center', va='top', fontsize=9.5, fontweight='bold',
    color='#1D2126', zorder=10
)

# ==============================================================================
# 5. 清理默认极坐标边框与网格
# ==============================================================================
ax.set_xticks([])
ax.set_yticks([])
ax.spines['polar'].set_visible(False)
ax.grid(False)

# ==============================================================================
# 6. 底部安全区图例 (双行/单行居中安全区，bbox_to_anchor 零重叠)
# ==============================================================================
legend_handles = [
    Line2D([0], [0], marker='o', color='w', label='主热环境特征节点',
           markerfacecolor=COLOR_PRIMARY, markeredgecolor='#1B355C',
           markersize=8.5, markeredgewidth=0.9),
    Line2D([0], [0], marker='o', color='w', label='协同植被/下垫面特征节点',
           markerfacecolor=COLOR_SECONDARY, markeredgecolor='#6A2E14',
           markersize=8.5, markeredgewidth=0.9),
    Rectangle((0, 0), 1, 1, facecolor=COLOR_MARGINAL_1, edgecolor='none',
              alpha=0.88, label='主特征径向边际分布'),
    Rectangle((0, 0), 1, 1, facecolor=COLOR_MARGINAL_2, edgecolor='none',
              alpha=0.85, label='协同特征径向边际分布'),
    Line2D([0], [0], color=COLOR_CHORD, linewidth=1.5, alpha=0.75,
           label='分面间空间耦合弦连线'),
    Rectangle((0, 0), 1, 1, facecolor=COLOR_BAND, edgecolor=COLOR_BAND_EDGE,
              linewidth=1.0, label='环境分面弧形标签带')
]

leg = fig.legend(
    handles=legend_handles,
    loc='lower center',
    bbox_to_anchor=(0.5, 0.018),
    ncol=3,
    frameon=True,
    facecolor='#FFFFFF',
    edgecolor='#DCDFE5',
    fontsize=9.2,
    handlelength=1.8,
    columnspacing=1.8,
    labelspacing=0.6
)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")