import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon
from matplotlib.lines import Line2D
from core.figures.plot_utils import get_palette, get_colormap

# =============================================================================
# 1. 全局配置与动态配色接口
# =============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 严格取自 PALETTE[0..5] 的主系列色彩
COLOR_COND1 = PALETTE[0]          # 条件一：植被覆盖情景主色
COLOR_COND2 = PALETTE[1]          # 条件二：热岛强度情景主色
COLOR_RING = '#595959'            # 30% 虚线参考圆环颜色
COLOR_DROP_PT = PALETTE[4]        # 中央点序列主节点色

# 固定随机种子以保证完全确定性
np.random.seed(42)

# =============================================================================
# 2. 原创科研数据生成：城市热岛效应时空演化与植被关联
# =============================================================================
n_axes = 20
axis_labels = [f"D{i}" for i in range(1, n_axes + 1)]

# 严格顺时针单调排列：D1 位于正上方 (90°)，随后每秒/每维度顺时针递增至 D20
angles = np.pi / 2.0 - np.linspace(0.0, 2.0 * np.pi, n_axes, endpoint=False)

# 条件一（植被覆盖情景）：多维外圈响应半径（0.55 ~ 0.88）
cond1_radius = np.array([
    0.64, 0.83, 0.66, 0.49, 0.57, 0.80, 0.72, 0.44, 0.53, 0.59,
    0.73, 0.63, 0.45, 0.57, 0.79, 0.82, 0.74, 0.52, 0.73, 0.84
])

# 条件二（热岛强度情景）：内层包络及局部交叉响应半径（0.38 ~ 0.83）
cond2_radius = np.array([
    0.56, 0.81, 0.55, 0.38, 0.43, 0.69, 0.58, 0.33, 0.43, 0.54,
    0.59, 0.49, 0.34, 0.45, 0.70, 0.78, 0.64, 0.42, 0.64, 0.73
])

# 为增强视觉细节，在连续曲线上进行高密度角度插值（仍严格锚定 20 个主维度节点）
def interp_closed_polar(base_theta, base_r, n_sub=8):
    theta_ext = np.append(base_theta, base_theta[0] - 2.0 * np.pi)
    r_ext = np.append(base_r, base_r[0])
    theta_dense = np.linspace(theta_ext[0], theta_ext[-1], len(base_theta) * n_sub + 1)
    r_dense = np.interp(theta_dense, theta_ext[::-1], r_ext[::-1])
    return theta_dense, r_dense

def polar_to_cartesian(theta, r):
    return r * np.cos(theta), r * np.sin(theta)

# 外圈主节点坐标
x1, y1 = polar_to_cartesian(angles, cond1_radius)
x2, y2 = polar_to_cartesian(angles, cond2_radius)

# 加密插值折线坐标（首尾闭合）
theta_dense, r1_dense = interp_closed_polar(angles, cond1_radius, n_sub=8)
_, r2_dense = interp_closed_polar(angles, cond2_radius, n_sub=8)
x1_dense, y1_dense = polar_to_cartesian(theta_dense, r1_dense)
x2_dense, y2_dense = polar_to_cartesian(theta_dense, r2_dense)

# =============================================================================
# 3. 中央内嵌三组嵌套点序列子面板坐标生成（半径严格位于 30% 环内）
# =============================================================================
# 在 30% 虚线圈内构造三组交错嵌套的折线点序列（类似星状/网状的 3 组序列）
# 序列 A（内层闭环）：12 个节点
theta_seq_a = np.linspace(0, 2 * np.pi, 12, endpoint=False) + 0.12
r_seq_a = np.array([0.11, 0.16, 0.10, 0.15, 0.12, 0.17, 0.11, 0.15, 0.10, 0.16, 0.12, 0.14])
xa, ya = polar_to_cartesian(theta_seq_a, r_seq_a)
xa_c, ya_c = np.append(xa, xa[0]), np.append(ya, ya[0])

# 序列 B（中层交错环）：12 个节点，角度旋转避开重叠
theta_seq_b = theta_seq_a + np.pi / 12.0
r_seq_b = np.array([0.18, 0.13, 0.19, 0.14, 0.17, 0.12, 0.19, 0.13, 0.18, 0.14, 0.16, 0.13])
xb, yb = polar_to_cartesian(theta_seq_b, r_seq_b)
xb_c, yb_c = np.append(xb, xb[0]), np.append(yb, yb[0])

# 序列 C（外围花瓣连接序列）：8 个不对称簇节点
theta_seq_c = np.linspace(0, 2 * np.pi, 8, endpoint=False) + 0.45
r_seq_c = np.array([0.21, 0.16, 0.22, 0.17, 0.20, 0.15, 0.22, 0.18])
xc, yc = polar_to_cartesian(theta_seq_c, r_seq_c)
xc_c, yc_c = np.append(xc, xc[0]), np.append(yc, yc[0])

# =============================================================================
# 4. 画布与双面板坐标系构建（左右独立子面板，保留参考与生成对照版式）
# =============================================================================
fig, axes = plt.subplots(1, 2, figsize=(17.2, 8.6), dpi=200)
fig.subplots_adjust(left=0.05, right=0.94, top=0.90, bottom=0.08, wspace=0.22)

PANEL_ACCENTS = [PALETTE[3], PALETTE[2]]  # 左右面板角标/标题强调色

def draw_radar_panel(ax, panel_idx, seq_scale=1.0, title_text="", label_tint_mode="reference"):
    ax.set_aspect('equal')
    ax.axis('off')

    # 纯白背景
    ax.set_facecolor('#FFFFFF')

    # 面板角标与顶部说明（无单面板大标题，仅简洁角标+说明）
    accent_color = PANEL_ACCENTS[panel_idx]
    ax.text(-1.32, 1.24, f"({chr(97 + panel_idx)})", fontsize=12.0, fontweight='bold',
            color='#222222', ha='left', va='top', zorder=15)
    ax.text(-1.18, 1.24, title_text, fontsize=10.5, fontweight='medium',
            color=accent_color, ha='left', va='top', zorder=15)

    # 外圈参考边界圆（半径 1.06）
    outer_radius = 1.06
    outer_circle = Circle((0, 0), outer_radius, facecolor='none',
                          edgecolor='#8C8C8C', linewidth=1.25, zorder=2)
    ax.add_patch(outer_circle)

    # 条件一填充多边形（淡蓝底色）
    poly_cond1 = Polygon(np.column_stack([x1_dense, y1_dense]), closed=True,
                         facecolor=COLOR_COND1, alpha=0.14, edgecolor='none', zorder=3)
    ax.add_patch(poly_cond1)

    # 条件二填充多边形（暖橙/浅棕底色）
    poly_cond2 = Polygon(np.column_stack([x2_dense, y2_dense]), closed=True,
                         facecolor=COLOR_COND2, alpha=0.18, edgecolor='none', zorder=4)
    ax.add_patch(poly_cond2)

    # 条件一折线与主维度数据点
    ax.plot(x1_dense, y1_dense, color=COLOR_COND1, linewidth=1.7, alpha=0.92, zorder=5)
    ax.scatter(x1, y1, s=40, facecolor=COLOR_COND1, edgecolor='#FFFFFF',
               linewidth=0.65, zorder=6)

    # 条件二折线与主维度数据点
    ax.plot(x2_dense, y2_dense, color=COLOR_COND2, linewidth=1.7, alpha=0.92, zorder=7)
    ax.scatter(x2, y2, s=40, facecolor=COLOR_COND2, edgecolor='#FFFFFF',
               linewidth=0.65, zorder=8)

    # =========================================================================
    # 5. 30% 虚线圆环与中央三组嵌套点序列子面板
    # =========================================================================
    ring_radius = 0.30
    ring_circle = Circle((0, 0), ring_radius, facecolor='none',
                         edgecolor=COLOR_RING, linestyle='--', linewidth=1.2, zorder=5)
    ax.add_patch(ring_circle)

    # 30% 标签置于圆环正上方内侧
    ax.text(0.0, ring_radius + 0.035, '30%', ha='center', va='bottom',
            fontsize=10.5, color='#333333', fontweight='medium', zorder=9)

    # 中央三组嵌套点序列（完整保留 3 组交错结构）
    # 组 1：金黄色/浅琥珀色节点 + 实线连接
    ax.plot(xa_c * seq_scale, ya_c * seq_scale, color=PALETTE[3], linewidth=1.35,
            alpha=0.88, zorder=7)
    ax.scatter(xa * seq_scale, ya * seq_scale, s=26, facecolor=COLOR_DROP_PT,
               edgecolor='#FFFFFF', linewidth=0.45, zorder=8)

    # 组 2：蓝青色节点 + 次级连接
    ax.plot(xb_c * seq_scale, yb_c * seq_scale, color=COLOR_COND1, linewidth=1.25,
            alpha=0.85, zorder=7)
    ax.scatter(xb * seq_scale, yb * seq_scale, s=24, facecolor=COLOR_COND1,
               edgecolor='#FFFFFF', linewidth=0.45, zorder=8)

    # 组 3：橙棕色节点 + 外围花瓣连接
    ax.plot(xc_c * seq_scale, yc_c * seq_scale, color=COLOR_COND2, linewidth=1.25,
            alpha=0.85, zorder=7)
    ax.scatter(xc * seq_scale, yc * seq_scale, s=24, facecolor=COLOR_COND2,
               edgecolor='#FFFFFF', linewidth=0.45, zorder=8)

    # =========================================================================
    # 6. 外圈 D1–D20 顺时针单调标签与扇区颜色编码
    # =========================================================================
    tick_len_in = 0.03
    label_radius = outer_radius + 0.068

    # 扇区四象限/多簇协同色系编码（全部取自 PALETTE[0..5] 及衍生深色）
    sector_palette = [
        PALETTE[0], PALETTE[1], PALETTE[2], PALETTE[3], PALETTE[4],
        '#2F4B7C', '#665191', '#A05195', '#D45087', '#F95D6A',
        PALETTE[1], PALETTE[2], PALETTE[0], PALETTE[4], PALETTE[3],
        '#2B5C8F', '#3B7A6B', '#8A5A44', PALETTE[2], PALETTE[0]
    ]

    for i in range(n_axes):
        theta = angles[i]
        # 外圈刻度短线
        x_in, y_in = polar_to_cartesian(theta, outer_radius - tick_len_in)
        x_out, y_out = polar_to_cartesian(theta, outer_radius)
        ax.plot([x_in, x_out], [y_in, y_out], color='#8E8E8E', linewidth=1.05, zorder=3)

        # 扇区外弧高亮色段（强化扇区颜色编码）
        arc_thetas = np.linspace(theta - 0.085, theta + 0.085, 12)
        arc_r = outer_radius + 0.018
        ax.plot(arc_r * np.cos(arc_thetas), arc_r * np.sin(arc_thetas),
                color=sector_palette[i], linewidth=2.0, alpha=0.75,
                solid_capstyle='round', zorder=4)

        # 动态对齐的维度标签
        lx, ly = polar_to_cartesian(theta, label_radius)
        cos_t = np.cos(theta)
        sin_t = np.sin(theta)

        if abs(cos_t) < 0.14:
            ha = 'center'
        elif cos_t > 0:
            ha = 'left'
        else:
            ha = 'right'

        if abs(sin_t) < 0.14:
            va = 'center'
        elif sin_t > 0:
            va = 'bottom'
        else:
            va = 'top'

        # 顶部/底部/左右端点微调偏移确保零贴边重叠
        if i == 0:      # D1 正上
            ly += 0.018
            va = 'bottom'
        elif i == 10:   # D11 正下
            ly -= 0.018
            va = 'top'
        elif i == 5:    # D6 正右
            lx += 0.015
            ha = 'left'
        elif i == 15:   # D16 正左
            lx -= 0.015
            ha = 'right'

        lbl_color = sector_palette[i] if label_tint_mode == "reference" else (
            COLOR_COND1 if i % 2 == 0 else COLOR_COND2
        )
        ax.text(lx, ly, axis_labels[i], ha=ha, va=va, fontsize=10.5,
                color=lbl_color, fontweight='medium', zorder=10)

    ax.set_xlim(-1.32, 1.32)
    ax.set_ylim(-1.28, 1.32)


# 绘制左右两幅完整雷达子面板
draw_radar_panel(
    axes[0], panel_idx=0, seq_scale=1.0,
    title_text="(a) 基准调度方案", label_tint_mode="reference"
)
draw_radar_panel(
    axes[1], panel_idx=1, seq_scale=1.0,
    title_text="(b) 协同优化方案", label_tint_mode="reference"
)

# =============================================================================
# 7. 统一盘外安全区图例（不遮挡画幅、统一字号排版）
# =============================================================================
legend_handles = [
    Line2D([0], [0], marker='o', color='none', label='条件一：植被覆盖情景',
           markerfacecolor=COLOR_COND1, markeredgecolor='none', markersize=8.5),
    Line2D([0], [0], marker='o', color='none', label='条件二：热岛强度情景',
           markerfacecolor=COLOR_COND2, markeredgecolor='none', markersize=8.5),
    Line2D([0], [0], marker='o', color='none', label='内嵌点序列：下降比例',
           markerfacecolor=COLOR_DROP_PT, markeredgecolor=PALETTE[3],
           markeredgewidth=1.0, markersize=8.2)
]

leg = axes[1].legend(
    handles=legend_handles,
    loc='center left',
    bbox_to_anchor=(1.06, 0.50),
    frameon=False,
    fontsize=10.5,
    labelspacing=1.15,
    handletextpad=0.65,
    borderaxespad=0.0
)
for text in leg.get_texts():
    text.set_color('#222222')
    text.set_fontweight('medium')

# 保存出版级图像
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")