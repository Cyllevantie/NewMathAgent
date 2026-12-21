import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.gridspec import GridSpec
from scipy import stats

from core.figures.plot_utils import get_palette, get_colormap

# ==================== 全局随机种子与字体设置 ====================
np.random.seed(42)

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.9
plt.rcParams['xtick.direction'] = 'out'
plt.rcParams['ytick.direction'] = 'out'

# ==================== 动态配色接口 ====================
PALETTE = get_palette('auto')
CMAP = get_colormap()


def get_color(idx):
    return PALETTE[idx % len(PALETTE)]


# ==================== 原创科研领域数据结构 ====================
# 3列主题对应目标图的3个生态/能源对照体系，严格复刻顶部标题与列图例分组
col_main_titles = ['红树林', '盐沼', '海草床']

# 底部按列分组的3套子系列名称（每列3个子系列，共9个类别）
col_sub_names = [
    ['农业', '水产养殖', '采伐'],
    ['农业', '气候水文', '放牧'],
    ['疏浚', '植被损失', '富营养化']
]

# 拟合统计参数配置：统一为 6 元组 (r2, pval, y_off, y_slope, slope, n_sample)
stats_params = {
    'a': [
        (0.79, 0.001, -10.0, 0.0, -0.32, 60),
        (0.66, 0.001, -25.0, 0.0, -0.24, 60),
        (0.75, 0.001, -18.0, 0.0, -0.28, 60),
    ],
    'c': [
        (0.79, 0.001, 8.0, 0.0, -0.24, 55),
        (0.81, 0.001, 12.0, 0.0, -0.22, 55),
        (0.79, 0.001, 5.0, 0.0, -0.25, 55),
    ],
    'e': [
        (0.90, 0.001, 12.0, 0.0, -0.22, 55),
        (0.56, 0.001, 18.0, 0.0, -0.15, 55),
        (0.56, 0.001, 15.0, 0.0, -0.16, 55),
    ],
    'b': [
        (0.52, 0.001, 18.0, -0.5, -1.2, 60),
        (0.15, 0.086, 12.0, -0.3, -0.8, 60),
        (0.01, 0.756, 6.0, -0.1, -0.4, 60),
    ],
    'd': [
        (0.41, 0.001, 25.0, -0.1, -0.25, 60),
        (0.01, 0.792, 15.0, -0.05, -0.15, 60),
        (0.61, 0.001, 20.0, -0.12, -0.30, 60),
    ],
    'f': [
        (0.68, 0.001, 22.0, -0.8, -1.5, 60),
        (0.19, 0.096, 28.0, -0.4, -0.9, 60),
        (0.52, 0.001, 16.0, -0.6, -1.2, 60),
    ]
}

# 基准损失参考线配置：(loss_25_slope, loss_75_slope)
loss_slopes = {
    'a': (-0.25, -0.75),
    'c': (-0.25, -0.75),
    'e': (-0.35, -1.05),
    'b': (-25.0, -75.0),
    'd': (-25.0, -75.0),
    'f': (-25.0, -75.0),
}

# ==================== 各面板坐标与范围配置 ====================
panel_configs = {
    'a': {'x_label': '初始储量 (Mg C/ha)', 'y_label': '储量变化 (Mg C/ha)', 'xlim': (-30, 950), 'ylim': (-880, 550),
          'xticks': [0, 500], 'yticks': [-500, 0, 500], 'x_max_data': 850, 'n_pts': 60},
    'c': {'x_label': '初始储量 (Mg C/ha)', 'y_label': '', 'xlim': (-20, 400), 'ylim': (-320, 195),
          'xticks': [0, 200], 'yticks': [-200, -100, 0, 100], 'x_max_data': 360, 'n_pts': 55},
    'e': {'x_label': '初始储量 (Mg C/ha)', 'y_label': '', 'xlim': (-20, 410), 'ylim': (-340, 220),
          'xticks': [0, 200, 400], 'yticks': [-200, 0, 200], 'x_max_data': 370, 'n_pts': 55},
    'b': {'x_label': '持续时间 (年)', 'y_label': '相对变化 (%)', 'xlim': (-2, 48), 'ylim': (-78, 72),
          'xticks': [0, 20, 40], 'yticks': [-50, 0, 50], 'x_max_data': 44, 'n_pts': 60},
    'd': {'x_label': '持续时间 (年)', 'y_label': '', 'xlim': (-15, 430), 'ylim': (-135, 95),
          'xticks': [0, 200, 400], 'yticks': [-100, -50, 0, 50], 'x_max_data': 400, 'n_pts': 60},
    'f': {'x_label': '持续时间 (年)', 'y_label': '', 'xlim': (-3, 85), 'ylim': (-130, 105),
          'xticks': [0, 50], 'yticks': [-100, -50, 0, 50, 100], 'x_max_data': 75, 'n_pts': 60}
}

# ==================== 生成散点与局部拟合数据 ====================
panel_data = {}
for pkey, cfg in panel_configs.items():
    x_max = cfg['x_max_data']
    n_pts = cfg['n_pts']
    panel_data[pkey] = []
    for g_idx in range(3):
        r2, pval, y_off, y_slope, slope, _ = stats_params[pkey][g_idx]
        # 按组错开 x 区间，使三组散点与各自拟合线清晰可辨
        x_start = x_max * (0.02 + 0.14 * g_idx)
        x_end = x_max * (0.52 + 0.23 * g_idx)
        x = np.linspace(x_start, x_end, n_pts)
        x = np.clip(x + np.random.normal(0, (x_end - x_start) * 0.08, n_pts), 2, x_max * 1.02)

        y_base = y_off + slope * x
        spread = abs(slope) * x_max * (0.28 if pkey in ['b', 'd', 'f'] else 0.16) + 10.0
        noise = np.random.normal(0, spread, n_pts)
        if pkey in ['b', 'd', 'f']:
            # 模拟对数衰减形态
            y_base = y_off + (y_off * 0.65 + slope * 3.0) * np.exp(-x / (x_max * 0.18))
            y_base = y_base - abs(slope) * 0.12 * x
        y = np.clip(y_base + noise, cfg['ylim'][0] * 0.85, cfg['ylim'][1] * 0.75)
        panel_data[pkey].append((x, y, slope))

# ==================== 创建画布与 GridSpec ====================
fig = plt.figure(figsize=(12.2, 9.6), facecolor='#FFFFFF')
gs = GridSpec(2, 3, figure=fig, wspace=0.28, hspace=0.38,
              left=0.08, right=0.97, top=0.92, bottom=0.18)

panel_order = [['a', 'c', 'e'], ['b', 'd', 'f']]

# ==================== 逐面板绘制 ====================
for row in range(2):
    for col in range(3):
        pkey = panel_order[row][col]
        cfg = panel_configs[pkey]
        ax = fig.add_subplot(gs[row, col])

        ax.set_facecolor('#FFFFFF')
        ax.spines['top'].set_visible(False)
        ax.spines['right'].set_visible(False)
        ax.spines['left'].set_color('#333333')
        ax.spines['bottom'].set_color('#333333')

        # 零基准线
        ax.axhline(0, color='#B0B0B0', linestyle=(0, (3, 3)), linewidth=1.0, zorder=1)

        # 绘制主体散点与拟合曲线
        for g_idx in range(3):
            xs, ys, slope = panel_data[pkey][g_idx]
            c_main = get_color(col * 3 + g_idx)

            ax.scatter(xs, ys, s=18, color=c_main, alpha=0.82,
                       edgecolors='none', zorder=3)

            # 生成连续平滑拟合线
            x_line = np.linspace(xs.min(), xs.max(), 100)
            if row == 0:
                y_line = np.polyval(np.polyfit(xs, ys, 1), x_line)
            else:
                # 对数衰减曲线拟合
                y_start = np.percentile(ys[xs < xs.min() + (xs.max() - xs.min()) * 0.25], 35)
                y_end = np.percentile(ys[xs > xs.max() - (xs.max() - xs.min()) * 0.25], 55)
                decay = np.exp(-3.0 * (x_line - x_line.min()) / (x_line.max() - x_line.min()))
                y_line = y_end + (y_start - y_end) * decay

            ax.plot(x_line, y_line, color=c_main, linewidth=1.8, zorder=4)

        # 绘制 25% 与 75% 损失参考虚线
        s25, s75 = loss_slopes[pkey]
        x_ref = np.linspace(0, cfg['xlim'][1] * 0.92, 50)
        if row == 0:
            y_ref_25 = s25 * x_ref
            y_ref_75 = s75 * x_ref * 0.78
            ax.plot(x_ref, y_ref_25, color='#444444', linestyle=(0, (3, 3)), linewidth=1.0, alpha=0.65, zorder=2)
            ax.plot(x_ref, y_ref_75, color='#111111', linestyle=(0, (3, 2)), linewidth=1.2, alpha=0.90, zorder=2)
        else:
            ax.axhline(s25, color='#666666', linestyle=(0, (3, 3)), linewidth=1.0, alpha=0.65, zorder=2)
            ax.axhline(s75, color='#111111', linestyle=(0, (3, 2)), linewidth=1.2, alpha=0.90, zorder=2)

        # 坐标轴范围与刻度
        ax.set_xlim(cfg['xlim'])
        ax.set_ylim(cfg['ylim'])
        ax.set_xticks(cfg['xticks'])
        ax.set_yticks(cfg['yticks'])
        ax.tick_params(labelsize=9, length=3.5, pad=3, colors='#222222')

        # 轴标签
        ax.set_xlabel(cfg['x_label'], fontsize=10, labelpad=4, color='#111111')
        if col == 0:
            ax.set_ylabel(cfg['y_label'], fontsize=10, labelpad=5, color='#111111')

        # 面板角标与列标题
        if row == 0:
            ax.set_title(f"{pkey} {col_main_titles[col]}", loc='left', fontsize=11.5,
                         fontweight='bold', pad=10, color='#111111')
        else:
            ax.set_title(f"{pkey}", loc='left', fontsize=11.5,
                         fontweight='bold', pad=10, color='#111111')

        # 在左上角安全区绘制 R² 与 P 值标签（留足顶部25%空白，零重叠）
        y_top = cfg['ylim'][1]
        y_bot = cfg['ylim'][0]
        span_y = y_top - y_bot
        y_text_top = y_top - 0.10 * span_y
        dy = 0.145 * span_y if row == 0 else 0.165 * span_y
        x_text = cfg['xlim'][0] + 0.03 * (cfg['xlim'][1] - cfg['xlim'][0])

        for g_idx in range(3):
            r2, pval, _, _, _, _ = stats_params[pkey][g_idx]
            c_main = get_color(col * 3 + g_idx)
            p_str = "P < 0.001" if pval < 0.001 else f"P = {pval:.3f}"
            r2_str = f"R² = {r2:.2f}  {p_str}"
            ax.text(x_text, y_text_top - g_idx * dy, r2_str,
                    fontsize=8.8, color=c_main, fontweight='medium',
                    va='top', ha='left', zorder=6)

# ==================== 底部三列分组图例（含实线与损失虚线标识） ====================
# 构建每个类别对应的颜色与名称，并按3列排布于画布底部安全区
handles_row1 = []
labels_row1 = []
handles_row2 = []
labels_row2 = []

for col in range(3):
    for g_idx in range(3):
        h = Line2D([0], [0], color=get_color(col * 3 + g_idx),
                   marker='o', markersize=4.5, linewidth=1.6,
                   label=col_sub_names[col][g_idx])
        if g_idx < 2:
            handles_row1.append(h)
            labels_row1.append(col_sub_names[col][g_idx])
        else:
            handles_row2.append(h)
            labels_row2.append(col_sub_names[col][g_idx])

loss_line_25 = Line2D([0], [0], color='#555555', linestyle=(0, (3, 3)),
                      linewidth=1.1, label='损失 25%')
loss_line_75 = Line2D([0], [0], color='#111111', linestyle=(0, (3, 2)),
                      linewidth=1.3, label='损失 75%')

all_handles = handles_row1 + handles_row2 + [loss_line_25, loss_line_75]
all_labels = labels_row1 + labels_row2 + ['损失 25%', '损失 75%']

fig.legend(all_handles, all_labels, loc='lower center', ncol=6,
           frameon=False, fontsize=9.2, columnspacing=1.5, handletextpad=0.6,
           bbox_to_anchor=(0.52, 0.025))

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()