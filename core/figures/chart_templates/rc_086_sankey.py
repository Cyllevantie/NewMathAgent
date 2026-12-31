import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.path import Path
import numpy as np

from core.figures.plot_utils import get_palette

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Noto Sans CJK SC", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

PALETTE = get_palette('auto')
np.random.seed(20240517)

# ---------------------------------------------------------
# Palette assignment (live)
# ---------------------------------------------------------
C_FLEET_HEAVY = PALETTE[0]   # 重型柴油车队
C_FLEET_MED   = PALETTE[1]   # 中型混合动力
C_FLEET_LIGHT = PALETTE[2]   # 轻型纯电
C_FLEET_EV    = PALETTE[3]   # 电动微面
C_FLEET_ALT   = PALETTE[4]   # 替代燃料
C_FLEET_EXTRA = PALETTE[5]   # 外包运力

C_COST   = PALETTE[0]
C_TIME   = PALETTE[1]
C_EMIS   = PALETTE[2]
C_UTIL   = PALETTE[3]
C_RELI   = PALETTE[4]
C_FLEX   = PALETTE[5]


def hex_to_rgba(hex_str, alpha=1.0):
    if hex_str is None:
        hex_str = '#888888'
    h = hex_str.lstrip('#')
    if len(h) == 3:
        h = ''.join(ch * 2 for ch in h)
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)) + (alpha,)


def draw_node(ax, x, y_top, y_bot, width, color, label=None, fontsize=9,
              label_side='right', zorder=6):
    height = y_top - y_bot
    rect = patches.Rectangle(
        (x, y_bot), width, height,
        facecolor=color, edgecolor='#334155', linewidth=0.8, zorder=zorder
    )
    ax.add_patch(rect)
    if label:
        cy = 0.5 * (y_top + y_bot)
        if label_side == 'right':
            ax.text(x + width + 0.9, cy, label, va='center', ha='left',
                    fontsize=fontsize, color='#1e293b', zorder=zorder + 3)
        elif label_side == 'left':
            ax.text(x - 0.9, cy, label, va='center', ha='right',
                    fontsize=fontsize, color='#1e293b', zorder=zorder + 3)


def draw_gradient_ribbon(ax, x0, y0_top, y0_bot, x1, y1_top, y1_bot,
                         color0, color1, alpha=0.50, zorder=2, n_pts=180):
    if color0 is None:
        color0 = '#888888'
    if color1 is None:
        color1 = '#888888'
    x_vals = np.linspace(x0, x1, n_pts)
    t = (x_vals - x0) / (x1 - x0 + 1e-12)
    s = 3 * t ** 2 - 2 * t ** 3

    y_top_vals = y0_top + (y1_top - y0_top) * s
    y_bot_vals = y0_bot + (y1_bot - y0_bot) * s

    verts_x = np.concatenate([x_vals, x_vals[::-1]])
    verts_y = np.concatenate([y_top_vals, y_bot_vals[::-1]])
    poly = patches.Polygon(
        np.column_stack([verts_x, verts_y]),
        closed=True, facecolor='none', edgecolor='none', zorder=zorder
    )
    ax.add_patch(poly)

    c0 = np.array(hex_to_rgba(color0))
    c1 = np.array(hex_to_rgba(color1))
    grad = np.linspace(0, 1, 200)
    rgba_img = np.zeros((4, 200, 4))
    for ch in range(3):
        rgba_img[:, :, ch] = (1 - grad[None, :]) * c0[ch] + grad[None, :] * c1[ch]
    rgba_img[:, :, 3] = alpha

    ymin = min(np.min(y_top_vals), np.min(y_bot_vals)) - 0.5
    ymax = max(np.max(y_top_vals), np.max(y_bot_vals)) + 0.5

    im = ax.imshow(rgba_img, extent=[x0, x1, ymin, ymax],
                   aspect='auto', origin='lower', zorder=zorder)
    im.set_clip_path(poly)


# ---------------------------------------------------------
# Figure
# ---------------------------------------------------------
fig, ax = plt.subplots(figsize=(7.2, 4.6), dpi=150)
fig.patch.set_facecolor('#FFFFFF')
ax.set_facecolor('#FFFFFF')
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis('off')

# Column x positions
X1, W1 = 8.0, 1.6
X2, W2 = 36.0, 1.6
X3, W3 = 64.0, 1.6
X4, W4 = 90.0, 1.6

# ---------------------------------------------------------
# Column 1: 车队类型 (出发端)
# ---------------------------------------------------------
c1_spec = [
    ("重型柴油", 98.0, 80.0, C_FLEET_HEAVY),
    ("中型混动", 77.0, 62.0, C_FLEET_MED),
    ("轻型纯电", 59.0, 44.0, C_FLEET_LIGHT),
    ("电动微面", 41.0, 26.0, C_FLEET_EV),
    ("替代燃料", 23.0, 10.0, C_FLEET_ALT),
]
c1_nodes = {}
for name, yt, yb, col in c1_spec:
    c1_nodes[name] = {"y_top": yt, "y_bot": yb, "col": col, "h": yt - yb}
    draw_node(ax, X1, yt, yb, W1, col, label=name, fontsize=9, label_side='left')

# ---------------------------------------------------------
# Column 2: 成本-时效分组
# ---------------------------------------------------------
c2_spec = [
    ("低成本组", 98.0, 66.0, C_COST),
    ("均衡时效组", 62.0, 28.0, C_TIME),
    ("高敏时效组", 24.0, 6.0, C_UTIL),
]
c2_nodes = {}
for name, yt, yb, col in c2_spec:
    c2_nodes[name] = {"y_top": yt, "y_bot": yb, "col": col, "h": yt - yb}
    draw_node(ax, X2, yt, yb, W2, col, label=name, fontsize=9, label_side='right')

# ---------------------------------------------------------
# Column 1 -> Column 2 flows
# ---------------------------------------------------------
c2_cursor = {n: c2_nodes[n]["y_top"] for n in c2_nodes}

flows_12 = {
    "重型柴油": [("低成本组", 0.55), ("均衡时效组", 0.35), ("高敏时效组", 0.10)],
    "中型混动": [("低成本组", 0.30), ("均衡时效组", 0.50), ("高敏时效组", 0.20)],
    "轻型纯电": [("低成本组", 0.20), ("均衡时效组", 0.45), ("高敏时效组", 0.35)],
    "电动微面": [("低成本组", 0.10), ("均衡时效组", 0.40), ("高敏时效组", 0.50)],
    "替代燃料": [("低成本组", 0.45), ("均衡时效组", 0.35), ("高敏时效组", 0.20)],
}

for src, targets in flows_12.items():
    node = c1_nodes[src]
    y = node["y_top"]
    for dst, frac in targets:
        fh = node["h"] * frac
        y0_t = y
        y0_b = y - fh
        y1_t = c2_cursor[dst]
        y1_b = y1_t - fh
        draw_gradient_ribbon(
            ax, X1 + W1, y0_t, y0_b, X2, y1_t, y1_b,
            node["col"], c2_nodes[dst]["col"], alpha=0.50
        )
        c2_cursor[dst] -= fh
        y -= fh

# ---------------------------------------------------------
# Column 3: 配送里程区间
# ---------------------------------------------------------
c3_spec = [
    ("<50 km",   98.0, 78.0, C_EMIS),
    ("50–150 km", 74.0, 46.0, C_RELI),
    ("150–300 km", 42.0, 20.0, C_FLEX),
    (">300 km",   16.0, 4.0,  C_UTIL),
]
c3_nodes = {}
for name, yt, yb, col in c3_spec:
    c3_nodes[name] = {"y_top": yt, "y_bot": yb, "col": col, "h": yt - yb}
    draw_node(ax, X3, yt, yb, W3, col, label=name, fontsize=9, label_side='right')

# ---------------------------------------------------------
# Column 2 -> Column 3 flows
# ---------------------------------------------------------
c3_cursor = {n: c3_nodes[n]["y_top"] for n in c3_nodes}

flows_23 = {
    "低成本组":   [("<50 km", 0.40), ("50–150 km", 0.35), ("150–300 km", 0.20), (">300 km", 0.05)],
    "均衡时效组": [("<50 km", 0.25), ("50–150 km", 0.40), ("150–300 km", 0.25), (">300 km", 0.10)],
    "高敏时效组": [("<50 km", 0.15), ("50–150 km", 0.35), ("150–300 km", 0.35), (">300 km", 0.15)],
}

for src, targets in flows_23.items():
    node = c2_nodes[src]
    y = node["y_top"]
    for dst, frac in targets:
        fh = node["h"] * frac
        y0_t = y
        y0_b = y - fh
        y1_t = c3_cursor[dst]
        y1_b = y1_t - fh
        draw_gradient_ribbon(
            ax, X2 + W2, y0_t, y0_b, X3, y1_t, y1_b,
            node["col"], c3_nodes[dst]["col"], alpha=0.50
        )
        c3_cursor[dst] -= fh
        y -= fh

# ---------------------------------------------------------
# Column 4: 末端指标 (时效灵敏度)
# ---------------------------------------------------------
c4_spec = [
    ("低敏",    98.0, 76.0, C_FLEET_LIGHT),
    ("中敏",    72.0, 44.0, C_FLEET_MED),
    ("高敏",    40.0, 18.0, C_RELI),
    ("极高敏",  14.0, 3.0,  C_FLEET_ALT),
]
c4_nodes = {}
for name, yt, yb, col in c4_spec:
    c4_nodes[name] = {"y_top": yt, "y_bot": yb, "col": col, "h": yt - yb}
    draw_node(ax, X4, yt, yb, W4, col, label=name, fontsize=9, label_side='right')

# ---------------------------------------------------------
# Column 3 -> Column 4 flows
# ---------------------------------------------------------
c4_cursor = {n: c4_nodes[n]["y_top"] for n in c4_nodes}

flows_34 = {
    "<50 km":    [("低敏", 0.50), ("中敏", 0.35), ("高敏", 0.12), ("极高敏", 0.03)],
    "50–150 km": [("低敏", 0.35), ("中敏", 0.40), ("高敏", 0.20), ("极高敏", 0.05)],
    "150–300 km": [("低敏", 0.20), ("中敏", 0.35), ("高敏", 0.30), ("极高敏", 0.15)],
    ">300 km":   [("低敏", 0.10), ("中敏", 0.30), ("高敏", 0.35), ("极高敏", 0.25)],
}

for src, targets in flows_34.items():
    node = c3_nodes[src]
    y = node["y_top"]
    for dst, frac in targets:
        fh = node["h"] * frac
        y0_t = y
        y0_b = y - fh
        y1_t = c4_cursor[dst]
        y1_b = y1_t - fh
        draw_gradient_ribbon(
            ax, X3 + W3, y0_t, y0_b, X4, y1_t, y1_b,
            node["col"], c4_nodes[dst]["col"], alpha=0.50
        )
        c4_cursor[dst] -= fh
        y -= fh

# ---------------------------------------------------------
# Column headers (axis-like, no title)
# ---------------------------------------------------------
header_y = 101.5
ax.text(X1 + W1 / 2, header_y, "车队类型", ha='center', va='bottom',
        fontsize=9, color='#334155', fontweight='bold')
ax.text(X2 + W2 / 2, header_y, "成本–时效分组", ha='center', va='bottom',
        fontsize=9, color='#334155', fontweight='bold')
ax.text(X3 + W3 / 2, header_y, "配送里程", ha='center', va='bottom',
        fontsize=9, color='#334155', fontweight='bold')
ax.text(X4 + W4 / 2, header_y, "时效灵敏度", ha='center', va='bottom',
        fontsize=9, color='#334155', fontweight='bold')

# ---------------------------------------------------------
# Flow proportions note (frameless legend-style, bottom)
# ---------------------------------------------------------
ax.text(50, -4.0,
        "流宽 ∝ 配送订单占比    |    S曲线 = 3t² − 2t³    |    渐变 = 源→目标色",
        ha='center', va='top', fontsize=8, color='#64748b')

fig.tight_layout()
fig.savefig('out.svg', bbox_inches='tight', facecolor='white')