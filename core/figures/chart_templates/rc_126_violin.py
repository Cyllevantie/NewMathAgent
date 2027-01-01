import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon
from matplotlib.colors import to_rgb
from scipy.stats import gaussian_kde

from core.figures.plot_utils import get_palette, get_colormap

# =========================================================
# 全局配置与动态配色接口
# =========================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 1.1
plt.rcParams['figure.facecolor'] = 'white'
plt.rcParams['axes.facecolor'] = 'white'

np.random.seed(42)

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 严格取自 PALETTE[0..5] 主色，并衍生柔和粉彩过渡色以匹配 8 组类别
base_colors = [PALETTE[i % len(PALETTE)] for i in range(6)]


def mix_white(color, factor=0.35):
    """生成低饱和度粉彩柔和色调"""
    r, g, b = to_rgb(color)
    return (
        float(np.clip(r + (1.0 - r) * factor, 0, 1)),
        float(np.clip(g + (1.0 - g) * factor, 0, 1)),
        float(np.clip(b + (1.0 - b) * factor, 0, 1)),
    )


def shade_color(color, factor=0.18):
    """生成深色文字/描边色调"""
    r, g, b = to_rgb(color)
    return (
        float(np.clip(r * (1.0 - factor), 0, 1)),
        float(np.clip(g * (1.0 - factor), 0, 1)),
        float(np.clip(b * (1.0 - factor), 0, 1)),
    )


# 8 个供应链韧性扰动情景的粉彩低饱和配色（主体严格基于 PALETTE[0..5]）
row_colors = [
    mix_white(base_colors[0], 0.42),  # 类别一：柔雾蓝
    mix_white(base_colors[1], 0.38),  # 类别二：柔杏橙
    mix_white(base_colors[2], 0.40),  # 类别三：柔薄荷绿
    mix_white(base_colors[3], 0.35),  # 类别四：柔丁香紫
    mix_white(base_colors[4], 0.42),  # 类别五：柔蔷薇粉
    mix_white(base_colors[5], 0.25),  # 类别六：柔暖金黄
    mix_white(base_colors[0], 0.55),  # 类别七：浅灰蓝
    mix_white(base_colors[1], 0.52),  # 类别八：浅灰青蓝
]

# 边缘描边为柔和同色深调
edge_colors = [
    mix_white(base_colors[0], 0.15),
    mix_white(base_colors[1], 0.15),
    mix_white(base_colors[2], 0.15),
    mix_white(base_colors[3], 0.15),
    mix_white(base_colors[4], 0.15),
    mix_white(base_colors[5], 0.05),
    mix_white(base_colors[0], 0.25),
    mix_white(base_colors[1], 0.20),
]

# =========================================================
# 原创科研题材与合成数据：供应链韧性恢复与应急库存权衡
# =========================================================
categories = [
    "类别一",
    "类别二",
    "类别三",
    "类别四",
    "类别五",
    "类别六",
    "类别七",
    "类别八",
]

# 交替强调样式（奇数常规灰字，偶数加粗主题色）
label_is_bold = [False, True, False, True, False, True, False, True]
label_text_colors = [
    '#595959',
    shade_color(base_colors[1], 0.25),
    '#595959',
    shade_color(base_colors[3], 0.22),
    '#595959',
    shade_color(base_colors[5], 0.32),
    '#595959',
    shade_color(base_colors[0], 0.35),
]

# A组（韧性恢复速率指数）与 B组（应急库存保障率）分布参数（10~50 标尺）
group_a_means = [29.2, 32.2, 29.4, 27.0, 27.6, 24.0, 25.2, 22.4]
group_b_means = [30.2, 34.0, 30.0, 33.2, 31.0, 25.5, 27.6, 29.4]

group_a_scales = [6.2, 5.8, 6.3, 5.4, 5.8, 5.0, 5.6, 6.4]
group_b_scales = [6.8, 6.2, 6.2, 5.8, 6.6, 5.4, 6.0, 7.0]

N_SAMPLES = 280
data_a = {}
data_b = {}

for idx in range(8):
    skew_a = 0.16 if idx % 2 == 0 else -0.12
    skew_b = -0.14 if idx % 2 == 0 else 0.16

    raw_a = (
        np.random.normal(loc=group_a_means[idx], scale=group_a_scales[idx], size=N_SAMPLES)
        + np.random.exponential(scale=1.0, size=N_SAMPLES) * skew_a
    )
    raw_b = (
        np.random.normal(loc=group_b_means[idx], scale=group_b_scales[idx], size=N_SAMPLES)
        + np.random.exponential(scale=1.0, size=N_SAMPLES) * skew_b
    )

    data_a[idx] = np.clip(raw_a, 8.0, 46.0)
    data_b[idx] = np.clip(raw_b, 8.0, 46.0)

# =========================================================
# 画布与对称双翼版式布局（左蝶翼 + 中轴标签 + 右蝶翼）
# =========================================================
fig = plt.figure(figsize=(13.6, 7.8), facecolor='white')

# 精确留白，顶部预留充足标尺空间，底部预留 A组/B组 说明区
ax_left = fig.add_axes([0.050, 0.155, 0.400, 0.760])
ax_mid = fig.add_axes([0.452, 0.155, 0.096, 0.760])
ax_right = fig.add_axes([0.550, 0.155, 0.400, 0.760])

Y_BOTTOM, Y_TOP = -0.95, 7.85
y_positions = [7 - i for i in range(8)]  # 从上到下：类别一 ~ 类别八


def configure_top_ruler(ax, xlim_tuple, ticks, labels):
    """统一配置顶部标尺轴与刻度样式"""
    ax.set_xlim(*xlim_tuple)
    ax.set_ylim(Y_BOTTOM, Y_TOP)
    ax.set_yticks([])

    for spine_name in ['left', 'right', 'bottom']:
        ax.spines[spine_name].set_visible(False)
    ax.spines['top'].set_visible(True)
    ax.spines['top'].set_linewidth(1.05)
    ax.spines['top'].set_color('#333333')

    ax.xaxis.tick_top()
    ax.set_xticks(ticks)
    ax.set_xticklabels(labels)
    ax.tick_params(
        axis='x',
        top=True,
        labeltop=True,
        bottom=False,
        labelbottom=False,
        direction='out',
        length=5.5,
        width=1.05,
        pad=6,
        labelsize=11.0,
        colors='#333333',
    )


def draw_violin_half(ax, data_dict, x_grid):
    """绘制单侧水平密度小提琴 + 内部白色箱线矩形 + 黑色中位线"""
    for idx, y_c in enumerate(y_positions):
        vals = data_dict[idx]
        col = row_colors[idx]
        ecol = edge_colors[idx]

        kde = gaussian_kde(vals, bw_method=0.36)
        dens = kde(x_grid)
        dens = dens / dens.max()

        # 构建平滑小提琴半边轮廓（调制密度尾部形成自然尖翼）
        max_half_width = 0.115
        dy = max_half_width * np.power(dens, 0.88)

        # 使用高阶平滑多边形精确勾勒小提琴外轮廓
        poly_x = np.concatenate([x_grid, x_grid[::-1]])
        poly_y = np.concatenate([y_c + dy, y_c - dy[::-1]])

        ax.fill(
            poly_x,
            poly_y,
            facecolor=col,
            edgecolor=ecol,
            linewidth=0.85,
            alpha=0.88,
            zorder=3,
        )

        # 内部统计量：Q1, Median, Q3
        q1, med, q3 = np.percentile(vals, [25, 50, 75])

        # 白色四分位矩形框（中央结构）
        box_half_h = 0.145
        rect = Rectangle(
            (q1, y_c - box_half_h),
            q3 - q1,
            2 * box_half_h,
            facecolor='white',
            edgecolor='#666666',
            linewidth=0.55,
            zorder=4,
        )
        ax.add_patch(rect)

        # 黑色垂直中位线
        ax.plot(
            [med, med],
            [y_c - 0.22, y_c + 0.22],
            color='#222222',
            linewidth=1.85,
            solid_capstyle='butt',
            zorder=5,
        )


# 左翼：顶部刻度从左至右 50 -> 40 -> 30 -> 20 -> 10（向中轴收敛）
xlim_left = (52.0, 8.0)
x_grid_left = np.linspace(49.0, 11.0, 320)
draw_violin_half(ax_left, data_a, x_grid_left)
configure_top_ruler(
    ax_left,
    xlim_tuple=xlim_left,
    ticks=[50, 40, 30, 20, 10],
    labels=['50', '40', '30', '20', '10'],
)

# 右翼：顶部刻度从中心向外 10 -> 20 -> 30 -> 40 -> 50
xlim_right = (8.0, 52.0)
x_grid_right = np.linspace(11.0, 49.0, 320)
draw_violin_half(ax_right, data_b, x_grid_right)
configure_top_ruler(
    ax_right,
    xlim_tuple=xlim_right,
    ticks=[10, 20, 30, 40, 50],
    labels=['10', '20', '30', '40', '50'],
)

# =========================================================
# 中央共享类别轴与纵向贯穿虚线
# =========================================================
ax_mid.set_xlim(-0.5, 0.5)
ax_mid.set_ylim(Y_BOTTOM, Y_TOP)
ax_mid.axis('off')

# 上端延续中央纵向虚线至顶部标尺基准线高度
ax_mid.plot(
    [0, 0],
    [Y_BOTTOM + 0.15, Y_TOP - 0.05],
    color='#888888',
    linestyle='--',
    linewidth=1.15,
    dashes=(4.2, 2.8),
    zorder=1,
)

# 中央类别文字标签（纯白底衬防止虚线穿字）
for idx, y_c in enumerate(y_positions):
    ax_mid.text(
        0.0,
        y_c,
        categories[idx],
        ha='center',
        va='center',
        fontsize=12.5,
        fontweight='bold' if label_is_bold[idx] else 'normal',
        color=label_text_colors[idx],
        bbox=dict(facecolor='white', edgecolor='none', pad=2.4),
        zorder=3,
    )

# =========================================================
# 底部 A组 / B组 标识与科研指标说明（居中锚定各自子轴下方）
# =========================================================
# A组标签位于左侧面板中轴下方中心位置（对应 x 数据坐标 30）
ax_left.text(
    30.0,
    Y_BOTTOM + 0.30,
    "A组",
    ha='center',
    va='top',
    fontsize=13.5,
    fontweight='bold',
    color=shade_color(base_colors[0], 0.32),
    clip_on=False,
)
ax_left.text(
    30.0,
    Y_BOTTOM - 0.25,
    "韧性恢复速率指数",
    ha='center',
    va='top',
    fontsize=10.2,
    color='#555555',
    clip_on=False,
)

# B组标签位于右侧面板中轴下方中心位置（对应 x 数据坐标 30）
ax_right.text(
    30.0,
    Y_BOTTOM + 0.30,
    "B组",
    ha='center',
    va='top',
    fontsize=13.5,
    fontweight='bold',
    color=shade_color(base_colors[1], 0.25),
    clip_on=False,
)
ax_right.text(
    30.0,
    Y_BOTTOM - 0.25,
    "应急库存保障率",
    ha='center',
    va='top',
    fontsize=10.2,
    color='#555555',
    clip_on=False,
)

# =========================================================
# 导出出版级图像
# =========================================================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()