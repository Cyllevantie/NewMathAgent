import numpy as np
import matplotlib
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, PathPatch
from matplotlib.path import Path
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.lines import Line2D
from matplotlib.gridspec import GridSpec

# ==============================================================================
# 0. 全局设置与配色接口
# ==============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = ['#4A6FE3', '#E69F00', '#4DBBD5', '#00A087', '#3C5488', '#F39B7F']
    CMAP = plt.cm.RdBu_r.copy()

np.random.seed(42)

# ==============================================================================
# 1. 合成科研数据：流域水库防洪与生态流量评估
# ==============================================================================
env_vars = [
    '洪峰流量', '汛限水位', '拦蓄水量', '生态基流', '涨水历时',
    '总氮', '总磷', '溶解氧', '水温', '浊度', '生境指数'
]
N = len(env_vars)

# 构造对称正定相关矩阵 (Pearson r)
R = np.eye(N)
groups = [
    (0, 3, 0.62),
    (3, 5, 0.66),
    (5, 7, 0.58),
    (7, 9, 0.54),
    (9, 11, 0.50),
]
for a, b, strength in groups:
    for i in range(a, min(b, N)):
        for j in range(a, min(b, N)):
            if i < j:
                val = np.random.uniform(strength - 0.14, strength + 0.16)
                R[i, j] = R[j, i] = val

for i in range(N):
    for j in range(i + 1, N):
        if R[i, j] == 0.0:
            if (i + j) % 3 == 0:
                R[i, j] = R[j, i] = np.random.uniform(-0.48, -0.18)
            else:
                R[i, j] = R[j, i] = np.random.uniform(0.12, 0.44)

# 特征值截断投影确保严格正定
eigvals, eigvecs = np.linalg.eigh(R)
eigvals = np.clip(eigvals, 0.18, None)
R = eigvecs @ np.diag(eigvals) @ eigvecs.T
d = np.sqrt(np.diag(R))
R = R / np.outer(d, d)
np.fill_diagonal(R, 1.0)
R = np.clip(R, -0.96, 0.96)

# 显著性 p 值矩阵
p_mat = np.ones((N, N))
df_val = 28
for i in range(N):
    for j in range(i + 1, N):
        r_abs = abs(R[i, j])
        t_stat = r_abs * np.sqrt(df_val / max(1e-6, 1.0 - r_abs ** 2))
        if t_stat > 3.35:
            p_val = 0.001
        elif t_stat > 2.65:
            p_val = 0.008
        elif t_stat > 2.05:
            p_val = 0.032
        else:
            p_val = 0.240
        p_mat[i, j] = p_mat[j, i] = p_val

# 外部生物群落节点
bio_nodes = ['细菌', '真菌', '病毒', '古菌']
M_bio = len(bio_nodes)

# Mantel 检验 r 与 p 矩阵
mantel_r = np.array([
    [0.46, 0.08, 0.34, 0.06, 0.24, 0.36, 0.29, 0.12, 0.39, 0.15, 0.43],
    [0.14, 0.27, 0.09, 0.32, 0.05, 0.19, 0.37, 0.25, 0.34, 0.11, 0.30],
    [0.37, 0.05, 0.42, 0.12, 0.27, 0.09, 0.20, 0.35, 0.23, 0.29, 0.14],
    [0.07, 0.12, 0.04, 0.40, 0.08, 0.26, 0.06, 0.22, 0.05, 0.11, 0.17],
])

mantel_p = np.array([
    [0.0008, 0.420, 0.0015, 0.380, 0.028, 0.0009, 0.0035, 0.320, 0.0007, 0.280, 0.0012],
    [0.240, 0.011, 0.350, 0.0025, 0.460, 0.190, 0.0008, 0.014, 0.0020, 0.310, 0.0045],
    [0.0006, 0.410, 0.0009, 0.270, 0.0075, 0.390, 0.160, 0.0010, 0.0105, 0.0038, 0.250],
    [0.370, 0.290, 0.450, 0.0008, 0.360, 0.0055, 0.410, 0.019, 0.440, 0.330, 0.220],
])

# ==============================================================================
# 2. 一体化画布与精确对齐网格布局
# ==============================================================================
fig = plt.figure(figsize=(15.8, 9.6), dpi=220, facecolor='#FFFFFF')

# 划分三大精准对齐联动区域：左下外部节点 + 中部三角热图 + 右侧图例安全区
gs = GridSpec(
    1, 3, figure=fig,
    width_ratios=[1.15, 5.60, 1.18],
    wspace=0.06,
    left=0.04, right=0.97, bottom=0.07, top=0.92
)

ax_net = fig.add_subplot(gs[0, 0])
ax_heat = fig.add_subplot(gs[0, 1])
ax_leg = fig.add_subplot(gs[0, 2])

for ax in (ax_net, ax_heat, ax_leg):
    ax.set_facecolor('#FFFFFF')
ax_leg.axis('off')

# 统一热图与左侧网络节点的纵向坐标体系（行 0 在顶部，行 N-1 在底部）
# 在 ax_heat 中，列 j 位于 x = j，行 i 位于 y = N - 1 - i (范围约 [-0.5, N - 0.5])
row_y_map = np.array([N - 1 - i for i in range(N)], dtype=float)

# ==============================================================================
# 3. 左侧面板：外侧弧形节点 (细菌/真菌/病毒/古菌) + 贝塞尔弧线
# ==============================================================================
ax_net.set_facecolor('#FFFFFF')
ax_net.axis('off')

# 设置与右侧密度匹配的等比例坐标系
ax_net.set_aspect('equal')
ax_net.set_xlim(-2.65, 0.35)
ax_net.set_ylim(-0.85, N - 0.15)

# 外部四个生物节点沿左侧圆弧分布，纵向中心严格对齐矩阵中心
y_top = row_y_map[0]
y_bot = row_y_map[-1]
y_mid = 0.5 * (y_top + y_bot)
arc_radius_y = 0.5 * (y_top - y_bot) * 0.78
arc_radius_x = 1.55

# 细菌在左上、真菌在中上、病毒在中下、古菌在左下（外侧弧形分布）
bio_angles = np.deg2rad([44, 15, -15, -44])
bio_x = -0.15 - arc_radius_x * np.cos(bio_angles) * 0.88
bio_y = y_mid + arc_radius_y * np.sin(bio_angles)

bio_colors = ['#2B5C8F', '#4A90E2', '#6BAED6', '#9ECAE1']

# 起点：靠近热图左边界内侧的列锚点 (j = -0.35)
anchor_x = -0.38

for b_idx in range(M_bio):
    p0 = np.array([bio_x[b_idx], bio_y[b_idx]])
    for e_idx in range(N):
        # 连接至热图上三角对应变量行（或各生态指标锚点）
        p1 = np.array([anchor_x, row_y_map[e_idx]])
        r_val = mantel_r[b_idx, e_idx]
        p_val = mantel_p[b_idx, e_idx]

        # 线宽编码 Mantel r
        if r_val < 0.1:
            lw = 1.05
        elif r_val < 0.2:
            lw = 2.0
        else:
            lw = 3.2

        # 颜色与层级编码 Mantel p
        if p_val <= 0.001:
            edge_color = '#3B6EE8'
            z_ord = 4
            alpha = 0.86
        elif p_val <= 0.05:
            edge_color = '#E69F00'
            z_ord = 3
            alpha = 0.82
        else:
            edge_color = '#9CA3AF'
            z_ord = 2
            alpha = 0.45

        # 二次贝塞尔曲线控制点：自然向右拱起，弧度随起点终点平滑过渡
        mid_pt = 0.5 * (p0 + p1)
        bulge_x = -0.22 + 0.06 * np.cos(bio_angles[b_idx])
        ctrl = np.array([mid_pt[0] + bulge_x, mid_pt[1]])

        verts = [p0, ctrl, p1]
        codes = [Path.MOVETO, Path.CURVE3, Path.CURVE3]
        path = Path(verts, codes)
        patch = PathPatch(
            path, facecolor='none', edgecolor=edge_color,
            lw=lw, alpha=alpha, capstyle='round', zorder=z_ord
        )
        ax_net.add_patch(patch)

# 矩阵左侧锚点列
ax_net.scatter(
    np.full(N, anchor_x), row_y_map,
    s=22, color='#374151', edgecolor='#FFFFFF', linewidth=0.5, zorder=5
)

# 绘制外侧生物节点与无遮挡标签
for idx in range(M_bio):
    bx, by = bio_x[idx], bio_y[idx]
    node_r = 0.095
    circle = Circle(
        (bx, by), radius=node_r, facecolor=bio_colors[idx],
        edgecolor='#FFFFFF', linewidth=1.6, zorder=7
    )
    ax_net.add_patch(circle)
    ax_net.text(
        bx - 0.22, by, bio_nodes[idx],
        ha='right', va='center', fontsize=12.5, fontweight='bold',
        color='#1F2937', zorder=8
    )

ax_net.text(
    0.02, 0.99, '(a)', transform=ax_net.transAxes,
    fontsize=13, fontweight='bold', color='#111827', ha='left', va='top'
)

# ==============================================================================
# 4. 中部面板：完整上三角 Pearson 相关性矩阵（含对角留白/边框、上三角色块与顶部/右侧标签）
# ==============================================================================
ax_heat.set_facecolor('#FFFFFF')
norm_r = Normalize(vmin=-1.0, vmax=1.0)

# 绘制浅灰底格
for i in range(N):
    for j in range(N):
        y_c = row_y_map[i]
        x_c = float(j)
        bg_rect = Rectangle(
            (x_c - 0.44, y_c - 0.44), 0.88, 0.88,
            facecolor='#F8FAFC', edgecolor='#EEF2F6', linewidth=0.7, zorder=1
        )
        ax_heat.add_patch(bg_rect)

        if j > i:
            # 上三角色块：颜色与尺寸双编码
            r_ij = R[i, j]
            size = 0.80 * (0.28 + 0.72 * abs(r_ij) ** 0.85)
            rect = Rectangle(
                (x_c - size / 2.0, y_c - size / 2.0),
                size, size,
                facecolor=CMAP(norm_r(r_ij)),
                edgecolor='none', alpha=0.94, zorder=3
            )
            ax_heat.add_patch(rect)

            # 显著性星号
            p_ij = p_mat[i, j]
            stars = ''
            if p_ij <= 0.001:
                stars = '***'
            elif p_ij <= 0.01:
                stars = '**'
            elif p_ij <= 0.05:
                stars = '*'
            if stars:
                ax_heat.text(
                    x_c, y_c, stars,
                    ha='center', va='center', fontsize=8.5,
                    fontweight='bold', color='#111827', zorder=4
                )
        elif j == i:
            # 对角线特殊标注/留出小方框结构，严格遵循规范留白
            diag_box = Rectangle(
                (x_c - 0.30, y_c - 0.30), 0.60, 0.60,
                facecolor='#FFFFFF', edgecolor='#CBD5E1', linewidth=1.0, zorder=3
            )
            ax_heat.add_patch(diag_box)

# 顶部纵向旋转标签（对应各列 0..N-1）
for j in range(N):
    ax_heat.text(
        j, N - 0.10, env_vars[j],
        ha='center', va='bottom', rotation=90,
        fontsize=10.5, fontweight='medium', color='#1F2937',
        clip_on=False
    )

# 右侧水平标签（对应各行 0..N-1）
for i in range(N):
    ax_heat.text(
        N - 0.05, row_y_map[i], env_vars[i],
        ha='left', va='center',
        fontsize=10.5, fontweight='medium', color='#1F2937',
        clip_on=False
    )

ax_heat.set_xlim(-0.65, N - 0.30)
ax_heat.set_ylim(-0.65, N + 0.25)
ax_heat.set_xticks([])
ax_heat.set_yticks([])
for spine in ax_heat.spines.values():
    spine.set_visible(False)

ax_heat.text(
    -0.08, 0.99, '(b)', transform=ax_heat.transAxes,
    fontsize=13, fontweight='bold', color='#111827', ha='left', va='top'
)

# ==============================================================================
# 5. 右侧独立图例安全区（Mantel p / Mantel r / Pearson r 色标）
# ==============================================================================
ax_leg.set_xlim(0.0, 1.0)
ax_leg.set_ylim(0.0, 1.0)

# --- 图例 1: Mantel p ---
ax_leg.text(0.12, 0.90, 'Mantel p', fontsize=12, fontweight='bold', color='#111827', ha='left', va='center')

p_legend_items = [
    ('#3B6EE8', '≤ 0.001'),
    ('#E69F00', '0.001–0.05'),
    ('#9CA3AF', '≥ 0.05'),
]
for k, (col, lab) in enumerate(p_legend_items):
    y_pos = 0.845 - k * 0.052
    ax_leg.plot([0.14, 0.28], [y_pos, y_pos], color=col, lw=2.6, solid_capstyle='round')
    ax_leg.text(0.34, y_pos, lab, fontsize=10.5, color='#1F2937', ha='left', va='center')

# --- 图例 2: Mantel r ---
ax_leg.text(0.12, 0.66, 'Mantel r', fontsize=12, fontweight='bold', color='#111827', ha='left', va='center')

r_legend_items = [
    (1.1, '< 0.1'),
    (2.2, '0.1–0.2'),
    (3.4, '≥ 0.2'),
]
for k, (lw_val, lab) in enumerate(r_legend_items):
    y_pos = 0.605 - k * 0.065
    ax_leg.plot([0.14, 0.28], [y_pos, y_pos], color='#374151', lw=lw_val, solid_capstyle='round')
    ax_leg.text(0.34, y_pos, lab, fontsize=10.5, color='#1F2937', ha='left', va='center')

# --- 图例 3: Pearson r 连续渐变色标 ---
cbar_ax = fig.add_axes([0.865, 0.16, 0.024, 0.26])
sm = ScalarMappable(norm=norm_r, cmap=CMAP)
sm.set_array([])
cbar = fig.colorbar(sm, cax=cbar_ax)
cbar.outline.set_linewidth(0.6)
cbar.outline.set_edgecolor('#9CA3AF')
cbar.set_ticks([-1.0, -0.5, 0.0, 0.5, 1.0])
cbar.ax.tick_params(labelsize=10, length=3, width=0.7, colors='#1F2937')
cbar.set_label('Pearson r', fontsize=12, fontweight='bold', color='#111827', labelpad=8)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")