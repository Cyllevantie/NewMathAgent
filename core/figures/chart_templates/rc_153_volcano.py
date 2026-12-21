import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap, to_rgb

# 原生动态配色接口
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = ['#4C5994', '#B84861', '#5E8C78', '#D89252', '#7B5E99', '#4A9BA8']
    CMAP = plt.cm.viridis

# 全局出版级字体与符号设置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.85

# 固定随机种子
np.random.seed(42)

# ==============================================================================
# 1. 合成原创科研数据：城市微电网储能优化与碳排对比
# ==============================================================================
# (a) 火山图数据：各微电网调度特征/节点指标差异
n_ns = 165
x_ns = np.random.normal(0.0, 0.44, n_ns)
x_ns = np.clip(x_ns, -0.86, 0.86)
y_ns = np.random.exponential(0.42, n_ns) + 0.08
y_ns = np.clip(y_ns, 0.05, 1.25)

n_down = 112
x_down = -np.random.gamma(shape=2.2, scale=0.72, size=n_down) - 0.92
x_down = np.clip(x_down, -4.55, -0.92)
y_down = (-x_down - 0.55) * np.random.uniform(2.1, 3.8, n_down) + np.random.normal(0.5, 1.1, n_down)
y_down = np.clip(y_down, 1.35, 17.8)

n_up = 178
x_up = np.random.gamma(shape=2.4, scale=0.76, size=n_up) + 0.92
x_up = np.clip(x_up, 0.92, 4.65)
y_up = (x_up + 0.1) * np.random.uniform(2.2, 5.2, n_up) + np.random.normal(0.8, 1.6, n_up)
y_up = np.clip(y_up, 1.35, 27.5)

# 右侧高显著性极值点，还原典型火山图右偏长尾形态
x_high = np.array([4.28, 4.18, 4.12, 3.92, 3.80, 3.62, 3.48])
y_high = np.array([34.8, 29.6, 23.4, 19.2, 17.6, 14.2, 12.1])
x_up = np.concatenate([x_up, x_high])
y_up = np.concatenate([y_up, y_high])

# (b) 下调模块（抑制/高碳依赖路径）
down_labels = [
    '弃风弃光消纳受限',
    '火电深度调峰依赖',
    '供热管网传输损耗',
    '变电站容量过载越限',
    '应急柴发机组启动'
]
down_ids = [
    'MGE0048  MGE0064  MGE0066',
    'MGE0006  MGE0062  MGE0007',
    'MGE0042  MGE0045  MGE0001',
    'MGE0010  MGE0064  MGE0062',
    'MGE0031  MGE0059  MGE0067'
]
down_vals = np.array([10.7, 9.2, 3.8, 5.7, 4.0])

# (c) 上调模块（储能优化/低碳协同路径）
up_labels = [
    '多能储能协同调度',
    '源荷双侧动态响应',
    '风光出力精准预测',
    '碳汇资源协同抵消',
    '需求侧柔性负荷调节'
]
up_ids = [
    'MGE0141  MGE0109  MGE0178',
    'MGE0105  MGE0178  MGE0148',
    'MGE0163  MGE0178  MGE0089',
    'MGE0086  MGE0163  MGE0081',
    'MGE0123  MGE0152  MGE0110'
]
up_vals = np.array([6.8, 6.2, 5.2, 4.8, 4.2])

# ==============================================================================
# 2. 构建衍生渐变色映射（严格基于 PALETTE[0..2]）
# ==============================================================================
base_blue = np.array(to_rgb(PALETTE[0]))
base_rose = np.array(to_rgb(PALETTE[1]))

light_blue = base_blue * 0.35 + np.array([1.0, 1.0, 1.0]) * 0.65
light_rose = base_rose * 0.32 + np.array([1.0, 1.0, 1.0]) * 0.68

cmap_down = LinearSegmentedColormap.from_list(
    'microgrid_down', [light_blue, base_blue, base_blue * 0.80]
)
cmap_up = LinearSegmentedColormap.from_list(
    'microgrid_up', [light_rose, base_rose, base_rose * 0.80]
)

# ==============================================================================
# 3. 画布与多面板布局
# ==============================================================================
fig = plt.figure(figsize=(12.8, 5.5), dpi=200, facecolor='#FFFFFF')
gs = gridspec.GridSpec(
    1, 3,
    width_ratios=[1.18, 1.0, 1.0],
    wspace=0.28,
    left=0.075,
    right=0.985,
    bottom=0.15,
    top=0.88
)

# ==============================================================================
# 4. 面板 (a)：火山图
# ==============================================================================
ax_a = fig.add_subplot(gs[0, 0])
ax_a.set_facecolor('#FFFFFF')

# 阈值辅助虚线
ax_a.axvline(-0.9, color='#333333', linestyle='--', linewidth=1.0, alpha=0.75, zorder=1)
ax_a.axvline(0.9, color='#333333', linestyle='--', linewidth=1.0, alpha=0.75, zorder=1)
ax_a.axhline(1.301, color='#333333', linestyle='--', linewidth=1.0, alpha=0.75, zorder=1)

# 散点绘制
ax_a.scatter(
    x_ns, y_ns, s=16, c='#B7B9C0', alpha=0.85, linewidths=0, zorder=2
)
ax_a.scatter(
    x_down, y_down, s=18, c=PALETTE[0], alpha=0.88, linewidths=0, zorder=3
)
ax_a.scatter(
    x_up, y_up, s=18, c=PALETTE[1], alpha=0.88, linewidths=0, zorder=3
)

# 坐标轴范围与刻度
ax_a.set_xlim(-4.8, 4.95)
ax_a.set_ylim(-1.2, 36.2)
ax_a.set_xticks([-4, -2, 0, 2, 4])
ax_a.set_yticks([0, 10, 20, 30])
ax_a.tick_params(direction='out', length=3.2, width=0.85, colors='#333333', labelsize=9.5)

# 轴标签
ax_a.set_xlabel(r'$\log_2\mathrm{FC}$ (储能优化 vs 基准)', fontsize=10.5, color='#222222', labelpad=5)
ax_a.set_ylabel(r'$-\log_{10} P$', fontsize=10.5, color='#222222', labelpad=5)

# 去除上、右框线
ax_a.spines['top'].set_visible(False)
ax_a.spines['right'].set_visible(False)

# 面板角标 (a)
ax_a.text(
    -0.14, 1.03, '(a)', transform=ax_a.transAxes,
    fontsize=13, fontweight='bold', color='#111111', va='bottom', ha='left'
)

# ==============================================================================
# 5. 辅助函数：绘制富集模块条形面板 (b)/(c)
# ==============================================================================
def draw_enrichment_panel(ax, labels, ids, vals, cmap, panel_tag, panel_title,
                          title_color, id_color, x_max, xticks):
    ax.set_facecolor('#FFFFFF')

    vmin, vmax = float(np.min(vals)), float(np.max(vals))
    k_count = len(labels)
    bar_h = 0.26

    # 垂直块排布：每块由 模块名称(上) -> 基因/节点ID(中) -> 水平条(下) 组成
    y_centers = [4.30 - i * 1.04 for i in range(k_count)]

    for y_c, lab, ids_str, val in zip(y_centers, labels, ids, vals):
        # 颜色按数值归一化映射
        norm_val = (val - vmin) / max(vmax - vmin, 1e-6)
        bar_color = cmap(0.25 + 0.72 * norm_val)

        # 水平条形
        ax.barh(
            y=y_c, width=val, height=bar_h, left=0,
            color=bar_color, edgecolor='none', zorder=3
        )

        # 条形上方 ID 行
        ax.text(
            0.0, y_c + bar_h * 0.5 + 0.11, ids_str,
            fontsize=8.3, color=id_color, ha='left', va='bottom', zorder=4
        )

        # 顶部加粗通路名称
        ax.text(
            0.0, y_c + bar_h * 0.5 + 0.43, lab,
            fontsize=11.0, fontweight='bold', color=title_color,
            ha='left', va='bottom', zorder=4
        )

    # 坐标轴设置
    ax.set_xlim(0.0, x_max)
    ax.set_ylim(-0.38, 5.52)
    ax.set_xticks(xticks)
    ax.set_yticks([])
    ax.set_xlabel(r'$-\log_{10} P$', fontsize=10.5, color='#222222', labelpad=5)
    ax.tick_params(axis='x', direction='out', length=3.0, width=0.85, colors='#333333', labelsize=9.5)

    # 去除上、右、左框线
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_visible(False)

    # 面板标题：(b) 下调通路 / (c) 上调通路
    ax.text(
        0.0, 1.03, f'({panel_tag}) {panel_title}',
        transform=ax.transAxes, fontsize=12.5, fontweight='bold',
        color='#111111', ha='left', va='bottom'
    )

    # 顶部微型连续渐变色标条
    cax = ax.inset_axes([0.55, 1.08, 0.36, 0.042])
    grad = np.linspace(0.0, 1.0, 256).reshape(1, -1)
    cax.imshow(
        grad, aspect='auto', cmap=cmap,
        extent=[vmin, vmax, 0, 1], origin='lower'
    )
    cax.set_xticks([])
    cax.set_yticks([])
    for sp in cax.spines.values():
        sp.set_visible(False)

    # 色标两端数值标注
    cax.text(
        vmin, 1.28, f'{vmin:.1f}',
        transform=cax.get_xaxis_transform(),
        fontsize=8.3, color='#333333', ha='center', va='bottom'
    )
    cax.text(
        vmax, 1.28, f'{vmax:.1f}',
        transform=cax.get_xaxis_transform(),
        fontsize=8.3, color='#333333', ha='center', va='bottom'
    )

# ==============================================================================
# 6. 面板 (b)：下调模块富集条形图
# ==============================================================================
ax_b = fig.add_subplot(gs[0, 1])
draw_enrichment_panel(
    ax=ax_b,
    labels=down_labels,
    ids=down_ids,
    vals=down_vals,
    cmap=cmap_down,
    panel_tag='b',
    panel_title='下调模块',
    title_color='#3A4478',
    id_color='#4E5778',
    x_max=11.6,
    xticks=[0, 5, 10]
)

# ==============================================================================
# 7. 面板 (c)：上调模块富集条形图
# ==============================================================================
ax_c = fig.add_subplot(gs[0, 2])
draw_enrichment_panel(
    ax=ax_c,
    labels=up_labels,
    ids=up_ids,
    vals=up_vals,
    cmap=cmap_up,
    panel_tag='c',
    panel_title='上调模块',
    title_color='#8E3147',
    id_color='#754956',
    x_max=7.45,
    xticks=[0, 2, 4, 6]
)

# ==============================================================================
# 8. 保存高分辨率成图
# ==============================================================================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.close(fig)