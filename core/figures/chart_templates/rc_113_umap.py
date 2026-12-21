import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import Patch, Circle, Wedge, Polygon
from matplotlib.colors import to_rgba, ListedColormap
from scipy.spatial import ConvexHull

# ==================== 动态配色接口 ====================
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except ImportError:
    # 兜底出版级配色（确保自包含可执行）
    PALETTE = [
        '#4E8BB8', '#E08E45', '#5AB4AC', '#8C7AA9',
        '#D98880', '#E6B84C', '#7B9EB8', '#B0C4DE', '#7FB3D5', '#F2C48D'
    ]
    CMAP = plt.get_cmap('RdYlBu_r')

np.random.seed(42)

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.8

# ==================== 原创数据生成：高速铁路客流预测与准点率诊断 ====================
# 10个列车运行工况/客流聚集簇
cluster_names = [
    '京沪干线客流簇', '沪宁城际客流簇', '长三角通勤簇', '夜间动卧客流簇', '节假峰值客流簇',
    '枢纽中转客流簇', '极端天气延误簇', '设备检修限速簇', '均衡平峰客流簇', '都市圈潮汐簇'
]
n_clusters = len(cluster_names)
n_timepoints = 6
timepoint_labels = ['基准平峰', '早高峰', '午间平峰', '晚高峰', '节假前夜', '极端天气']
timepoint_colors = ['#F4F1A5', '#F7D358', '#F2A64B', '#E56B3E', '#C92A2A', '#8B0000']

# 簇中心在 UMAP 空间中的布局（还原紧密流形分布）
centers = np.array([
    [0.05, 1.65],   # 京沪干线
    [1.45, 0.55],   # 沪宁城际
    [-1.55, 0.45],  # 长三角通勤
    [1.50, -0.95],  # 夜间动卧
    [-0.65, -1.45], # 节假峰值
    [0.35, -0.25],  # 枢纽中转
    [1.15, 0.95],   # 极端天气
    [-1.45, 0.85],  # 设备检修
    [-0.25, -0.65], # 均衡平峰
    [1.65, -0.35],  # 都市圈潮汐
])

# 调整中心确保视觉分离度与紧凑感兼备
centers = np.array([
    [-0.05, 1.55],  # 0
    [1.35, 1.05],   # 1
    [-1.55, -0.85], # 2
    [1.55, -0.75],  # 3
    [-0.55, -1.45], # 4
    [0.05, -0.05],  # 5
    [1.10, 0.05],   # 6
    [-1.45, 0.95],  # 7
    [0.55, -0.85],  # 8
    [1.65, 0.45],   # 9
])

cluster_counts = [320, 210, 240, 180, 150, 260, 190, 160, 140, 170]
total_points = sum(cluster_counts)

# 生成各簇散点坐标（略带椭圆/高斯流形形态）
pts_list = []
labels_list = []
for cid, (cnt, ctr) in enumerate(zip(cluster_counts, centers)):
    cov = np.array([[0.18, 0.04 * (-1)**cid],
                    [0.04 * (-1)**cid, 0.12]])
    pts = np.random.multivariate_normal(ctr, cov, size=cnt)
    pts_list.append(pts)
    labels_list.append(np.full(cnt, cid))

umap_pts = np.vstack(pts_list)
umap_labels = np.concatenate(labels_list)

# 各簇的时间点构成比例（用于环图堆叠）
cluster_tp_props = np.array([
    [0.35, 0.25, 0.15, 0.08, 0.10, 0.07],  # 京沪干线
    [0.30, 0.28, 0.16, 0.10, 0.08, 0.08],  # 沪宁城际
    [0.25, 0.32, 0.20, 0.10, 0.06, 0.07],  # 长三角通勤
    [0.15, 0.20, 0.25, 0.18, 0.12, 0.10],  # 夜间动卧
    [0.20, 0.18, 0.14, 0.10, 0.28, 0.10],  # 节假峰值
    [0.28, 0.22, 0.18, 0.12, 0.10, 0.10],  # 枢纽中转
    [0.18, 0.15, 0.12, 0.12, 0.13, 0.30],  # 极端天气
    [0.25, 0.18, 0.20, 0.15, 0.10, 0.12],  # 设备检修
    [0.40, 0.20, 0.15, 0.08, 0.09, 0.08],  # 均衡平峰
    [0.22, 0.26, 0.16, 0.14, 0.12, 0.10],  # 都市圈潮汐
])
# 归一化
cluster_tp_props = cluster_tp_props / cluster_tp_props.sum(axis=1, keepdims=True)

# 各簇在对照组 vs 损伤组（对应本题：正常运行 vs 延误冲击）的占比
ctrl_ratio = np.array([0.64, 0.61, 0.63, 0.55, 0.50, 0.58, 0.46, 0.48, 0.66, 0.59])

# ==================== 画布与 GridSpec 布局 ====================
fig = plt.figure(figsize=(15.5, 9.2), facecolor='#FFFFFF')
gs = gridspec.GridSpec(1, 3, width_ratios=[1.65, 0.95, 1.15], wspace=0.28)
# 留出右侧图例安全区
fig.subplots_adjust(left=0.04, right=0.83, top=0.90, bottom=0.10)

# 配色方案绑定
cluster_colors = [
    '#D98880', '#E6B84C', '#7FB3D5', '#B0C4DE', '#F2C48D',
    '#8C7AA9', '#E08E45', '#5AB4AC', '#4E8BB8', '#7B9EB8'
]
# 确保与主调色板协调
cluster_colors = [
    '#E08E45', '#F2C48D', '#7FB3D5', '#B0C4DE', '#D98880',
    '#8C7AA9', '#E6B84C', '#5AB4AC', '#4E8BB8', '#7B9EB8'
]

# ==================== 面板 (a)：Circos-Style UMAP ====================
ax_circos = fig.add_subplot(gs[0])
ax_circos.set_aspect('equal')
ax_circos.axis('off')

# 坐标映射：将 UMAP 点嵌入圆环内部
umap_scale = 1.02
center_offset = np.array([0.10, 0.05])
umap_mapped = (umap_pts - np.mean(umap_pts, axis=0)) * umap_scale + center_offset

# 1. 绘制内部 UMAP 散点与半透明轮廓边界
for cid in range(n_clusters):
    mask = (umap_labels == cid)
    c_pts = umap_mapped[mask]
    c_col = cluster_colors[cid]

    # 绘制柔和轮廓边界 (Convex Hull)
    if len(c_pts) >= 5:
        try:
            hull = ConvexHull(c_pts)
            hull_pts = c_pts[hull.vertices]
            poly = Polygon(
                hull_pts, closed=True,
                facecolor=to_rgba(c_col, 0.16),
                edgecolor=to_rgba(c_col, 0.55),
                linewidth=1.1, linestyle='--', zorder=1
            )
            ax_circos.add_patch(poly)
        except Exception:
            pass

    # 散点
    ax_circos.scatter(
        c_pts[:, 0], c_pts[:, 1],
        s=11, color=c_col, alpha=0.72,
        edgecolors='white', linewidths=0.25, zorder=2
    )

# 2. 绘制外圈 Circos 多层同心轨道
R_outer = 2.35
R_mid_outer = 2.25
R_mid_gap = 2.16
R_inner_outer = 2.08
R_inner_inner = 1.98

# 按簇大小计算角度弧段（从顶部按照顺时针排布，留出微小间隙）
total_angle = 360.0
gap_angle = 2.0  # 簇间间隙度数
available_angle = total_angle - n_clusters * gap_angle
angles = np.array(cluster_counts) / total_points * available_angle

start_angle = 90.0  # 从正上方开始顺时针
for cid in range(n_clusters):
    arc_span = angles[cid]
    end_angle = start_angle - arc_span
    mid_angle = np.deg2rad(start_angle - arc_span / 2.0)

    # --- 第一层（最外圈）：细胞类型/簇颜色弧段 ---
    n_sub = 30
    theta_sub = np.linspace(np.deg2rad(start_angle), np.deg2rad(end_angle), n_sub)
    for k in range(n_sub - 1):
        t0, t1 = theta_sub[k], theta_sub[k + 1]
        wedge = Wedge(
            (0, 0), R_outer, np.rad2deg(t0), np.rad2deg(t1),
            width=R_outer - R_mid_outer,
            facecolor=cluster_colors[cid], edgecolor='none', zorder=4
        )
        ax_circos.add_patch(wedge)

    # --- 第二层（中间圈）：时间点堆叠弧段 ---
    sub_start = start_angle
    for tid, prop in enumerate(cluster_tp_props[cid]):
        sub_span = arc_span * prop
        sub_end = sub_start - sub_span
        wedge_tp = Wedge(
            (0, 0), R_mid_gap, sub_end, sub_start,
            width=R_mid_gap - R_inner_outer,
            facecolor=timepoint_colors[tid], edgecolor='none', zorder=4
        )
        ax_circos.add_patch(wedge_tp)
        sub_start = sub_end

    # --- 第三层（内圈）：处理组/工况占比（对照组 vs 损伤组） ---
    # 内置细黑环底 + 分层比例
    ctrl_span = arc_span * ctrl_ratio[cid]
    shock_span = arc_span * (1.0 - ctrl_ratio[cid])

    # 损伤组（黑灰）
    wedge_shock = Wedge(
        (0, 0), R_inner_inner, start_angle - ctrl_span - shock_span, start_angle - ctrl_span,
        width=R_inner_inner - (R_inner_inner - 0.08),
        facecolor='#424242', edgecolor='none', zorder=4
    )
    ax_circos.add_patch(wedge_shock)

    # 对照组（浅灰）
    wedge_ctrl = Wedge(
        (0, 0), R_inner_inner, start_angle, start_angle - ctrl_span,
        width=R_inner_inner - (R_inner_inner - 0.08),
        facecolor='#C8C8C8', edgecolor='none', zorder=4
    )
    ax_circos.add_patch(wedge_ctrl)

    # --- 外圈刻度短线 ---
    rad_start = np.deg2rad(start_angle)
    rad_end = np.deg2rad(end_angle)
    ax_circos.plot(
        [R_outer * np.cos(rad_start), (R_outer + 0.06) * np.cos(rad_start)],
        [R_outer * np.sin(rad_start), (R_outer + 0.06) * np.sin(rad_start)],
        color='#444444', lw=0.8, zorder=5
    )
    ax_circos.plot(
        [R_outer * np.cos(rad_end), (R_outer + 0.06) * np.cos(rad_end)],
        [R_outer * np.sin(rad_end), (R_outer + 0.06) * np.sin(rad_end)],
        color='#444444', lw=0.8, zorder=5
    )

    # --- 径向外部中文标签 ---
    R_label = 2.62
    # 针对顶部、底部、左右做精细微调，避免撞字或裁切
    lx = R_label * np.cos(mid_angle)
    ly = R_label * np.sin(mid_angle)
    rot = np.rad2deg(mid_angle)

    if np.cos(mid_angle) < -0.05:
        rot = rot + 180.0
        lx -= 0.08
        ha = 'right'
    elif np.cos(mid_angle) > 0.05:
        ha = 'left'
        lx += 0.05
    else:
        rot = 90.0 if np.sin(mid_angle) > 0 else -90.0
        ha = 'center' if np.sin(mid_angle) < 0 else 'left'
        ly += 0.10 if np.sin(mid_angle) > 0 else -0.10

    # 缩短部分长标签防止顶部挤压
    short_name = cluster_names[cid].replace('客流簇', '客流').replace('长三角', '长三角')
    ax_circos.text(
        lx, ly, short_name,
        fontsize=9.0, fontweight='bold', color='#222222',
        ha=ha, va='center', rotation=rot,
        rotation_mode='anchor', zorder=6
    )

    # 内部簇紧凑标签（仅对面积够大的簇显示简短文字，避免重叠）
    if cid in [0, 1, 2, 3, 4, 5]:
        c_mean = np.mean(umap_mapped[umap_labels == cid], axis=0)
        tag_short = ['京沪', '沪宁', '长三', '动卧', '节假', '枢纽'][ [0, 1, 2, 3, 4, 5].index(cid) ]
        # 仅微调避免遮挡
        ax_circos.text(
            c_mean[0], c_mean[1] - 0.24, tag_short,
            fontsize=8.0, color='#1A1A1A', fontweight='bold',
            ha='center', va='center',
            bbox=dict(boxstyle='round,pad=0.15', facecolor='white', alpha=0.72, edgecolor='none'),
            zorder=7
        )

    start_angle = end_angle - gap_angle

# 设定完整坐标范围（严禁裁切）
ax_circos.set_xlim(-3.35, 3.55)
ax_circos.set_ylim(-3.20, 3.20)

# 面板角标 (a)
ax_circos.text(
    -3.20, 3.05, '(a) 客流聚类流形与多维运行轨道图',
    fontsize=11.5, fontweight='bold', color='#111111', ha='left', va='top'
)

# ==================== 面板 (b)：簇占比条形图 ====================
ax_bar = fig.add_subplot(gs[1])
y_pos = np.arange(n_clusters)[::-1]  # 从上到下对齐
bar_widths = np.array(cluster_counts) / total_points * 100.0

# 水平条形图，带轻微渐变色与数值标注
bars = ax_bar.barh(
    y_pos, bar_widths, height=0.64,
    color=cluster_colors, edgecolor='white', linewidth=0.8, alpha=0.92
)

# 叠加准点率基准线数据（双维度视觉层次）
for idx, (yp, bw) in enumerate(zip(y_pos, bar_widths)):
    ax_bar.text(
        bw + 0.45, yp, f'{bw:.1f}%',
        va='center', ha='left', fontsize=8.8, color='#222222', fontweight='bold'
    )

ax_bar.set_yticks(y_pos)
ax_bar.set_yticklabels(
    [f'{name}' for name in cluster_names],
    fontsize=9.2, color='#222222'
)
ax_bar.set_xlim(0, max(bar_widths) * 1.22)
ax_bar.set_xlabel('工况样本占比 (%)', fontsize=9.8, fontweight='bold', labelpad=6, color='#222222')
ax_bar.spines['top'].set_visible(False)
ax_bar.spines['right'].set_visible(False)
ax_bar.grid(axis='x', linestyle=':', alpha=0.45, color='#888888')
ax_bar.tick_params(axis='x', labelsize=8.8)
ax_bar.set_axisbelow(True)
ax_bar.set_title('(b) 聚集簇占比分布', fontsize=11.5, fontweight='bold', loc='left', pad=12, color='#111111')

# ==================== 面板 (c)：特征热力/小提琴组合诊断图 ====================
gs_right = gridspec.GridSpecFromSubplotSpec(2, 1, subplot_spec=gs[2], height_ratios=[1.15, 0.95], hspace=0.35)
ax_heat = fig.add_subplot(gs_right[0])
ax_viol = fig.add_subplot(gs_right[1])

# --- 上子面板：簇特征热力图 (10 x 6 矩阵，完全满足 <=36x36 矢量规范) ---
# 特征维度：客流强度、波动指数、准点率、延误恢复度、运力饱和度、天气敏感度
feature_names = ['客流强度', '波动指数', '准点率', '恢复度', '饱和度', '敏感度']
heat_data = np.array([
    [0.92, 0.45, 0.88, 0.82, 0.78, 0.35],
    [0.84, 0.55, 0.85, 0.79, 0.72, 0.40],
    [0.76, 0.62, 0.90, 0.86, 0.80, 0.32],
    [0.48, 0.38, 0.92, 0.88, 0.52, 0.28],
    [0.95, 0.85, 0.62, 0.55, 0.94, 0.75],
    [0.82, 0.68, 0.78, 0.74, 0.85, 0.50],
    [0.65, 0.92, 0.45, 0.48, 0.76, 0.96],
    [0.70, 0.74, 0.58, 0.60, 0.68, 0.65],
    [0.58, 0.35, 0.94, 0.90, 0.60, 0.25],
    [0.80, 0.58, 0.82, 0.76, 0.74, 0.45],
])

im = ax_heat.imshow(
    heat_data, cmap=CMAP, aspect='auto', vmin=0.2, vmax=1.0,
    interpolation='nearest'
)

# 标注热力格数值
for i in range(n_clusters):
    for j in range(len(feature_names)):
        val = heat_data[i, j]
        txt_col = 'white' if (val > 0.78 or val < 0.42) else '#111111'
        ax_heat.text(
            j, i, f'{val:.2f}',
            ha='center', va='center', fontsize=7.5, color=txt_col, fontweight='bold'
        )

ax_heat.set_xticks(np.arange(len(feature_names)))
ax_heat.set_xticklabels(feature_names, fontsize=8.5, rotation=20, ha='right', color='#222222')
ax_heat.set_yticks(np.arange(n_clusters))
ax_heat.set_yticklabels([f'C{i+1}' for i in range(n_clusters)], fontsize=8.2, color='#222222')
ax_heat.set_title('(c) 簇诊断特征热力与分布', fontsize=11.5, fontweight='bold', loc='left', pad=12, color='#111111')

# 添加紧凑 Colorbar
cbar = fig.colorbar(im, ax=ax_heat, fraction=0.046, pad=0.03)
cbar.ax.tick_params(labelsize=7.8)
cbar.set_label('标准化指标值', fontsize=8.2, labelpad=4)

# --- 下子面板：准点率诊断小提琴/密度分布 ---
viol_positions = np.linspace(0.8, n_clusters - 0.2, 3)
viol_groups = ['正常工况', '高峰冲击', '极端延误']
viol_means = [92.5, 84.2, 71.8]
viol_stds = [2.8, 5.4, 8.6]
viol_cols = [PALETTE[0], PALETTE[1], PALETTE[4]]

for k, (pos_x, mu, sd, vcol, gname) in enumerate(zip(viol_positions, viol_means, viol_stds, viol_cols, viol_groups)):
    data = np.clip(np.random.normal(mu, sd, 250), 50, 99.5)
    parts = ax_viol.violinplot(
        [data], positions=[pos_x], widths=0.68,
        showmeans=True, showextrema=False, vert=True
    )
    for pc in parts['bodies']:
        pc.set_facecolor(to_rgba(vcol, 0.55))
        pc.set_edgecolor(vcol)
        pc.set_linewidth(1.2)

    # 均值点与极值连接线
    ax_viol.scatter([pos_x], [mu], color='#111111', s=22, zorder=5)
    ax_viol.plot([pos_x, pos_x], [mu - sd, mu + sd], color='#222222', lw=1.6, zorder=4)
    ax_viol.text(
        pos_x, 99.0, f'{gname}\n({mu:.1f}%)',
        ha='center', va='top', fontsize=8.0, fontweight='bold', color='#222222'
    )

ax_viol.set_xlim(0.2, n_clusters - 0.4)
ax_viol.set_ylim(50, 103)
ax_viol.set_xticks([])
ax_viol.set_ylabel('列车准点率 (%)', fontsize=9.0, fontweight='bold', labelpad=5, color='#222222')
ax_viol.spines['top'].set_visible(False)
ax_viol.spines['right'].set_visible(False)
ax_viol.grid(axis='y', linestyle=':', alpha=0.45, color='#888888')
ax_viol.tick_params(axis='y', labelsize=8.2)
ax_viol.set_axisbelow(True)

# ==================== 右侧全局图例（安全区，绝不压数据） ====================
# 1. 簇类型图例
legend_elements_cluster = [
    Patch(facecolor=cluster_colors[i], edgecolor='none', label=cluster_names[i])
    for i in range(n_clusters)
]
leg1 = fig.legend(
    handles=legend_elements_cluster,
    title='客流聚集簇类型',
    title_fontsize=10.0, fontsize=8.4,
    loc='upper left', bbox_to_anchor=(0.845, 0.90),
    frameon=False, labelspacing=0.52, handlelength=1.2
)
leg1.get_title().set_fontweight('bold')

# 2. 时间点图例
legend_elements_tp = [
    Patch(facecolor=timepoint_colors[i], edgecolor='none', label=timepoint_labels[i])
    for i in range(n_timepoints)
]
leg2 = fig.legend(
    handles=legend_elements_tp,
    title='运行时间点',
    title_fontsize=10.0, fontsize=8.4,
    loc='upper left', bbox_to_anchor=(0.845, 0.41),
    frameon=False, labelspacing=0.52, handlelength=1.2
)
leg2.get_title().set_fontweight('bold')

# 3. 处理组/工况图例
legend_elements_grp = [
    Patch(facecolor='#C8C8C8', edgecolor='none', label='对照组（常规调度）'),
    Patch(facecolor='#424242', edgecolor='none', label='损伤组（延误冲击）')
]
leg3 = fig.legend(
    handles=legend_elements_grp,
    title='处理组',
    title_fontsize=10.0, fontsize=8.4,
    loc='upper left', bbox_to_anchor=(0.845, 0.16),
    frameon=False, labelspacing=0.55, handlelength=1.2
)
leg3.get_title().set_fontweight('bold')

# 保存成图
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()