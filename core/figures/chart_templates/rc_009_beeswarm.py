import warnings
warnings.filterwarnings('ignore')

import numpy as np
import matplotlib.pyplot as plt
from scipy.stats import gaussian_kde
from matplotlib.path import Path
import matplotlib.patches as patches
from matplotlib.transforms import blended_transform_factory
from matplotlib.gridspec import GridSpec

# 原生动态配色接口（含自包含回退，确保独立可执行）
try:
    from core.figures.plot_utils import get_palette, get_colormap
except ImportError:
    def get_palette(name='auto'):
        return [
            '#D57A8C',  # 0: 珊瑚玫粉
            '#5B8DA6',  # 1: 钢青蓝
            '#8B7BB8',  # 2: 柔和紫
            '#4B9EA0',  # 3: 青碧色
            '#E0A458',  # 4: 琥珀黄
            '#7A9E6B',  # 5: 苔藓绿
        ]

    def get_colormap():
        return plt.cm.viridis

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 全局出版级字体与绘图规范设置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['savefig.facecolor'] = '#FFFFFF'

# 固定随机种子
np.random.seed(42)


def make_dist(mu, sigma, skew=0.0, tail_shift=0.0, n=160):
    """生成具有偏态与局部尾峰特征的合成差异分布数据"""
    base = np.random.normal(mu, sigma, n)
    if abs(skew) > 1e-6:
        base += np.random.exponential(scale=abs(skew), size=n) * np.sign(skew)
    if abs(tail_shift) > 1e-6:
        n_sub = int(n * 0.28)
        idx = np.random.choice(n, n_sub, replace=False)
        base[idx] = np.random.normal(mu + tail_shift, sigma * 1.1, n_sub)
    return base


def draw_density_beeswarm(ax, y_pos, vals, base_color, xlim, y_half=0.30):
    """在指定 y 位置绘制横向核密度小提琴 + 密度自适应抖动散点"""
    grid = np.linspace(xlim[0], xlim[1], 70)
    kde = gaussian_kde(vals, bw_method=0.34)
    dens = kde(grid)
    dens = dens / (np.max(dens) + 1e-9) * y_half

    # 横向半透明密度填充体
    ax.fill_betweenx(
        grid, y_pos - dens, y_pos + dens,
        color=base_color, alpha=0.46, lw=0.0, zorder=2
    )
    # 纤细轮廓线增强清晰度
    ax.plot(y_pos - dens, grid, color=base_color, lw=0.48, alpha=0.65, zorder=2.2)
    ax.plot(y_pos + dens, grid, color=base_color, lw=0.48, alpha=0.65, zorder=2.2)

    # 密度自适应抖动散点
    dens_pts = np.interp(vals, grid, dens)
    jitter = np.random.uniform(-0.15, 0.15, size=len(vals))
    y_scatter = y_pos + jitter * (0.60 + 0.52 * (dens_pts / (y_half + 1e-9)))
    y_scatter = np.clip(y_scatter, y_pos - y_half * 0.86, y_pos + y_half * 0.86)

    ax.scatter(
        vals, y_scatter,
        s=2.0, color=base_color, alpha=0.52,
        edgecolors='none', zorder=3
    )


def draw_group_brace(ax, y_bot, y_top, label, x_pos=-0.175, brace_width=0.016):
    """在坐标轴左侧使用混合变换绘制分组花括号与垂直标签"""
    trans = blended_transform_factory(ax.transAxes, ax.transData)
    y_mid = 0.5 * (y_bot + y_top)
    h = y_top - y_bot

    verts = [
        (x_pos, y_top),
        (x_pos - brace_width, y_top),
        (x_pos - brace_width, y_top - 0.12 * h),
        (x_pos - brace_width * 0.5, y_top - 0.25 * h),
        (x_pos - brace_width * 0.5, y_mid + 0.04 * h),
        (x_pos - brace_width * 1.5, y_mid),
        (x_pos - brace_width * 0.5, y_mid - 0.04 * h),
        (x_pos - brace_width * 0.5, y_bot + 0.25 * h),
        (x_pos - brace_width, y_bot + 0.12 * h),
        (x_pos - brace_width, y_bot),
        (x_pos, y_bot),
    ]
    codes = [
        Path.MOVETO,
        Path.CURVE4, Path.CURVE4, Path.CURVE4,
        Path.CURVE4, Path.CURVE4, Path.CURVE4,
        Path.CURVE4, Path.CURVE4, Path.CURVE4,
        Path.LINETO,
    ]
    path = Path(verts, codes)
    patch = patches.PathPatch(
        path, facecolor='none', edgecolor='#333333',
        lw=0.95, transform=trans, clip_on=False, zorder=5
    )
    ax.add_patch(patch)

    ax.text(
        x_pos - brace_width * 2.5, y_mid, label,
        transform=trans, rotation=90,
        ha='center', va='center',
        fontsize=9.8, fontweight='medium', color='#1A1A1A',
        clip_on=False
    )


def draw_split_header(ax, left_text, right_text, panel_tag):
    """在面板上方绘制双向箭头分面标题与简洁角标"""
    # 最左侧角标 (a) / (b)
    ax.text(
        -0.138, 1.125, panel_tag,
        transform=ax.transAxes, fontsize=10.2,
        fontweight='bold', color='#222222', ha='left', va='center',
        clip_on=False
    )
    # 左右方向标签与双向箭头
    y_txt = 1.135
    ax.text(
        0.02, y_txt, left_text,
        transform=ax.transAxes, fontsize=10.2,
        fontweight='bold', color='#111111', ha='left', va='center',
        clip_on=False
    )
    ax.text(
        0.84, y_txt, right_text,
        transform=ax.transAxes, fontsize=10.2,
        fontweight='bold', color='#111111', ha='right', va='center',
        clip_on=False
    )
    ax.annotate(
        '', xy=(0.82, y_txt), xytext=(0.06, y_txt),
        xycoords='axes fraction', textcoords='axes fraction',
        arrowprops=dict(
            arrowstyle='<->', color='#222222',
            lw=1.0, mutation_scale=8.0, shrinkA=12, shrinkB=12
        ),
        annotation_clip=False
    )


def configure_axis(ax, n_rows, xlim, xticks, gray_bands, show_yticklabels=True):
    """配置背景阈值灰带、零线、边框与刻度样式"""
    for b_left, b_right in gray_bands:
        ax.axvspan(
            b_left, b_right,
            facecolor='#F2F3F5', edgecolor='#CFD3D9',
            lw=0.60, zorder=0
        )

    # 零值黑色虚线
    ax.axvline(0.0, color='#111111', ls=(0, (4.0, 2.8)), lw=1.40, zorder=4)

    ax.set_xlim(xlim)
    ax.set_ylim(-0.50, n_rows - 0.50)
    ax.invert_yaxis()

    ax.set_xticks(xticks)
    ax.tick_params(axis='x', labelsize=9.0, colors='#222222', length=3.0, pad=3.5)
    ax.tick_params(axis='y', length=0)

    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['left'].set_color('#333333')
    ax.spines['left'].set_linewidth(0.90)
    ax.spines['bottom'].set_color('#333333')
    ax.spines['bottom'].set_linewidth(0.90)

    if show_yticklabels:
        ax.set_yticks(np.arange(n_rows))
        ax.tick_params(axis='y', labelsize=9.2, colors='#1A1A1A', pad=5)
    else:
        ax.set_yticks([])


def add_bracket_annotation(ax, x1, x2, y_line, y_text, text):
    """在指定 x 范围内添加显著性连接括号与文字"""
    h = y_text - y_line
    ax.plot(
        [x1, x1, x2, x2],
        [y_line, y_text, y_text, y_line],
        color='#222222', lw=0.95, clip_on=False, zorder=6
    )
    ax.text(
        0.5 * (x1 + x2), y_text + h * 0.25, text,
        ha='center', va='bottom', fontsize=8.6, color='#222222',
        clip_on=False
    )


def main():
    # 主系列色彩取自 PALETTE[0..5]
    col_pink = PALETTE[0]
    col_blue = PALETTE[1]
    col_purple = PALETTE[2]
    col_teal = PALETTE[3]
    col_amber = PALETTE[4]
    col_green = PALETTE[5]

    fig = plt.figure(figsize=(15.2, 11.4), dpi=200, facecolor='#FFFFFF')
    gs = GridSpec(
        2, 2,
        figure=fig,
        height_ratios=[1.52, 1.0],
        width_ratios=[1.0, 1.0],
        left=0.175, right=0.975, bottom=0.075, top=0.90,
        wspace=0.18, hspace=0.30
    )

    # =========================================================================
    # 上半部分 (a)：行1（成软骨 & 成骨）
    # =========================================================================
    labels_top = [
        '间区软骨', '软骨祖细胞1', '软骨祖细胞2',
        '增殖软骨', '关节软骨1', '关节软骨2',
        '肥大软骨', '肢芽间充质', '颅部间充质',
        '骨缝间充质1', '骨缝间充质2', '前成骨细胞',
        '成骨细胞', '骨细胞'
    ]
    n_top = len(labels_top)
    ax_top_left = fig.add_subplot(gs[0, 0])
    ax_top_right = fig.add_subplot(gs[0, 1], sharey=ax_top_left)

    params_tl = [
        (-0.8, 0.55, 0.10,  1.8),  # 间区软骨
        ( 2.2, 0.75, 0.20, -1.8),  # 软骨祖细胞1
        ( 0.5, 0.65, 0.30,  1.2),  # 软骨祖细胞2
        (-2.5, 0.60, 0.10, -1.5),  # 增殖软骨
        ( 0.9, 0.70, 0.20,  1.8),  # 关节软骨1
        ( 1.5, 0.75, 0.20, -1.2),  # 关节软骨2
        ( 0.2, 0.70, 0.30,  1.8),  # 肥大软骨
        ( 1.4, 0.75, 0.10, -1.2),  # 肢芽间充质
        (-1.2, 0.70, 0.20,  2.2),  # 颅部间充质
        (-2.6, 0.55, 0.10, -1.0),  # 骨缝间充质1
        ( 3.4, 0.80, 0.10, -1.5),  # 骨缝间充质2
        ( 1.8, 0.75, 0.10, -1.4),  # 前成骨细胞
        (-2.4, 0.75, 0.10,  1.2),  # 成骨细胞
        ( 0.4, 0.75, 0.10,  1.6),  # 骨细胞
    ]
    params_tr = [
        ( 0.68, 0.16, 0.05, -0.15),
        (-0.52, 0.22, 0.10,  0.25),
        (-0.08, 0.18, 0.20,  0.25),
        (-0.32, 0.16, 0.10,  0.20),
        (-0.25, 0.16, 0.10, -0.10),
        (-0.15, 0.15, 0.10, -0.10),
        ( 0.34, 0.22, 0.10,  0.18),
        ( 0.42, 0.28, 0.10,  0.15),
        ( 0.20, 0.18, 0.10,  0.25),
        (-0.05, 0.25, 0.15,  0.22),
        (-0.45, 0.24, 0.10,  0.22),
        (-0.75, 0.20, 0.10, -0.20),
        ( 0.08, 0.24, 0.10,  0.20),
        (-0.02, 0.22, 0.10,  0.20),
    ]

    xlim_tl = (-5.8, 5.2)
    xticks_tl = [-5, 0, 5]
    gray_tl = [(-0.85, 0.85)]

    xlim_tr = (-1.25, 1.15)
    xticks_tr = [-1, 0, 1]
    gray_tr = [(-0.18, 0.18)]

    for i in range(n_top):
        vals_l = make_dist(*params_tl[i], n=160)
        draw_density_beeswarm(ax_top_left, i, vals_l, col_pink, xlim_tl)

        vals_r = make_dist(*params_tr[i], n=160)
        draw_density_beeswarm(ax_top_right, i, vals_r, col_blue, xlim_tr)

    configure_axis(ax_top_left, n_top, xlim_tl, xticks_tl, gray_tl, show_yticklabels=True)
    configure_axis(ax_top_right, n_top, xlim_tr, xticks_tr, gray_tr, show_yticklabels=False)
    ax_top_left.set_yticks(np.arange(n_top))
    ax_top_left.set_yticklabels(labels_top)

    # 左侧分组花括号
    draw_group_brace(ax_top_left, 0.08, 6.05, '成软骨', x_pos=-0.155)
    draw_group_brace(ax_top_left, 6.45, 13.05, '成骨', x_pos=-0.155)

    # 顶部子标题与坐标轴标签
    draw_split_header(ax_top_left, '四肢', '头颅', '(a)')
    draw_split_header(ax_top_right, '早期', '晚期', '')
    ax_top_left.set_xlabel(r'$\log_2\mathrm{FC}$', fontsize=10.5, color='#111111', labelpad=4.5)

    # 右上子面板显著性括号（顶部留足空间）
    add_bracket_annotation(ax_top_right, -0.45, 0.45, -0.42, -0.82, '**')

    # =========================================================================
    # 下半部分 (b)：行2（颅骨成骨 & 四肢成骨）
    # =========================================================================
    labels_bot = [
        '颅顶部间充质', '面部间充质',
        '腮弓间充质', '骨缝间充质1',
        '骨缝间充质2', '前成骨细胞',
        '成骨细胞', '骨细胞'
    ]
    n_bot = len(labels_bot)
    ax_bot_left = fig.add_subplot(gs[1, 0])
    ax_bot_right = fig.add_subplot(gs[1, 1], sharey=ax_bot_left)

    params_bl = [
        (-0.60, 0.65, 0.15,  1.2),  # 颅顶部间充质
        (-0.35, 0.45, 0.10,  0.9),  # 面部间充质
        ( 0.15, 0.48, 0.10, -0.8),  # 腮弓间充质
        (-0.25, 0.42, 0.10,  0.8),  # 骨缝间充质1
        (-0.30, 0.50, 0.10,  1.0),  # 骨缝间充质2
        (-0.45, 0.60, 0.15,  0.9),  # 前成骨细胞
        ( 0.42, 0.42, 0.10, -0.7),  # 成骨细胞
        ( 0.88, 0.45, 0.10, -0.6),  # 骨细胞
    ]
    params_br = [
        (-0.32, 0.38, 0.10, -0.25),
        ( 0.10, 0.28, 0.10,  0.20),
        ( 0.38, 0.26, 0.10,  0.25),
        ( 0.05, 0.30, 0.10,  0.20),
        ( 0.22, 0.28, 0.10,  0.22),
        (-0.62, 0.28, 0.10, -0.20),
        ( 0.98, 0.30, 0.10,  0.20),
        ( 1.42, 0.35, 0.10,  0.25),
    ]

    xlim_bl = (-5.5, 5.0)
    xticks_bl = [-5, 0, 5]
    gray_bl = [(-0.65, 0.65)]

    xlim_br = (-2.4, 5.8)
    xticks_br = [0.0, 2.5, 5.0]
    gray_br = [(-0.25, 0.25)]

    for i in range(n_bot):
        vals_l = make_dist(*params_bl[i], n=150)
        draw_density_beeswarm(ax_bot_left, i, vals_l, col_purple, xlim_bl)

        vals_r = make_dist(*params_br[i], n=150)
        draw_density_beeswarm(ax_bot_right, i, vals_r, col_blue, xlim_br)

    configure_axis(ax_bot_left, n_bot, xlim_bl, xticks_bl, gray_bl, show_yticklabels=True)
    configure_axis(ax_bot_right, n_bot, xlim_br, xticks_br, gray_br, show_yticklabels=False)
    ax_bot_left.set_yticks(np.arange(n_bot))
    ax_bot_left.set_yticklabels(labels_bot)

    # 左侧分组花括号
    draw_group_brace(ax_bot_left, 0.08, 4.05, '颅骨成骨', x_pos=-0.155)
    draw_group_brace(ax_bot_left, 4.45, 7.05, '四肢成骨', x_pos=-0.155)

    # 顶部子标题
    draw_split_header(ax_bot_left, '前部', '后部', '(b)')
    draw_split_header(ax_bot_right, '早期', '晚期', '')
    ax_bot_left.set_xlabel(r'$\log_2\mathrm{FC}$', fontsize=10.5, color='#111111', labelpad=4.5)

    fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")


if __name__ == '__main__':
    main()