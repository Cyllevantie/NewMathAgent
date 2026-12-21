import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Rectangle, Circle
from matplotlib.colors import LinearSegmentedColormap
import matplotlib.gridspec as gridspec

# ==============================================================================
# 1. 原生动态配色与全局出版级字体设置
# ==============================================================================
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except ImportError:
    # 兜底自包含高对比顶刊配色接口
    PALETTE = ['#4E79A7', '#59A14F', '#F28E2B', '#E15759', '#76B7B2',
               '#EDC948', '#B07AA1', '#FF9DA7', '#9C755F', '#BAB0AC']
    CMAP = LinearSegmentedColormap.from_list(
        'sci_div', ['#2B5C8F', '#6BAED6', '#F7F7F7', '#FDAE6B', '#D94801']
    )

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

np.random.seed(42)

# ==============================================================================
# 2. 100% 原创科研题材合成数据：光伏风电出力预测模型多指标评测
# ==============================================================================
# 9大模型门类（对应参考图的 门01 ~ 门09），合计 180 个预测模型分支（20/门）
N_CLADES = 9
N_PER_CLADE = 20
N_LEAVES = N_CLADES * N_PER_CLADE  # 180

clade_names = [f'门{i+1:02d}' for i in range(N_CLADES)]
# 6 个核心评测指标维度（顺时针/径向排列：MAE, RMSE, MAPE, nRMSE, R2, SkillScore）
metric_names = ['MAE 误差', 'RMSE 误差', 'MAPE 偏差', 'nRMSE 波动', '拟合度 R²', '预测技巧分']

# 统一平滑编排叶节点角度：按 门01~门09 分布在整圆上，每个门内部按角度连续排列
# 为还原参考图底部的微开口与顶部视觉流向，将主扇区置于极坐标全覆盖（留出极小微缝便于阅读）
theta_all = np.linspace(0.03 * np.pi, 2.03 * np.pi, N_LEAVES, endpoint=False)
# 逆时针/顺时针视觉映射匹配：设定角度起点与门类连续块对应
clade_idx_all = np.repeat(np.arange(N_CLADES), N_PER_CLADE)

# 构建树状拓扑结构（无根辐射树 + 多级分枝节点）
# 根中心1个总节点 + 3个主簇 + 9个门簇 + 45个亚簇 + 180个叶节点
root_xy = np.array([0.0, 0.0])

# 每个门的中心角度
clade_center_angles = []
for c in range(N_CLADES):
    mask = (clade_idx_all == c)
    c_ang = np.mean(theta_all[mask])
    clade_center_angles.append(c_ang)
clade_center_angles = np.array(clade_center_angles)

# 3大超簇（每3个门合成1个超簇）
super_clades = [(0, 1, 2), (3, 4, 5), (6, 7, 8)]
super_node_r = 0.24
clade_node_r = 0.36
sub_node_r = 0.43
leaf_node_r = 0.48

# 计算门节点坐标
clade_nodes_xy = np.column_stack([
    clade_node_r * np.cos(clade_center_angles),
    clade_node_r * np.sin(clade_center_angles)
])

# 计算超簇节点坐标
super_nodes_xy = []
for sc in super_clades:
    ang = np.mean(clade_center_angles[list(sc)])
    super_nodes_xy.append([super_node_r * np.cos(ang), super_node_r * np.sin(ang)])
super_nodes_xy = np.array(super_nodes_xy)

# 计算180个叶节点内侧分枝基点坐标与末端坐标
leaf_base_r = 0.485
leaf_tip_r = 0.525
leaf_base_xy = np.column_stack([
    leaf_base_r * np.cos(theta_all),
    leaf_base_r * np.sin(theta_all)
])
leaf_tip_xy = np.column_stack([
    leaf_tip_r * np.cos(theta_all),
    leaf_tip_xy_y := leaf_base_r * np.sin(theta_all)  # placeholder replaced below
])
leaf_tip_xy = np.column_stack([
    leaf_tip_r * np.cos(theta_all),
    leaf_tip_r * np.sin(theta_all)
])

# 亚簇节点（每4个叶合并为1个亚簇，每门5个亚簇，共45个亚簇）
sub_nodes_xy = []
sub_leaf_groups = []
for c in range(N_CLADES):
    idx_start = c * N_PER_CLADE
    for s in range(5):
        g_idx = np.arange(idx_start + s * 4, idx_start + (s + 1) * 4)
        ang = np.mean(theta_all[g_idx])
        sub_nodes_xy.append([sub_node_r * np.cos(ang), sub_node_r * np.sin(ang)])
        sub_leaf_groups.append(g_idx)
sub_nodes_xy = np.array(sub_nodes_xy)

# 合成热图检测矩阵 (6圈 × 180叶节点)：1=有(检出)，0=无(未检出)
detect_matrix = np.zeros((6, N_LEAVES), dtype=int)
for m in range(6):
    for c in range(N_CLADES):
        # 每个门具有独特的指标优势模式，形成参考图中密集与稀疏交替的条带环
        base_prob = 0.22 + 0.55 * ((c * 2 + m) % 4) / 3.0
        if m in (0, 1) and c in (1, 3, 7):
            base_prob += 0.25
        if m in (2, 3) and c in (0, 4, 8):
            base_prob += 0.22
        if m in (4, 5) and c in (2, 5, 6):
            base_prob += 0.25
        base_prob = np.clip(base_prob, 0.12, 0.86)
        # 门内部采用局部相关性生成连续条带
        for j in range(N_PER_CLADE):
            idx = c * N_PER_CLADE + j
            prob = base_prob + 0.18 * np.sin(j * 0.7 + m)
            detect_matrix[m, idx] = 1 if np.random.rand() < prob else 0

# 合成外圈径向柱形图数据：相对丰度 / 综合评测指标得分 (范围 0 ~ 0.68)
radial_scores = np.zeros(N_LEAVES)
for c in range(N_CLADES):
    idx_start = c * N_PER_CLADE
    # 每个门有特定的峰值水平与离散尖峰
    clade_scale = 0.26 + 0.34 * np.abs(np.sin(c * 1.15 + 0.3))
    raw = np.random.gamma(shape=2.2, scale=clade_scale / 3.5, size=N_PER_CLADE)
    # 注入若干显著高丰度尖峰（还原参考图中一柱冲天的视觉效果）
    spikes = np.random.choice(N_PER_CLADE, size=3, replace=False)
    raw[spikes] *= np.random.uniform(1.6, 2.8, size=3)
    radial_scores[idx_start:idx_start + N_PER_CLADE] = raw

# 人为强化几个典型尖峰以完全还原参考图视觉张力
radial_scores[3] = 0.69   # 顶部突破 0.6 的极值尖峰
radial_scores[23] = 0.52
radial_scores[48] = 0.42
radial_scores[82] = 0.45
radial_scores[115] = 0.39
radial_scores[140] = 0.43
radial_scores = np.clip(radial_scores, 0.03, 0.70)

# ==============================================================================
# 3. 画布与极坐标主版式配置
# ==============================================================================
fig = plt.figure(figsize=(13.5, 11.2), dpi=200)
# 采用精准 GridSpec 分配左侧主极坐标图区与右侧图例安全区，杜绝任何重叠
gs = gridspec.GridSpec(
    1, 2, width_ratios=[3.6, 1.0],
    wspace=0.02, left=0.03, right=0.97, top=0.96, bottom=0.04
)

ax = fig.add_subplot(gs[0, 0], projection='polar')
ax_leg = fig.add_subplot(gs[0, 1])
ax_leg.axis('off')

# 极坐标旋转与方向设定（0度在正上方并顺时针延展，与参考图及常见环形图一致）
ax.set_theta_zero_location('N')
ax.set_theta_direction(-1)
ax.set_ylim(0, 1.02)
ax.axis('off')

# 背景同心参考圆线（浅灰极细环，建立标尺空间感）
for r_grid in [0.55, 0.68, 0.79, 0.89, 0.96]:
    circle_theta = np.linspace(0, 2 * np.pi, 360)
    ax.plot(circle_theta, np.full_like(circle_theta, r_grid),
            color='#E4E8EC', lw=0.85, zorder=1)

# ==============================================================================
# 4. 绘制外圈门类半透明背景扇形轨道（Clade Background Wedges）
# ==============================================================================
wedge_r_inner = 0.535
wedge_r_outer = 0.955
clade_colors_hex = []
for c in range(N_CLADES):
    base_col = PALETTE[c % len(PALETTE)]
    clade_colors_hex.append(base_col)
    idx_start = c * N_PER_CLADE
    idx_end = (c + 1) * N_PER_CLADE - 1
    # 若跨越 0 度边界则特殊处理
    th1 = theta_all[idx_start] - 0.018
    th2 = theta_all[idx_end] + 0.018
    if th2 < th1:
        th2 += 2 * np.pi
    # 绘制半透明淡彩背景扇区
    n_seg = 40
    seg_th = np.linspace(th1, th2, n_seg)
    ax.fill_between(
        seg_th, wedge_r_inner, wedge_r_outer,
        color=base_col, alpha=0.11, edgecolor='none', zorder=2
    )

# ==============================================================================
# 5. 绘制 6 圈蛋白/模型指标检出热图环（Detect Heatmap Rings）
# ==============================================================================
# 6个环由外向内排布，与参考图外圈柱图、内圈热图、中心树严丝合缝对应
ring_r_centers = [0.912, 0.870, 0.828, 0.786, 0.744, 0.702]
ring_height = 0.032
detect_dtheta = (theta_all[1] - theta_all[0]) * 0.70

color_detect_yes = '#8C8C8C'   # 检出=有：中深灰
color_detect_no = '#E8ECEF'    # 检出=无：极浅灰

for m_idx, r_c in enumerate(ring_r_centers):
    for i in range(N_LEAVES):
        th = theta_all[i]
        w_deg = np.degrees(detect_dtheta)
        t_deg = np.degrees(th) - w_deg / 2.0
        fill_col = color_detect_yes if detect_matrix[m_idx, i] == 1 else color_detect_no
        wedge = Wedge(
            center=(0, 0), r=r_c + ring_height / 2,
            theta1=t_deg, theta2=t_deg + w_deg, width=ring_height,
            facecolor=fill_col, edgecolor='none', zorder=4
        )
        ax.add_patch(wedge)

# ==============================================================================
# 6. 绘制外圈径向柱形图（Radial Bar Chart, 对应 相对丰度 / 综合得分）
# ==============================================================================
bar_base_r = 0.945
bar_width = (theta_all[1] - theta_all[0]) * 0.48

for i in range(N_LEAVES):
    val = radial_scores[i]
    if val <= 0.015:
        continue
    c_idx = clade_idx_all[i]
    bar_col = clade_colors_hex[c_idx]
    th = theta_all[i]
    r_end = bar_base_r + val * 0.58  # 映射至 0.98 顶部最大外环
    # 使用极坐标多边形绘制精准径向柱体
    dth = bar_width / 2.0
    t1, t2 = th - dth, th + dth
    verts_xy = np.array([
        [bar_base_r * np.cos(t1), bar_base_r * np.sin(t1)],
        [r_end * np.cos(t1), r_end * np.sin(t1)],
        [r_end * np.cos(t2), r_end * np.sin(t2)],
        [bar_base_r * np.cos(t2), bar_base_r * np.sin(t2)],
    ])
    # 若柱体特别高，加粗突出显示
    lw = 1.0 if val < 0.35 else 1.25
    poly = plt.Polygon(verts_xy, closed=True, facecolor=bar_col,
                       edgecolor=bar_col, lw=lw, alpha=0.92, zorder=5)
    ax.add_patch(poly)

# 在热图圈与外圈柱基之间加一条浅灰分隔细环线
th_Full = np.linspace(0, 2 * np.pi, 360)
ax.plot(th_Full, np.full_like(th_Full, 0.942),
        color='#D2D8DE', lw=0.8, zorder=3)

# ==============================================================================
# 7. 绘制中心无根辐射进化树（Unrooted Radial Phylogenetic Tree）
# ==============================================================================
# 7.1 根节点到超簇节点的深色主干束
for sc_idx, sc in enumerate(super_clades):
    sc_xy = super_nodes_xy[sc_idx]
    ax.plot([root_xy[0], sc_xy[0]], [root_xy[1], sc_xy[1]],
            color='#1A1A1A', lw=1.65, solid_capstyle='round', zorder=7)
    # 超簇到下属3个门节点
    for c in sc:
        c_xy = clade_nodes_xy[c]
        ax.plot([sc_xy[0], c_xy[0]], [sc_xy[1], c_xy[1]],
                color='#1A1A1A', lw=1.35, solid_capstyle='round', zorder=7)
        # 门节点到5个亚簇节点
        for s in range(5):
            sub_global_idx = c * 5 + s
            s_xy = sub_nodes_xy[sub_global_idx]
            ax.plot([c_xy[0], s_xy[0]], [c_xy[1], s_xy[1]],
                    color='#1F1F1F', lw=1.05, solid_capstyle='round', zorder=7)
            # 亚簇到4个叶基节点
            g_leaves = sub_leaf_groups[sub_global_idx]
            # 引入微小的随机内节点径向偏移以呈现真实系统发育树的分枝层次
            for l_idx in g_leaves:
                b_xy = leaf_base_xy[l_idx]
                # 中段转折微节点
                mid_xy = 0.55 * s_xy + 0.45 * b_xy + np.random.normal(0, 0.003, 2)
                ax.plot([s_xy[0], mid_xy[0]], [s_xy[1], mid_xy[1]],
                        color='#222222', lw=0.78, zorder=7)
                ax.plot([mid_xy[0], b_xy[0]], [mid_xy[1], b_xy[1]],
                        color='#222222', lw=0.68, zorder=7)
                # 叶柄连向热图内缘 (r=0.525)
                t_xy = leaf_tip_xy[l_idx]
                ax.plot([b_xy[0], t_xy[0]], [b_xy[1], t_xy[1]],
                        color='#333333', lw=0.52, zorder=6)

# 添加中心树根簇的深色节点圆点
ax.scatter([0], [0], s=18, color='#111111', zorder=9)

# ==============================================================================
# 8. 扇形内圈标尺与径向刻度标注（0.2 0.4 0.6 相对丰度）
# ==============================================================================
# 在底部偏右空白缺口区（约 160°~200° 极角方向）绘制清晰的同心弧标尺线与刻度文字
# 极坐标下 0°=北，顺时针为正；底部偏右约 168°~192°
scale_theta_vals = np.linspace(np.radians(162), np.radians(198), 60)
scale_ticks = [
    (0.2, 0.945 + 0.2 * 0.58),
    (0.4, 0.945 + 0.4 * 0.58),
    (0.6, 0.945 + 0.6 * 0.58),
]

# 在最外缘保留浅灰标尺弧线
for val, r_tick in scale_ticks:
    ax.plot(scale_theta_vals, np.full_like(scale_theta_vals, r_tick),
            color='#C6CDD4', lw=0.9, ls='--', zorder=3)

# 添加高对比度标尺微线段与文字标注（置于正下方/右下方安全缺口或内圈空白层）
# 为避免遮挡密集柱体，复刻参考图在右下象限内圈空隙平行排列刻度数字与中文标题
label_angle_rad = np.radians(166)
# 放置“相对丰度”及“0.2 0.4 0.6”标签于图心右下方精准位置
ax.text(
    np.radians(155), 0.72, '模型指标\n相对得分', fontsize=11.5,
    color='#1F2933', ha='center', va='center', linespacing=1.25,
    bbox=dict(boxstyle='round,pad=0.28', facecolor='white', edgecolor='none', alpha=0.92),
    zorder=15
)
ax.text(
    np.radians(176), 0.72, '0.2  0.4  0.6', fontsize=10.5,
    color='#334155', ha='center', va='center',
    bbox=dict(boxstyle='round,pad=0.25', facecolor='white', edgecolor='none', alpha=0.92),
    zorder=15
)

# 同时在内圈紧贴热图环处标明6层评测指标名称（以极小字号逆时针方向排布，极简不撞字）
# 在左侧 270° 方向引出一条整齐的阶梯刻度引线以强化科研标尺感
tick_ruler_theta = np.radians(282)
for val in [0.2, 0.4, 0.6]:
    r_pos = 0.945 + val * 0.58
    x0, y0 = r_pos * np.cos(tick_ruler_theta), r_pos * np.sin(tick_ruler_theta)
    ax.plot([tick_ruler_theta - 0.025, tick_ruler_theta + 0.025], [r_pos, r_pos],
            color='#475569', lw=1.1, zorder=12)
    ax.text(tick_ruler_theta - 0.065, r_pos, f'·{val:.1f}', fontsize=8.5,
            color='#334155', ha='right', va='center', zorder=13)

# ==============================================================================
# 9. 右侧出版级图例与色标系统（完全置于独立安全子面板 ax_leg）
# ==============================================================================
ax_leg.set_xlim(0, 1)
ax_leg.set_ylim(0, 1)

# 9.1 “检出”图例项（灰色方块：有 / 无）
y_cursor = 0.92
ax_leg.text(0.08, y_cursor, '检出状态', fontsize=12.5, fontweight='bold',
            color='#111827', va='center', ha='left')
y_cursor -= 0.055
for label_txt, col_hex in [('有 (检出)', color_detect_yes), ('无 (未检出)', color_detect_no)]:
    ax_leg.add_patch(Rectangle((0.10, y_cursor - 0.013), 0.065, 0.026,
                               facecolor=col_hex, edgecolor='#CBD5E1', lw=0.6))
    ax_leg.text(0.21, y_cursor, label_txt, fontsize=11, color='#1F2933', va='center')
    y_cursor -= 0.045

# 9.2 “门”分类图例项（门01 ~ 门09）
y_cursor -= 0.025
ax_leg.text(0.08, y_cursor, '模型门类', fontsize=12.5, fontweight='bold',
            color='#111827', va='center', ha='left')
y_cursor -= 0.048
for c in range(N_CLADES):
    col_hex = clade_colors_hex[c]
    ax_leg.add_patch(Rectangle((0.10, y_cursor - 0.012), 0.065, 0.024,
                               facecolor=col_hex, edgecolor='none', alpha=0.90))
    ax_leg.text(0.21, y_cursor, clade_names[c], fontsize=10.5,
                color='#1F2933', va='center')
    y_cursor -= 0.038

# 9.3 底部渐变评测指标色标条（绑定 CMAP，展示核心连续评测梯度）
y_cursor -= 0.025
ax_leg.text(0.08, y_cursor, '综合预测效能', fontsize=12.0, fontweight='bold',
            color='#111827', va='center', ha='left')
y_cursor -= 0.045

# 绘制梯度色块条（贴合 CMAP，12级精细离散过渡，保证矢量渲染极速清晰）
n_grad = 12
bar_x0, bar_y0 = 0.10, y_cursor - 0.015
bar_w, bar_h = 0.66, 0.022
for k in range(n_grad):
    frac = k / (n_grad - 1)
    c_rgba = CMAP(frac)
    ax_leg.add_patch(Rectangle(
        (bar_x0 + k * bar_w / n_grad, bar_y0), bar_w / n_grad + 0.002, bar_h,
        facecolor=c_rgba, edgecolor='none'
    ))
ax_leg.add_patch(Rectangle((bar_x0, bar_y0), bar_w, bar_h,
                           facecolor='none', edgecolor='#94A3B8', lw=0.7))

ax_leg.text(bar_x0, bar_y0 - 0.018, '低效/高误差', fontsize=9.5,
            color='#475569', ha='left', va='top')
ax_leg.text(bar_x0 + bar_w, bar_y0 - 0.018, '高效/低误差', fontsize=9.5,
            color='#475569', ha='right', va='top')

# 9.4 补充6个环对应评测指标说明（整洁排列于色标下方，无任何重叠）
y_cursor = bar_y0 - 0.062
ax_leg.text(0.08, y_cursor, '同心检出环指标 (外→内)', fontsize=11.0, fontweight='bold',
            color='#111827', va='center', ha='left')
y_cursor -= 0.035
for idx_m, m_name in enumerate(metric_names):
    ax_leg.text(0.11, y_cursor, f'R{idx_m+1}: {m_name}', fontsize=9.8,
                color='#334155', va='center', ha='left')
    y_cursor -= 0.032

# ==============================================================================
# 10. 保存高分辨率成图
# ==============================================================================
plt.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()