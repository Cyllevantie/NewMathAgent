import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import Patch
from scipy import stats

# ==================== 原生动态配色接口 ====================
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except ImportError:
    # 顶刊高雅浅亮科研配色回退方案
    PALETTE = [
        '#6BAED6', '#F6A66B', '#7BC8A4', '#E5989B', '#9E9AC8', '#80B1D3'
    ]
    CMAP = plt.cm.viridis

# 全局字体与画布配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

np.random.seed(42)

# ==================== 合成科研数据生成 ====================
# 科研题材：光伏风电出力预测模型多指标评测
inner_labels = ['气象特征维', '时序动态维', '空间拓扑维']
inner_pcts = [35, 25, 20]
inner_rem = 100 - sum(inner_pcts)  # 20%

# 外圈细分指标映射到各大维度 (保持外圈顺序与内圈扇区及参考图一致)
# 按顺时针从顶部偏左开始排布
outer_items = [
    ('A1', 50, PALETTE[0]),
    ('A2', 42, PALETTE[0]),
    ('C1', 36, PALETTE[2]),
    ('A3', 38, PALETTE[0]),
    ('B1', 42, PALETTE[1]),
    ('B2', 38, PALETTE[1]),
    ('D1', 34, PALETTE[3]),
    ('E1', 32, PALETTE[4]),
    ('B3', 30, PALETTE[1]),
    ('C2', 34, PALETTE[2]),
    ('C3', 28, PALETTE[2]),
    ('D2', 30, PALETTE[3]),
    ('B4', 32, PALETTE[1]),
    ('E2', 28, PALETTE[4]),
    ('C4', 26, '#B3D9C2'),
    ('A4', 22, '#B3D1E8'),
    ('D3', 20, '#F0C1C3'),
    ('A5', 18, '#C9C7E0'),
]

outer_labels = [item[0] for item in outer_items]
outer_vals = [item[1] for item in outer_items]
outer_colors = [item[2] for item in outer_items]
n_outer = len(outer_labels)

# 右面板：较上期变化 (分组对比水平误差棒与 P 值列)
categories = ['类别A', '类别B', '类别C', '类别D', '类别E']
cat_colors = [PALETTE[0], PALETTE[1], PALETTE[2], PALETTE[3], PALETTE[4]]
deltas = [2.4, -1.2, 0.6, -1.5, 0.0]
err_low = [2.7, 2.6, 2.9, 2.5, 2.8]
err_high = [2.9, 2.7, 2.8, 2.6, 2.8]
p_vals = [0.27, 0.43, 0.66, 0.30, 1.00]

# ==================== 画布与网格布局 ====================
fig = plt.figure(figsize=(14.5, 6.4), dpi=200)
gs = gridspec.GridSpec(
    1, 2, width_ratios=[1.22, 1.0],
    wspace=0.30, left=0.06, right=0.94, top=0.86, bottom=0.13
)

# ==================== 子面板 (a): 双层清新环形图 ====================
ax_a = fig.add_subplot(gs[0], projection='polar')
ax_a.set_theta_offset(np.pi / 2)
ax_a.set_theta_direction(-1)

R_INNER = 0.36
R_OUTER_BASE = 0.78
max_val = 52.0
MAX_BAR_H = 0.42

# 外圈角度均匀分布
angles_outer = np.linspace(0, 2 * np.pi, n_outer, endpoint=False)
theta_step = 2 * np.pi / n_outer
theta_width_outer = theta_step * 0.68
angles_centers = angles_outer + theta_step * 0.5

# 绘制外圈柱体
for idx in range(n_outer):
    h_norm = outer_vals[idx] / max_val * MAX_BAR_H
    ax_a.bar(
        angles_centers[idx],
        h_norm,
        width=theta_width_outer,
        bottom=R_OUTER_BASE,
        color=outer_colors[idx],
        edgecolor='white',
        linewidth=1.1,
        zorder=3
    )

# 绘制外圈放射状折线引导标签 (保持径向排布，零重叠错位)
for idx in range(n_outer):
    ang = angles_centers[idx]
    h_norm = outer_vals[idx] / max_val * MAX_BAR_H
    r_top = R_OUTER_BASE + h_norm

    # 计算象限对齐方式
    cos_a = np.cos(ang)
    sin_a = np.sin(ang)
    ha_align = 'left' if cos_a >= 0.05 else ('right' if cos_a <= -0.05 else 'center')
    va_align = 'bottom' if sin_a >= 0.05 else ('top' if sin_a <= -0.05 else 'center')

    # 放射状折线引导
    r_elbow = r_top + 0.045
    r_end = r_top + 0.085
    # 径向延长线加水平短折线
    ax_a.plot(
        [ang, ang], [r_top - 0.01, r_elbow],
        color='#64748B', lw=0.85, zorder=2
    )
    if abs(cos_a) >= 0.25:
        dx_ang = 0.055 * (1 if cos_a > 0 else -1)
        ax_a.plot(
            [ang, ang + dx_ang], [r_elbow, r_elbow],
            color='#64748B', lw=0.85, zorder=2
        )
        label_ang = ang + dx_ang * 1.15
        label_r = r_elbow
        ha_text = 'left' if cos_a > 0 else 'right'
        va_text = 'center'
    else:
        label_ang = ang
        label_r = r_end + 0.025
        ha_text = 'center'
        va_text = 'bottom' if sin_a > 0 else 'top'

    ax_a.text(
        label_ang, label_r, outer_labels[idx],
        ha=ha_text, va=va_text,
        fontsize=8.8, fontweight='semibold', color='#2D3748',
        rotation=0, zorder=7
    )

# 绘制内圈4个主扇区 (3大维度 + 基准缺口)
inner_all_pcts = inner_pcts + [inner_rem]
inner_all_colors = [PALETTE[0], PALETTE[1], PALETTE[2], '#DCE4EC']
inner_start_angles = np.cumsum([0] + [p / 100 * 2 * np.pi for p in inner_all_pcts[:-1]])
inner_widths = [p / 100 * 2 * np.pi * 0.96 for p in inner_all_pcts]

for i, pct in enumerate(inner_all_pcts):
    theta_center = inner_start_angles[i] + pct / 100 * np.pi
    width_rad = inner_widths[i]
    ax_a.bar(
        theta_center,
        R_OUTER_BASE - 0.05 - R_INNER,
        width=width_rad,
        bottom=R_INNER,
        color=inner_all_colors[i],
        edgecolor='white',
        linewidth=1.6,
        zorder=4
    )

# 内圈文字标签 (居中清晰排布)
ax_a.text(
    np.radians(52), R_INNER + 0.16, '气象特征维\n35%',
    ha='center', va='center', fontsize=10.5, fontweight='bold', color='#1F2937', zorder=6
)
ax_a.text(
    np.radians(132), R_INNER + 0.16, '时序动态维\n25%',
    ha='center', va='center', fontsize=10.5, fontweight='bold', color='#1F2937', zorder=6
)
ax_a.text(
    np.radians(215), R_INNER + 0.16, '空间拓扑维\n20%',
    ha='center', va='center', fontsize=10.5, fontweight='bold', color='#1F2937', zorder=6
)
# 缺口区域 8% 与 12%
ax_a.text(
    np.radians(268), R_INNER + 0.16, '8%',
    ha='center', va='center', fontsize=9.2, fontweight='bold', color='#374151', zorder=6
)
ax_a.text(
    np.radians(315), R_INNER + 0.16, '12%',
    ha='center', va='center', fontsize=9.2, fontweight='bold', color='#374151', zorder=6
)

# 内圈至中心分割灰线
for ang_deg in [95, 185, 257]:
    ang_rad = np.radians(ang_deg)
    ax_a.plot([ang_rad, ang_rad], [0.22, R_INNER], color='#9CA3AF', lw=0.9, zorder=5)

# 外圈刻度标尺 (50, 25, 0) 放置在左上空白缺口区
scale_ang = np.radians(298)
for val, frac in [(0, 0.0), (25, 0.21), (50, 0.42)]:
    r_pos = R_OUTER_BASE + frac
    ax_a.text(
        scale_ang, r_pos, str(val),
        ha='right', va='center', fontsize=8.5, color='#374151', fontweight='medium'
    )
ax_a.plot(
    [scale_ang, scale_ang], [R_OUTER_BASE, R_OUTER_BASE + MAX_BAR_H],
    color='#6B7280', lw=1.0, zorder=5
)
for frac in [0.0, 0.21, 0.42]:
    ax_a.plot(
        [scale_ang - 0.05, scale_ang], [R_OUTER_BASE + frac, R_OUTER_BASE + frac],
        color='#6B7280', lw=0.9, zorder=5
    )

# 极坐标隐藏边框与刻度
ax_a.set_ylim(0, 1.24)
ax_a.set_axis_off()

# 子面板 (a) 角标
ax_a.text(
    np.radians(180), 1.42, '(a) 本期构成 (n = 600)',
    ha='center', va='center', fontsize=12.0, fontweight='bold', color='#1E293B',
    bbox=dict(
        boxstyle='round,pad=0.36',
        facecolor='#F1F5F9',
        edgecolor='#CBD5E1',
        linewidth=0.9
    ),
    clip_on=False
)

# ==================== 子面板 (b): 较上期变化水平对比与P值 ====================
ax_b = fig.add_subplot(gs[1])

y_pos = np.arange(len(categories))[::-1]  # 从上到下 A -> E
x_left_min, x_left_max = -6.5, 7.8

# 零基准线与辅助网格线
ax_b.axvline(0, color='#475569', lw=1.3, zorder=2)
for xtick in [-5, 5]:
    ax_b.axvline(xtick, color='#E2E8F0', lw=0.85, ls='--', zorder=1)

# 水平误差线与圆点标记
for i, y in enumerate(y_pos):
    d = deltas[i]
    el, eh = err_low[i], err_high[i]
    c = cat_colors[i]

    # 95% CI 误差线
    ax_b.plot([d - el, d + eh], [y, y], color='#334155', lw=1.35, zorder=3)
    cap_h = 0.15
    ax_b.plot([d - el, d - el], [y - cap_h, y + cap_h], color='#334155', lw=1.35, zorder=3)
    ax_b.plot([d + eh, d + eh], [y - cap_h, y + cap_h], color='#334155', lw=1.35, zorder=3)

    # 数据圆点
    ax_b.scatter(d, y, s=115, color=c, edgecolor='#1E293B', linewidth=1.2, zorder=4)

    # 左侧彩色类别图例与标签
    ax_b.text(
        x_left_min - 0.25, y, categories[i],
        ha='right', va='center',
        fontsize=10.5, fontweight='bold', color=c
    )

    # 右侧 P 值对齐列
    ax_b.text(
        x_left_max + 0.15, y, f'P = {p_vals[i]:.2f}',
        ha='left', va='center',
        fontsize=10.2, fontweight='medium', color='#334155'
    )

# 顶部 χ² 检验总标题
ax_b.text(
    0.5, 4.72, 'χ² 检验 P = 0.67',
    ha='center', va='center',
    fontsize=10.8, fontweight='medium', color='#475569'
)

# 子面板 (b) 角标
ax_b.text(
    0.12, 5.28, '(b) 较上期变化',
    ha='center', va='center', fontsize=12.0, fontweight='bold', color='#1E293B',
    bbox=dict(
        boxstyle='round,pad=0.36',
        facecolor='#F1F5F9',
        edgecolor='#CBD5E1',
        linewidth=0.9
    ),
    clip_on=False
)

# 补齐面板 (b) 色块图例 (置于画布外安全区)
legend_handles = [
    Patch(facecolor=cat_colors[i], edgecolor='#475569', linewidth=0.6, label=categories[i])
    for i in range(len(categories))
]
ax_b.legend(
    handles=legend_handles,
    loc='upper center',
    bbox_to_anchor=(0.48, -0.14),
    ncol=5, frameon=False,
    fontsize=9.5, handlelength=1.1, handleheight=1.1,
    columnspacing=1.2, handletextpad=0.4
)

# 坐标轴范围与刻度
ax_b.set_xlim(x_left_min, x_left_max)
ax_b.set_ylim(-0.65, 5.0)
ax_b.set_yticks([])
ax_b.set_xticks([-5, 0, 5])
ax_b.set_xticklabels(['-5', '0', '5'], fontsize=10, color='#334155')
ax_b.set_xlabel('占比变化 (百分点)', fontsize=11, fontweight='medium', color='#1E293B', labelpad=8)

# 清理多余框线
ax_b.spines['top'].set_visible(False)
ax_b.spines['right'].set_visible(False)
ax_b.spines['left'].set_visible(False)
ax_b.spines['bottom'].set_color('#475569')
ax_b.spines['bottom'].set_linewidth(1.1)

# 保存输出
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")