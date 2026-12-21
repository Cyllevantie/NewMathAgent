import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt

# 原生动态配色接口
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = ['#2B6CB0', '#2F855A', '#C53030', '#6B46C1', '#B7791F', '#319795']
    CMAP = 'viridis'

# 中文字体回退配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

np.random.seed(42)

# ============================================================
# 原创科研题材：智能制造车间多目标调度性能
# 外圈分组环 A-B-C 高亮为“核心效率组”，D-H 为“综合保障组”
# A: 完工周期  B: 设备利用率  C: 能耗效率  D: 交期达成率
# E: 换模损耗  F: 负荷均衡度  G: 在制品周转  H: 鲁棒抗扰性
# ============================================================
dims = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H']
n_dims = len(dims)
theta = np.linspace(0, 2 * np.pi, n_dims, endpoint=False)
sector_width = 2 * np.pi / n_dims

# 三个调度方案的 8 维归一化性能数据（0~1）
data = {
    '(a) 方案一 · 均衡型': {
        'vals': [0.78, 0.82, 0.66, 0.48, 0.44, 0.58, 0.62, 0.40],
        'color': PALETTE[0],
    },
    '(b) 方案二 · 低碳型': {
        'vals': [0.44, 0.86, 0.72, 0.54, 0.58, 0.88, 0.86, 0.76],
        'color': PALETTE[1],
    },
    '(c) 方案三 · 敏捷型': {
        'vals': [0.50, 0.62, 0.88, 0.64, 0.86, 0.48, 0.92, 0.54],
        'color': PALETTE[2],
    },
}

# 画布与 GridSpec 布局
fig, axes = plt.subplots(
    1, 3,
    figsize=(14.0, 5.2),
    subplot_kw={'projection': 'polar'}
)
plt.subplots_adjust(
    left=0.025, right=0.975,
    top=0.84, bottom=0.05,
    wspace=0.16
)

# 外圈分组环几何参数
r_inner = 1.10
r_outer = 1.36
r_max = 1.46
ring_highlight_color = '#A6BDD0'  # A-B-C 高亮组蓝灰
ring_base_color = '#E1E4E7'       # D-H 基础浅灰

theta_fine = np.linspace(0, 2 * np.pi, 360)

for ax, (title, info) in zip(axes, data.items()):
    # 极坐标方向：A 在正上方，顺时针 B-H
    ax.set_theta_zero_location('N')
    ax.set_theta_direction(-1)
    ax.set_ylim(0, r_max)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.grid(False)
    ax.spines['polar'].set_visible(False)
    ax.set_facecolor('white')

    # 1. 内部同心圆参考网格（极淡）
    for r_grid in [0.28, 0.56, 0.84]:
        ax.plot(
            theta_fine, np.full_like(theta_fine, r_grid),
            color='#E6EAEE', lw=0.75, zorder=0
        )

    # 2. 八条径向参考线（极淡）
    for t in theta:
        ax.plot(
            [t, t], [0, r_inner],
            color='#E2E7EB', lw=0.75, zorder=0
        )

    # 3. 外圈分组环：A-B-C 蓝灰高亮，D-H 浅灰
    for i, t in enumerate(theta):
        ring_color = ring_highlight_color if i in (0, 1, 2) else ring_base_color
        ax.bar(
            t,
            height=r_outer - r_inner,
            width=sector_width,
            bottom=r_inner,
            align='center',
            color=ring_color,
            edgecolor='white',
            linewidth=1.8,
            zorder=2
        )

    # 外环内外缘纯白细边界
    ax.plot(
        theta_fine, np.full_like(theta_fine, r_inner),
        color='#FFFFFF', lw=1.8, zorder=3
    )
    ax.plot(
        theta_fine, np.full_like(theta_fine, r_outer),
        color='#FFFFFF', lw=1.8, zorder=3
    )

    # 4. 外环字母标注 A-H（正立、居中）
    r_label = (r_inner + r_outer) / 2.0
    for i, ch in enumerate(dims):
        ax.text(
            theta[i], r_label, ch,
            ha='center', va='center',
            fontsize=13.5, fontweight='bold',
            color='#1E2A32', rotation=0,
            zorder=5
        )

    # 5. 内部数据雷达多边形
    vals = np.asarray(info['vals'], dtype=float)
    color = info['color']
    theta_closed = np.append(theta, theta[0])
    vals_closed = np.append(vals, vals[0])

    ax.fill(
        theta_closed, vals_closed,
        color=mpl.colors.to_rgba(color, 0.22),
        zorder=3
    )
    ax.plot(
        theta_closed, vals_closed,
        color=color, lw=2.3,
        solid_joinstyle='round', zorder=4
    )
    ax.scatter(
        theta, vals,
        s=36, color=color,
        edgecolor='white', linewidth=0.9,
        zorder=5
    )

    # 6. 子图标题：预留足够 pad，避免压住外环顶部
    ax.set_title(
        title,
        fontsize=14.5, fontweight='bold',
        color='#1A202C', pad=22
    )

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")