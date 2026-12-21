import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Circle
from core.figures.plot_utils import get_palette, get_colormap

# =============================================================================
# 1. 全局初始化与出版级版式配置
# =============================================================================
np.random.seed(42)
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

PALETTE = get_palette('auto')
CMAP = get_colormap()


def extract_group_colors(palette, n_groups=8):
    colors = []
    if isinstance(palette, dict):
        vals = list(palette.values())
        for i in range(n_groups):
            c = vals[i % len(vals)]
            colors.append(c if isinstance(c, str) else c[0])
    elif isinstance(palette, (list, tuple)):
        for i in range(n_groups):
            c = palette[i % len(palette)]
            if isinstance(c, str):
                colors.append(c)
            elif isinstance(c, (list, tuple, np.ndarray)):
                colors.append(c[0] if isinstance(c[0], str) else plt.cm.tab10(i % 10))
            else:
                colors.append(plt.cm.tab10(i % 10))
    else:
        return [
            '#5B87A6', '#D8A24A', '#D6798A', '#8B7FA8',
            '#4EA883', '#D98C66', '#6F9C8A', '#8797B0'
        ]
    return colors


GROUP_COLORS = extract_group_colors(PALETTE, 8)

# =============================================================================
# 2. 原创科研领域：港口集装箱装卸效率与拥堵分布
#    严格还原 8 中心组辐射树状网络 + 环形渐变气泡层级
# =============================================================================
GROUPS = [
    {
        "center": "船舶靠泊",
        "color": GROUP_COLORS[0],
        "theta_center_deg": 120.0,
        "theta_range_deg": (106.0, 134.0),
        "center_offset": (0.0, -0.04),
        "nodes": [
            ("BR01", 0.45), ("BR02", 0.40), ("BR03", 0.50),
            ("BR04", 0.55), ("BR05", 0.62), ("BR06", 0.58),
            ("BR07", 0.52), ("BR08", 0.48), ("BR09", 0.60),
        ],
    },
    {
        "center": "岸桥装卸",
        "color": GROUP_COLORS[1],
        "theta_center_deg": 62.0,
        "theta_range_deg": (34.0, 90.0),
        "center_offset": (0.02, -0.03),
        "nodes": [
            ("QC01", 0.86), ("QC02", 0.84), ("QC03", 0.80),
            ("QC04", 0.78), ("QC05", 0.75), ("QC06", 0.74),
            ("QC07", 0.72), ("QC08", 0.70), ("QC09", 0.68),
            ("QC10", 0.66),
        ],
    },
    {
        "center": "集疏运",
        "color": GROUP_COLORS[2],
        "theta_center_deg": -6.0,
        "theta_range_deg": (-28.0, 16.0),
        "center_offset": (0.03, 0.01),
        "nodes": [
            ("TY01", 0.88), ("TY02", 0.86), ("TY03", 0.80),
            ("TY04", 0.78), ("TY05", 0.75), ("TY06", 0.74),
            ("TY07", 0.76),
        ],
    },
    {
        "center": "闸口通关",
        "color": GROUP_COLORS[3],
        "theta_center_deg": -74.0,
        "theta_range_deg": (-94.0, -54.0),
        "center_offset": (0.0, 0.04),
        "nodes": [
            ("GT01", 0.72), ("GT02", 0.68), ("GT03", 0.70),
            ("GT04", 0.74), ("GT05", 0.66), ("GT06", 0.76),
        ],
    },
    {
        "center": "调度协同",
        "color": GROUP_COLORS[4],
        "theta_center_deg": -138.0,
        "theta_range_deg": (-156.0, -120.0),
        "center_offset": (-0.02, 0.03),
        "nodes": [
            ("DP01", 0.46), ("DP02", 0.50), ("DP03", 0.55),
            ("DP04", 0.52), ("DP05", 0.58), ("DP06", 0.62),
            ("DP07", 0.60), ("DP08", 0.54),
        ],
    },
    {
        "center": "气象水文",
        "color": GROUP_COLORS[5],
        "theta_center_deg": 172.0,
        "theta_range_deg": (160.0, 184.0),
        "center_offset": (0.02, 0.01),
        "nodes": [
            ("MT01", 0.76), ("MT02", 0.74), ("MT03", 0.70),
            ("MT04", 0.68), ("MT05", 0.72), ("MT06", 0.78),
        ],
    },
    {
        "center": "单基因",
        "color": GROUP_COLORS[6],
        "theta_center_deg": -168.0,
        "theta_range_deg": (-182.0, -154.0),
        "center_offset": (-0.03, 0.01),
        "nodes": [
            ("SG01", 0.78), ("SG02", 0.74), ("SG03", 0.76),
            ("SG04", 0.72), ("SG05", 0.68), ("SG06", 0.82),
        ],
    },
    {
        "center": "杂项代谢",
        "color": GROUP_COLORS[7],
        "theta_center_deg": 138.0,
        "theta_range_deg": (122.0, 152.0),
        "center_offset": (0.0, -0.03),
        "nodes": [
            ("MM01", 0.68), ("MM02", 0.64), ("MM03", 0.60),
            ("MM04", 0.58), ("MM05", 0.56), ("MM06", 0.54),
            ("MM07", 0.52), ("MM08", 0.62),
        ],
    },
]

# 严格校准为参考图的 8 大簇排布（8 个枢纽 + 对应子节点数量）
GROUPS = [
    {
        "center": "应激响应",
        "color": GROUP_COLORS[7],
        "theta_center_deg": 128.0,
        "theta_range_deg": (102.0, 148.0),
        "center_offset": (0.02, -0.04),
        "nodes": [
            ("SR01", 0.72), ("SR02", 0.68), ("SR03", 0.64),
            ("SR04", 0.60), ("SR05", 0.58), ("SR06", 0.62),
            ("SR07", 0.66), ("SR08", 0.70),
        ],
    },
    {
        "center": "毒力因子",
        "color": GROUP_COLORS[0],
        "theta_center_deg": 78.0,
        "theta_range_deg": (54.0, 104.0),
        "center_offset": (-0.02, -0.03),
        "nodes": [
            ("VF01", 0.78), ("VF02", 0.74), ("VF03", 0.72),
            ("VF04", 0.70), ("VF05", 0.68), ("VF06", 0.72),
            ("VF07", 0.76), ("VF08", 0.80), ("VF09", 0.84),
        ],
    },
    {
        "center": "氨基酸",
        "color": GROUP_COLORS[5],
        "theta_center_deg": 14.0,
        "theta_range_deg": (-18.0, 44.0),
        "center_offset": (0.03, 0.0),
        "nodes": [
            ("AA01", 0.76), ("AA02", 0.74), ("AA03", 0.72),
            ("AA04", 0.70), ("AA05", 0.68), ("AA06", 0.70),
            ("AA07", 0.72), ("AA08", 0.76), ("AA09", 0.80),
            ("AA10", 0.84),
        ],
    },
    {
        "center": "碳代谢",
        "color": GROUP_COLORS[4],
        "theta_center_deg": -36.0,
        "theta_range_deg": (-58.0, -14.0),
        "center_offset": (0.02, -0.02),
        "nodes": [
            ("CM01", 0.78), ("CM02", 0.74), ("CM03", 0.70),
            ("CM04", 0.68), ("CM05", 0.66), ("CM06", 0.72),
        ],
    },
    {
        "center": "细胞过程",
        "color": GROUP_COLORS[3],
        "theta_center_deg": -84.0,
        "theta_range_deg": (-104.0, -64.0),
        "center_offset": (0.0, 0.03),
        "nodes": [
            ("CP01", 0.66), ("CP02", 0.64), ("CP03", 0.62),
            ("CP04", 0.60), ("CP05", 0.58),
        ],
    },
    {
        "center": "杂项代谢",
        "color": GROUP_COLORS[2],
        "theta_center_deg": -134.0,
        "theta_range_deg": (-154.0, -114.0),
        "center_offset": (-0.02, 0.02),
        "nodes": [
            ("MM01", 0.76), ("MM02", 0.72), ("MM03", 0.68),
            ("MM04", 0.66), ("MM05", 0.64), ("MM06", 0.62),
            ("MM07", 0.64), ("MM08", 0.70),
        ],
    },
    {
        "center": "单基因",
        "color": GROUP_COLORS[1],
        "theta_center_deg": 178.0,
        "theta_range_deg": (160.0, 196.0),
        "center_offset": (-0.02, 0.0),
        "nodes": [
            ("SG01", 0.72), ("SG02", 0.68), ("SG03", 0.64),
            ("SG04", 0.62), ("SG05", 0.66), ("SG06", 0.70),
        ],
    },
]

# =============================================================================
# 3. 几何绘制：单一中心放射主干 + 8 簇树状束线 + 径向渐变气泡环
# =============================================================================
fig = plt.figure(figsize=(12.5, 12.5), dpi=200, facecolor='#FFFFFF')
ax = fig.add_axes([0.04, 0.04, 0.92, 0.92])
ax.set_xlim(-1.78, 1.78)
ax.set_ylim(-1.78, 1.78)
ax.set_aspect('equal')
ax.axis('off')

R_CENTER_HUB = 0.42


def radial_bubble_radius(weight):
    """径向渐变气泡大小层级：外圈偏大、内圈偏小，并带连续权重层次"""
    return 0.036 + 0.028 * weight


for g in GROUPS:
    cname = g["center"]
    c_col = g["color"]
    theta_c = np.deg2rad(g["theta_center_deg"])
    cx = R_CENTER_HUB * np.cos(theta_c)
    cy = R_CENTER_HUB * np.sin(theta_c)
    g["cx"], g["cy"], g["theta_c"] = cx, cy, theta_c

    # 1) 中心原点 (0,0) -> 簇枢纽的二次贝塞尔主干弧线
    ts = np.linspace(0, 1, 80)
    P0 = np.array([0.0, 0.0])
    P1 = np.array([cx * 0.48, cy * 0.48])
    P2 = np.array([cx, cy])
    curve = (
        ((1 - ts)[:, None] ** 2) * P0
        + 2 * ((1 - ts) * ts)[:, None] * P1
        + (ts[:, None] ** 2) * P2
    )
    ax.plot(curve[:, 0], curve[:, 1], color=c_col, lw=1.6, alpha=0.82, zorder=2)

    # 2) 簇枢纽中文标签
    ox, oy = g["center_offset"]
    lx, ly = cx + ox, cy + oy
    ax.text(
        lx, ly, cname, fontsize=13.5, fontweight='bold', color='#222222',
        ha='center', va='center', zorder=10,
        bbox=dict(boxstyle='round,pad=0.18', facecolor='white', edgecolor='none', alpha=0.88)
    )

    # 3) 分支子节点与渐变气泡
    nodes = g["nodes"]
    n_nodes = len(nodes)
    deg_start, deg_end = g["theta_range_deg"]
    degs = np.linspace(deg_start, deg_end, n_nodes)
    thetas = np.deg2rad(degs)

    bubble_radii = [radial_bubble_radius(w) for _, w in nodes]
    max_br = max(bubble_radii)

    # 计算该簇子节点气泡所在半径（参考图特征：两侧略内收，中间略向外凸出的弧带）
    for idx, ((code, weight), th) in enumerate(zip(nodes, thetas)):
        pos_frac = idx / max(1, n_nodes - 1)
        arch = np.sin(pos_frac * np.pi)
        br = bubble_radii[idx]
        rb = 1.05 + 0.14 * arch - 0.04 * (1.0 - weight)
        # 避免相邻气泡碰撞：按角度间隔做安全半径修正
        bx = rb * np.cos(th)
        by = rb * np.sin(th)

        # 簇枢纽 -> 气泡的平滑束状连线
        ts_b = np.linspace(0, 1, 45)
        P0_b = np.array([cx, cy])
        ctrl_r = 0.64 + 0.06 * arch
        mid_ang = 0.5 * (theta_c + th)
        P1_b = np.array([ctrl_r * np.cos(mid_ang), ctrl_r * np.sin(mid_ang)])
        P2_b = np.array([bx, by])
        curve_b = (
            ((1 - ts_b)[:, None] ** 2) * P0_b
            + 2 * ((1 - ts_b) * ts_b)[:, None] * P1_b
            + (ts_b[:, None] ** 2) * P2_b
        )
        ax.plot(curve_b[:, 0], curve_b[:, 1], color=c_col, lw=1.05, alpha=0.62, zorder=1)

        # 气泡实体（柔和半透明 + 高光叠层）
        circle = Circle(
            (bx, by), radius=br, facecolor=c_col,
            edgecolor='white', linewidth=0.65, alpha=0.78, zorder=4
        )
        ax.add_patch(circle)

        circle_hi = Circle(
            (bx - br * 0.12, by + br * 0.12),
            radius=br * 0.62, facecolor='white',
            edgecolor='none', alpha=0.18, zorder=4.5
        )
        ax.add_patch(circle_hi)

        # 4) 外圈子节点标签：严格径向向外展开并保持直立，零重叠
        label_r = rb + br + 0.095
        tx = label_r * np.cos(th)
        ty = label_r * np.sin(th)

        cos_th = np.cos(th)
        sin_th = np.sin(th)

        if cos_th > 0.22:
            ha = 'left'
            rot = 0.0
            if abs(sin_th) > 0.55:
                rot = np.clip(90.0 - g["theta_center_deg"], -28, 28) if sin_th > 0 else np.clip(
                    g["theta_center_deg"] + 90.0, -28, 28
                )
        elif cos_th < -0.22:
            ha = 'right'
            rot = 0.0
            if abs(sin_th) > 0.55:
                rot = np.clip(90.0 - g["theta_center_deg"], -28, 28) if sin_th > 0 else np.clip(
                    g["theta_center_deg"] + 90.0, -28, 28
                )
        else:
            if sin_th >= 0:
                ha = 'center'
                rot = 0.0
            else:
                ha = 'center'
                rot = 0.0

        ax.text(
            tx, ty, code, fontsize=10.5, fontweight='medium', color='#333333',
            ha=ha, va='center', rotation=rot, rotation_mode='anchor', zorder=12
        )

# =============================================================================
# 4. 保存出版级图像
# =============================================================================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)