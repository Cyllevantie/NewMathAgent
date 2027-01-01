import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
from matplotlib.gridspec import GridSpec
from matplotlib.lines import Line2D

from core.figures.plot_utils import get_palette, get_colormap

# ==================== 全局配置 ====================
np.random.seed(42)
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.edgecolor'] = '#333333'
plt.rcParams['axes.linewidth'] = 0.9
plt.rcParams['xtick.color'] = '#333333'
plt.rcParams['ytick.color'] = '#333333'

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 离散分组主色（严禁偏离 PALETTE[0..2]）
C_MAIN = PALETTE[0]
C_B = PALETTE[1]
C_C = PALETTE[2]
COLORS = [C_MAIN, C_B, C_C]


def mix_white(hex_color, weight=0.82):
    """将主色与纯白混合，得到不透明的浅色填充，确保斜线与边框饱和度清晰。"""
    rgb = mcolors.to_rgb(hex_color)
    return tuple(rgb[i] * (1.0 - weight) + weight for i in range(3))


def smooth_noise(n, scale=0.45):
    """生成平滑随机扰动，模拟真实迭代曲线波动。"""
    raw = np.random.normal(0.0, scale, n)
    kernel = np.array([0.2, 0.6, 0.2])
    return np.convolve(raw, kernel, mode='same')


def add_sig_bracket(ax, x1, x2, y, h, text='***', fontsize=10.5):
    """在柱状图上绘制显著性括号。"""
    ax.plot([x1, x1, x2, x2], [y, y + h, y + h, y],
            lw=1.0, color='#333333', clip_on=False)
    ax.text((x1 + x2) / 2.0, y + h + 1.5, text,
            ha='center', va='bottom', fontsize=fontsize, color='#222222')


# ==================== 画布与网格 ====================
fig = plt.figure(figsize=(11.8, 8.2), dpi=200, facecolor='#FFFFFF')
gs = GridSpec(
    2, 2, figure=fig,
    left=0.085, right=0.975,
    bottom=0.085, top=0.855,
    wspace=0.27, hspace=0.32
)

# 子图句柄
ax_a = fig.add_subplot(gs[0, 0])
ax_b = fig.add_subplot(gs[0, 1])
ax_c = fig.add_subplot(gs[1, 0])
ax_d = fig.add_subplot(gs[1, 1])

# 统一去掉上、右框线
for ax in (ax_a, ax_b, ax_c, ax_d):
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.tick_params(axis='both', which='major', labelsize=10,
                   direction='out', length=3.5, width=0.8)

# ==================== 顶部共享图例 ====================
legend_handles = [
    Line2D([0], [0], color=C_MAIN, marker='o', markersize=4.5, lw=1.8, label='本文方法'),
    Line2D([0], [0], color=C_B, marker='o', markersize=4.5, lw=1.8, label='方法B'),
    Line2D([0], [0], color=C_C, marker='o', markersize=4.5, lw=1.8, label='方法C'),
]
fig.legend(
    handles=legend_handles,
    loc='upper center',
    bbox_to_anchor=(0.51, 0.955),
    ncol=3,
    frameon=False,
    fontsize=11.5,
    handlelength=2.3,
    columnspacing=3.0
)

# 标题高级底色样式
TITLE_BBOX = dict(boxstyle='square,pad=0.26', facecolor='#F3F3F3', edgecolor='none')


# ==================== (a) 迭代收敛曲线 ====================
x_iter = np.arange(1, 31)

y_main = 91.8 - 37.5 * np.exp(-x_iter / 8.5) + smooth_noise(30, 0.40)
y_b = 88.4 - 36.0 * np.exp(-x_iter / 8.8) + smooth_noise(30, 0.42)
y_c = 85.9 - 35.0 * np.exp(-x_iter / 9.2) + smooth_noise(30, 0.45)

ax_a.plot(x_iter, y_main, color=C_MAIN, lw=2.2, zorder=4)
ax_a.plot(x_iter, y_b, color=C_B, lw=2.2, zorder=3)
ax_a.plot(x_iter, y_c, color=C_C, lw=2.2, zorder=2)

ax_a.set_xlim(0, 31)
ax_a.set_ylim(50, 96)
ax_a.set_xticks([10, 20, 30])
ax_a.set_yticks([60, 70, 80, 90])
ax_a.set_xlabel('优化轮次', fontsize=11, labelpad=5)
ax_a.set_ylabel('时效达标率 (%)', fontsize=11, labelpad=5)
ax_a.set_title(
    '(a) 迭代收敛曲线',
    loc='left', fontsize=12.5, fontweight='bold',
    pad=10, color='#222222', bbox=TITLE_BBOX
)
ax_a.grid(axis='y', linestyle=':', alpha=0.35, color='#BDBDBD')


# ==================== (b) 最终性能得分 ====================
categories = ['成本控制率', '时效达标率']
val_main = [94.2, 93.1]
err_main = [0.85, 0.95]

val_b = [90.4, 83.8]
err_b = [1.05, 1.15]

val_c = [88.1, 81.9]
err_c = [1.00, 1.10]

x_pos = np.arange(len(categories))
bar_w = 0.23
offset = 0.245

# 主要柱体：斜线填充 + 浅色填充 + 饱和边框
for idx, (vals, errs) in enumerate(zip(
        [val_main, val_b, val_c],
        [err_main, err_b, err_c])):
    pos = x_pos + (idx - 1) * offset
    face_col = mix_white(COLORS[idx], weight=0.84)
    hatch_pattern = '////' if idx == 0 else None

    ax_b.bar(
        pos, vals, width=bar_w,
        color=face_col,
        edgecolor=COLORS[idx],
        linewidth=1.7,
        hatch=hatch_pattern,
        yerr=errs,
        error_kw=dict(ecolor=COLORS[idx], elinewidth=1.1, capsize=2.2, capthick=1.1),
        zorder=3
    )

# 显著性括号（预留 22-28% 顶部空间：ylim=124）
for gi in range(len(categories)):
    x0 = x_pos[gi] - offset
    x1 = x_pos[gi]
    x2 = x_pos[gi] + offset
    # 下层括号：本文方法 vs 方法B
    add_sig_bracket(ax_b, x0 - bar_w * 0.38, x1 + bar_w * 0.38, 98.0, 4.0, '***')
    # 上层括号：本文方法 vs 方法C
    add_sig_bracket(ax_b, x0 - bar_w * 0.38, x2 + bar_w * 0.38, 107.5, 4.2, '***')

ax_b.set_ylim(0, 123)
ax_b.set_xlim(-0.58, 1.58)
ax_b.set_xticks(x_pos)
ax_b.set_xticklabels(categories, fontsize=10.8)
ax_b.set_yticks([0, 25, 50, 75, 100])
ax_b.set_ylabel('得分 (%)', fontsize=11, labelpad=5)
ax_b.set_title(
    '(b) 最终性能得分',
    loc='left', fontsize=12.5, fontweight='bold',
    pad=10, color='#222222', bbox=TITLE_BBOX
)
ax_b.grid(axis='y', linestyle=':', alpha=0.35, color='#BDBDBD')
ax_b.set_axisbelow(True)


# ==================== (c) 成本与响应耗时 ====================
n_pts = 28

scatter_specs = [
    (14.2, 1.35, 91.8, 0.62, C_MAIN),
    (22.0, 1.50, 88.9, 0.72, C_B),
    (9.0, 1.05, 86.1, 0.62, C_C),
]

for mx, sx, my, sy, col in scatter_specs:
    xs = np.random.normal(mx, sx, n_pts)
    ys = np.random.normal(my, sy, n_pts)

    # 半透明散点云
    ax_c.scatter(
        xs, ys, s=18, color=col, alpha=0.28,
        edgecolors='none', zorder=2
    )

    # 中心均值与双向误差棒
    mean_x, mean_y = np.mean(xs), np.mean(ys)
    std_x, std_y = np.std(xs) * 0.72, np.std(ys) * 0.72

    ax_c.errorbar(
        mean_x, mean_y,
        xerr=std_x, yerr=std_y,
        fmt='o', markersize=8.5,
        mfc=col, mec='#222222', mew=1.2,
        ecolor=col, elinewidth=2.0, capsize=3.2, capthick=1.4,
        zorder=5
    )

ax_c.set_xlim(6.0, 25.5)
ax_c.set_ylim(84.0, 94.0)
ax_c.set_xticks([10, 15, 20, 25])
ax_c.set_yticks([86, 88, 90, 92])
ax_c.set_xlabel('响应耗时 (s)', fontsize=11, labelpad=5)
ax_c.set_ylabel('成本优化率 (%)', fontsize=11, labelpad=5)
ax_c.set_title(
    '(c) 成本与响应耗时',
    loc='left', fontsize=12.5, fontweight='bold',
    pad=10, color='#222222', bbox=TITLE_BBOX
)
ax_c.grid(linestyle=':', alpha=0.32, color='#BDBDBD')
ax_c.set_axisbelow(True)


# ==================== (d) 成本误差分布 ====================
bins = np.linspace(0, 14.0, 32)

err_samples = [
    np.clip(np.random.gamma(shape=1.85, scale=0.74, size=410), 0, 14),
    np.clip(np.random.gamma(shape=2.20, scale=0.86, size=410), 0, 14),
    np.clip(np.random.gamma(shape=2.55, scale=0.94, size=410), 0, 14),
]

for samples, col in zip(err_samples, COLORS):
    # 半透明阶梯填充 + 饱和轮廓线
    ax_d.hist(
        samples, bins=bins,
        histtype='stepfilled', alpha=0.22, color=col, edgecolor='none',
        zorder=2
    )
    ax_d.hist(
        samples, bins=bins,
        histtype='step', linewidth=1.45, color=col, alpha=0.88,
        zorder=3
    )
    # 中位数参考垂直虚线
    med_val = np.median(samples)
    ax_d.axvline(
        med_val, color=col, linestyle='--',
        linewidth=1.45, alpha=0.85, zorder=4
    )

ax_d.set_xlim(0, 14.3)
ax_d.set_ylim(0, 88)
ax_d.set_xticks([0, 5, 10])
ax_d.set_yticks([0, 20, 40, 60, 80])
ax_d.set_xlabel('绝对成本偏差 (%)', fontsize=11, labelpad=5)
ax_d.set_ylabel('样本数', fontsize=11, labelpad=5)
ax_d.set_title(
    '(d) 成本误差分布',
    loc='left', fontsize=12.5, fontweight='bold',
    pad=10, color='#222222', bbox=TITLE_BBOX
)
ax_d.grid(axis='y', linestyle=':', alpha=0.35, color='#BDBDBD')
ax_d.set_axisbelow(True)


# ==================== 紧凑边距与保存 ====================
plt.subplots_adjust(left=0.085, right=0.975, bottom=0.085, top=0.855, wspace=0.27, hspace=0.32)
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()