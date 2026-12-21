import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from core.figures.plot_utils import get_palette, get_colormap

# ==========================================
# 1. 全局配置与字体回退
# ==========================================
np.random.seed(42)
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')
CMAP = get_colormap()


def extract_n_colors(palette, n=4):
    """安全提取指定数量的颜色，兼容不同返回结构（list/tuple/dict）"""
    fallback = ['#4B8BBE', '#E08B36', '#56A765', '#C96A7B']
    colors = []
    if isinstance(palette, dict):
        cand = list(palette.values())
        for item in cand:
            if isinstance(item, (list, tuple, np.ndarray)):
                colors.extend([str(c) for c in item])
            elif isinstance(item, str):
                colors.append(item)
    elif isinstance(palette, (list, tuple, np.ndarray)):
        for item in palette:
            if isinstance(item, (list, tuple, np.ndarray)):
                colors.extend([str(c) for c in item])
            elif isinstance(item, str):
                colors.append(item)
    if len(colors) < n:
        colors = fallback
    return colors[:n]


CLASS_COLORS = extract_n_colors(PALETTE, 4)

# ==========================================
# 2. 原创合成数据生成（城市热岛效应时空演化与植被关联）
# ==========================================
class_meta = [
    {
        'tag': '类别A',
        'name': '高密热核区 (A)',
        'short': '热核A',
        'mean': np.array([-2.55, -1.25, 0.15]),
        'std': np.array([0.56, 0.60, 0.74]),
        'n': 115,
    },
    {
        'tag': '类别B',
        'name': '低密热翼区 (B)',
        'short': '热翼B',
        'mean': np.array([-0.35, 1.55, 1.35]),
        'std': np.array([0.58, 0.56, 0.70]),
        'n': 120,
    },
    {
        'tag': '类别C',
        'name': '植被冷岛区 (C)',
        'short': '冷岛C',
        'mean': np.array([2.55, -1.35, -0.35]),
        'std': np.array([0.48, 0.52, 0.60]),
        'n': 110,
    },
    {
        'tag': '类别D',
        'name': '过渡缓冲带 (D)',
        'short': '缓冲D',
        'mean': np.array([2.35, 0.95, 0.65]),
        'std': np.array([0.46, 0.50, 0.58]),
        'n': 108,
    },
]

data_list = []
for meta in class_meta:
    corr = np.array([
        [1.0, 0.16, -0.10],
        [0.16, 1.0, 0.20],
        [-0.10, 0.20, 1.0]
    ])
    cov = np.outer(meta['std'], meta['std']) * corr
    pts = np.random.multivariate_normal(meta['mean'], cov, size=meta['n'])
    data_list.append(pts)

# 类间可分度 d' 上三角矩阵（行：B/C/D；列：A/B/C）
dprime_matrix = np.array([
    [8.8, np.nan, np.nan],
    [9.2, 9.0, np.nan],
    [9.3, 9.1, 2.2]
])


def compute_50pct_ellipse(pts_xy):
    """计算二维 50% 核心区置信椭圆"""
    mean_xy = np.mean(pts_xy, axis=0)
    cov_xy = np.cov(pts_xy.T)
    vals, vecs = np.linalg.eigh(cov_xy)
    order = vals.argsort()[::-1]
    vals, vecs = vals[order], vecs[:, order]
    scale = np.sqrt(-2.0 * np.log(1.0 - 0.50))
    axes = scale * np.sqrt(np.maximum(vals, 1e-6))
    theta = np.linspace(0, 2 * np.pi, 120)
    circle = np.column_stack([np.cos(theta), np.sin(theta)])
    ellipse = circle @ np.diag(axes) @ vecs.T + mean_xy
    return mean_xy, ellipse


# ==========================================
# 3. 画布与 GridSpec 双面板布局（显式留白，彻底规避文字重叠）
# ==========================================
fig = plt.figure(figsize=(13.8, 6.8), facecolor='#FFFFFF')
gs = fig.add_gridspec(
    nrows=2, ncols=2,
    width_ratios=[1.78, 1.0],
    height_ratios=[1.42, 0.82],
    wspace=0.22, hspace=0.34,
    left=0.04, right=0.96, top=0.89, bottom=0.07
)

ax3d = fig.add_subplot(gs[:, 0], projection='3d', facecolor='#FFFFFF')
ax_mat = fig.add_subplot(gs[0, 1], facecolor='#FFFFFF')
ax_leg = fig.add_subplot(gs[1, 1], facecolor='#FFFFFF')

# 角标与子面板标题（拉开纵向安全间距）
fig.text(0.035, 0.935, '(a) 三维城市热环境特征空间', fontsize=12.0, fontweight='bold', color='#1A1A1A')
fig.text(0.650, 0.935, '(b) 类间可分度与密度投影', fontsize=12.0, fontweight='bold', color='#1A1A1A')

# ==========================================
# 4. 绘制左侧 3D 特征空间散点 + 底部投影 + 核心区
# ==========================================
z_base = -2.35
for idx, (meta, pts) in enumerate(zip(class_meta, data_list)):
    color = CLASS_COLORS[idx]
    cx, cy, cz = np.mean(pts, axis=0)

    ax3d.scatter(
        pts[:, 0], pts[:, 1], pts[:, 2],
        s=17, color=color, alpha=0.70, edgecolors='none',
        depthshade=False, zorder=3
    )

    ax3d.scatter(
        pts[:, 0], pts[:, 1], np.full(pts.shape[0], z_base),
        s=6, color=color, alpha=0.14, edgecolors='none',
        depthshade=False, zorder=1
    )

    mean_xy, ellipse_xy = compute_50pct_ellipse(pts[:, :2])
    ellipse_z = np.full(ellipse_xy.shape[0], z_base)
    verts_3d = [np.column_stack([ellipse_xy[:, 0], ellipse_xy[:, 1], ellipse_z])]
    poly_fill = Poly3DCollection(
        verts_3d, facecolors=color, edgecolors=color,
        linewidths=1.5, alpha=0.26, zorder=2
    )
    ax3d.add_collection3d(poly_fill)
    ax3d.plot(
        ellipse_xy[:, 0], ellipse_xy[:, 1], ellipse_z,
        color=color, lw=1.4, alpha=0.85, zorder=2
    )

    ax3d.scatter(
        [mean_xy[0]], [mean_xy[1]], [z_base],
        s=30, color='#111111', edgecolors='white', linewidths=0.6,
        depthshade=False, zorder=4
    )

    ax3d.plot(
        [cx, cx], [cy, cy], [z_base, cz],
        linestyle='--', color='#333333', lw=1.15, alpha=0.75, zorder=3
    )

    ax3d.scatter(
        [cx], [cy], [cz],
        marker='x', s=55, color='#111111', linewidths=2.0,
        depthshade=False, zorder=5
    )

    # 针对类别C与D在视觉上做标签高度错开与方位微调，避免拥挤重叠
    z_offsets = [1.05, 1.08, 0.85, 1.18]
    xy_label_offsets = [
        (0.0, 0.0),
        (0.0, 0.0),
        (-0.35, -0.25),
        (0.25, 0.30),
    ]
    dx, dy = xy_label_offsets[idx]
    lx, ly, lz = cx + dx, cy + dy, cz + z_offsets[idx]

    ax3d.plot(
        [cx, lx], [cy, ly], [cz + 0.22, lz - 0.28],
        linestyle=':', color='#444444', lw=1.0, alpha=0.8, zorder=3
    )
    ax3d.text(
        lx, ly, lz, meta['tag'],
        fontsize=9.5, fontweight='bold', color='#1A1A1A',
        ha='center', va='center',
        bbox=dict(
            boxstyle='round,pad=0.32',
            facecolor=color, edgecolor='#444444',
            linewidth=0.9, alpha=0.82
        ),
        zorder=6
    )

ax3d.set_xlim(-4.1, 4.1)
ax3d.set_ylim(-3.6, 3.6)
ax3d.set_zlim(z_base - 0.35, 3.20)
ax3d.set_xticks([-3, 0, 3])
ax3d.set_yticks([-4, 0, 4])
ax3d.set_zticks([-2.5, 0.0, 2.5])
ax3d.tick_params(axis='both', which='major', labelsize=9.5, pad=2, colors='#222222')

ax3d.set_xlabel('热场 PC1 (17.2%)', fontsize=10.5, labelpad=6, color='#111111')
ax3d.set_ylabel('热场 PC2 (12.1%)', fontsize=10.5, labelpad=7, color='#111111')
ax3d.set_zlabel('热场 PC3 (2.3%)', fontsize=10.5, labelpad=5, color='#111111')

ax3d.view_init(elev=20, azim=-54)
ax3d.set_box_aspect((1.22, 1.02, 0.86))

for axis in (ax3d.xaxis, ax3d.yaxis, ax3d.zaxis):
    axis.pane.set_facecolor((1.0, 1.0, 1.0, 0.0))
    axis.pane.set_edgecolor('#DDDDDD')
    axis._axinfo["grid"]['color'] = '#E2E2E2'
    axis._axinfo["grid"]['linewidth'] = 0.6
    axis._axinfo["grid"]['linestyle'] = '-'

# ==========================================
# 5. 绘制右上子面板：类间可分度 d' 上三角矩阵热图
# ==========================================
# 先铺设完整浅灰底色以保留6格上三角空间结构感
ax_mat.set_facecolor('#FFFFFF')

# 反转颜色映射方向使高分度呈现深红暖色调、低分度呈现蓝冷色调
pcm = ax_mat.pcolormesh(
    dprime_matrix,
    cmap=CMAP.reversed(),
    vmin=1.0, vmax=10.0,
    edgecolors='#FFFFFF',
    linewidths=2.4
)

rows, cols = dprime_matrix.shape
for r in range(rows):
    for c in range(cols):
        val = dprime_matrix[r, c]
        if not np.isnan(val):
            txt_color = '#FFFFFF' if val >= 6.5 else '#1F1F1F'
            ax_mat.text(
                c + 0.5, r + 0.5, f"{val:.1f}",
                ha='center', va='center',
                fontsize=11.2, fontweight='bold', color=txt_color
            )

col_labels = [class_meta[0]['short'], class_meta[1]['short'], class_meta[2]['short']]
row_labels = [class_meta[1]['short'], class_meta[2]['short'], class_meta[3]['short']]

ax_mat.set_xticks(np.arange(3) + 0.5)
ax_mat.set_xticklabels(col_labels, fontsize=9.8, fontweight='bold')
ax_mat.xaxis.tick_top()
# 增加 pad 到 9，确保顶部列标签与上方子面板标题彻底分离无碰撞
ax_mat.tick_params(axis='x', length=0, pad=9)

for tick, idx_c in zip(ax_mat.get_xticklabels(), [0, 1, 2]):
    tick.set_color(CLASS_COLORS[idx_c])

ax_mat.set_yticks(np.arange(3) + 0.5)
ax_mat.set_yticklabels(row_labels, fontsize=9.8, fontweight='bold')
ax_mat.tick_params(axis='y', length=0, pad=7, colors='#222222')

for tick, idx_r in zip(ax_mat.get_yticklabels(), [1, 2, 3]):
    tick.set_color(CLASS_COLORS[idx_r])

ax_mat.invert_yaxis()
ax_mat.set_xlim(0, 3)
ax_mat.set_ylim(3, 0)

for spine in ax_mat.spines.values():
    spine.set_visible(False)

# 颜色条
cbar = fig.colorbar(pcm, ax=ax_mat, fraction=0.046, pad=0.06)
cbar.set_label("类间可分度 d'", fontsize=9.5, color='#222222', labelpad=6)
cbar.ax.tick_params(labelsize=8.5, colors='#222222')
cbar.outline.set_edgecolor('#CCCCCC')
cbar.outline.set_linewidth(0.6)

# ==========================================
# 6. 右下子面板：图例与统计注释
# ==========================================
ax_leg.axis('off')

legend_handles = []
for idx, meta in enumerate(class_meta):
    legend_handles.append(
        Line2D(
            [0], [0], marker='o', linestyle='None',
            markerfacecolor=CLASS_COLORS[idx],
            markeredgecolor='none',
            markersize=7.5,
            label=f"{meta['tag']} {meta['name']} (n={meta['n']})"
        )
    )

legend_handles.extend([
    Line2D([0], [0], marker='x', linestyle='None', color='#111111',
           markeredgewidth=1.8, markersize=8.5, label='类中心'),
    Line2D([0], [0], linestyle='--', color='#333333', lw=1.2,
           label='中心—底面投影线'),
    Patch(facecolor='#BBBBBB', edgecolor='#666666', alpha=0.35,
          label='底面 50% 核心置信区')
])

leg = ax_leg.legend(
    handles=legend_handles,
    loc='upper center',
    bbox_to_anchor=(0.5, 0.98),
    ncol=1,
    frameon=True,
    facecolor='#FAFAFA',
    edgecolor='#D5D5D5',
    fontsize=8.8,
    handlelength=2.2,
    labelspacing=0.48,
    borderpad=0.65
)
leg.get_frame().set_linewidth(0.75)

ax_leg.text(
    0.5, 0.02,
    "注：底面椭圆展示各类在 PC1–PC2 平面上的 50% 核心置信区；\n"
    "d' ≥ 6.5 视为高度可分（深色），d' < 6.5 视为难分（浅色）。",
    ha='center', va='bottom',
    fontsize=8.3, color='#555555', transform=ax_leg.transAxes,
    linespacing=1.35
)

plt.subplots_adjust(left=0.04, right=0.96, top=0.89, bottom=0.07)
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")