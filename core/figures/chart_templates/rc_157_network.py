import numpy as np
import matplotlib
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from scipy.spatial import ConvexHull

# 引入原生动态配色接口
from core.figures.plot_utils import get_palette, get_colormap

# ==================== 全局出版级配置 ====================
np.random.seed(42)
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 兼容不同长度的调色板返回
def safe_color(idx):
    if isinstance(PALETTE, (list, tuple, np.ndarray)):
        if len(PALETTE) > 0 and isinstance(PALETTE[0], (list, tuple, np.ndarray)):
            return PALETTE[0][idx % len(PALETTE[0])]
        return PALETTE[idx % len(PALETTE)]
    return plt.get_cmap('tab10')(idx % 10)

# 8个制造车间调度子域 / 工位簇的专属配色
NODE_LABELS = ['单元A', '单元B', '单元C', '单元D', '单元E', '单元F', '单元G', '单元H']
UNIT_COLORS = [
    safe_color(0), '#e69f63', safe_color(2), '#8f77b5',
    '#d67a93', '#e0b63b', '#7e9bbd', '#6c9f99'
]
# 确保正负相关配色高区分度且符合顶刊审美
POS_EDGE_COLOR = '#e08e6d'
NEG_EDGE_COLOR = '#7fb07d'


# ==================== 合成网络数据生成函数 ====================
def generate_network_data(n_nodes, cluster_centers, spread=1.0,
                          pos_prob=0.45, neg_prob=0.18, hub_bonus=0.06):
    """生成具有多中心社区结构的车间调度性能共现网络"""
    coords = []
    unit_ids = []
    degrees_w = []

    nodes_per_unit = n_nodes // len(cluster_centers)
    for u_idx, center in enumerate(cluster_centers):
        n_u = nodes_per_unit + (1 if u_idx < n_nodes % len(cluster_centers) else 0)
        # 每个单元内部生成核心枢纽与边缘节点
        angles = np.random.uniform(0, 2 * np.pi, n_u)
        radii = np.random.gamma(shape=1.6, scale=spread * 0.42, size=n_u)
        x = center[0] + radii * np.cos(angles)
        y = center[1] + radii * np.sin(angles)
        coords.append(np.column_stack([x, y]))
        unit_ids.extend([u_idx] * n_u)
        degrees_w.extend(np.random.uniform(0.8, 2.2, size=n_u))

    coords = np.vstack(coords)
    unit_ids = np.array(unit_ids)

    # 计算节点间欧氏距离与同单元加权
    diff = coords[:, None, :] - coords[None, :, :]
    dist = np.linalg.norm(diff, axis=-1)
    same_unit = (unit_ids[:, None] == unit_ids[None, :]).astype(float)
    hub_w = np.outer(degrees_w, degrees_w)

    # 形成连接概率矩阵
    prob_mat = pos_prob * np.exp(-dist / (spread * 1.15)) * (1.0 + 0.75 * same_unit) * (0.65 + 0.22 * hub_w)
    rand_mat = np.random.rand(n_nodes, n_nodes)
    adj = (rand_mat < prob_mat)
    np.fill_diagonal(adj, False)
    # 对称化
    adj = np.triu(adj, 1)
    adj = adj | adj.T

    pos_edges = []
    neg_edges = []
    for i in range(n_nodes):
        for j in range(i + 1, n_nodes):
            if adj[i, j]:
                # 负相关多出现在跨单元或远距离节点之间
                p_neg = neg_prob * (1.2 - 0.6 * same_unit[i, j])
                if np.random.rand() < p_neg:
                    neg_edges.append((i, j))
                else:
                    pos_edges.append((i, j))

    return coords, unit_ids, pos_edges, neg_edges


def draw_network_subplot(ax, coords, unit_ids, pos_edges, neg_edges, title_str):
    """绘制共现网络图子面板"""
    # 柔和背景社区晕影
    for u_idx in range(len(NODE_LABELS)):
        mask = (unit_ids == u_idx)
        if np.sum(mask) >= 4:
            pts = coords[mask]
            try:
                hull = ConvexHull(pts)
                hull_pts = pts[hull.vertices]
                ax.fill(
                    hull_pts[:, 0], hull_pts[:, 1],
                    color=UNIT_COLORS[u_idx % len(UNIT_COLORS)],
                    alpha=0.07, zorder=0, lw=0
                )
            except Exception:
                pass

    # 绘制负相关边
    for i, j in neg_edges:
        ax.plot(
            [coords[i, 0], coords[j, 0]],
            [coords[i, 1], coords[j, 1]],
            color=NEG_EDGE_COLOR, lw=0.55, alpha=0.48, zorder=1
        )

    # 绘制正相关边
    for i, j in pos_edges:
        ax.plot(
            [coords[i, 0], coords[j, 0]],
            [coords[i, 1], coords[j, 1]],
            color=POS_EDGE_COLOR, lw=0.55, alpha=0.42, zorder=2
        )

    # 按单元绘制节点
    for u_idx in range(len(NODE_LABELS)):
        mask = (unit_ids == u_idx)
        if np.any(mask):
            ax.scatter(
                coords[mask, 0], coords[mask, 1],
                s=26, color=UNIT_COLORS[u_idx % len(UNIT_COLORS)],
                edgecolors='#2b2b2b', linewidths=0.45, alpha=0.92, zorder=3
            )

    ax.set_title(title_str, fontsize=13, fontweight='bold', pad=10, loc='center', color='#111111')
    ax.set_aspect('equal')
    ax.axis('off')


# ==================== 构造网络拓扑与 Zi-Pi 数据 ====================
# (a) 处理组：多目标协同调度优化后的高聚合网络
centers_sched = np.array([
    [-1.35, 0.85], [-0.25, 1.20], [0.75, 0.65],
    [-0.85, -0.35], [0.25, -0.25], [1.25, -0.55],
    [-0.25, -1.25], [0.65, -1.35]
]) * 1.15

centers_ctrl = np.array([
    [-1.55, 1.25], [-0.15, 1.15], [1.05, 1.05],
    [-1.15, -0.15], [0.20, 0.05], [1.40, -0.35],
    [-0.65, -1.45], [0.65, -1.35]
]) * 1.30

n_total_nodes = 135
coords_a, unit_ids_a, pos_a, neg_a = generate_network_data(
    n_total_nodes, centers_sched, spread=1.05,
    pos_prob=0.40, neg_prob=0.12, hub_bonus=0.08
)
coords_b, unit_ids_b, pos_b, neg_b = generate_network_data(
    n_total_nodes, centers_ctrl, spread=1.25,
    pos_prob=0.26, neg_prob=0.18, hub_bonus=0.05
)


def generate_zi_pi_data(n_points, is_treatment=True):
    """生成模块内连通度 Zi 与模块间连通度 Pi 合成数据"""
    # 外围节点主体：Pi 集中在 0.00 ~ 0.58，Zi 集中在 -2.6 ~ 1.9
    n_periph = int(n_points * 0.86)
    pi_periph = np.clip(np.random.beta(2.2, 3.6, n_periph) * 0.62, 0.02, 0.58)
    zi_periph = np.random.normal(loc=-0.15, scale=1.05, size=n_periph)
    # 控制极端值使分布呈现自然双峰与边缘离群
    zi_periph = np.clip(zi_periph, -3.6, 2.15)
    zi_periph[:18] -= np.random.uniform(0.7, 1.5, size=18)
    zi_periph = np.clip(zi_periph, -3.8, 2.2)
    pi_periph[:15] = np.random.uniform(0.01, 0.16, size=15)

    # 连接节点：Pi > 0.62，-1.2 < Zi < 0.95
    n_conn = int(n_points * 0.10)
    pi_conn = np.random.uniform(0.62, 0.76, n_conn)
    zi_conn = np.random.normal(loc=0.05, scale=0.55, size=n_conn)
    # 补充少量下偏连接节点
    zi_conn[-4:] = np.random.uniform(-0.95, -0.45, 4)
    zi_conn = np.clip(zi_conn, -1.15, 0.90)

    # 模块枢纽：Pi < 0.62，Zi > 2.5（少量或临界高值）
    # 网络枢纽：Pi > 0.62，Zi > 2.5（极少）
    n_hub = n_points - n_periph - n_conn
    if n_hub > 0:
        pi_hub = np.random.uniform(0.15, 0.52, n_hub)
        zi_hub = np.random.uniform(2.15, 2.55, n_hub)
    else:
        pi_hub, zi_hub = np.array([]), np.array([])

    return np.concatenate([pi_periph, pi_conn, pi_hub]), \
           np.concatenate([zi_periph, zi_conn, zi_hub])


pi_a, zi_a = generate_zi_pi_data(128, is_treatment=True)
pi_b, zi_b = generate_zi_pi_data(122, is_treatment=False)

# ==================== 创建画布与 GridSpec 版式 ====================
fig = plt.figure(figsize=(13.6, 11.8), dpi=200)
gs = gridspec.GridSpec(
    2, 2, figure=fig,
    height_ratios=[1.08, 1.02],
    width_ratios=[1.0, 1.0],
    wspace=0.23, hspace=0.25,
    left=0.065, right=0.845, top=0.945, bottom=0.065
)

ax_net_a = fig.add_subplot(gs[0, 0])
ax_net_b = fig.add_subplot(gs[0, 1])
ax_zi_pi_a = fig.add_subplot(gs[1, 0])
ax_zi_pi_b = fig.add_subplot(gs[1, 1])

# ==================== 1. 绘制顶部 (a)(b) 共现网络图 ====================
draw_network_subplot(
    ax_net_a, coords_a, unit_ids_a, pos_a, neg_a,
    title_str='(a) 处理组'
)
draw_network_subplot(
    ax_net_b, coords_b, unit_ids_b, pos_b, neg_b,
    title_str='(b) 对照组'
)

# 顶部右侧集成图例：前半部为 8 个节点单元，后半部为正负相关连线
net_legend_handles = []
for u_idx, label in enumerate(NODE_LABELS):
    net_legend_handles.append(
        Line2D([0], [0], marker='o', color='w',
               markerfacecolor=UNIT_COLORS[u_idx],
               markeredgecolor='#2b2b2b', markeredgewidth=0.6,
               markersize=8.2, label=label)
    )
net_legend_handles.extend([
    Line2D([0], [0], color=POS_EDGE_COLOR, lw=1.8, label='正相关'),
    Line2D([0], [0], color=NEG_EDGE_COLOR, lw=1.8, label='负相关')
])

# 放置于右上网络图右侧画布空白安全带，绝不遮挡数据
leg_net = ax_net_b.legend(
    handles=net_legend_handles,
    loc='upper left',
    bbox_to_anchor=(1.03, 1.04),
    frameon=False,
    fontsize=9.5,
    labelspacing=0.72,
    handletextpad=0.65,
    borderaxespad=0.0
)

# ==================== 2. 绘制底部 (c)(d) Zi-Pi 散点图 ====================
def plot_zi_pi(ax, pi_data, zi_data, panel_title):
    """绘制模块内连通度 Zi - 模块间连通度 Pi 拓扑角色图"""
    pi_thresh = 0.62
    zi_thresh = 2.50

    # 分类节点类型
    # 外围节点: Pi < 0.62, Zi < 2.5
    mask_periph = (pi_data < pi_thresh) & (zi_data < zi_thresh)
    # 连接节点: Pi >= 0.62, Zi < 2.5
    mask_conn = (pi_data >= pi_thresh) & (zi_data < zi_thresh)
    # 模块枢纽: Pi < 0.62, Zi >= 2.5
    mask_mod_hub = (pi_data < pi_thresh) & (zi_data >= zi_thresh)
    # 网络枢纽: Pi >= 0.62, Zi >= 2.5
    mask_net_hub = (pi_data >= pi_thresh) & (zi_data >= zi_thresh)

    # 绘制外围节点（灰色钝角方块）
    ax.scatter(
        pi_data[mask_periph], zi_data[mask_periph],
        s=25, marker='s', color='#a8a8a8',
        edgecolors='#8f8f8f', linewidths=0.4, alpha=0.88, zorder=2
    )

    # 绘制连接节点（深红/砖红正三角）
    conn_color = '#b82e2e'
    ax.scatter(
        pi_data[mask_conn], zi_data[mask_conn],
        s=36, marker='^', color=conn_color,
        edgecolors='#5c1414', linewidths=0.45, alpha=0.95, zorder=3
    )

    # 模块枢纽与网络枢纽（如有落入阈值区）
    if np.any(mask_mod_hub):
        ax.scatter(
            pi_data[mask_mod_hub], zi_data[mask_mod_hub],
            s=42, marker='o', color='#3b8c3b',
            edgecolors='#1d4d1d', linewidths=0.5, zorder=4
        )
    if np.any(mask_net_hub):
        ax.scatter(
            pi_data[mask_net_hub], zi_data[mask_net_hub],
            s=48, marker='D', color='#1f1f1f',
            edgecolors='#000000', linewidths=0.5, zorder=4
        )

    # 阈值分割虚线
    ax.axvline(pi_thresh, color='#333333', linestyle='--', linewidth=0.95, zorder=1)
    ax.axhline(zi_thresh, color='#333333', linestyle='--', linewidth=0.95, zorder=1)

    # 坐标轴范围与刻度
    ax.set_xlim(0.0, 1.02)
    ax.set_ylim(-4.1, 3.15)
    ax.set_xticks(np.arange(0.0, 1.01, 0.25))
    ax.set_yticks(np.arange(-4, 4, 1))
    ax.tick_params(axis='both', labelsize=10.5, length=3.5, width=0.8, pad=4)

    ax.set_xlabel('模块间连通度 Pi', fontsize=11.5, fontweight='medium', labelpad=6, color='#111111')
    ax.set_ylabel('模块内连通度 Zi', fontsize=11.5, fontweight='medium', labelpad=6, color='#111111')

    # 仅保留左、下框线，刻度朝内或极简朝向
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_linewidth(0.9)
    ax.spines['bottom'].set_linewidth(0.9)
    ax.tick_params(direction='in', top=False, right=False)

    # 面板角标标题（相对于当前子图坐标系，防重叠）
    ax.text(-0.18, 1.045, panel_title, transform=ax.transAxes,
            fontsize=13, fontweight='bold', va='bottom', ha='left', color='#111111')

    # 四个象限内文字标注（避开散点密集区与边缘）
    ax.text(0.24, 2.96, '模块枢纽', fontsize=10.5, ha='center', va='center', color='#222222')
    ax.text(0.82, 2.96, '网络枢纽', fontsize=10.5, ha='center', va='center', color='#222222')
    ax.text(0.17, -3.68, '外围节点', fontsize=10.5, ha='center', va='center', color='#222222')
    ax.text(0.82, -3.68, '连接节点', fontsize=10.5, ha='center', va='center', color='#222222')

    return mask_periph, mask_conn, mask_mod_hub, mask_net_hub


plot_zi_pi(ax_zi_pi_a, pi_a, zi_a, '(c)')
plot_zi_pi(ax_zi_pi_b, pi_b, zi_b, '(d)')

# 底部右侧 Zi-Pi 图例，置于画布外侧安全区，与上半区图例垂直对齐
zipi_legend_handles = [
    Line2D([0], [0], marker='s', color='w', markerfacecolor='#a8a8a8',
           markeredgecolor='#8f8f8f', markersize=7.5, label='外围节点'),
    Line2D([0], [0], marker='^', color='w', markerfacecolor='#b82e2e',
           markeredgecolor='#5c1414', markersize=8.2, label='连接节点'),
    Line2D([0], [0], marker='o', color='w', markerfacecolor='#3b8c3b',
           markeredgecolor='#1d4d1d', markersize=7.5, label='模块枢纽'),
    Line2D([0], [0], marker='D', color='w', markerfacecolor='#1f1f1f',
           markeredgecolor='#000000', markersize=7.2, label='网络枢纽')
]

leg_zipi = ax_zi_pi_b.legend(
    handles=zipi_legend_handles,
    loc='upper left',
    bbox_to_anchor=(1.03, 0.92),
    frameon=False,
    fontsize=10.2,
    labelspacing=0.85,
    handletextpad=0.65,
    borderaxespad=0.0
)

# ==================== 保存出版级高清图像 ====================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()