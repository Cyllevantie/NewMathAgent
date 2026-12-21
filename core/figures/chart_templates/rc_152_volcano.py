import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from matplotlib.colors import Normalize
from core.figures.plot_utils import get_palette, get_colormap

# ============================================================
# 全局随机种子与出版级字体配置
# ============================================================
np.random.seed(42)
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# 原生动态配色接口
PALETTE = get_palette('auto')
CMAP = get_colormap()

COL_UP = PALETTE[0]      # 增益/上调主色
COL_DOWN = PALETTE[1]    # 亏损/下调主色
COL_EDGE = '#334455'
COL_LINE = '#7a8a9a'

# ============================================================
# 画布与版式骨架：左侧火山图 + 左中圆环富集网络 + 右侧火山图 + 右侧机理网络圆簇 + 图例
# ============================================================
fig = plt.figure(figsize=(16.5, 6.4), dpi=200, facecolor='#FFFFFF')

# 顶部双粉色结构条（严格对应两个主区域）
rect_left = Rectangle(
    (0.055, 0.878), 0.505, 0.046,
    transform=fig.transFigure, facecolor='#eeb5b5',
    edgecolor='#d99a9a', lw=0.6, zorder=2, clip_on=False
)
rect_right = Rectangle(
    (0.605, 0.878), 0.365, 0.046,
    transform=fig.transFigure, facecolor='#eeb5b5',
    edgecolor='#d99a9a', lw=0.6, zorder=2, clip_on=False
)
fig.add_artist(rect_left)
fig.add_artist(rect_right)

fig.text(0.185, 0.901, '内皮细胞', ha='center', va='center',
         fontsize=11.5, color='#1a1a1a', fontweight='medium', zorder=3)
fig.text(0.415, 0.901, '内皮细胞', ha='center', va='center',
         fontsize=11.5, color='#1a1a1a', fontweight='medium', zorder=3)
fig.text(0.787, 0.901, '尾流损失与增益机理模块', ha='center', va='center',
         fontsize=11.5, color='#1a1a1a', fontweight='medium', zorder=3)

# ============================================================
# 1. 左侧主面板：火山图 (Volcano Plot)
# ============================================================
ax_vol = fig.add_axes([0.055, 0.175, 0.195, 0.635])
ax_vol.set_facecolor('#FFFFFF')

# --- 合成上调/发电增益特征点 ---
n_up1 = 360
n_up2 = 160
x_up = np.concatenate([
    np.random.gamma(shape=2.0, scale=45, size=n_up1),
    np.random.uniform(150, 342, size=n_up2)
])
x_up = np.clip(x_up, 2.0, 345.0)

y_low_up = 0.16 + 0.66 * np.log1p(x_up / 10.5)
y_high_up = 0.72 + 0.88 * np.log1p(x_up / 8.2)
t_up = np.random.beta(1.35, 1.85, size=len(x_up))
y_up = y_low_up + (y_high_up - y_low_up) * t_up + np.random.normal(0, 0.04, size=len(x_up))
y_up = np.clip(y_up, 0.08, 3.50)

# --- 合成下调/尾流亏损特征点 ---
n_down1 = 240
n_down2 = 95
x_down = np.concatenate([
    np.random.gamma(shape=1.45, scale=21, size=n_down1),
    np.random.uniform(55, 210, size=n_down2)
])
x_down = np.clip(x_down, 2.0, 212.0)

y_low_dn = -0.24 - 1.18 * (1.0 - np.exp(-x_down / 25.0)) - 0.055 * np.sin(x_down / 38.0)
y_high_dn = -0.08 - 0.54 * (1.0 - np.exp(-x_down / 17.0)) - 0.20 * (x_down / 212.0)
y_high_dn = np.maximum(y_high_dn, y_low_dn + 0.05)
t_dn = np.random.beta(1.25, 1.45, size=len(x_down))
y_down = y_low_dn + (y_high_dn - y_low_dn) * t_dn + np.random.normal(0, 0.025, size=len(x_down))
y_down = np.clip(y_down, -1.46, -0.04)

# 四个指定标注点（精准锚定于左下散点区）
special_pts = np.array([
    [45.0,  -1.08],
    [78.0,  -1.18],
    [132.0, -1.28],
    [168.0, -1.35],
])
x_down = np.concatenate([x_down, special_pts[:, 0]])
y_down = np.concatenate([y_down, special_pts[:, 1]])

# 绘制散点
ax_vol.scatter(x_down, y_down, s=13, color=COL_DOWN, edgecolors='none', alpha=0.92, zorder=3)
ax_vol.scatter(x_up, y_up, s=13, color=COL_UP, edgecolors='none', alpha=0.92, zorder=3)

# 零重叠标注与引线（严格置于点群上方空白区，杜绝交叉与重叠）
annotations = [
    ('Gene1457', (55.0,  -0.42), (50.0,  -0.75), (45.0,  -1.08)),
    ('Gene2628', (88.0,  -0.52), (83.0,  -0.85), (78.0,  -1.18)),
    ('Gene2433', (142.0, -0.85), (137.0, -1.06), (132.0, -1.28)),
    ('Gene2598', (176.0, -1.02), (172.0, -1.18), (168.0, -1.35)),
]

for label, text_xy, elbow_xy, target_xy in annotations:
    ax_vol.plot(
        [elbow_xy[0], target_xy[0]],
        [elbow_xy[1], target_xy[1]],
        color=COL_LINE, lw=0.85, ls='-', zorder=4
    )
    ax_vol.scatter([target_xy[0]], [target_xy[1]], s=18, color=COL_DOWN,
                   edgecolor='#223344', linewidth=0.5, zorder=5)
    ax_vol.text(
        text_xy[0], text_xy[1], label,
        fontsize=8.8, color='#1f2d3d', ha='left', va='center', zorder=6,
        bbox=dict(boxstyle='round,pad=0.12', facecolor='white', edgecolor='none', alpha=0.85)
    )

ax_vol.set_xlim(-8, 330)
ax_vol.set_ylim(-1.62, 3.82)
ax_vol.set_xticks([0, 100, 200, 300])
ax_vol.set_yticks([-1, 0, 1, 2, 3])
ax_vol.tick_params(axis='both', which='major', labelsize=10.0, length=3.5,
                   width=0.9, colors='#333333', direction='out')

ax_vol.set_xlabel(r'$-\log_{10}\ \mathrm{FDR}$', fontsize=11.0, color='#222222', labelpad=5)
ax_vol.set_ylabel(r'$\log_{2}\mathrm{FC}$', fontsize=11.0, color='#222222', labelpad=5)

ax_vol.spines['top'].set_visible(False)
ax_vol.spines['right'].set_visible(False)
ax_vol.spines['left'].set_color('#555555')
ax_vol.spines['bottom'].set_color('#555555')
ax_vol.spines['left'].set_linewidth(1.0)
ax_vol.spines['bottom'].set_linewidth(1.0)

# ============================================================
# 2. 左中面板：2x3 嵌套圆圈富集网络 (DNA修复、细胞周期、蛋白转运、RNA加工、血管生成、免疫应答)
# ============================================================
enrich_titles = [
    'DNA修复', '细胞周期', '蛋白转运',
    'RNA加工', '血管生成', '免疫应答'
]

# 每个圆内网络的定制参数：(节点数, 聚集半径, 颜色基准值, 节点大小分布)
enrich_specs = [
    (11, 0.55, 14.0, (35, 110)),  # DNA修复：浅蓝中密
    (14, 0.42, 22.0, (45, 135)),  # 细胞周期：深蓝核心紧密
    (10, 0.58, 5.0,  (35, 110)),  # 蛋白转运：浅白蓝分散
    (11, 0.56, 12.0, (40, 120)),  # RNA加工：浅蓝
    (10, 0.44, 16.0, (40, 115)),  # 血管生成：中蓝核心簇
    (9,  0.38, 10.0, (45, 120)),  # 免疫应答：偏右下中蓝密簇
]

col_ex = [0.285, 0.365, 0.445]
row_ey = [0.545, 0.175]
w_circle = 0.072
h_circle = w_circle * (16.5 / 6.4)

norm_p = Normalize(vmin=0.0, vmax=22.0)

for idx, (title, spec) in enumerate(zip(enrich_titles, enrich_specs)):
    row = idx // 3
    col = idx % 3

    ax_en = fig.add_axes([col_ex[col], row_ey[row], w_circle, h_circle])
    ax_en.set_facecolor('#FFFFFF')
    ax_en.set_xlim(-1.25, 1.25)
    ax_en.set_ylim(-1.25, 1.25)
    ax_en.set_aspect('equal')
    ax_en.axis('off')

    # 外圈包围圆
    outer_circle = Circle((0, 0), 1.04, facecolor='none',
                          edgecolor='#9aa5b1', lw=0.9, zorder=1)
    ax_en.add_patch(outer_circle)

    n_nodes, radius, c_mean, (s_min, s_max) = spec

    # 生成节点坐标（针对最后两个模块做偏置以还原不对称空间拓扑）
    angles = np.linspace(0, 2 * np.pi, n_nodes, endpoint=False) + np.random.uniform(-0.18, 0.18, n_nodes)
    rad = radius * np.sqrt(np.random.uniform(0.08, 1.0, n_nodes))
    ox, oy = 0.0, 0.0
    if idx == 4:      # 血管生成偏左下
        ox, oy = -0.12, -0.18
    elif idx == 5:    # 免疫应答偏右下
        ox, oy = 0.12, -0.15

    nx = ox + rad * np.cos(angles)
    ny = oy + rad * np.sin(angles)

    # 节点颜色与大小
    node_val = np.clip(c_mean + np.random.uniform(-3.5, 3.5, n_nodes), 0.0, 22.0)
    node_colors = CMAP(norm_p(node_val))
    node_sizes = np.random.uniform(s_min, s_max, n_nodes)

    # 内部连线
    for i in range(n_nodes):
        dists = np.hypot(nx - nx[i], ny - ny[i])
        order = np.argsort(dists)
        for j in order[1:3]:
            ax_en.plot([nx[i], nx[j]], [ny[i], ny[j]],
                       color='#aab4be', lw=0.65, alpha=0.75, zorder=2)

    ax_en.scatter(nx, ny, s=node_sizes, c=node_colors,
                  edgecolors=COL_EDGE, linewidths=0.55, zorder=3)

    ax_en.set_title(title, fontsize=9.8, color='#222222', pad=3.0)

# ============================================================
# 3. 左中图例区：基因数圆点大小 + -log10 P 色标
# ============================================================
ax_leg_left = fig.add_axes([0.525, 0.42, 0.072, 0.34])
ax_leg_left.axis('off')
ax_leg_left.set_xlim(0, 1)
ax_leg_left.set_ylim(0, 1)

ax_leg_left.text(0.0, 0.96, '基因数', fontsize=9.5, color='#222222', ha='left', va='top')
for y_pos, sz, lab in zip([0.72, 0.52, 0.32], [45, 85, 130], ['25', '45', '65']):
    ax_leg_left.scatter([0.24], [y_pos], s=sz, facecolor='#d0d7de',
                        edgecolors=COL_EDGE, linewidths=0.6)
    ax_leg_left.text(0.55, y_pos, lab, fontsize=8.8, color='#333333', va='center', ha='left')

ax_cb_left = fig.add_axes([0.525, 0.20, 0.016, 0.17])
cbar_l = plt.colorbar(
    plt.cm.ScalarMappable(norm=norm_p, cmap=CMAP),
    cax=ax_cb_left
)
cbar_l.set_ticks([0, 10, 20])
cbar_l.ax.tick_params(labelsize=8.0, length=2.0, width=0.6, colors='#333333')
cbar_l.outline.set_linewidth(0.5)
cbar_l.outline.set_edgecolor('#9aa5b1')
cbar_l.set_label(r'$-\log_{10}\ \mathrm{P}$', fontsize=8.6, color='#222222', labelpad=4)

# ============================================================
# 4. 右侧火山图 (海上风电场尾流分异)
# ============================================================
ax_vol_r = fig.add_axes([0.605, 0.175, 0.220, 0.635])
ax_vol_r.set_facecolor('#FFFFFF')

# 上调/高发电增益点（天青色/蓝色系，取自ALETTE[0]）
x_r_up = np.concatenate([
    np.random.gamma(shape=2.0, scale=45, size=380),
    np.random.uniform(150, 340, size=160)
])
x_r_up = np.clip(x_r_up, 4.0, 342.0)
y_r_up = 0.85 + 0.88 * np.log1p(x_r_up / 8.5) + np.random.normal(0, 0.11, size=len(x_r_up))
y_r_up = np.clip(y_r_up, 0.55, 3.50)

# 下调/尾流亏损点（橙色系，取自PALETTE[1]）
x_r_dn = np.concatenate([
    np.random.gamma(shape=1.5, scale=24, size=260),
    np.random.uniform(60, 225, size=100)
])
x_r_dn = np.clip(x_r_dn, 4.0, 226.0)
y_r_dn = -1.15 - 0.38 * (1.0 - np.exp(-x_r_dn / 30.0)) + np.random.normal(0, 0.05, size=len(x_r_dn))
y_r_dn = np.clip(y_r_dn, -1.62, -0.65)

# 四个标注点（位于下支橙色点群上沿，引线与文字零重叠）
pts_r = np.array([
    [48.0,  -0.82],
    [84.0,  -0.96],
    [128.0, -1.08],
    [172.0, -1.20],
])
x_r_dn = np.concatenate([x_r_dn, pts_r[:, 0]])
y_r_dn = np.concatenate([y_r_dn, pts_r[:, 1]])

ax_vol_r.scatter(x_r_dn, y_r_dn, s=13, color=PALETTE[1], edgecolors='none', alpha=0.92, zorder=3)
ax_vol_r.scatter(x_r_up, y_r_up, s=13, color=PALETTE[0], edgecolors='none', alpha=0.92, zorder=3)

annotations_r = [
    ('T-1457', (38.0,  -0.35), (44.0,  -0.62), (48.0,  -0.82)),
    ('T-2628', (74.0,  -0.52), (80.0,  -0.78), (84.0,  -0.96)),
    ('T-2433', (122.0, -0.78), (126.0, -0.96), (128.0, -1.08)),
    ('T-2598', (166.0, -0.96), (170.0, -1.12), (172.0, -1.20)),
]

for label, text_xy, elbow_xy, target_xy in annotations_r:
    ax_vol_r.plot(
        [elbow_xy[0], target_xy[0]],
        [elbow_xy[1], target_xy[1]],
        color=COL_LINE, lw=0.8, ls='-', zorder=4
    )
    ax_vol_r.scatter([target_xy[0]], [target_xy[1]], s=16, color=PALETTE[1],
                     edgecolor='#223344', linewidth=0.45, zorder=5)
    ax_vol_r.text(
        text_xy[0], text_xy[1], label,
        fontsize=7.8, color='#1f2d3d', ha='left', va='center', zorder=6,
        bbox=dict(boxstyle='round,pad=0.10', facecolor='white', edgecolor='none', alpha=0.82)
    )

ax_vol_r.set_xlim(-10, 345)
ax_vol_r.set_ylim(-1.75, 3.85)
ax_vol_r.set_xticks([0, 100, 200, 300])
ax_vol_r.set_yticks([-1, 0, 1, 2, 3])
ax_vol_r.tick_params(axis='both', which='major', labelsize=9.8, length=3.5,
                     width=0.9, colors='#333333', direction='out')

ax_vol_r.set_xlabel(r'$-\log_{10}\ \mathrm{FDR}$', fontsize=10.8, color='#222222', labelpad=5)
ax_vol_r.set_ylabel(r'$\log_{2}\ \mathrm{FC}$', fontsize=10.8, color='#222222', labelpad=5)

ax_vol_r.spines['top'].set_visible(False)
ax_vol_r.spines['right'].set_visible(False)
ax_vol_r.spines['left'].set_color('#555555')
ax_vol_r.spines['bottom'].set_color('#555555')
ax_vol_r.spines['left'].set_linewidth(1.0)
ax_vol_r.spines['bottom'].set_linewidth(1.0)

# ============================================================
# 5. 右侧 2x3 尾流损失与增益机理模块网络圆簇
# ============================================================
module_titles = [
    '尾流亏损', '湍流掺混', '偏航偏转',
    '阵列布局', '功率增益', '气象修正'
]

cluster_specs = [
    (12, 0.65, 5.0,  4.0),   # 尾流亏损：浅蓝分散
    (13, 0.36, 18.0, 4.0),   # 湍流掺混：暖色致密核心
    (12, 0.62, 6.5,  4.5),   # 偏航偏转：浅蓝分散
    (13, 0.66, 3.5,  3.5),   # 阵列布局：浅灰蓝环状
    (11, 0.42, 9.0,  4.5),   # 功率增益：中浅蓝紧簇
    (10, 0.44, 10.0, 4.5),   # 气象修正：中蓝斜簇
]

col_rx = [0.855, 0.945, 1.035]
row_ry = [0.545, 0.175]
w_rnet = 0.075
h_rnet = w_rnet * (16.5 / 6.4)

norm_p_r = Normalize(vmin=0.0, vmax=20.0)

for idx, (title, spec) in enumerate(zip(module_titles, cluster_specs)):
    row = idx // 3
    col = idx % 3

    ax_rn = fig.add_axes([col_rx[col], row_ry[row], w_rnet, h_rnet])
    ax_rn.set_facecolor('#FFFFFF')
    ax_rn.set_xlim(-1.15, 1.15)
    ax_rn.set_ylim(-1.15, 1.15)
    ax_rn.set_aspect('equal')
    ax_rn.axis('off')

    n_nodes, radius, c_mean, c_span = spec

    # 针对湍流掺混(1)与阵列布局(3)生成特征环状/向心拓扑
    if idx == 1:
        angles = np.linspace(0, 2 * np.pi, 7, endpoint=False)
        nx1, ny1 = 0.32 * np.cos(angles), 0.32 * np.sin(angles)
        nx2 = np.random.uniform(-0.16, 0.16, n_nodes - 7)
        ny2 = np.random.uniform(-0.16, 0.16, n_nodes - 7)
        nx = np.concatenate([nx1, nx2])
        ny = np.concatenate([ny1, ny2])
    elif idx == 3:
        angles = np.linspace(0, 2 * np.pi, n_nodes, endpoint=False) + np.random.uniform(-0.1, 0.1, n_nodes)
        rad = 0.62 + np.random.uniform(-0.10, 0.10, n_nodes)
        nx = rad * np.cos(angles)
        ny = rad * np.sin(angles)
    else:
        angles = np.linspace(0, 2 * np.pi, n_nodes, endpoint=False) + np.random.uniform(-0.16, 0.16, n_nodes)
        rad = radius * np.sqrt(np.random.uniform(0.08, 1.0, n_nodes))
        nx = rad * np.cos(angles)
        ny = rad * np.sin(angles)

    # 节点着色：湍流掺混使用暖色映射以还原多色对比，其余使用蓝青主色映射
    if idx == 1:
        node_vals = np.clip((c_mean - 8.0) + np.random.uniform(-c_span / 2, c_span / 2, n_nodes), 0.0, 20.0)
        node_colors = plt.cm.YlOrRd(Normalize(0, 20)(node_vals))
    else:
        node_val = np.clip(c_mean + np.random.uniform(-c_span / 2, c_span / 2, n_nodes), 0.0, 20.0)
        node_colors = CMAP(norm_p_r(node_val))

    node_sizes = np.random.uniform(34, 82, n_nodes)

    # 近邻连线
    for i in range(n_nodes):
        dists = np.hypot(nx - nx[i], ny - ny[i])
        order = np.argsort(dists)
        for j in order[1:3]:
            ax_rn.plot([nx[i], nx[j]], [ny[i], ny[j]],
                       color='#c8d0d8', lw=0.65, alpha=0.75, zorder=1)

    ax_rn.scatter(nx, ny, s=node_sizes, c=node_colors,
                  edgecolors=COL_EDGE, linewidths=0.45, zorder=3)

    ax_rn.set_title(title, fontsize=9.2, color='#223344', pad=2.0)

# ============================================================
# 6. 右侧图例与色标区（安全置于画布最右侧）
# ============================================================
ax_leg_r = fig.add_axes([1.115, 0.42, 0.075, 0.34])
ax_leg_r.axis('off')
ax_leg_r.set_xlim(0, 1)
ax_leg_r.set_ylim(0, 1)

ax_leg_r.text(0.0, 0.96, '节点权重', fontsize=9.2, color='#223344', ha='left', va='top')
for y_pos, sz, lab in zip([0.72, 0.52, 0.32], [34, 60, 90], ['低', '中', '高']):
    ax_leg_r.scatter([0.24], [y_pos], s=sz, color=CMAP(norm_p_r(8.0)),
                     edgecolors=COL_EDGE, linewidths=0.5)
    ax_leg_r.text(0.56, y_pos, lab, fontsize=8.6, color='#334455', va='center', ha='left')

ax_cb_r = fig.add_axes([1.120, 0.20, 0.016, 0.17])
cbar_r = plt.colorbar(
    plt.cm.ScalarMappable(norm=norm_p_r, cmap=CMAP),
    cax=ax_cb_r
)
cbar_r.set_ticks([0, 5, 10, 15, 20])
cbar_r.ax.tick_params(labelsize=8.0, length=2.0, width=0.6, colors='#333333')
cbar_r.outline.set_linewidth(0.5)
cbar_r.outline.set_edgecolor('#9aa5b1')
cbar_r.set_label('模块富集', fontsize=8.4, color='#223344', labelpad=4)

fig.text(1.115, 0.165, '拓扑节点与\n机理模块富集', fontsize=8.2,
         color='#556677', ha='left', va='top', linespacing=1.35)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()