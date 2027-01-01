import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Patch
from matplotlib.colors import to_rgb
from scipy.stats import gaussian_kde, ttest_ind

from core.figures.plot_utils import get_palette, get_colormap

# -----------------------------------------------------------------------------
# 全局字体与出版级样式设置
# -----------------------------------------------------------------------------
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#4A4A4A'
plt.rcParams['axes.linewidth'] = 0.9
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'

np.random.seed(42)

PALETTE = get_palette('auto')
CMAP = get_colormap()


# -----------------------------------------------------------------------------
# 颜色混合与配色派生工具
# -----------------------------------------------------------------------------
def blend_color(color, target, weight):
    """将 color 与 target 按 weight 比例混合，返回 RGB 元组。"""
    c1 = np.array(to_rgb(color), dtype=float)
    c2 = np.array(to_rgb(target), dtype=float)
    mixed = (1.0 - weight) * c1 + weight * c2
    return tuple(np.clip(mixed, 0.0, 1.0))


def build_column_palette(palette, n_cols=7):
    """7列指标主色优先取自 PALETTE[0..5]，第7列由主色衍生保持视觉和谐。"""
    base_list = [palette[i] for i in range(min(len(palette), 6))]
    targets = ['#3A86FF', '#D99B26', '#D9534F', '#2A9D6F', '#7E6BC4', '#D96B27']
    cols = []
    for i in range(n_cols):
        if i < 6:
            src = base_list[i % len(base_list)]
            cols.append(blend_color(src, targets[i], 0.52))
        else:
            cols.append(blend_color(base_list[0], '#3E6B89', 0.52))
    return cols


COL_BASE = build_column_palette(PALETTE, 7)


# -----------------------------------------------------------------------------
# 核心绘图组件：成对小提琴 + 内嵌白色箱线 + 顶部圆角胶囊 + p值括号
# -----------------------------------------------------------------------------
def draw_violin_with_inner_box(ax, data, pos_x, base_color, max_width=0.34, shade='dark'):
    """绘制单侧垂直平滑小提琴，内嵌白色 IQR 条、须线与中位圆点。
    shade='light' 表示对照组（浅色），shade='dark' 表示处理组（深色）。
    """
    arr = np.asarray(data, dtype=float)

    if shade == 'light':
        fill_col = blend_color(base_color, '#FFFFFF', 0.50)
        edge_col = blend_color(base_color, '#555555', 0.16)
        lw_edge = 0.65
    else:
        fill_col = blend_color(base_color, '#1F1F1F', 0.10)
        edge_col = blend_color(base_color, '#1F1F1F', 0.32)
        lw_edge = 0.75

    # 平滑核密度估计
    lo, hi = np.percentile(arr, [0.5, 99.5])
    span = max(hi - lo, 1e-3)
    y_grid = np.linspace(lo - 0.10 * span, hi + 0.10 * span, 260)
    kde = gaussian_kde(arr, bw_method=0.38)
    dens = kde(y_grid)
    half_w = (dens / dens.max()) * (max_width / 2.0) if dens.max() > 0 else np.zeros_like(y_grid)

    ax.fill_betweenx(
        y_grid,
        pos_x - half_w,
        pos_x + half_w,
        facecolor=fill_col,
        edgecolor=edge_col,
        linewidth=lw_edge,
        alpha=0.92,
        zorder=3,
    )

    # 内嵌白色箱线（IQR、须线、中位数）
    q1, med, q3 = np.percentile(arr, [25, 50, 75])
    low_w = max(np.percentile(arr, 5), y_grid[0] + 0.04 * span)
    high_w = min(np.percentile(arr, 95), y_grid[-1] - 0.04 * span)

    # 白色上下须线
    ax.plot([pos_x, pos_x], [low_w, q1], color='#FFFFFF', lw=1.7, alpha=0.96,
            solid_capstyle='round', zorder=4)
    ax.plot([pos_x, pos_x], [q3, high_w], color='#FFFFFF', lw=1.7, alpha=0.96,
            solid_capstyle='round', zorder=4)

    # 白色 IQR 粗条
    ax.plot([pos_x, pos_x], [q1, q3], color='#FFFFFF', lw=4.0, alpha=0.96,
            solid_capstyle='round', zorder=5)

    # 中位圆点
    ax.scatter([pos_x], [med], s=38, color='#FFFFFF', edgecolor=edge_col,
               linewidth=0.9, zorder=6)


def draw_capsule_header(ax, x_center, y_pos, text, base_color, width=0.92, height=1.75):
    """在顶部绘制鲜明彩色圆角指标胶囊标签（坐标系数据单位）。"""
    box_col = blend_color(base_color, '#2B2B2B', 0.08)
    capsule = FancyBboxPatch(
        (x_center - width / 2.0, y_pos - height / 2.0),
        width,
        height,
        boxstyle='round,pad=0.02,rounding_size=0.18',
        facecolor=box_col,
        edgecolor='none',
        zorder=7,
        clip_on=False,
    )
    ax.add_patch(capsule)
    ax.text(
        x_center,
        y_pos,
        text,
        ha='center',
        va='center',
        fontsize=10.0,
        fontweight='bold',
        color='#FFFFFF',
        zorder=8,
        clip_on=False,
    )


def draw_pvalue_bracket(ax, x1, x2, y_base, y_tip, p_str):
    """绘制两组间显著性比较括号及 p 值标注。"""
    ax.plot([x1, x1, x2, x2], [y_base, y_tip, y_tip, y_base],
            color='#555555', lw=0.95, solid_capstyle='round', zorder=6)
    ax.text(
        0.5 * (x1 + x2),
        y_tip + 0.32,
        p_str,
        ha='center',
        va='bottom',
        fontsize=9.4,
        color='#222222',
        zorder=7,
    )


def draw_bottom_tickbar(ax, x_center, y_pos, width=1.42):
    """在每个指标列底部绘制极简水平短横线装饰。"""
    ax.plot(
        [x_center - width / 2.0, x_center + width / 2.0],
        [y_pos, y_pos],
        color='#4A4A4A',
        lw=1.1,
        solid_capstyle='butt',
        clip_on=False,
        zorder=5,
    )


# -----------------------------------------------------------------------------
# 主流程：生成成对比较小提琴图并保存
# -----------------------------------------------------------------------------
def main():
    indicators = [
        '指标A', '指标B', '指标C', '指标D',
        '指标E', '指标F', '指标G'
    ]
    n_cols = len(indicators)

    # 针对锂离子电池循环寿命与热稳定性的7组成对指标基准分布
    rng = np.random.RandomState(42)
    base_means_ctrl = [9.4, 10.2, 10.1, 10.7, 10.4, 10.2, 9.8]
    base_means_trt = [9.6, 11.7, 11.0, 12.4, 11.8, 10.9, 13.4]
    scales_ctrl = [2.3, 2.0, 2.4, 3.1, 2.3, 2.1, 2.1]
    scales_trt = [2.9, 2.2, 2.5, 3.4, 2.7, 2.5, 2.6]
    span_ctrl = [5.8, 6.8, 5.8, 7.8, 6.8, 5.8, 5.8]
    span_trt = [7.8, 7.8, 7.8, 8.8, 7.8, 8.8, 8.8]

    data_ctrl = []
    data_trt = []
    for i in range(n_cols):
        c_arr = np.clip(
            rng.normal(base_means_ctrl[i], scales_ctrl[i], 180),
            base_means_ctrl[i] - span_ctrl[i] * 0.55,
            base_means_ctrl[i] + span_ctrl[i] * 0.62
        )
        t_arr = np.clip(
            rng.normal(base_means_trt[i], scales_trt[i], 180),
            base_means_trt[i] - span_trt[i] * 0.58,
            base_means_trt[i] + span_trt[i] * 0.68
        )
        data_ctrl.append(c_arr)
        data_trt.append(t_arr)

    # 画布与单面板设置：保持7组单面板高宽比舒展，避免横向压扁与边缘拥挤
    fig, ax = plt.subplots(figsize=(13.6, 6.5), dpi=200)
    fig.patch.set_facecolor('#FFFFFF')
    ax.set_facecolor('#FFFFFF')
    fig.subplots_adjust(left=0.075, right=0.975, top=0.92, bottom=0.14)

    # 固定纵轴范围，保证顶部胶囊与 p 值之间留有充裕垂直间距
    y_min, y_max = 4.2, 25.0
    ax.set_ylim(y_min, y_max)
    ax.set_xlim(0.35, n_cols + 0.65)

    # 水平浅灰参考网格线
    ax.grid(axis='y', linestyle='-', color='#EAEAEA', linewidth=0.75, zorder=0)
    ax.set_axisbelow(True)

    # 去除顶部与右侧边框
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#8A8A8A')
    ax.spines['bottom'].set_color('#8A8A8A')

    # 显著性检验与逐列绘制
    p_vals_str = []
    for i in range(n_cols):
        _, p_val = ttest_ind(data_ctrl[i], data_trt[i], equal_var=False)
        if p_val < 0.001:
            p_str = r'p<0.001'
        else:
            p_str = f'p={p_val:.2f}'
        p_vals_str.append(p_str)

    for i in range(n_cols):
        xc = i + 1.0
        x_left = xc - 0.28
        x_right = xc + 0.28
        col_color = COL_BASE[i]

        # 1. 顶部鲜明彩色圆角指标胶囊标签（位于 y=23.6 安全区）
        draw_capsule_header(
            ax,
            x_center=xc,
            y_pos=23.55,
            text=indicators[i],
            base_color=col_color,
            width=0.96,
            height=1.80,
        )

        # 2. 成对小提琴（左浅色=对照组，右深色=处理组）
        draw_violin_with_inner_box(
            ax, data_ctrl[i], pos_x=x_left, base_color=col_color,
            max_width=0.36, shade='light'
        )
        draw_violin_with_inner_box(
            ax, data_trt[i], pos_x=x_right, base_color=col_color,
            max_width=0.36, shade='dark'
        )

        # 3. 两组间显著性 p 值括号（横跨当前列成对小提琴，顶部与胶囊留足 2.0+ 间距）
        top_ctrl = np.percentile(data_ctrl[i], 98.5)
        top_trt = np.percentile(data_trt[i], 98.5)
        y_bracket_base = max(top_ctrl + 0.50, 15.8)
        y_bracket_tip = max(y_bracket_base + 0.85, top_trt + 0.45)
        y_bracket_tip = min(y_bracket_tip, 20.4)  # 严格低于顶部胶囊底部 22.65

        draw_pvalue_bracket(
            ax,
            x1=x_left,
            x2=x_right,
            y_base=y_bracket_base,
            y_tip=y_bracket_tip,
            p_str=p_vals_str[i],
        )

        # 4. 底部短横线装饰
        draw_bottom_tickbar(ax, x_center=xc, y_pos=4.35, width=1.36)

    # 坐标轴刻度与标签设置
    ax.set_xticks(range(1, n_cols + 1))
    ax.set_xticklabels([''] * n_cols)
    ax.set_yticks([5.0, 7.5, 10.0, 12.5, 15.0, 17.5, 20.0, 22.5])
    ax.tick_params(axis='y', labelsize=10.5, colors='#333333', length=3.5, width=0.9)
    ax.tick_params(axis='x', length=0)

    ax.set_ylabel('测量值 (单位)', fontsize=12.5, fontweight='medium', color='#222222', labelpad=8)

    # 底部居中简洁图例（置于坐标轴下方安全区，绝不与基线或小提琴重叠）
    legend_handles = [
        Patch(facecolor='#BFBFBF', edgecolor='#7A7A7A', linewidth=0.7, label='对照组 (浅色)'),
        Patch(facecolor='#3A3A3A', edgecolor='#1F1F1F', linewidth=0.7, label='处理组 (深色)'),
    ]
    ax.legend(
        handles=legend_handles,
        loc='upper center',
        bbox_to_anchor=(0.5, -0.05),
        ncol=2,
        frameon=False,
        fontsize=10.5,
        handlelength=1.6,
        handleheight=0.85,
        columnspacing=2.4,
    )

    fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()