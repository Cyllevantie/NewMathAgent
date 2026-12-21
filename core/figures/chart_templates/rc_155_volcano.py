import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import ConnectionPatch
from matplotlib.lines import Line2D

# 原生动态配色接口（含独立运行回退保障）
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = ['#9B1B72', '#C84B8F', '#7D5A50', '#BDBDBD', '#2B6CB0', '#319795']
    CMAP = 'viridis'

# 全局字体与出版级样式配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 1.0
plt.rcParams['xtick.color'] = '#333333'
plt.rcParams['ytick.color'] = '#333333'

np.random.seed(42)

# ==========================================
# 1. 合成原创科研数据：流域水库防洪与生态流量评估
# ==========================================
sig_color = PALETTE[0]      # 显著主色（深品红/紫红）
gray_color = PALETTE[3]     # 不显著主色（中性灰）

# 右侧局部放大窗核心显著点位（精确还原层次与分布密度，共56个点）
zoom_pts = np.array([
    # 左上簇
    [-0.502, 4.18], [-0.514, 4.34], [-0.488, 4.42], [-0.475, 4.16],
    [-0.496, 3.48], [-0.486, 3.92], [-0.468, 3.72], [-0.458, 3.40],
    # 中上簇
    [-0.415, 4.26], [-0.426, 4.08], [-0.372, 3.90], [-0.448, 3.95],
    [-0.335, 3.70],
    # 中部簇
    [-0.432, 3.62], [-0.402, 3.70], [-0.385, 3.48], [-0.375, 3.30],
    [-0.342, 3.52], [-0.328, 3.48], [-0.312, 3.45], [-0.302, 3.55],
    [-0.305, 3.30],
    # 中右下簇
    [-0.318, 3.05], [-0.355, 2.92], [-0.368, 3.32], [-0.385, 3.25],
    [-0.392, 3.18], [-0.398, 3.15], [-0.412, 3.12], [-0.435, 3.18],
    [-0.452, 3.05],
    # 右侧断面带
    [-0.308, 2.62], [-0.312, 2.48], [-0.315, 2.35], [-0.305, 2.25],
    [-0.312, 1.60],
    # 下部斜向带与引导线点位
    [-0.338, 2.52], [-0.352, 2.65], [-0.372, 2.55], [-0.392, 2.45],
    [-0.405, 2.28], [-0.422, 2.24], [-0.438, 2.15], [-0.455, 1.95],
    [-0.478, 1.85], [-0.492, 1.62],
    # 补充高密度背景显著点
    [-0.518, 3.18], [-0.448, 3.15], [-0.362, 3.95], [-0.480, 3.88],
    [-0.455, 1.68], [-0.435, 1.66], [-0.328, 1.64], [-0.335, 3.28],
    [-0.305, 2.95], [-0.338, 2.82], [-0.318, 1.96], [-0.425, 1.62]
])

# 左侧主火山图：生成高密度不显著背景点（灰色火山两翼）
n_gray = 950
x_right = np.random.uniform(0.01, 0.60, int(n_gray * 0.65))
y_right = 0.08 + 24.5 * (x_right ** 1.28) + np.random.normal(0, 0.52, len(x_right))
x_right = np.clip(x_right, 0.01, 0.62)
y_right = np.clip(y_right, 0.05, 4.85)

x_center = np.random.normal(0.0, 0.11, int(n_gray * 0.35))
y_center = 0.05 + 16.0 * (x_center ** 2) + np.random.normal(0, 0.35, len(x_center))
mask_c = (y_center >= 0.02) & (y_center < 1.70) & (x_center > -0.24) & (x_center < 0.22)
x_center, y_center = x_center[mask_c], y_center[mask_c]

# 左侧低区灰色小段（阈值线以下左翼过渡）
x_left_low = np.random.uniform(-0.42, -0.04, 140)
y_left_low = 0.06 + 14.0 * ((x_left_low + 0.02) ** 2) + np.random.normal(0, 0.28, len(x_left_low))
mask_ll = (y_left_low > 0.05) & (y_left_low < 1.30)
x_left_low, y_left_low = x_left_low[mask_ll], y_left_low[mask_ll]

gray_x = np.concatenate([x_right, x_center, x_left_low])
gray_y = np.concatenate([y_right, y_center, y_left_low])

# 左侧显著点群：由局部放大窗真实点位 + 左翼簇 + 远端离群点组成
n_sig_cluster = 190
x_sig_bg = np.random.uniform(-0.55, -0.21, n_sig_cluster)
y_sig_bg = 1.35 + 7.8 * ((x_sig_bg + 0.56) ** 1.15) + np.random.normal(0, 0.55, n_sig_cluster)
mask_sig = (y_sig_bg >= 1.34) & (y_sig_bg <= 4.78)
x_sig_bg, y_sig_bg = x_sig_bg[mask_sig], y_sig_bg[mask_sig]

x_core = np.random.normal(-0.34, 0.075, 85)
y_core = np.random.normal(2.95, 0.65, 85)
mask_core = (x_core >= -0.54) & (x_core <= -0.20) & (y_core >= 1.36) & (y_core <= 4.75)
x_core, y_core = x_core[mask_core], y_core[mask_core]

# 远端左侧离群显著测站
outliers_x = np.array([-0.97, -0.95, -0.98, -0.90, -0.85, -0.76, -0.88])
outliers_y = np.array([7.12, 4.52, 2.68, 2.44, 3.40, 2.48, 4.50])

sig_x = np.concatenate([zoom_pts[:, 0], x_sig_bg, x_core, outliers_x])
sig_y = np.concatenate([zoom_pts[:, 1], y_sig_bg, y_core, outliers_y])

# ==========================================
# 2. 画布与多面板版式构建
# ==========================================
fig = plt.figure(figsize=(14.2, 5.8), facecolor='#FFFFFF')

# 显式高精度坐标分配：左主面板 + 右局部放大面板，左右留足安全间距
ax1 = fig.add_axes([0.065, 0.145, 0.385, 0.755])
ax2 = fig.add_axes([0.565, 0.145, 0.405, 0.755])

# 阈值参数
x_thresh = -0.195
y_thresh = 1.32
box_x0, box_y0 = -0.545, 1.08
box_w, box_h = 0.350, 3.70
box_x1, box_y1 = box_x0 + box_w, box_y0 + box_h  # (-0.195, 4.78)

# ==========================================
# 3. 左侧主火山图 (a)
# ==========================================
ax1.axhline(y_thresh, color='#8C8C8C', linestyle=(0, (4, 3)), linewidth=1.0, zorder=1)
ax1.axvline(x_thresh, color='#8C8C8C', linestyle=(0, (4, 3)), linewidth=1.0, zorder=1)
ax1.axvline(0.0, color='#8C8C8C', linestyle=(0, (4, 3)), linewidth=1.0, zorder=1)

# 散点绘制
ax1.scatter(gray_x, gray_y, s=16, c=gray_color, alpha=0.88, edgecolors='none', zorder=2, label='不显著')
ax1.scatter(sig_x, sig_y, s=22, c=sig_color, alpha=0.94, edgecolors='white', linewidths=0.3, zorder=3, label='显著')

# 局部放大指示框（与右侧边框同色）
rect = patches.Rectangle(
    (box_x0, box_y0), box_w, box_h,
    fill=False, edgecolor=sig_color, linewidth=1.6,
    linestyle=(0, (5, 2.5)), zorder=5
)
ax1.add_patch(rect)

# 放大框内高亮代表性库湾测站编号（置于框内上方空白安全区，彻底消除与散点/虚线重叠）
ax1.text(-0.435, 4.92, '库湾K043', color=sig_color, fontsize=11.5,
         fontweight='medium', ha='center', va='bottom', zorder=6)

# 坐标轴范围与刻度
ax1.set_xlim(-1.15, 1.05)
ax1.set_ylim(-0.05, 9.10)
ax1.set_xticks([-1.0, -0.5, 0.0, 0.5, 1.0])
ax1.set_yticks([0, 1, 2, 3, 4, 5, 6, 7, 8])
ax1.tick_params(axis='both', which='major', labelsize=10.5, length=4, width=0.9, pad=4)

ax1.set_xlabel('Δ调蓄指数（处理 - 对照）', fontsize=13, labelpad=7, color='#111111')
ax1.set_ylabel(r'$-\log_{10}\ P$', fontsize=13.5, labelpad=7, color='#111111')

# 去除冗余上、右框线
ax1.spines['top'].set_visible(False)
ax1.spines['right'].set_visible(False)

# 顶部安全区图例（绝不压盖数据点）
legend_handles = [
    Line2D([0], [0], marker='o', color='none', markerfacecolor=sig_color,
           markersize=8.5, markeredgecolor='white', markeredgewidth=0.4, label='显著'),
    Line2D([0], [0], marker='o', color='none', markerfacecolor=gray_color,
           markersize=8.5, markeredgecolor='none', label='不显著')
]
ax1.legend(
    handles=legend_handles, loc='lower left', bbox_to_anchor=(-0.015, 1.015),
    ncol=2, frameon=False, fontsize=11.5, handletextpad=0.35, columnspacing=1.25
)

# ==========================================
# 4. 右侧局部放大面板 (b)
# ==========================================
# 放大窗内参考阈值虚线
ax2.axhline(y_thresh, color='#8C8C8C', linestyle=(0, (4, 3)), linewidth=1.0, zorder=1)
ax2.axvline(-0.500, color='#8C8C8C', linestyle=(0, (4, 3)), linewidth=0.9, alpha=0.65, zorder=1)

ax2.scatter(
    zoom_pts[:, 0], zoom_pts[:, 1],
    s=34, c=sig_color, alpha=0.95, edgecolors='white', linewidths=0.4, zorder=3
)

# 局部放大图全四周品红/紫红边框
for spine in ax2.spines.values():
    spine.set_visible(True)
    spine.set_color(sig_color)
    spine.set_linewidth(1.6)

# 扩大上下及左右显示边界，确保最外侧文字与散点绝不贴边或越界
ax2.set_xlim(-0.565, -0.265)
ax2.set_ylim(1.15, 4.92)
ax2.set_xticks([-0.50, -0.45, -0.40, -0.35, -0.30])
ax2.set_xticklabels(['-0.50', '-0.45', '-0.40', '-0.35', '-0.30'])
ax2.set_yticks([1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5])
ax2.set_yticklabels(['1.5', '2.0', '2.5', '3.0', '3.5', '4.0', '4.5'])
ax2.tick_params(axis='both', which='major', labelsize=10, length=3.5, width=0.9, pad=4, color='#444444')

# 放大窗内对应库湾测站指示框与标签（还原指示框结构，消除裁切与拥挤）
ax2.add_patch(patches.Rectangle(
    (-0.548, 3.80), 0.085, 0.65,
    fill=False, edgecolor=sig_color, linewidth=1.1,
    linestyle=(0, (3, 2)), alpha=0.85, zorder=4
))
ax2.text(-0.5055, 4.62, '库湾K043', color=sig_color, fontsize=10.5,
         fontweight='medium', ha='center', va='bottom', zorder=6)

# 放大窗内关键生态调度断面/库湾标注（内缩安全距离，零重叠）
annotations = [
    (-0.515, 4.42, '库湾K010'),
    (-0.418, 4.44, '库湾K008'),
    (-0.372, 4.12, '库湾K009'),
    (-0.332, 3.85, '断面K003'),
    (-0.342, 3.08, '断面K004'),
    (-0.492, 3.68, '断面K007'),
    (-0.472, 2.18, '断面K002'),
    (-0.488, 1.92, '断面K015'),
    (-0.402, 1.72, '断面K005'),
    (-0.338, 1.38, '断面K027'),
]

for tx, ty, label in annotations:
    ax2.text(tx, ty, label, fontsize=10.0, color='#222222',
             ha='center', va='center', zorder=6)

# 断面K005/K015 细引导线
ax2.plot([-0.408, -0.395], [2.26, 2.05], color='#555555', linewidth=0.85, zorder=4)

# 跨面板局部放大连接虚线（连接左图指示框与右图放大面板上下左角）
con_top = ConnectionPatch(
    xyA=(box_x1, box_y1), coordsA=ax1.transData,
    xyB=(-0.565, 4.92), coordsB=ax2.transData,
    linestyle=(0, (5, 3)), linewidth=1.15, color=sig_color, zorder=10
)
con_bot = ConnectionPatch(
    xyA=(box_x1, box_y0), coordsA=ax1.transData,
    xyB=(-0.565, 1.15), coordsB=ax2.transData,
    linestyle=(0, (5, 3)), linewidth=1.15, color=sig_color, zorder=10
)
fig.add_artist(con_top)
fig.add_artist(con_bot)

# 导出出版级图像
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)