import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.patches import Rectangle, Polygon
from matplotlib.lines import Line2D

# ==============================================================================
# 0. 原生配色接口与全局出版级样式配置
# ==============================================================================
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except ImportError:
    # 自包含安全回退配色（高对比度离散色板）
    PALETTE = [
        '#2B5C8F', '#D95F02', '#1B9E77', '#7570B3',
        '#E7298A', '#66A61E', '#E6AB02', '#A6761D'
    ]
    CMAP = plt.cm.viridis

plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans', 'Arial Unicode MS']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['font.size'] = 10.2
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.9

np.random.seed(42)

# ==============================================================================
# 1. 智能制造车间多目标调度性能合成数据
# ==============================================================================
METRICS = ['Acc', 'F1', 'Prec', 'Rec']
METRIC_DY = {'Acc': 0.27, 'F1': 0.09, 'Prec': -0.09, 'Rec': -0.27}
METRIC_MARKER = {'Acc': 'o', 'F1': 's', 'Prec': '^', 'Rec': 'v'}

METHODS = [
    'Ours (MG-DRL)',
    'Transformer\nSched',
    'LLM-Heur\nAgent',
    'GNN-Actor',
    'LSTM-Rule'
]

# 结构: method -> metric -> (mean, ci_half, contains_0)
#       method -> summary -> (pooled_delta, ci_low, ci_high, sig_cnt, p_str, p_num)
RAW_DATA = {
    'Ours (MG-DRL)': {
        'Acc':  (7.35, 0.58, False),
        'F1':   (8.15, 0.65, False),
        'Prec': (6.90, 0.72, False),
        'Rec':  (8.05, 0.78, False),
        'summary': (7.66, 7.21, 8.10, '4/4', '<0.001 ***', 0.0004)
    },
    'Transformer\nSched': {
        'Acc':  (4.30, 0.62, False),
        'F1':   (4.05, 0.68, False),
        'Prec': (3.85, 0.74, False),
        'Rec':  (4.35, 0.70, False),
        'summary': (4.14, 3.62, 4.67, '4/4', '<0.001 ***', 0.0006)
    },
    'LLM-Heur\nAgent': {
        'Acc':  (6.10, 0.58, False),
        'F1':   (6.45, 0.64, False),
        'Prec': (5.35, 0.72, False),
        'Rec':  (5.75, 0.68, False),
        'summary': (5.86, 5.20, 6.51, '4/4', '<0.001 ***', 0.0005)
    },
    'GNN-Actor': {
        'Acc':  (0.45, 0.64, True),
        'F1':   (0.30, 0.66, True),
        'Prec': (0.55, 0.70, True),
        'Rec':  (0.35, 0.70, True),
        'summary': (0.41, -0.20, 1.02, '0/4', '0.187', 0.187)
    },
    'LSTM-Rule': {
        'Acc':  (2.60, 0.62, False),
        'F1':   (2.50, 0.66, False),
        'Prec': (2.35, 0.68, True),
        'Rec':  (2.65, 0.66, False),
        'summary': (2.52, 1.93, 3.11, '3/4', '<0.001 ***', 0.0007)
    }
}

# 取自 PALETTE 的协调色系映射
COLOR_FLAT_BG   = '#F4F6F8'
COLOR_SMALL_BG  = '#E3F0FA'
COLOR_LARGE_BG  = '#FBE8D8'
COLOR_STRIPE    = '#EAECEF'
COLOR_SIGNAL_A  = PALETTE[0]   # 钢青蓝 (负向/持平或特定系列)
COLOR_SIGNAL_B  = PALETTE[1]   # 暖橙
COLOR_SIGNAL_C  = '#B85D19'    # 深琥珀棕
COLOR_DIAMOND   = '#B8B8B8'

# ==============================================================================
# 2. 画布与精确列布局（GridSpec 显式分列）
# ==============================================================================
fig = plt.figure(figsize=(13.2, 6.4), facecolor='#FFFFFF', dpi=200)

gs = gridspec.GridSpec(
    2, 1, height_ratios=[1.15, 5.35],
    left=0.045, right=0.975, top=0.90, bottom=0.115,
    hspace=0.04
)

# 表头子图
ax_head = fig.add_subplot(gs[0])
ax_head.set_xlim(0, 1)
ax_head.set_ylim(0, 1)
ax_head.axis('off')

# 主体复合子图
ax = fig.add_subplot(gs[1])
ax.set_xlim(0, 1)
ax.set_ylim(0, 1)
ax.axis('off')

# ------------------------------------------------------------------------------
# 精确水平坐标定义（归一化 0~1 坐标）
# ------------------------------------------------------------------------------
X_COL_METHOD = 0.012       # 方法名列左对齐
X_PLOT_LEFT  = 0.175       # 中央森林点图区左边界
X_PLOT_RIGHT = 0.555       # 中央森林点图区右边界

# 右侧 3 列统计数值精确坐标（x > 11 数据点对应区域）
X_COL_SUM    = 0.585       # 合并 Δ (95% CI)
X_COL_SIGCNT = 0.805       # 显著个数
X_COL_PVAL   = 0.870       # P 值

# 数据轴范围（相对基线提升 Δ，百分点）
X_DATA_MIN = -3.2
X_DATA_MAX = 12.2

def map_x(val):
    """将数据 Δ 值线性映射到主画布的归一化 X 坐标"""
    frac = (val - X_DATA_MIN) / (X_DATA_MAX - X_DATA_MIN)
    return X_PLOT_LEFT + frac * (X_PLOT_RIGHT - X_PLOT_LEFT)

# ==============================================================================
# 3. 顶部图例与表头渲染（确保口径与表头完全一致）
# ==============================================================================
legend_y = 0.80
legend_specs = [
    ('o', '#222222', 'Acc (综合完工率)'),
    ('s', '#222222', 'F1 (能耗-交期F1)'),
    ('^', '#222222', 'Prec (瓶颈资源利用率)'),
    ('v', '#222222', 'Rec (急单响应率)'),
    (None, '#222222', '合并 Δ (95% CI)'),
    ('open_circle', '#222222', 'CI 含 0')
]

lx = 0.155
for marker, color, label in legend_specs:
    if marker is None:
        ax_head.plot([lx, lx + 0.018], [legend_y, legend_y], color='#555555', lw=1.3, zorder=3)
        ax_head.plot(lx + 0.009, legend_y, marker='D', ms=6.0, color=COLOR_DIAMOND,
                     markeredgecolor='#555555', markeredgewidth=0.9, zorder=4)
        tx = lx + 0.024
    elif marker == 'open_circle':
        ax_head.plot(lx + 0.007, legend_y, marker='o', ms=5.8, markerfacecolor='#FFFFFF',
                     markeredgecolor='#222222', markeredgewidth=1.2, zorder=4)
        tx = lx + 0.021
    else:
        ax_head.plot(lx + 0.007, legend_y, marker=marker, ms=5.5, color=color, zorder=4)
        tx = lx + 0.021
    ax_head.text(tx, legend_y, label, va='center', ha='left', fontsize=9.0, color='#222222')
    lx = tx + 0.125

# 表头列标题
header_y = 0.22
ax_head.text(X_COL_METHOD, header_y, '方法', va='center', ha='left',
             fontsize=10.5, fontweight='bold', color='#111111')
ax_head.text(0.265, header_y, '持平', va='center', ha='center',
             fontsize=10.0, fontweight='bold', color='#222222')
ax_head.text(0.335, header_y, '小幅', va='center', ha='center',
             fontsize=10.0, fontweight='bold', color=COLOR_SIGNAL_A)
ax_head.text(0.435, header_y, '明显', va='center', ha='center',
             fontsize=10.0, fontweight='bold', color=COLOR_SIGNAL_B)

ax_head.text(X_COL_SUM, header_y, '合并 Δ (95% CI)', va='center', ha='left',
             fontsize=10.0, fontweight='bold', color='#111111')
ax_head.text(X_COL_SIGCNT, header_y, '显著', va='center', ha='center',
             fontsize=10.0, fontweight='bold', color='#111111')
ax_head.text(X_COL_PVAL, header_y, 'P', va='center', ha='left',
             fontsize=10.0, fontweight='bold', color='#111111')

# 表头水平分隔线
ax_head.plot([0.008, 0.995], [0.03, 0.03], color='#222222', lw=1.3)
ax.plot([0.008, 0.995], [0.996, 0.996], color='#222222', lw=1.15)

# ==============================================================================
# 4. 中央分面背景带与各行斑马底纹
# ==============================================================================
n_meth = len(METHODS)
row_h = 1.0 / n_meth

x_flat_l, x_flat_r   = map_x(-1.5), map_x(1.5)
x_small_l, x_small_r = x_flat_r, map_x(4.3)
x_large_l, x_large_r = x_small_r, map_x(12.0)

# 4.1 分组浅色背景带（贯穿全部行）
ax.add_patch(Rectangle((x_flat_l, 0.0), x_flat_r - x_flat_l, 1.0,
                       facecolor=COLOR_FLAT_BG, edgecolor='none', zorder=0))
ax.add_patch(Rectangle((x_small_l, 0.0), x_small_r - x_small_l, 1.0,
                       facecolor=COLOR_SMALL_BG, edgecolor='none', zorder=0))
ax.add_patch(Rectangle((x_large_l, 0.0), x_large_r - x_large_l, 1.0,
                       facecolor=COLOR_LARGE_BG, edgecolor='none', zorder=0))

# 4.2 竖直分区参考线
x_zero = map_x(0.0)
ax.plot([x_zero, x_zero], [0.0, 1.0], color='#222222', lw=1.15, ls='--', zorder=2)
ax.plot([x_small_l, x_small_l], [0.0, 1.0], color='#777777', lw=0.85, ls='--', zorder=2)
ax.plot([x_large_l, x_large_l], [0.0, 1.0], color='#B87333', lw=0.85, ls='--', zorder=2)

# 4.3 方法行分隔细线与左侧交错底纹
for i in range(n_meth):
    y_top = 1.0 - i * row_h
    y_bot = 1.0 - (i + 1) * row_h
    y_mid = 0.5 * (y_top + y_bot)

    # 行间水平分隔细线
    if i > 0:
        ax.plot([0.008, 0.995], [y_top, y_top], color='#D5D9DE', lw=0.8, zorder=2)

    # 左侧方法名列斑马底纹
    if i % 2 == 0:
        ax.add_patch(Rectangle((0.002, y_bot), 0.155, row_h,
                               facecolor='#EAECEF', alpha=0.85, edgecolor='none', zorder=1))
    else:
        ax.add_patch(Rectangle((0.002, y_bot), 0.155, row_h,
                               facecolor='#F7F8FA', alpha=0.85, edgecolor='none', zorder=1))

    # 方法名文本
    is_top = (i == 0)
    ax.text(X_COL_METHOD, y_mid, METHODS[i], va='center', ha='left',
            fontsize=10.2, fontweight='bold' if is_top else 'normal',
            color='#111111', linespacing=1.15, zorder=5)

    # --------------------------------------------------------------------------
    # 中央森林点图：4指标水平误差棒 + 合并菱形 + 右表3列完整统计数值
    # --------------------------------------------------------------------------
    method_key = METHODS[i]
    m_data = RAW_DATA[method_key]

    for m_name in METRICS:
        mean_v, ci_h, contains_0 = m_data[m_name]
        dy = METRIC_DY[m_name]
        y_pos = y_mid + dy

        low_v  = mean_v - ci_h
        high_v = mean_v + ci_h
        x_mu   = map_x(mean_v)
        x_lo   = map_x(low_v)
        x_hi   = map_x(high_v)

        # 根据提升幅度与指标属性选择 PALETTE 色系
        if mean_v < 1.5:
            c_line = '#4A4A4A'
            c_fill = '#FFFFFF'
        elif m_name in ('Prec', 'Acc') and mean_v < 6.0:
            c_line = COLOR_SIGNAL_A
            c_fill = COLOR_SIGNAL_A
        else:
            c_line = PALETTE[1]
            c_fill = PALETTE[1]

        # 误差棒水平线
        ax.plot([x_lo, x_hi], [y_pos, y_pos], color=c_line, lw=1.35, zorder=4)
        # 端点帽（caps）
        cap_h = 0.018
        ax.plot([x_lo, x_lo], [y_pos - cap_h, y_pos + cap_h], color=c_line, lw=1.15, zorder=4)
        ax.plot([x_hi, x_hi], [y_pos - cap_h, y_pos + cap_h], color=c_line, lw=1.15, zorder=4)

        # 均值标记（CI 含 0 时用空心圈强调）
        if contains_0:
            ax.plot(x_mu, y_pos, marker=METRIC_MARKER[m_name], ms=5.6,
                    markerfacecolor='#FFFFFF', markeredgecolor='#222222',
                    markeredgewidth=1.25, zorder=6)
        else:
            ax.plot(x_mu, y_pos, marker=METRIC_MARKER[m_name], ms=5.2,
                    color=c_fill, markeredgecolor=c_line,
                    markeredgewidth=0.7, zorder=6)

    # 合并效应量菱形 (Pooled Diamond)
    s_delta, s_lo, s_hi, s_sigcnt, s_pstr, s_pnum = m_data['summary']
    x_d_c  = map_x(s_delta)
    x_d_lo = map_x(s_lo)
    x_d_hi = map_x(s_hi)

    # 若菱形与中央指标有交叠，将其略微拉大/绘制于独立层级并精准定位在 y_mid
    # 为清晰展示合并菱形，绘制对角菱形多边形（宽度为 CI，高度为视觉跨度）
    diamond_h = 0.048
    diamond_w_half = max(x_d_hi - x_d_c, 0.014)
    diamond_pts = [
        [x_d_c - diamond_w_half, y_mid],
        [x_d_c, y_mid + diamond_h],
        [x_d_c + diamond_w_half, y_mid],
        [x_d_c, y_mid - diamond_h]
    ]
    poly = Polygon(diamond_pts, closed=True,
                   facecolor='#8C8C8C' if s_pnum >= 0.05 else COLOR_DIAMOND,
                   edgecolor='#444444', lw=1.0, alpha=0.90, zorder=5)
    ax.add_patch(poly)

    # --------------------------------------------------------------------------
    # 右侧 3 列完整统计数值（严禁缺失）
    # --------------------------------------------------------------------------
    # 第 1 列：合并 Δ (95% CI)
    sum_text = f"{s_delta:.2f} ({s_lo:.2f}, {s_hi:.2f})" if s_lo >= 0 else f"{s_delta:.2f} ({s_lo:.2f}, {s_hi:.2f})"
    ax.text(X_COL_SUM, y_mid, sum_text, va='center', ha='left',
            fontsize=10.0, fontweight='bold' if is_top else 'normal',
            color='#111111', zorder=5)

    # 第 2 列：显著个数
    ax.text(X_COL_SIGCNT, y_mid, s_sigcnt, va='center', ha='center',
            fontsize=10.0, fontweight='bold' if is_top else 'normal',
            color='#111111', zorder=5)

    # 第 3 列：P 值
    ax.text(X_COL_PVAL, y_mid, s_pstr, va='center', ha='left',
            fontsize=10.0, color='#111111', zorder=5)

# 表格底线
ax.plot([0.008, 0.995], [0.0, 0.0], color='#222222', lw=1.3)

# ==============================================================================
# 5. 底部独立坐标刻度轴（严格对齐中央森林点图区域）
# ==============================================================================
ax_btm = fig.add_axes([0.045 + 0.175 * (0.975 - 0.045),
                       0.045,
                       (0.975 - 0.045) * (0.555 - 0.175),
                       0.065])

# 计算对应刻度
ticks_val = [-2.5, 0.0, 2.5, 5.0, 7.5, 10.0]
tick_pos  = [map_x(v) for v in ticks_val]
# 将归一化坐标还原到底部独立轴 0~1 刻度
norm_tick_pos = [(p - X_PLOT_LEFT) / (X_PLOT_RIGHT - X_PLOT_LEFT) for p in tick_pos]

ax_btm.set_xlim(0, 1)
ax_btm.set_xticks(norm_tick_pos)
ax_btm.set_xticklabels([f"{v:.1f}" for v in ticks_val], fontsize=9.5, color='#222222')
ax_btm.set_yticks([])
ax_btm.spines['top'].set_visible(False)
ax_btm.spines['left'].set_visible(False)
ax_btm.spines['right'].set_visible(False)
ax_btm.spines['bottom'].set_color('#333333')
ax_btm.spines['bottom'].set_linewidth(0.9)
ax_btm.tick_params(axis='x', direction='out', length=4, width=0.9, pad=4)

ax_btm.set_xlabel('相对基线的提升 Δ (百分点)', fontsize=10.5, fontweight='bold',
                  color='#111111', labelpad=6)

fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")