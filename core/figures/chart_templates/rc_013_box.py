import numpy as np
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.lines import Line2D
from matplotlib.gridspec import GridSpec
from core.figures.plot_utils import get_palette, get_colormap

# ============================================================
# 全局出版级样式与中文字体回退
# ============================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#666666'
plt.rcParams['axes.linewidth'] = 1.0
plt.rcParams['xtick.color'] = '#333333'
plt.rcParams['ytick.color'] = '#333333'

# 动态配色接口
PALETTE = get_palette('auto')
CMAP = get_colormap()

np.random.seed(42)

# ============================================================
# 原创科研题材与合成数据：智能制造车间多目标调度性能
# ============================================================
categories = [
    "FCFS规则", "SPT规则", "EDD规则", "GA遗传", "PSO群智",
    "ACO蚁群", "SA退火", "TS禁忌", "ILS迭代", "DRL强化学", "混合调度"
]
target_means = [28.7, 26.2, 25.8, 14.5, 9.6, 29.8, 19.5, 7.8, 28.8, 29.7, 14.6]
label_y_positions = [55.5, 51.5, 54.5, 37.5, 22.0, 58.5, 37.5, 18.0, 54.5, 66.0, 31.0]

# 提取自 PALETTE[0..5] 的主色循环（对应 11 组调度策略）
base_colors = [PALETTE[i % 6] for i in range(len(categories))]


def hex_to_rgb(hex_color):
    """将十六进制颜色转换为 RGB 浮点数组"""
    c = hex_color.lstrip('#')
    if len(c) == 3:
        c = ''.join([ch * 2 for ch in c])
    return np.array([int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


def adjust_rgb(rgb, factor):
    """对 RGB 亮度/饱和度进行微调"""
    return np.clip(rgb * factor, 0.0, 1.0)


def generate_scheduling_group(rng, target_mean, base_std, n_samples=36):
    """生成具有真实右偏/高离群特征的调度综合指标样本"""
    # 主体正态样本 + 少量高端/低端工况离群点，模拟车间扰动
    core = rng.normal(loc=0.0, scale=base_std, size=int(n_samples * 0.80))
    upper = rng.normal(loc=1.35 * base_std, scale=0.55 * base_std, size=int(n_samples * 0.12))
    lower = rng.normal(loc=-1.20 * base_std, scale=0.45 * base_std, size=n_samples - len(core) - len(upper))
    raw = np.concatenate([core, upper, lower])
    raw = raw - np.mean(raw)
    data = target_mean + raw
    data = np.clip(data, 2.5, 68.0)
    # 精确对齐目标均值以便顶部统计数字完全一致
    data = data + (target_mean - np.mean(data))
    return data


samples = []
for cat_idx, (mean_val, base_std) in enumerate(zip(
        target_means,
        [8.8, 9.5, 9.0, 4.6, 3.2, 8.5, 5.8, 2.4, 8.9, 9.8, 5.2]
)):
    group_data = generate_scheduling_group(np.random, mean_val, base_std, n_samples=36)
    samples.append(group_data)

# ============================================================
# 画布与 GridSpec 初始化
# ============================================================
fig = plt.figure(figsize=(13.2, 6.6), facecolor='#FFFFFF')
gs = GridSpec(1, 1, figure=fig, left=0.075, right=0.975, bottom=0.20, top=0.86, wspace=0.0, hspace=0.0)
ax = fig.add_subplot(gs[0, 0])
ax.set_facecolor('#FFFFFF')

# ============================================================
# 绘制箱线图 + 抖动散点
# ============================================================
positions = np.arange(1, len(categories) + 1, dtype=float)
box_width = 0.46

for idx, (pos, data, color_hex) in enumerate(zip(positions, samples, base_colors)):
    rgb = hex_to_rgb(color_hex)
    edge_rgb = adjust_rgb(rgb, 0.82)
    fill_rgb = 0.55 * rgb + 0.45 * np.ones(3)  # 柔和浅填充，匹配期刊淡雅风格

    # 随机抖动点（位于箱体前后过渡层，无裁切）
    rng_jitter = np.random.RandomState(42 + idx)
    jitter_x = pos + rng_jitter.uniform(-0.14, 0.14, size=len(data))
    ax.scatter(
        jitter_x,
        data,
        s=14,
        color=adjust_rgb(rgb, 0.92),
        alpha=0.58,
        edgecolors='none',
        zorder=2
    )

    # 箱线图
    bp = ax.boxplot(
        [data],
        positions=[pos],
        widths=box_width,
        patch_artist=True,
        showfliers=False,
        showcaps=False,
        zorder=3,
        boxprops=dict(
            facecolor=fill_rgb,
            edgecolor=edge_rgb,
            linewidth=1.5,
            alpha=0.90
        ),
        medianprops=dict(
            color=edge_rgb,
            linewidth=2.0
        ),
        whiskerprops=dict(
            color=edge_rgb,
            linewidth=1.35,
            linestyle='-'
        )
    )

    # 自定义精确箱须端帽（更精致细腻）
    q1, med, q3 = np.percentile(data, [25, 50, 75])
    iqr = q3 - q1
    low_vals = data[data >= q1 - 1.5 * iqr]
    high_vals = data[data <= q3 + 1.5 * iqr]
    whis_lo = np.min(low_vals) if len(low_vals) > 0 else q1
    whis_hi = np.max(high_vals) if len(high_vals) > 0 else q3

    cap_half = 0.10
    ax.plot([pos - cap_half, pos + cap_half], [whis_hi, whis_hi], color=edge_rgb, lw=1.35, zorder=3)
    ax.plot([pos - cap_half, pos + cap_half], [whis_lo, whis_lo], color=edge_rgb, lw=1.35, zorder=3)

    # 顶部组别综合指标数值标注
    ax.text(
        pos,
        label_y_positions[idx],
        f"{target_means[idx]:.1f}",
        ha='center',
        va='bottom',
        fontsize=11.0,
        fontweight='medium',
        color='#222222',
        zorder=5
    )

# ============================================================
# 显著性括号辅助函数与多层标注
# ============================================================
def add_significance_bracket(ax, x1, x2, y, text, h=2.4, text_offset=1.2, fontsize=11.0):
    """绘制出版级双层刻线显著性括号与 p 值标注"""
    ax.plot(
        [x1, x1, x2, x2],
        [y - h, y, y, y - h],
        color='#333333',
        linewidth=1.15,
        solid_capstyle='butt',
        zorder=6
    )
    ax.text(
        0.5 * (x1 + x2),
        y + text_offset,
        text,
        ha='center',
        va='bottom',
        fontsize=fontsize,
        color='#1A1A1A',
        fontweight='normal',
        zorder=7
    )


# 顶部四组显著性检验括号（与参考层次完全一致）
add_significance_bracket(ax, 1.0, 2.0, 80.0, "p=0.118", h=2.2, text_offset=1.4, fontsize=10.8)
add_significance_bracket(ax, 3.0, 6.0, 80.0, "p<0.001", h=2.2, text_offset=1.4, fontsize=10.8)
add_significance_bracket(ax, 4.0, 7.0, 88.0, "p<0.001", h=2.2, text_offset=1.4, fontsize=10.8)
add_significance_bracket(ax, 2.0, 11.0, 95.0, "p<0.001", h=2.2, text_offset=1.4, fontsize=10.8)

# ============================================================
# 坐标轴、留白与纯净框线设置
# ============================================================
ax.set_xlim(0.45, len(categories) + 0.55)
# 顶部预留 >25% 空间用于数值标签与全部显著性括号
ax.set_ylim(0, 102)

ax.set_xticks(positions)
ax.set_xticklabels(categories, rotation=90, fontsize=10.5, color='#2B2B2B')
ax.set_yticks(np.arange(0, 101, 20))
ax.tick_params(axis='y', labelsize=10.5, length=4, width=1.0, pad=5)
ax.tick_params(axis='x', length=4, width=1.0, pad=4)

ax.set_ylabel("调度综合指标 (单位)", fontsize=12.0, color='#1A1A1A', labelpad=8)

# 去除顶部与右侧框线，保持顶刊极简风格
ax.spines['top'].set_visible(False)
ax.spines['right'].set_visible(False)
ax.spines['left'].set_color('#666666')
ax.spines['bottom'].set_color('#666666')
ax.grid(False)

# ============================================================
# 图例置于画布顶部外部安全区（绝不影响显著性括号与数据区）
# ============================================================
legend_handles = [
    mpatches.Patch(facecolor='#B8D0E8', edgecolor='#4A78A8', linewidth=1.4, label='四分位间距 (IQR)'),
    Line2D([0], [0], color='#4A78A8', lw=2.0, label='组别样本中位数'),
    Line2D([0], [0], marker='o', color='none', markerfacecolor='#6B9AC4',
           markeredgecolor='none', markersize=6, alpha=0.75, label='车间扰动工况散点 (n=36)'),
    Line2D([0], [0], color='#333333', lw=1.15, label='配对显著性检验括号')
]

ax.legend(
    handles=legend_handles,
    loc='lower center',
    bbox_to_anchor=(0.5, 1.035),
    ncol=4,
    frameon=False,
    fontsize=10.2,
    handlelength=2.1,
    columnspacing=1.8,
    handletextpad=0.6
)

# 显式留白调整
plt.subplots_adjust(left=0.075, right=0.975, bottom=0.20, top=0.86)

# ============================================================
# 保存高清出版图像
# ============================================================
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()