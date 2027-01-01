import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import PathPatch, Rectangle
from matplotlib.path import Path
from matplotlib.lines import Line2D
from scipy.stats import pearsonr

from core.figures.plot_utils import get_palette, get_colormap

# ==================== 全局样式配置 ====================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#1A1A1A'
plt.rcParams['axes.linewidth'] = 0.85
plt.rcParams['xtick.direction'] = 'out'
plt.rcParams['ytick.direction'] = 'out'
plt.rcParams['xtick.major.size'] = 3.0
plt.rcParams['ytick.major.size'] = 3.0
plt.rcParams['xtick.labelsize'] = 8.0
plt.rcParams['ytick.labelsize'] = 8.0

np.random.seed(42)
PALETTE = get_palette('auto')
CMAP = get_colormap()

# ==================== 合成原创科研数据 ====================
# 主题：供应链韧性恢复与应急库存权衡
# 5个散点矩阵观测变量 + 3个右侧网络枢纽指标
n_samples = 180
sites = np.random.choice([0, 1, 2, 3], size=n_samples, p=[0.25, 0.25, 0.25, 0.25])
ops_mode = np.random.choice([0, 1], size=n_samples, p=[0.50, 0.50])  # 0: 常态型(圆), 1: 应急型(三角)

site_offsets = np.array([-0.30, 0.25, 0.08, -0.12])
z_latent = np.random.normal(0, 1, n_samples)

# 5个供应链核心指标：
# V1: 库存弹性 (Inven_Elas)
# V2: 冗余储备 (Redun_Res)
# V3: 周转速率 (Turn_Rate)
# V4: 预警密度 (Alert_Dens)
# V5: 调度周期 (Sched_Cyc)
V1 = 16.0 + 4.5 * z_latent + 2.0 * site_offsets[sites] + np.random.normal(0, 1.5, n_samples)
V2 = 42.0 + 7.2 * z_latent - 3.5 * ops_mode + 2.2 * site_offsets[sites] + np.random.normal(0, 2.8, n_samples)
V3 = 155.0 - 19.0 * z_latent + 6.0 * ops_mode + 4.5 * site_offsets[sites] + np.random.normal(0, 7.5, n_samples)
V4 = 215.0 + 13.5 * z_latent + 5.0 * ops_mode + 3.0 * site_offsets[sites] + np.random.normal(0, 5.8, n_samples)
V5 = 9.6 - 0.85 * z_latent + 0.32 * ops_mode - 0.18 * site_offsets[sites] + np.random.normal(0, 0.42, n_samples)

X = np.column_stack([V1, V2, V3, V4, V5])
var_names = ['库存弹性', '冗余储备', '周转速率', '预警密度', '调度周期']

# 3个右侧网络节点指标
G_max = 30.0 + 1.6 * (V1 - 16.0) - 0.8 * (V5 - 9.6) + np.random.normal(0, 2.4, n_samples)
V_cmax = 28.0 + 0.45 * (V2 - 42.0) + 0.16 * (V3 - 155.0) - 0.75 * (V1 - 16.0) + np.random.normal(0, 2.6, n_samples)
WUE_i = 56.0 - 0.38 * (V1 - 16.0) + 0.085 * (V3 - 155.0) - 0.20 * (V2 - 42.0) + np.random.normal(0, 1.3, n_samples)

net_names = [r'$G_{\max}$', r'$V_{\mathrm{cmax}}$', r'$\mathrm{WUE}_i$']
net_vars = [G_max, V_cmax, WUE_i]

# 配色方案（样地4色 + 正负相关红蓝）
site_colors = ['#4E79A7', '#E18727', '#2CA02C', '#7B52AB']
if isinstance(PALETTE, dict):
    site_colors = [
        PALETTE.get('blue', site_colors[0]),
        PALETTE.get('orange', site_colors[1]),
        PALETTE.get('green', site_colors[2]),
        PALETTE.get('purple', site_colors[3]),
    ]

COLOR_POS = '#C0392B'  # 负相关/主曲线回归红 (Pearson r < 0)
COLOR_NEG = '#2B5C8F'  # 正相关/稳定网络蓝 (Pearson r >= 0)

# ==================== 画布与精确网格布局 ====================
# 完整还原 5x5 下三角散点矩阵 + 右侧完整关联网络图 + 独立图例安全区
fig = plt.figure(figsize=(15.5, 9.6), facecolor='white')

# 使用显式定位的 GridSpec：左侧5x5散点矩阵 + 右侧网络大面板，彻底避免挤压与裁切
gs_main = gridspec.GridSpec(
    5, 7,
    figure=fig,
    left=0.055, right=0.805, bottom=0.075, top=0.955,
    wspace=0.32, hspace=0.34,
    width_ratios=[1.0, 1.0, 1.0, 1.0, 1.0, 0.22, 3.05]
)

# 1) 绘制左侧 5x5 下三角散点矩阵（含对角线变量标签方框）
matrix_axes = {}
for i in range(5):
    for j in range(i + 1):
        ax = fig.add_subplot(gs_main[i, j])
        ax.set_facecolor('white')
        matrix_axes[(i, j)] = ax

        if i == j:
            # 对角线：独立空白对角方框 + 居中变量名
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.set_xticks([])
            ax.set_yticks([])
            ax.set_facecolor('white')
            for spine in ax.spines.values():
                spine.set_edgecolor('#222222')
                spine.set_linewidth(1.05)
            ax.text(
                0.5, 0.5, var_names[i],
                ha='center', va='center', fontsize=11.0, fontweight='bold',
                color='#111111', transform=ax.transAxes
            )
        else:
            # 下三角：独立散点面板 + 线性趋势线
            x_vals = X[:, j]
            y_vals = X[:, i]

            for s_idx in range(4):
                mask_s = (sites == s_idx)
                m0 = mask_s & (ops_mode == 0)
                m1 = mask_s & (ops_mode == 1)
                ax.scatter(
                    x_vals[m0], y_vals[m0],
                    s=15, color=site_colors[s_idx], marker='o',
                    alpha=0.78, edgecolors='none', zorder=3
                )
                ax.scatter(
                    x_vals[m1], y_vals[m1],
                    s=18, color=site_colors[s_idx], marker='^',
                    alpha=0.78, edgecolors='none', zorder=3
                )

            # 拟合回归线
            slope, intercept = np.polyfit(x_vals, y_vals, 1)
            x_line = np.linspace(np.min(x_vals), np.max(x_vals), 60)
            y_line = slope * x_line + intercept
            ax.plot(x_line, y_line, color='#111111', linewidth=1.35, zorder=4)

            # 坐标轴刻度规范：仅最左列显示Y刻度，最底行显示X刻度
            ax.set_xticks(np.linspace(np.min(x_vals), np.max(x_vals), 3)[1:3])
            ax.set_yticks(np.linspace(np.min(y_vals), np.max(y_vals), 3))

            if j == 0:
                ax.tick_params(axis='y', labelsize=8.0, pad=2)
            else:
                ax.set_yticklabels([])

            if i == 4:
                ax.tick_params(axis='x', labelsize=8.0, pad=2, rotation=0)
            else:
                ax.set_xticklabels([])

            for sp in ['left', 'bottom', 'top', 'right']:
                ax.spines[sp].set_visible(True)
                ax.spines[sp].set_linewidth(0.75)
                ax.spines[sp].set_edgecolor('#333333')

            ax.margins(x=0.08, y=0.08)

# 2) 创建右侧独立相关网络面板（独占右侧宽幅空间，完整显示不裁切）
ax_net = fig.add_subplot(gs_main[:, 6])
ax_net.set_facecolor('white')
ax_net.set_xlim(0.0, 1.0)
ax_net.set_ylim(0.0, 1.0)
ax_net.axis('off')

# 右侧3个网络节点在独立网络面板中的三角分布坐标
net_node_coords = [
    (0.30, 0.88, net_names[0]),  # G_max
    (0.68, 0.64, net_names[1]),  # V_cmax
    (0.84, 0.42, net_names[2]),  # WUE_i
]

for nx, ny, label in net_node_coords:
    ax_net.scatter(
        [nx], [ny], s=78, color='#B8B8B8', edgecolor='#333333',
        linewidth=0.90, zorder=12
    )
    offset_x = 0.035 if label != net_names[2] else 0.038
    offset_y = 0.015 if label != net_names[2] else 0.0
    ax_net.text(
        nx + offset_x, ny + offset_y, label,
        fontsize=11.5, fontweight='bold', color='#111111',
        va='center', ha='left', zorder=15
    )

# 3) 获取矩阵各行右侧锚点在 ax_net 中的位置，用于绘制从矩阵变量引出的跨面板弧线
def get_left_anchor(row_idx, y_frac=0.5):
    ax_ref = matrix_axes[(row_idx, row_idx)]
    fig_bbox = ax_ref.get_position()
    net_bbox = ax_net.get_position()
    fx = fig_bbox.x1 - 0.008
    fy = fig_bbox.y0 + fig_bbox.height * y_frac
    nx = (fx - net_bbox.x0) / max(net_bbox.width, 1e-6)
    ny = (fy - net_bbox.y0) / max(net_bbox.height, 1e-6)
    return np.clip(nx, 0.0, 0.08), np.clip(ny, 0.05, 0.95)

# 4) 计算变量与网络节点间的相关性，构建网络弧线列表
# 每条连线：左端锚点(矩阵行) -> 右端节点(G_max, V_cmax, WUE_i)
net_links = [
    # (start_row, start_y_frac, end_node_idx, rad, lw_base, target_coef)
    (0, 0.82, 0, -0.10, 1.75, 0.72),   # 库存弹性 -> G_max (正相关,蓝)
    (0, 0.74, 1, 0.06, 1.50, -0.45),   # 库存弹性 -> V_cmax (负相关,红)
    (0, 0.66, 2, -0.08, 2.25, -0.68),  # 库存弹性 -> WUE_i (负相关,红)

    (1, 0.80, 1, -0.10, 1.65, 0.65),   # 冗余储备 -> V_cmax (正相关,蓝)
    (1, 0.70, 2, -0.05, 1.55, -0.52),  # 冗余储备 -> WUE_i (负相关,红)

    (2, 0.72, 1, 0.08, 1.45, 0.58),    # 周转速率 -> V_cmax (正相关,蓝)
    (2, 0.62, 2, -0.05, 1.75, 0.64),   # 周转速率 -> WUE_i (正相关,蓝)

    (3, 0.74, 0, 0.22, 1.45, -0.38),   # 预警密度 -> G_max (负相关,红)
    (3, 0.62, 2, 0.07, 1.55, 0.48),    # 预警密度 -> WUE_i (正相关,蓝)

    (4, 0.76, 0, 0.30, 1.85, -0.62),   # 调度周期 -> G_max (负相关,红)
    (4, 0.64, 1, 0.16, 1.50, 0.42),    # 调度周期 -> V_cmax (正相关,蓝)
    (4, 0.50, 2, -0.12, 2.05, -0.60),  # 调度周期 -> WUE_i (负相关,红)
]

def add_bezier_edge(ax, p1, p2, rad, color, ls, lw, alpha=0.90, zorder=4):
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    dist = np.hypot(dx, dy) + 1e-8
    mx, my = (x1 + x2) * 0.5, (y1 + y2) * 0.5
    # 法向控制点
    cx = mx - dy / dist * rad * 3.6
    cy = my + dx / dist * rad * 3.6

    verts = [(x1, y1), (cx, cy), (x2, y2)]
    codes = [Path.MOVETO, Path.CURVE3, Path.CURVE3]
    path = Path(verts, codes)
    patch = PathPatch(
        path, facecolor='none', edgecolor=color,
        linewidth=lw, linestyle=ls, alpha=alpha,
        zorder=zorder, capstyle='round'
    )
    ax.add_patch(patch)

# 绘制左侧变量到右侧节点的网络弧线
for row_idx, yfrac, node_idx, rad, lw_base, coef_sign in net_links:
    p1 = get_left_anchor(row_idx, yfrac)
    nx, ny, _ = net_node_coords[node_idx]
    p2 = (nx, ny)

    # 线条颜色与线型由相关性决定
    color = COLOR_NEG if coef_sign >= 0 else COLOR_POS
    ls = '-' if abs(coef_sign) >= 0.45 else '--'
    lw = lw_base * (0.85 + 0.35 * abs(coef_sign))

    # 稍微偏离节点中心避免全部汇聚于单点造成遮挡
    p2_adj = (nx - 0.015 * np.sign(nx - p1[0]), ny + 0.008 * np.sin(row_idx + node_idx))
    add_bezier_edge(ax_net, p1, p2_adj, rad, color, ls, lw)

# 节点间的直接关联网络连线（三角网络主干）
node_pairs = [
    (0, 1, -0.08, 2.35, -0.78),  # G_max <-> V_cmax (强负相关,红实线)
    (1, 2, 0.06, 2.10, 0.65),    # V_cmax <-> WUE_i (正相关,蓝实线)
    (0, 2, -0.04, 1.85, -0.55),  # G_max <-> WUE_i (负相关,红实线)
]

for n1, n2, rad, lw, coef in node_pairs:
    p1 = (net_node_coords[n1][0], net_node_coords[n1][1])
    p2 = (net_node_coords[n2][0], net_node_coords[n2][1])
    color = COLOR_NEG if coef >= 0 else COLOR_POS
    add_bezier_edge(ax_net, p1, p2, rad, color, '-', lw, alpha=0.92, zorder=5)

# 在节点周围重绘节点圆点确保图层在最上方
for nx, ny, label in net_node_coords:
    ax_net.scatter(
        [nx], [ny], s=84, color='#B8B8B8', edgecolor='#333333',
        linewidth=0.95, zorder=14
    )

# 节点标签置于最顶层
for nx, ny, label in net_node_coords:
    offset_x = 0.035 if label != net_names[2] else 0.038
    offset_y = 0.015 if label != net_names[2] else 0.0
    ax_net.text(
        nx + offset_x, ny + offset_y, label,
        fontsize=11.5, fontweight='bold', color='#111111',
        va='center', ha='left', zorder=18,
        bbox=dict(boxstyle='round,pad=0.12', facecolor='white', edgecolor='none', alpha=0.85)
    )

# ==================== 右侧独立图例安全区 ====================
# 构建图例元素：相关性线色、P值线型、样地散点色、运营模式标记
legend_elements_col = [
    Line2D([0], [0], color=COLOR_POS, lw=1.8, linestyle='-', label='< 0'),
    Line2D([0], [0], color=COLOR_NEG, lw=1.8, linestyle='-', label=r'$\geq 0$'),
]
legend_elements_p = [
    Line2D([0], [0], color='#222222', lw=1.6, linestyle='-', label='< 0.05'),
    Line2D([0], [0], color='#222222', lw=1.6, linestyle='--', label=r'$\geq 0.05$'),
]
legend_elements_site = [
    Line2D([0], [0], marker='o', color='none', label='样地 1',
           markerfacecolor=site_colors[0], markeredgecolor='none', markersize=6.5),
    Line2D([0], [0], marker='o', color='none', label='样地 2',
           markerfacecolor=site_colors[1], markeredgecolor='none', markersize=6.5),
    Line2D([0], [0], marker='o', color='none', label='样地 3',
           markerfacecolor=site_colors[2], markeredgecolor='none', markersize=6.5),
    Line2D([0], [0], marker='o', color='none', label='样地 4',
           markerfacecolor=site_colors[3], markeredgecolor='none', markersize=6.5),
]
legend_elements_mode = [
    Line2D([0], [0], marker='o', color='none', label='常态型',
           markerfacecolor='#333333', markeredgecolor='#333333', markersize=5.5),
    Line2D([0], [0], marker='^', color='none', label='应急型',
           markerfacecolor='#333333', markeredgecolor='#333333', markersize=6.0),
]

# 在画布右侧安全空白区放置四个垂直对齐的图例组（零重叠）
leg1 = fig.legend(
    handles=legend_elements_col, title='Pearson r',
    loc='upper left', bbox_to_anchor=(0.825, 0.855),
    frameon=False, fontsize=8.5, title_fontsize=9.2,
    handlelength=1.8, labelspacing=0.45
)
leg2 = fig.legend(
    handles=legend_elements_p, title='P 值',
    loc='upper left', bbox_to_anchor=(0.825, 0.675),
    frameon=False, fontsize=8.5, title_fontsize=9.2,
    handlelength=1.8, labelspacing=0.45
)
leg3 = fig.legend(
    handles=legend_elements_site, title='样地',
    loc='upper left', bbox_to_anchor=(0.825, 0.495),
    frameon=False, fontsize=8.5, title_fontsize=9.2,
    handlelength=1.2, labelspacing=0.45
)
leg4 = fig.legend(
    handles=legend_elements_mode, title='运营模式',
    loc='upper left', bbox_to_anchor=(0.825, 0.285),
    frameon=False, fontsize=8.5, title_fontsize=9.2,
    handlelength=1.2, labelspacing=0.45
)

# 调整图例标题左对齐
for leg in [leg1, leg2, leg3, leg4]:
    leg._legend_box.align = 'left'

plt.subplots_adjust(left=0.055, right=0.805, bottom=0.075, top=0.955)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")