import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import to_rgb
from matplotlib.gridspec import GridSpec
from scipy.stats import gaussian_kde
from core.figures.plot_utils import get_palette, get_colormap

# ==========================================
# 全局字体与绘图风格配置
# ==========================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['figure.facecolor'] = '#FFFFFF'

np.random.seed(42)

# 原生动态配色接口
PALETTE = get_palette('auto')
CMAP = get_colormap()

# 离散分组主色严格取自 PALETTE[0..5]
BASE_COLORS = [
    PALETTE[0],
    PALETTE[1],
    PALETTE[2] if len(PALETTE) > 2 else PALETTE[0],
]


def mix_color(color, target_color, weight):
    """将基础颜色与目标颜色按权重线性混合，生成同色系层级渐变色。"""
    c1 = np.array(to_rgb(color))
    c2 = np.array(to_rgb(target_color))
    return tuple(np.clip(c1 * (1.0 - weight) + c2 * weight, 0.0, 1.0))


def generate_kde_curve(mean, std, x_grid, n_samples=600):
    """生成稳定的高斯核密度估计曲线并返回归一化密度与中位数。"""
    samples = np.random.normal(loc=mean, scale=std, size=n_samples)
    # 少量偏态扰动以增强真实科研分布质感
    skew_shift = np.random.exponential(scale=std * 0.04, size=n_samples)
    samples = samples + skew_shift * 0.25
    kde = gaussian_kde(samples, bw_method='scott')
    density = kde(x_grid)
    density = density / np.max(density)
    median_val = float(np.median(samples))
    return density, median_val


def draw_bracket(ax, x_pos, y_top, y_bot, label, tick_len=0.025, fontsize=11, color='#222222'):
    """在指定水平位置绘制右侧统计显著性括号及文字标签。"""
    y_mid = 0.5 * (y_top + y_bot)
    ax.plot(
        [x_pos - tick_len, x_pos, x_pos, x_pos - tick_len],
        [y_top, y_top, y_bot, y_bot],
        color=color,
        lw=1.15,
        clip_on=False,
        zorder=30,
    )
    ax.text(
        x_pos + tick_len * 1.45,
        y_mid,
        label,
        ha='left',
        va='center',
        fontsize=fontsize,
        fontweight='bold' if label != 'ns' else 'normal',
        color='#1A1A1A',
        clip_on=False,
        zorder=31,
    )


# ==========================================
# 原创合成数据：供应链韧性恢复与应急库存权衡
# ==========================================
time_points = ['0 d', '10 d', '20 d', '30 d', '40 d', '50 d']

# 3 个子面板：均值/标准差演化参数与横轴配置
panel_specs = [
    {
        'xlabel': '核心枢纽履约时延 (h)',
        'xlim': (2.2, 5.65),
        'xticks': [2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5],
        'means': [2.85, 3.68, 4.36, 4.74, 4.96, 5.06],
        'stds': [0.20, 0.23, 0.23, 0.24, 0.22, 0.23],
        'adj_labels': ['***', '***', '***', '**', 'ns'],
        'grp_brackets': [(0, 2, '***'), (2, 4, '***'), (3, 5, '***')],
    },
    {
        'xlabel': '应急调度响应偏移 (h)',
        'xlim': (3.4, 14.55),
        'xticks': [4, 6, 8, 10, 12, 14],
        'means': [4.85, 8.05, 10.42, 11.48, 12.28, 12.64],
        'stds': [0.62, 0.82, 0.74, 0.72, 0.68, 0.66],
        'adj_labels': ['***', '***', '***', '**', 'ns'],
        'grp_brackets': [(0, 2, '***'), (2, 4, '***'), (3, 5, '***')],
    },
    {
        'xlabel': '跨区供应张力指数 (A.U.)',
        'xlim': (-7.4, 14.95),
        'xticks': [-5, 0, 5, 10, 15],
        'means': [-4.75, 0.45, 4.35, 6.58, 9.05, 9.92],
        'stds': [0.88, 1.06, 1.18, 1.24, 1.15, 1.10],
        'adj_labels': ['***', '***', '***', '**', 'ns'],
        'grp_brackets': [(0, 2, '***'), (2, 4, '***'), (3, 5, '***')],
    },
]

# ==========================================
# 构建画布与网格布局
# ==========================================
fig = plt.figure(figsize=(9.6, 9.6), dpi=200)
gs = GridSpec(
    nrows=3,
    ncols=1,
    figure=fig,
    height_ratios=[1.0, 1.0, 1.0],
    hspace=0.46,
    left=0.11,
    right=0.88,
    top=0.94,
    bottom=0.07,
)

for panel_idx, spec in enumerate(panel_specs):
    ax = fig.add_subplot(gs[panel_idx])

    base_color = BASE_COLORS[panel_idx]
    x_min, x_max = spec['xlim']
    span = x_max - x_min
    x_grid = np.linspace(x_min, x_max - 0.25 * span, 320)

    # 6 层纵向山脊位置：0 d 在顶部 (y=5)，50 d 在底部 (y=0)
    n_layers = len(time_points)
    y_bases = np.arange(n_layers - 1, -1, -1, dtype=float)  # [5, 4, 3, 2, 1, 0]
    peak_height = 0.78

    # 从后往前绘制，保证层次透叠自然
    for i in range(n_layers):
        y_base = y_bases[i]
        mean_val = spec['means'][i]
        std_val = spec['stds'][i]

        density, med_val = generate_kde_curve(mean_val, std_val, x_grid, n_samples=650)
        y_curve = y_base + density * peak_height

        # 同色系递进着色：顶部浅色 -> 底部深色
        t = i / (n_layers - 1)
        white_mix = 0.56 * (1.0 - t) + 0.04 * t
        fill_color = mix_color(base_color, '#FFFFFF', white_mix)
        edge_color = mix_color(base_color, '#000000', 0.18 * t + 0.04)

        # 半透明核密度峰填充
        ax.fill_between(
            x_grid,
            y_base,
            y_curve,
            color=fill_color,
            alpha=0.83,
            linewidth=0.0,
            zorder=5 + i,
        )

        # 山脊上沿高光细描边与底部基线
        ax.plot(
            x_grid,
            y_curve,
            color=edge_color,
            lw=0.85,
            alpha=0.65,
            zorder=6 + i,
        )
        ax.plot(
            [x_min, x_max - 0.25 * span],
            [y_base, y_base],
            color='#FFFFFF',
            lw=0.9,
            alpha=0.75,
            zorder=6 + i,
        )

        # 中位数竖线（白色清晰高亮）
        med_idx = int(np.argmin(np.abs(x_grid - med_val)))
        med_height = max(density[med_idx] * peak_height * 0.92, 0.42)
        ax.plot(
            [med_val, med_val],
            [y_base + 0.025, y_base + med_height],
            color='#FFFFFF',
            lw=1.45,
            alpha=0.95,
            solid_capstyle='round',
            zorder=20 + i,
        )

    # 左侧时间标签（零重叠，对齐各山脊基线）
    ax.set_yticks(y_bases)
    ax.set_yticklabels(time_points, fontsize=11.0, color='#1A1A1A')
    ax.tick_params(axis='y', length=0, pad=10)

    # X 轴配置
    ax.set_xlim(x_min, x_max)
    ax.set_ylim(-0.55, n_layers - 1 + 0.85)
    ax.set_xticks(spec['xticks'])
    ax.tick_params(axis='x', labelsize=10.0, colors='#222222', length=3.5, width=0.8, pad=4)
    ax.set_xlabel(spec['xlabel'], fontsize=12.0, fontweight='semibold', color='#1A1A1A', labelpad=7)

    # 去除冗余上右框线及左边框，底部保留极简浅灰轴线
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_visible(False)
    ax.spines['bottom'].set_color('#C8C8C8')
    ax.spines['bottom'].set_linewidth(0.85)

    # 右侧显著性括号与统计标注
    x_data_right = x_max - 0.25 * span
    x_bracket_inner = x_data_right + 0.032 * span
    x_bracket_outer = x_data_right + 0.138 * span

    # 内列：相邻时间点两两比较括号
    for i, stat_label in enumerate(spec['adj_labels']):
        y_upper = y_bases[i] + 0.10
        y_lower = y_bases[i + 1] + 0.42
        draw_bracket(
            ax,
            x_pos=x_bracket_inner,
            y_top=y_upper,
            y_bot=y_lower,
            label=stat_label,
            tick_len=0.018 * span,
            fontsize=10.5,
            color='#222222',
        )

    # 外列：跨阶段长跨度显著性括号
    for idx_a, idx_b, grp_label in spec['grp_brackets']:
        y_upper = y_bases[idx_a] + 0.08
        y_lower = y_bases[idx_b] + 0.35
        draw_bracket(
            ax,
            x_pos=x_bracket_outer,
            y_top=y_upper,
            y_bot=y_lower,
            label=grp_label,
            tick_len=0.018 * span,
            fontsize=10.5,
            color='#222222',
        )

# 保存出版级图像
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")