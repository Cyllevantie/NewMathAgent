import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Circle, PathPatch
from matplotlib.path import Path
from matplotlib.gridspec import GridSpec

# ==========================================
# 接口导入与回退保护
# ==========================================
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = [
        "#EB8C86",  # 珊瑚粉红
        "#F3C35A",  # 暖金黄
        "#67AED4",  # 科技蓝
        "#E26D64",  # 深珊瑚红
        "#78679C",  # 紫罗兰灰
        "#86C9B2",  # 薄荷青
    ]
    CMAP = plt.cm.get_cmap("YlGnBu")

if len(PALETTE) < 6:
    base = list(PALETTE)
    fallback = ["#EB8C86", "#F3C35A", "#67AED4", "#E26D64", "#78679C", "#86C9B2"]
    for c in fallback:
        if len(base) >= 6:
            break
        base.append(c)
    PALETTE = base

# ==========================================
# 全局字体与画布设置
# ==========================================
np.random.seed(42)

plt.rcParams['font.sans-serif'] = [
    'Microsoft YaHei', 'SimHei', 'PingFang SC',
    'Noto Sans CJK SC', 'DejaVu Sans'
]
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

# 主色提取（严格取自 PALETTE[0..5]）
C_PINK = PALETTE[0]
C_YELLOW = PALETTE[1]
C_BLUE = PALETTE[2]
C_RED = PALETTE[3]
C_PURPLE = PALETTE[4]
C_MINT = PALETTE[5]

PIE_COLORS = [C_PINK, C_YELLOW, C_BLUE, C_MINT]

# ==========================================
# 创建主画布（左大环 + 右 3x4 矩阵等比例双栏布局）
# ==========================================
fig = plt.figure(figsize=(19.2, 9.8), dpi=150, facecolor='#FFFFFF')

# 左侧大尺寸通路弦图/环图区域（充分占据左半幅全部垂直空间）
ax_circ = fig.add_axes([0.015, 0.025, 0.425, 0.95])
ax_circ.set_aspect('equal')
ax_circ.axis('off')
ax_circ.set_xlim(-2.85, 2.85)
ax_circ.set_ylim(-2.85, 2.85)

# 右侧 3 行 × 4 列共 12 个迷你饼图节点网络子图（显式 GridSpec 留足间距）
gs = GridSpec(
    3, 4,
    figure=fig,
    left=0.455, right=0.985,
    top=0.935, bottom=0.045,
    wspace=0.18, hspace=0.38
)

# ==========================================
# 左侧面板 (a): 通路弦图 (Circos + Chord)
# ==========================================
domains = [
    {
        "name": "甲组",
        "start": 102.0, "end": 222.0,
        "color": C_BLUE,
        "label_angle": 162.0,
        "label_r": 2.42,
        "label_rot": 18,
        "vertical": False
    },
    {
        "name": "乙组",
        "start": 226.0, "end": 336.0,
        "color": C_PINK,
        "label_angle": 281.0,
        "label_r": 2.44,
        "label_rot": -71,
        "vertical": False
    },
    {
        "name": "丙组",
        "start": 340.0, "end": 458.0,
        "color": C_YELLOW,
        "label_angle": 39.0,
        "label_r": 2.42,
        "label_rot": 39,
        "vertical": False
    }
]

# 多层同心弧段轨道半径定义
r_outer = 2.08
w_outer = 0.17

r_heat_out = 1.88
r_heat_in = 1.68

r_track_out = 1.53
r_track_in = 1.43

for dom in domains:
    st, en = dom["start"], dom["end"]
    col = dom["color"]

    # 1. 外圈主粗弧段
    wedge_outer = Wedge(
        (0, 0), r_outer, st, en, width=w_outer,
        facecolor=col, edgecolor='#FFFFFF', linewidth=1.2, alpha=0.96, zorder=5
    )
    ax_circ.add_patch(wedge_outer)

    # 外弧两端分隔白线
    for ang in [st, en]:
        rad = np.deg2rad(ang)
        ax_circ.plot(
            [(r_outer - w_outer) * np.cos(rad), r_outer * np.cos(rad)],
            [(r_outer - w_outer) * np.sin(rad), r_outer * np.sin(rad)],
            color='#FFFFFF', lw=1.0, zorder=6
        )

    # 2. 第二层轨道：底色带 + 密集细分条形码色块
    wedge_bg = Wedge(
        (0, 0), r_heat_out, st, en, width=(r_heat_out - r_heat_in),
        facecolor='#FDF1C6', edgecolor='none', alpha=0.90, zorder=2
    )
    ax_circ.add_patch(wedge_bg)

    step_deg = 2.1
    n_bins = int((en - st) / step_deg)
    edges = np.linspace(st, en, n_bins + 1)
    phase = np.random.uniform(0, 1)
    for i in range(n_bins):
        a1, a2 = edges[i], edges[i + 1]
        if a2 - a1 < 0.35:
            continue
        t_norm = (a1 - st) / (en - st)
        val = 0.48 + 0.36 * np.sin(3.0 * np.pi * t_norm + phase) + np.random.uniform(-0.16, 0.16)
        val = np.clip(val, 0.05, 1.0)
        if val < 0.26:
            c_bin = '#FCE79E'
        elif val < 0.50:
            c_bin = C_YELLOW
        elif val < 0.74:
            c_bin = C_PINK
        else:
            c_bin = C_RED if dom["name"] != "甲组" else C_BLUE
        w_bin = Wedge(
            (0, 0), r_heat_out - 0.015, a1 + 0.12, a2 - 0.12,
            width=(r_heat_out - r_heat_in) - 0.035,
            facecolor=c_bin, edgecolor='none', alpha=0.94, zorder=3
        )
        ax_circ.add_patch(w_bin)

    # 3. 第三层细分刻度内轨
    wedge_tr = Wedge(
        (0, 0), r_track_out, st, en, width=(r_track_out - r_track_in),
        facecolor='#ECEFF6', edgecolor='none', zorder=2
    )
    ax_circ.add_patch(wedge_tr)

    # 细分刻度线
    ang_ticks = np.arange(st + 0.8, en - 0.5, 2.2)
    for ang in ang_ticks:
        rad = np.deg2rad(ang)
        r1 = r_track_in + 0.01
        r2 = r_track_out - 0.01
        ax_circ.plot(
            [r1 * np.cos(rad), r2 * np.cos(rad)],
            [r1 * np.sin(rad), r2 * np.sin(rad)],
            color='#9EA7BA', lw=0.45, alpha=0.75, zorder=3
        )

    # 主刻度线
    ang_major = np.arange(st + 6.0, en - 2.0, 12.0)
    for ang in ang_major:
        rad = np.deg2rad(ang)
        ax_circ.plot(
            [(r_track_in - 0.035) * np.cos(rad), (r_track_out + 0.035) * np.cos(rad)],
            [(r_track_in - 0.035) * np.sin(rad), (r_track_out + 0.035) * np.sin(rad)],
            color='#737D94', lw=0.75, alpha=0.85, zorder=4
        )

    # 外圈标签（沿扇区外侧安全排布，无重叠）
    lrad = np.deg2rad(dom["label_angle"])
    lx = dom["label_r"] * np.cos(lrad)
    ly = dom["label_r"] * np.sin(lrad)
    ax_circ.text(
        lx, ly, dom["name"],
        fontsize=13.5, fontweight='bold', color='#333A48',
        ha='center', va='center', rotation=dom["label_rot"],
        rotation_mode='anchor', zorder=8
    )

# 内部同心参考圆环
for r_ref in [0.42, 0.84, 1.26]:
    circle_ref = Circle(
        (0, 0), r_ref, fill=False, edgecolor='#E6E9F2',
        linewidth=0.75, linestyle='--', alpha=0.80, zorder=1
    )
    ax_circ.add_patch(circle_ref)

# 内部稠密弦图/网络连线生成
r_anchor = 1.38
anchor_points = {}
for dom in domains:
    st, en = dom["start"], dom["end"]
    n_anchor = 14
    angles = np.linspace(st + 3.0, en - 3.0, n_anchor)
    anchor_points[dom["name"]] = angles

rng = np.random.default_rng(42)

def chord_path(a1_deg, a2_deg, r=1.38, ctrl_r=0.26):
    a1 = np.deg2rad(a1_deg)
    a2 = np.deg2rad(a2_deg)
    p1 = np.array([r * np.cos(a1), r * np.sin(a1)])
    p2 = np.array([r * np.cos(a2), r * np.sin(a2)])
    c1 = np.array([ctrl_r * np.cos(a1), ctrl_r * np.sin(a1)])
    c2 = np.array([ctrl_r * np.cos(a2), ctrl_r * np.sin(a2)])
    verts = [p1, c1, c2, p2]
    codes = [Path.MOVETO, Path.CURVE4, Path.CURVE4, Path.CURVE4]
    return Path(verts, codes)

domain_names = ["甲组", "乙组", "丙组"]

# 生成跨域与域内高密度弦线网络
for i in range(3):
    for j in range(i, 3):
        d1, d2 = domain_names[i], domain_names[j]
        a_list_1 = anchor_points[d1]
        a_list_2 = anchor_points[d2]
        n_links = 18 if i != j else 13
        idx1 = rng.choice(len(a_list_1), size=n_links, replace=True)
        idx2 = rng.choice(len(a_list_2), size=n_links, replace=True)
        for k in range(n_links):
            a1 = a_list_1[idx1[k]]
            a2 = a_list_2[idx2[k]]
            path = chord_path(a1, a2, r=r_anchor, ctrl_r=0.24 + rng.uniform(-0.08, 0.14))
            col_edge = C_PURPLE if i == j else (C_PURPLE if i == 0 else C_BLUE)
            patch = PathPatch(
                path, facecolor='none', edgecolor=col_edge,
                lw=0.75 + rng.uniform(0, 0.85),
                alpha=0.22 + rng.uniform(0, 0.22),
                zorder=2
            )
            ax_circ.add_patch(patch)

# 弦线两端小圆点锚点
for dom in domains:
    angles = anchor_points[dom["name"]]
    for a in angles:
        rad = np.deg2rad(a)
        x = r_anchor * np.cos(rad)
        y = r_anchor * np.sin(rad)
        ax_circ.plot(
            x, y, 'o', color=dom["color"], markersize=3.2,
            markeredgecolor='#FFFFFF', markeredgewidth=0.6, zorder=5
        )

# 面板角标 (a)
ax_circ.text(
    -2.72, 2.64, "(a)",
    fontsize=14.5, fontweight='bold', color='#333A48',
    ha='left', va='center', zorder=10
)

# ==========================================
# 右侧面板 (b): 3×4 迷你饼图节点簇网络
# ==========================================
cluster_terms = [
    "突触信号", "细胞投射", "昼夜节律", "囊泡运输",
    "蛋白分解", "纤毛组装", "DNA 损伤", "糖类代谢",
    "核苷酸代谢", "染色质重塑", "营养吸收", "应激反应"
]

# 12 个迷你簇的节点布局与连线拓扑（全部约束在安全坐标范围内，确保标题绝不压住节点）
cluster_specs = [
    # Row 1
    {
        "nodes": [(-0.36, 0.26), (0.30, 0.28), (-0.38, -0.24), (0.04, -0.38), (0.38, -0.12)],
        "edges": [(0, 1), (0, 2), (1, 3), (2, 4), (3, 4)]
    },
    {
        "nodes": [(-0.36, 0.12), (0.02, 0.28), (0.38, 0.04), (-0.08, -0.28)],
        "edges": [(0, 1), (1, 2), (1, 3), (0, 3)]
    },
    {
        "nodes": [(-0.34, 0.28), (0.06, 0.26), (-0.16, -0.08), (0.34, -0.20)],
        "edges": [(0, 1), (0, 2), (1, 3), (2, 3)]
    },
    {
        "nodes": [(-0.36, 0.16), (0.02, 0.22), (0.34, -0.08), (-0.18, -0.28)],
        "edges": [(0, 1), (0, 2), (1, 2), (2, 3)]
    },
    # Row 2
    {
        "nodes": [(-0.38, 0.24), (0.04, 0.30), (0.38, 0.08), (-0.12, -0.26), (0.22, -0.32)],
        "edges": [(0, 2), (1, 2), (2, 3), (1, 3), (3, 4)]
    },
    {
        "nodes": [(-0.34, 0.18), (0.02, 0.14), (0.34, -0.18)],
        "edges": [(0, 1), (1, 2)]
    },
    {
        "nodes": [(-0.32, 0.26), (0.24, 0.26), (-0.28, -0.16), (0.12, -0.16), (0.38, -0.34)],
        "edges": [(0, 2), (0, 3), (1, 3), (2, 4)]
    },
    {
        "nodes": [(-0.36, 0.20), (-0.04, 0.20), (0.28, 0.16), (-0.18, -0.28), (0.16, -0.28), (0.38, 0.36)],
        "edges": [(0, 1), (1, 2), (2, 5), (0, 3), (1, 4), (3, 4)]
    },
    # Row 3
    {
        "nodes": [(-0.36, 0.24), (0.26, 0.26), (-0.32, -0.18), (0.02, -0.32), (0.36, -0.18)],
        "edges": [(0, 1), (0, 2), (1, 4), (2, 3), (3, 4)]
    },
    {
        "nodes": [(-0.38, 0.14), (0.32, 0.20), (-0.04, -0.28)],
        "edges": [(0, 1), (1, 2), (0, 2)]
    },
    {
        "nodes": [(-0.34, 0.26), (0.30, 0.22), (-0.36, -0.22), (0.24, -0.26)],
        "edges": [(0, 1), (0, 2), (1, 3), (2, 3)]
    },
    {
        "nodes": [(-0.36, 0.24), (0.04, 0.26), (0.34, -0.02), (-0.10, -0.30), (0.30, -0.32)],
        "edges": [(0, 1), (1, 2), (2, 4), (3, 4), (0, 3)]
    }
]

# 右上角面板角标 (b)
first_ax_pos = gs[0, 0].get_position(fig)
fig.text(
    first_ax_pos.x0 - 0.015, first_ax_pos.y1 + 0.045, "(b)",
    fontsize=14.5, fontweight='bold', color='#333A48',
    ha='left', va='center'
)

# 逐格绘制 12 个迷你饼图网络子图
pie_radius = 0.155
pie_ratios_list = [
    [0.38, 0.28, 0.20, 0.14],
    [0.26, 0.36, 0.24, 0.14],
    [0.42, 0.22, 0.22, 0.14],
    [0.30, 0.30, 0.24, 0.16],
    [0.24, 0.32, 0.28, 0.16],
    [0.35, 0.35, 0.18, 0.12],
    [0.28, 0.26, 0.30, 0.16],
    [0.32, 0.38, 0.18, 0.12],
    [0.36, 0.24, 0.24, 0.16],
    [0.25, 0.40, 0.20, 0.15],
    [0.30, 0.28, 0.26, 0.16],
    [0.34, 0.26, 0.24, 0.16],
]

for idx, term in enumerate(cluster_terms):
    row = idx // 4
    col_idx = idx % 4
    ax_sub = fig.add_subplot(gs[row, col_idx])
    ax_sub.set_aspect('equal')
    ax_sub.axis('off')
    ax_sub.set_xlim(-0.78, 0.78)
    ax_sub.set_ylim(-0.78, 0.82)

    # 子图标题置于正上方，留足 pad，严禁压住下方节点
    ax_sub.text(
        0.0, 0.72, term,
        fontsize=11.5, fontweight='bold', color='#2E3440',
        ha='center', va='center', zorder=10
    )

    spec = cluster_specs[idx]
    nodes = spec["nodes"]
    edges = spec["edges"]

    # 绘制簇内底层灰色连接线
    for u, v in edges:
        x1, y1 = nodes[u]
        x2, y2 = nodes[v]
        ax_sub.plot(
            [x1, x2], [y1, y2],
            color='#B8C0D0', lw=1.3, alpha=0.85, zorder=1
        )

    # 绘制各节点迷你饼图
    ratios = pie_ratios_list[idx]
    for n_i, (nx, ny) in enumerate(nodes):
        # 微调旋转角使各节点视觉自然
        theta1 = (n_i * 37 + idx * 23) % 360
        ratios_norm = np.array(ratios, dtype=float)
        ratios_norm = ratios_norm / ratios_norm.sum()

        # 使用非零比例循环分配主色
        active_colors = [PIE_COLORS[(n_i + c) % len(PIE_COLORS)] for c in range(len(ratios_norm))]
        start_ang = theta1
        for frac, pcol in zip(ratios_norm, active_colors):
            sweep = 360.0 * frac
            if sweep < 0.5:
                continue
            wedge = Wedge(
                (nx, ny), pie_radius, start_ang, start_ang + sweep,
                facecolor=pcol, edgecolor='#FFFFFF', linewidth=0.55, zorder=3
            )
            ax_sub.add_patch(wedge)
            start_ang += sweep

        # 外描边细环保证精致度
        circ_border = Circle(
            (nx, ny), pie_radius, fill=False,
            edgecolor='#FFFFFF', linewidth=0.4, zorder=4
        )
        ax_sub.add_patch(circ_border)

# 保存输出
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")