import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.lines import Line2D
from matplotlib.ticker import FormatStrFormatter

# 尝试导入平台动态配色接口，若外部独立运行则提供等价顶刊回退配色
try:
    from core.figures.plot_utils import get_palette, get_colormap
    PALETTE = get_palette('auto')
    CMAP = get_colormap()
except Exception:
    PALETTE = ['#717579', '#F4B68E', '#A6C9E3', '#7FB085', '#C59ACD', '#E28A8A']
    CMAP = plt.get_cmap('viridis')

# 全局出版级字体与样式配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 1.1
plt.rcParams['xtick.color'] = '#222222'
plt.rcParams['ytick.color'] = '#222222'
plt.rcParams['text.color'] = '#111111'

np.random.seed(42)

# =============================================================================
# 1. 原创科研数据构造：高速铁路客流预测与准点率诊断
# 指标：高峰客流负荷相对指数（PR1a -> 客流负荷相对指数）
# 分组：常规调度（对照） vs 高峰预警协同（处理）
# 模型：基准模型、融合模型1、融合模型3
# =============================================================================
group_labels = ['常规调度', '高峰预警协同']
series_labels = ['基准模型', '融合模型1', '融合模型3']
colors = [PALETTE[0], PALETTE[1], PALETTE[2]]

# X轴组中心与柱偏移（宽间距以匹配原图留白）
group_centers = np.array([0.0, 1.45])
bar_width = 0.18
offsets = np.array([-bar_width * 1.05, 0.0, bar_width * 1.05])

# 均值数据：
# 常规调度组：全部落在下轴区间 (0 ~ 2.0)
means_ctrl = np.array([0.96, 0.66, 0.79])
sds_ctrl = np.array([0.18, 0.11, 0.15])

# 高峰预警协同组：显著上升突破断轴（> 2.0）
means_treat = np.array([1320.0, 275.0, 235.0])
sds_treat = np.array([360.0, 55.0, 45.0])

# 固定标准化偏移序列（n=5），保证散点分布自然且均值与误差棒严谨对应
z_offsets = np.array([-0.95, -0.35, 0.05, 0.45, 0.85])
x_jitters = np.array([-0.045, 0.038, -0.015, 0.048, -0.032])

# =============================================================================
# 2. 画布与断轴双面板 GridSpec 布局
# =============================================================================
fig = plt.figure(figsize=(8.6, 6.4), facecolor='#FFFFFF')
gs = gridspec.GridSpec(
    2, 1,
    height_ratios=[1.18, 1.0],
    hspace=0.11,
    left=0.14, right=0.95, top=0.86, bottom=0.12
)

ax_top = fig.add_subplot(gs[0])
ax_bot = fig.add_subplot(gs[1], sharex=ax_top)

# =============================================================================
# 3. 绘制柱状图与误差棒（断轴逻辑）
# =============================================================================
# 3.1 下轴绘制
for g_idx, gx in enumerate(group_centers):
    if g_idx == 0:
        vals = means_ctrl
        errs = sds_ctrl
        # 常规调度组：正常高度柱
        for s_idx, (off, val, err, col) in enumerate(zip(offsets, vals, errs, colors)):
            x_pos = gx + off
            ax_bot.bar(
                x_pos, val, width=bar_width * 0.88,
                color=col, edgecolor='#2B2B2B', linewidth=1.1,
                zorder=2
            )
            ax_bot.errorbar(
                x_pos, val, yerr=err,
                fmt='none', ecolor='#222222', elinewidth=1.1,
                capsize=4.5, capthick=1.1, zorder=4
            )
            # 散点叠加
            pts = val + z_offsets * err * 0.85
            ax_bot.scatter(
                x_pos + x_jitters, pts,
                s=26, color=col, edgecolor='#333333', linewidth=0.8,
                zorder=5
            )
    else:
        # 高峰预警协同组：所有值均超过断轴，下轴全填充至顶部
        for s_idx, (off, col) in enumerate(zip(offsets, colors)):
            x_pos = gx + off
            ax_bot.bar(
                x_pos, 3.0, width=bar_width * 0.88,
                color=col, edgecolor='#2B2B2B', linewidth=1.1,
                zorder=2
            )

# 3.2 上轴绘制
for g_idx, gx in enumerate(group_centers):
    if g_idx == 1:
        vals = means_treat
        errs = sds_treat
        for s_idx, (off, val, err, col) in enumerate(zip(offsets, vals, errs, colors)):
            x_pos = gx + off
            # 上轴柱体从底界向上绘制（bar 从 0 起画，由 ylim 裁切）
            ax_top.bar(
                x_pos, val, width=bar_width * 0.88,
                color=col, edgecolor='#2B2B2B', linewidth=1.1,
                zorder=2
            )
            ax_top.errorbar(
                x_pos, val, yerr=err,
                fmt='none', ecolor='#222222', elinewidth=1.1,
                capsize=4.5, capthick=1.1, zorder=4
            )
            # 散点叠加（带轻微合理性截断防越界）
            pts = val + z_offsets * err * 0.85
            pts = np.clip(pts, 80, None)
            ax_top.scatter(
                x_pos + x_jitters, pts,
                s=26, color=col, edgecolor='#333333', linewidth=0.8,
                zorder=5
            )

# =============================================================================
# 4. 坐标轴范围、刻度与断轴视觉修饰
# =============================================================================
ax_top.set_ylim(220, 4250)
ax_top.set_yticks([1000, 2000, 3000, 4000])
ax_top.set_yticklabels(['1000', '2000', '3000', '4000'], fontsize=11)

ax_bot.set_ylim(0.0, 2.08)
ax_bot.set_yticks([0.0, 0.5, 1.0, 1.5, 2.0])
ax_bot.yaxis.set_major_formatter(FormatStrFormatter('%.1f'))
ax_bot.tick_params(axis='y', labelsize=11)

# 隐藏多余框线
for ax in (ax_top, ax_bot):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.grid(False)

ax_top.spines['bottom'].set_visible(False)
ax_top.tick_params(axis='x', which='both', bottom=False, labelbottom=False)
ax_bot.spines['bottom'].set_visible(True)

# X轴类别标签
ax_bot.set_xticks(group_centers)
ax_bot.set_xticklabels(group_labels, fontsize=12.5)
ax_bot.tick_params(axis='x', length=5, width=1.1, pad=6)
ax_bot.set_xlim(-0.55, 2.02)

# 断轴斜杠标记（左侧Y轴上下各两条平行斜线）
d_x = 0.012
d_y_top = 0.030
d_y_bot = 0.036

kwargs_top = dict(transform=ax_top.transAxes, color='#222222', clip_on=False, linewidth=1.15)
ax_top.plot((-d_x, +d_x), (-d_y_top, +d_y_top), **kwargs_top)
ax_top.plot((-d_x, +d_x), (-d_y_top + 0.018, +d_y_top + 0.018), **kwargs_top)

kwargs_bot = dict(transform=ax_bot.transAxes, color='#222222', clip_on=False, linewidth=1.15)
ax_bot.plot((-d_x, +d_x), (1 - d_y_bot, 1 + d_y_bot), **kwargs_bot)
ax_bot.plot((-d_x, +d_x), (1 - d_y_bot + 0.018, 1 + d_y_bot + 0.018), **kwargs_bot)

# Y轴总标签（居中跨越双面板）
fig.text(
    0.045, 0.50, '高峰客流负荷相对指数',
    va='center', ha='center', rotation='vertical',
    fontsize=13, fontweight='medium'
)

# =============================================================================
# 5. 显著性括号（Fisher's LSD，n.s. 与 ***）
# =============================================================================
def add_sig_bracket(ax, x1, x2, y, h, text, fontsize=11.5):
    """绘制顶刊风格开口向下显著性括号及标注"""
    ax.plot(
        [x1, x1, x2, x2],
        [y, y + h, y + h, y],
        color='#222222', linewidth=1.2,
        clip_on=False, zorder=6
    )
    ax.text(
        (x1 + x2) / 2.0, y + h + (h * 0.15),
        text, ha='center', va='bottom',
        fontsize=fontsize, color='#111111', zorder=7
    )

# 下轴（常规调度组）：两个 n.s. 括号
x_c = group_centers[0] + offsets
add_sig_bracket(ax_bot, x_c[0], x_c[1], y=1.14, h=0.09, text='n.s.', fontsize=11.5)
add_sig_bracket(ax_bot, x_c[0], x_c[2], y=1.44, h=0.09, text='n.s.', fontsize=11.5)

# 上轴（高峰预警协同组）：两个 *** 括号
x_t = group_centers[1] + offsets
add_sig_bracket(ax_top, x_t[0], x_t[1], y=2780, h=190, text='***', fontsize=12.5)
add_sig_bracket(ax_top, x_t[0], x_t[2], y=3420, h=210, text='***', fontsize=12.5)

# =============================================================================
# 6. 顶部水平图例（位于安全留白区，绝不遮挡数据与括号）
# =============================================================================
legend_handles = [
    Line2D(
        [0], [0], marker='o', color='w',
        label=lab, markerfacecolor=col,
        markeredgecolor='#333333', markeredgewidth=0.9,
        markersize=8.5
    )
    for lab, col in zip(series_labels, colors)
]

fig.legend(
    handles=legend_handles,
    loc='upper center',
    bbox_to_anchor=(0.54, 0.975),
    ncol=3,
    frameon=False,
    fontsize=12,
    handletextpad=0.35,
    columnspacing=2.2
)

# =============================================================================
# 7. 保存高分辨率成品图
# =============================================================================
plt.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()