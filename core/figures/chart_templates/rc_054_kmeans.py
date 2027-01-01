import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgba
from matplotlib.patches import FancyBboxPatch
from scipy.spatial import cKDTree

# =============================================================================
# 1. 字体与出版级全局样式配置
# =============================================================================
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False
plt.rcParams["axes.edgecolor"] = "#333333"
plt.rcParams["axes.linewidth"] = 0.9

# 原生动态配色接口（含无外部依赖时的顶刊回退色板）
try:
    from core.figures.plot_utils import get_palette, get_colormap

    PALETTE = get_palette("auto")
    CMAP = get_colormap()
except Exception:
    PALETTE = [
        "#4E79A7",  # 簇1：沉稳科研蓝
        "#E28B54",  # 簇2：暖杏橙
        "#59A88B",  # 簇3：青翠绿
        "#D27685",  # 簇4：柔玫粉
        "#8C76B4",
        "#C4A46B",
    ]
    CMAP = "viridis"


# =============================================================================
# 2. 固定随机种子与原创合成数据生成（供应链韧性恢复与应急库存权衡）
# =============================================================================
np.random.seed(42)

# 坐标轴物理意义：
# X 轴：应急库存冗余度（%） —— 范围 0 ~ 12
# Y 轴：供应链韧性恢复指数 —— 范围 0 ~ 27
cluster_specs = [
    # (簇名称, 样本量, 中心x, 中心y, 标准差x, 标准差y, 相关旋转角度)
    ("簇1", 110, 2.85, 5.80, 0.82, 1.65, 0.15),
    ("簇2", 80, 8.75, 7.90, 1.05, 1.95, -0.10),
    ("簇3", 74, 3.65, 18.75, 0.90, 2.05, 0.08),
    ("簇4", 56, 8.85, 20.40, 0.92, 1.90, -0.12),
]

cluster_data = []
cluster_centers = []
cluster_counts = []

for idx, (name, n_pts, cx, cy, sx, sy, theta) in enumerate(cluster_specs):
    # 构造带轻微旋转相关性的二维高斯微数据
    cov = [
        [sx**2, theta * sx * sy],
        [theta * sx * sy, sy**2],
    ]
    pts = np.random.multivariate_normal([cx, cy], cov, size=n_pts)
    # 边界温和截断确保紧凑视觉形态
    pts[:, 0] = np.clip(pts[:, 0], 0.35, 11.4)
    pts[:, 1] = np.clip(pts[:, 1], 1.0, 26.2)
    cluster_data.append(pts)
    cluster_centers.append(np.mean(pts, axis=0))
    cluster_counts.append(n_pts)

cluster_centers = np.array(cluster_centers)

# k=2..8 平均轮廓系数及波动带
k_values = np.arange(2, 9)
avg_sil = np.array([0.45, 0.55, 0.67, 0.59, 0.51, 0.40, 0.41])
sil_band = np.array([0.020, 0.028, 0.026, 0.032, 0.030, 0.022, 0.018])
# 各簇平均轮廓系数（用于面板 c 右侧标注）
cluster_sil_means = [0.71, 0.64, 0.63, 0.68]
overall_sil_mean = 0.67


# =============================================================================
# 3. 画布与 GridSpec 三面板布局
# =============================================================================
fig = plt.figure(figsize=(12.2, 5.6), facecolor="#FFFFFF")
gs = fig.add_gridspec(
    2,
    2,
    width_ratios=[1.58, 1.0],
    height_ratios=[0.92, 1.18],
    wspace=0.30,
    hspace=0.44,
)

ax_a = fig.add_subplot(gs[0:2, 0])
ax_b = fig.add_subplot(gs[0, 1])
ax_c = fig.add_subplot(gs[1, 1])


# =============================================================================
# 4. 面板 (a)：聚类结果散点 + 柔和 Voronoi 决策阴影 + 类心标注
# =============================================================================
x_min, x_max = -0.4, 11.6
y_min, y_max = -1.2, 27.2
ax_a.set_xlim(x_min, x_max)
ax_a.set_ylim(y_min, y_max)

# 生成背景柔和分区阴影（按类心马氏距离归一化构造平滑 Voronoi 边界）
grid_n = 320
gx = np.linspace(x_min, x_max, grid_n)
gy = np.linspace(y_min, y_max, grid_n)
XX, YY = np.meshgrid(gx, gy)

# 各簇半轴尺度用于塑造自然微弯曲的类间分界
scale_x = np.array([3.2, 3.0, 3.2, 3.0])
scale_y = np.array([1.0, 1.0, 1.0, 1.0])
dist_stack = []
for c_idx, (cx, cy) in enumerate(cluster_centers):
    d = np.sqrt(((XX - cx) / scale_x[c_idx]) ** 2 + ((YY - cy - 13.2) / (scale_y[c_idx] * 6.2)) ** 2)
    # 混合普通欧氏距离与归一化距离，得到接近参考图的横平竖直柔缓分界
    d_raw = np.sqrt(((XX - cx) / 5.6) ** 2 + ((YY - cy) / 12.8) ** 2)
    dist_stack.append(0.72 * d_raw + 0.28 * d)
region_map = np.argmin(np.stack(dist_stack, axis=0), axis=0)

# 绘制柔和背景区域
bg_colors = [to_rgba(PALETTE[i], alpha=0.11) for i in range(4)]
ax_a.imshow(
    region_map,
    extent=[x_min, x_max, y_min, y_max],
    origin="lower",
    cmap=plt.matplotlib.colors.ListedColormap(bg_colors),
    aspect="auto",
    interpolation="bilinear",
    zorder=0,
)

# 绘制各簇样本散点与局部凸包淡边界
for i, pts in enumerate(cluster_data):
    col = PALETTE[i]
    ax_a.scatter(
        pts[:, 0],
        pts[:, 1],
        s=16,
        color=col,
        alpha=0.78,
        edgecolors="#FFFFFF",
        linewidths=0.45,
        zorder=3,
        label=f"{cluster_specs[i][0]} ({cluster_counts[i]})",
    )

# 绘制类心（黑色 x）与带框引线标签
label_offsets = [
    (-1.55, 4.30),  # 簇1：左上方
    (0.15, -4.95),  # 簇2：正下方
    (1.20, 1.55),   # 簇3：右上方
    (1.65, 1.15),   # 簇4：右侧偏上
]

for i, (cx, cy) in enumerate(cluster_centers):
    col = PALETTE[i]
    # 类心黑叉
    ax_a.scatter(
        cx,
        cy,
        marker="x",
        s=68,
        color="#111111",
        linewidths=2.0,
        zorder=6,
    )

    # 标签框位置
    lx = cx + label_offsets[i][0]
    ly = cy + label_offsets[i][1]
    # 标签文本
    ax_a.annotate(
        cluster_specs[i][0],
        xy=(cx, cy),
        xytext=(lx, ly),
        fontsize=10.5,
        fontweight="bold",
        color="#1F2933",
        ha="center",
        va="center",
        bbox=dict(
            boxstyle="round,pad=0.28",
            facecolor=to_rgba(col, alpha=0.22),
            edgecolor=to_rgba(col, alpha=0.85),
            linewidth=1.1,
        ),
        arrowprops=dict(
            arrowstyle="-",
            color=to_rgba(col, alpha=0.85),
            lw=1.1,
            shrinkA=2,
            shrinkB=4,
        ),
        zorder=8,
    )

# 坐标轴与面板 (a) 样式
ax_a.set_xlabel("应急库存冗余度（%）", fontsize=11, labelpad=7, color="#222222")
ax_a.set_ylabel("供应链韧性恢复指数", fontsize=11, labelpad=8, color="#222222")
ax_a.set_xticks([0, 2, 4, 6, 8, 10, 12])
ax_a.set_yticks([0, 5, 10, 15, 20, 25])
ax_a.tick_params(axis="both", labelsize=9.8, colors="#333333", length=3.5, width=0.9)
ax_a.set_title(
    "(a) 聚类结果 (k = 4)",
    loc="left",
    fontsize=13,
    fontweight="bold",
    color="#111111",
    pad=10,
)
ax_a.spines["top"].set_visible(False)
ax_a.spines["right"].set_visible(False)


# =============================================================================
# 5. 面板 (b)：选 k 诊断折线图（平均轮廓系数 + 误差阴影带）
# =============================================================================
ax_b.fill_between(
    k_values,
    avg_sil - sil_band,
    avg_sil + sil_band,
    color="#9BB5C7",
    alpha=0.36,
    zorder=1,
)
ax_b.plot(
    k_values,
    avg_sil,
    color="#1A1A1A",
    marker="o",
    markersize=4.8,
    markerfacecolor="#1A1A1A",
    markeredgecolor="#1A1A1A",
    linewidth=1.7,
    zorder=4,
)

# 最优 k=4 垂直参考线与峰值标注
best_k = 4
best_val = 0.67
ax_b.axvline(
    best_k,
    color="#7E95A8",
    linestyle="--",
    linewidth=1.15,
    alpha=0.85,
    zorder=2,
)
ax_b.scatter(
    [best_k],
    [best_val],
    s=48,
    color="#5B84B1",
    edgecolors="#1A1A1A",
    linewidths=1.0,
    zorder=5,
)
ax_b.text(
    best_k + 0.18,
    best_val + 0.045,
    "0.67",
    fontsize=10.5,
    fontweight="bold",
    color="#111111",
    ha="left",
    va="bottom",
)

ax_b.set_xlim(1.6, 8.4)
ax_b.set_ylim(0.35, 0.74)
ax_b.set_xticks(k_values)
ax_b.set_yticks([0.4, 0.6])
ax_b.set_xlabel("簇数 k", fontsize=10.5, labelpad=6, color="#222222")
ax_b.set_ylabel("平均轮廓系数", fontsize=10.0, labelpad=6, color="#222222")
ax_b.tick_params(axis="both", labelsize=9.2, colors="#333333", length=3.2, width=0.85)
ax_b.set_title(
    "(b) 选 k",
    loc="left",
    fontsize=12.5,
    fontweight="bold",
    color="#111111",
    pad=10,
)
ax_b.spines["top"].set_visible(False)
ax_b.spines["right"].set_visible(False)


# =============================================================================
# 6. 面板 (c)：样本轮廓系数水平剪影带 + 均值虚线
# =============================================================================
# 整体均值垂直虚线
ax_c.axvline(
    overall_sil_mean,
    color="#4A4A4A",
    linestyle="--",
    linewidth=1.15,
    alpha=0.85,
    zorder=4,
)

# 自上而下绘制 4 个簇的轮廓剪影带（左侧平齐 x=0，右侧呈排序平滑斜坡）
y_positions = [3.25, 2.15, 1.05, -0.05]
bar_height = 0.64

for i, (yp, sil_mean, count) in enumerate(
    zip(y_positions, cluster_sil_means, cluster_counts)
):
    col = PALETTE[i]
    # 构造沿垂直高度平滑变化的轮廓边界，平均宽度契合各簇均值
    t = np.linspace(-1.0, 1.0, 160)
    # 顶部略高、底部渐收的平滑轮廓带，使右侧呈圆润斜坡状
    profile_curve = (
        sil_mean
        + 0.085 * (1.0 - 0.35 * t**2)
        - 0.075 * np.maximum(0.0, t - 0.15) ** 1.45
        - 0.025 * np.maximum(0.0, -t - 0.25) ** 2.0
    )
    profile_curve = np.clip(profile_curve, 0.12, 0.95)
    y_vals = yp + t * (bar_height / 2.0)

    ax_c.fill_betweenx(
        y_vals,
        0.0,
        profile_curve,
        color=col,
        alpha=0.68,
        edgecolor=col,
        linewidth=0.8,
        zorder=3,
    )
    # 左侧簇名称与样本量
    ax_c.text(
        -0.04,
        yp,
        f"{cluster_specs[i][0]} ({count})",
        fontsize=9.8,
        fontweight="medium",
        color=col,
        ha="right",
        va="center",
    )
    # 右侧簇平均轮廓系数
    ax_c.text(
        sil_mean + 0.115,
        yp,
        f"{sil_mean:.2f}",
        fontsize=9.8,
        fontweight="medium",
        color="#222222",
        ha="left",
        va="center",
    )

# 顶部总体均值标注
ax_c.text(
    overall_sil_mean,
    3.82,
    f"{overall_sil_mean:.2f}",
    fontsize=10.2,
    fontweight="bold",
    color="#1A1A1A",
    ha="center",
    va="bottom",
    zorder=6,
)

ax_c.set_xlim(0.0, 1.05)
ax_c.set_ylim(-0.55, 4.18)
ax_c.set_xticks([0.0, 0.5, 1.0])
ax_c.set_yticks([])
ax_c.set_xlabel("轮廓系数", fontsize=10.5, labelpad=6, color="#222222")
ax_c.tick_params(axis="x", labelsize=9.2, colors="#333333", length=3.2, width=0.85)
ax_c.set_title(
    "(c) 样本轮廓系数",
    loc="left",
    fontsize=12.5,
    fontweight="bold",
    color="#111111",
    pad=10,
)
ax_c.spines["top"].set_visible(False)
ax_c.spines["right"].set_visible(False)
ax_c.spines["left"].set_visible(False)


# =============================================================================
# 7. 布局微调与导出
# =============================================================================
plt.subplots_adjust(left=0.07, right=0.97, top=0.92, bottom=0.11)
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()