import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Wedge, Circle, Arc
from matplotlib.colors import LinearSegmentedColormap, Normalize
from matplotlib.cm import ScalarMappable
from core.figures.plot_utils import get_palette, get_colormap

# ==========================================
# 1. 全局样式与配色接口
# ==========================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

np.random.seed(42)

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 连续发散渐变热图色标（绿-浅绿-白-粉红-深洋红）
heat_cmap = LinearSegmentedColormap.from_list(
    "HeatGreenMagenta",
    ["#2E7D32", "#66BB6A", "#A5D6A7", "#FFFFFF", "#F48FB1", "#AD1457"]
)

# q值显著性连续色标（深红-橙-黄-浅绿）
qval_cmap = LinearSegmentedColormap.from_list(
    "QvalRedYellow",
    ["#B71C1C", "#E53935", "#FB8C00", "#FDD835", "#DCE775"]
)


# ==========================================
# 2. 原创科研数据：供应链韧性恢复与应急库存权衡
# ==========================================
# 中心三圆韦恩集合数据
venn_data = {
    "left_only": 18,
    "right_only": 26,
    "bottom_only": 11,
    "left_right": 2,
    "left_bottom": 1,
    "right_bottom": 1,
    "all_three": 1,
}

# 三个扇区：缓冲稳健(左上)、敏捷响应(右侧)、协同恢复(底部)
sectors = [
    {
        "name": "缓冲稳健",
        "color": "#BFE3E0",
        "border": "#6FB5AE",
        "angles": (108, 172),
        "dot_color": "#B71C1C",
        "labels": [
            "Gu2", "Hu5", "Se2", "Ni8", "Lo1", "Hi9", "Mi8",
            "Bo1", "Ca5", "Ce1", "To7", "Co4", "Gu4", "Di1"
        ],
        "qvals_sig": [
            0.05, 0.12, 0.15, 0.08, 0.22, 0.04, 0.18,
            0.25, 0.09, 0.11, 0.16, 0.07, 0.20, 0.10
        ],
    },
    {
        "name": "敏捷响应",
        "color": "#B8D4EA",
        "border": "#6C9BC2",
        "angles": (5, 72),
        "dot_color": "#C62828",
        "labels": [
            "Ca6", "Bu6", "Ni8", "Nu2", "Ha2", "Ta4", "Fo7", "He7", "Ko5", "Ni7",
            "Ni6", "Ki8", "Te4", "Li2", "Bu3", "Po6", "Hi6", "So1", "Hu6", "Di9"
        ],
        "qvals_sig": [
            0.08, 0.14, 0.19, 0.06, 0.25, 0.11, 0.04, 0.21, 0.15, 0.09,
            0.17, 0.12, 0.07, 0.23, 0.05, 0.18, 0.10, 0.16, 0.13, 0.22
        ],
    },
    {
        "name": "协同恢复",
        "color": "#F9CEA7",
        "border": "#DD8D4F",
        "angles": (222, 324),
        "dot_color": "#B71C1C",
        "labels": [
            "Ka1", "Ka5", "Pe5", "Pi4", "Ku6", "Pe2", "Da7", "Ce2", "Do5",
            "Pe9", "Pu7", "Mi6", "So3", "Pe7", "Pu9", "Fa2", "Mi8", "Ki4",
            "Nu4", "Le3", "Ru7", "Ra9", "Ko9", "Ne6", "Me7", "De2"
        ],
        "qvals_sig": [
            0.06, 0.15, 0.09, 0.22, 0.04, 0.18, 0.12, 0.07, 0.24,
            0.11, 0.16, 0.05, 0.20, 0.13, 0.08, 0.19, 0.14, 0.03,
            0.21, 0.10, 0.17, 0.06, 0.23, 0.15, 0.12, 0.09
        ],
    },
]

# 5层同心热图对应的供应链韧性维度
tissues = ["上游库存", "核心枢纽", "干线响应", "边缘缓冲", "峰值恢复"]
n_heat_rings = len(tissues)


# ==========================================
# 3. 画布与极坐标径向层级规划
# ==========================================
fig = plt.figure(figsize=(12.2, 9.2), dpi=200, facecolor='#FFFFFF')

# 主绘图轴（居中偏左，为右侧双色标留足空间）
ax = fig.add_axes([0.04, 0.05, 0.76, 0.90])
ax.set_aspect('equal')
ax.axis('off')

# 环形层级半径规划（保证中心韦恩清爽居中、环形热图完整无挤压）
r_venn_limit = 0.70   # 中心韦恩区域最大半径限制
r_arc_in = 0.78       # 中间分类弧形带内径
r_arc_out = 0.92      # 中间分类弧形带外径
r_dot = 0.96          # 显著性点圈半径
r_heat_in = 1.00      # 多层同心热图内径
r_heat_out = 1.54     # 多层同心热图外径
ring_h = (r_heat_out - r_heat_in) / n_heat_rings
r_label = r_heat_out + 0.065  # 放射状指标标签半径

# 计算扇区列宽与参数
sector_infos = []
for idx, s in enumerate(sectors):
    a0, a1 = s["angles"]
    n_col = len(s["labels"])
    sector_infos.append({
        "idx": idx,
        "a0": a0,
        "a1": a1,
        "span": a1 - a0,
        "n_col": n_col,
        "col_width": (a1 - a0) / n_col,
        "data": s,
    })

# 设定统一的径向显示范围，保证整体环形完全对称且在画布内居中
ax.set_xlim(-1.88, 1.88)
ax.set_ylim(-1.88, 1.88)


# ==========================================
# 4. 生成并绘制外围多层同心环形热图
# ==========================================
norm_heat = Normalize(vmin=0.0, vmax=0.42)

for sinfo in sector_infos:
    s = sinfo["data"]
    n_col = sinfo["n_col"]
    a0 = sinfo["a0"]
    cw = sinfo["col_width"]

    # 构造高对比度分块表达比例矩阵（模拟供应链恢复指标）
    mat = np.zeros((n_heat_rings, n_col))
    for r in range(n_heat_rings):
        for c in range(n_col):
            val = np.random.beta(1.5, 2.2) * 0.28
            if (r + c * 2 + sinfo["idx"]) % 7 == 0:
                val = 0.33 + np.random.rand() * 0.08
            elif (r * 2 + c) % 5 == 0:
                val = 0.04 + np.random.rand() * 0.07
            elif (r + c + sinfo["idx"]) % 4 == 0:
                val = 0.18 + np.random.rand() * 0.08
            mat[r, c] = val
    sinfo["heat_mat"] = mat

    for c in range(n_col):
        theta1 = a0 + c * cw
        theta2 = a0 + (c + 1) * cw
        theta_mid = 0.5 * (theta1 + theta2)

        for r in range(n_heat_rings):
            rr0 = r_heat_in + r * ring_h
            rr1 = rr0 + ring_h
            fc = heat_cmap(norm_heat(mat[r, c]))

            wedge = Wedge(
                center=(0, 0),
                r=rr1,
                theta1=theta1,
                theta2=theta2,
                width=ring_h,
                facecolor=fc,
                edgecolor='white',
                linewidth=0.5,
                zorder=3
            )
            ax.add_patch(wedge)

        # 绘制外圈放射状指标标签（确保零重叠、无倒置）
        rad = np.deg2rad(theta_mid)
        x_t = r_label * np.cos(rad)
        y_t = r_label * np.sin(rad)

        rot = theta_mid
        if 90 < theta_mid < 270:
            rot = theta_mid + 180
            ha = 'right'
        else:
            ha = 'left'

        ax.text(
            x_t, y_t, s["labels"][c],
            fontsize=8.4,
            color='#222222',
            rotation=rot - 90,
            rotation_mode='anchor',
            ha=ha,
            va='center',
            zorder=10
        )


# ==========================================
# 5. 绘制中间弧形分区带与q值显著性点圈
# ==========================================
for sinfo in sector_infos:
    s = sinfo["data"]
    a0, a1 = sinfo["a0"], sinfo["a1"]
    n_col = sinfo["n_col"]
    cw = sinfo["col_width"]

    # 粗弧形分类带
    arc_wedge = Wedge(
        center=(0, 0),
        r=r_arc_out,
        theta1=a0 + 1.0,
        theta2=a1 - 1.0,
        width=r_arc_out - r_arc_in,
        facecolor=s["color"],
        edgecolor=s["border"],
        linewidth=1.2,
        zorder=4
    )
    ax.add_patch(arc_wedge)

    # 弧形中央类别文字（按切向对齐且保持正向可读）
    mid_ang = 0.5 * (a0 + a1)
    r_arc_mid = 0.5 * (r_arc_in + r_arc_out)
    rad_mid = np.deg2rad(mid_ang)
    tx = r_arc_mid * np.cos(rad_mid)
    ty = r_arc_mid * np.sin(rad_mid)

    rot_arc = mid_ang - 90
    if 90 < mid_ang < 270:
        rot_arc += 180
    ax.text(
        tx, ty, s["name"],
        fontsize=10.5,
        fontweight='bold',
        color='#2B2B2B',
        rotation=rot_arc,
        ha='center',
        va='center',
        zorder=8
    )

    # q值显著性点圈（红色菱形显著 / 黄色圆点非显著）
    for c in range(n_col):
        ang_c = a0 + (c + 0.5) * cw
        rad_c = np.deg2rad(ang_c)
        dx = r_dot * np.cos(rad_c)
        dy = r_dot * np.sin(rad_c)

        if s["qvals_sig"][c] < 0.12:
            ax.scatter(
                [dx], [dy],
                marker='D',
                s=24,
                color=s["dot_color"],
                edgecolors='none',
                zorder=8
            )
        else:
            ax.scatter(
                [dx], [dy],
                marker='o',
                s=18,
                color='#F6C86E',
                edgecolors='none',
                zorder=8
            )


# ==========================================
# 6. 绘制中心三圆韦恩图与核心标题
# ==========================================
# 三个圆以原点为中心呈等边三角形对称分布，完全处于 r <= 0.68 区域内
venn_r = 0.26
dist = 0.18

c_left = (-0.12, 0.14)    # 左上圆：缓冲稳健
c_right = (0.14, 0.10)    # 右上圆：敏捷响应
c_bottom = (0.01, -0.16)  # 底部圆：协同恢复

# 绘制底层柔和半透明韦恩圆
venn_left = Circle(c_left, venn_r, facecolor='#B8D4EA', edgecolor='#7FA8C9', linewidth=1.2, alpha=0.65, zorder=5)
venn_right = Circle(c_right, venn_r, facecolor='#F9CEA7', edgecolor='#DD9A63', linewidth=1.2, alpha=0.65, zorder=5)
venn_bottom = Circle(c_bottom, venn_r, facecolor='#BFE3E0', edgecolor='#6FB5AE', linewidth=1.2, alpha=0.65, zorder=5)

ax.add_patch(venn_left)
ax.add_patch(venn_right)
ax.add_patch(venn_bottom)

# 韦恩各分区清晰居中数字
# 1) 单集合独占区
ax.text(-0.17, 0.20, str(venn_data["left_only"]), fontsize=9.2, ha='center', va='center', color='#1F2D3D', zorder=9)
ax.text(0.19, 0.16, str(venn_data["right_only"]), fontsize=9.2, ha='center', va='center', color='#1F2D3D', zorder=9)
ax.text(0.01, -0.29, str(venn_data["bottom_only"]), fontsize=9.2, ha='center', va='center', color='#1F2D3D', zorder=9)

# 2) 两两交集区
ax.text(0.00, 0.11, str(venn_data["left_right"]), fontsize=8.2, ha='center', va='center', color='#1F2D3D', zorder=9)
ax.text(-0.10, -0.05, str(venn_data["left_bottom"]), fontsize=8.2, ha='center', va='center', color='#1F2D3D', zorder=9)
ax.text(0.12, -0.06, str(venn_data["right_bottom"]), fontsize=8.2, ha='center', va='center', color='#1F2D3D', zorder=9)

# 3) 三集合交集区
ax.text(0.005, -0.01, str(venn_data["all_three"]), fontsize=8.4, ha='center', va='center', color='#1F2D3D', zorder=9)


# ==========================================
# 7. 右侧双色标（热图色标 + q值色标）
# ==========================================
# 热图色标
cax_heat = fig.add_axes([0.83, 0.55, 0.022, 0.32])
sm_heat = ScalarMappable(cmap=heat_cmap, norm=Normalize(vmin=0.0, vmax=0.42))
sm_heat.set_array([])
cb_heat = fig.colorbar(sm_heat, cax=cax_heat)
cb_heat.set_label("恢复指标比例", fontsize=9.5, color='#222222')
cb_heat.ax.tick_params(labelsize=8.2, colors='#222222')
cb_heat.outline.set_edgecolor('#CCCCCC')

# q值显著性色标
cax_qval = fig.add_axes([0.83, 0.13, 0.022, 0.32])
sm_q = ScalarMappable(cmap=qval_cmap, norm=Normalize(vmin=0.0, vmax=0.25))
sm_q.set_array([])
cb_q = fig.colorbar(sm_q, cax=cax_qval)
cb_q.set_label("q 值显著性", fontsize=9.5, color='#222222')
cb_q.ax.tick_params(labelsize=8.2, colors='#222222')
cb_q.outline.set_edgecolor('#CCCCCC')

# q值显著性点图例
legend_patch1 = plt.Line2D([0], [0], marker='D', color='w', label='显著 (q < 0.12)',
                           markerfacecolor='#B71C1C', markersize=7)
legend_patch2 = plt.Line2D([0], [0], marker='o', color='w', label='非显著 (q ≥ 0.12)',
                           markerfacecolor='#F6C86E', markersize=7)
ax.legend(handles=[legend_patch1, legend_patch2], loc='lower left',
          bbox_to_anchor=(0.0, -0.03), frameon=False, fontsize=8.5,
          handletextpad=0.5, labelspacing=0.6)

# 顶部标题
fig.text(0.42, 0.97, "供应链韧性恢复与应急库存权衡 —— 三层环形热图与韦恩交集",
         ha='center', va='top', fontsize=14, fontweight='bold', color='#1F2D3D')

plt.show()