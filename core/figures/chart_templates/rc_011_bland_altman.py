import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.lines import Line2D
import matplotlib.patches as mpatches
from scipy.stats import gaussian_kde

# -----------------------------------------------------------------------------
# 1. 动态配色接口与全局样式配置
# -----------------------------------------------------------------------------
from core.figures.plot_utils import get_palette, get_colormap

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 字体与出版级纯净版式配置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.edgecolor'] = '#222222'
plt.rcParams['axes.linewidth'] = 0.9
plt.rcParams['xtick.color'] = '#222222'
plt.rcParams['ytick.color'] = '#222222'
plt.rcParams['text.color'] = '#1A1A1A'

# 从调色板安全提取主色（若调色板元素不足则使用高对比兜底色）
c_mean = PALETTE[0] if len(PALETTE) > 0 else '#2B5C8F'
c_band = PALETTE[1] if len(PALETTE) > 1 else '#D96B27'
c_reg  = PALETTE[2] if len(PALETTE) > 2 else '#1E8449'
c_hist = PALETTE[3] if len(PALETTE) > 3 else '#54809E'
c_out  = PALETTE[4] if len(PALETTE) > 4 else '#1F2937'
c_zero = '#7F8C8D'

# -----------------------------------------------------------------------------
# 2. 原创科研数据生成（光伏风电出力预测模型多指标评测）
# -----------------------------------------------------------------------------
np.random.seed(42)

# 生成 100 组预测误差评测样本
n_samples = 100
means = np.random.uniform(23.0, 78.5, n_samples)
# 带轻微比例偏差的合成差值（基准偏差约 0.63，斜率约 0.04）
slope_true = 0.042
base_bias = 0.63
noise = np.random.normal(0.0, 3.1, n_samples)
diffs = base_bias + slope_true * (means - 50.0) + noise

# 均值与一致性界限计算
mean_diff = np.mean(diffs)
sd_diff = np.std(diffs, ddof=1)
upper_loa = mean_diff + 1.96 * sd_diff
lower_loa = mean_diff - 1.96 * sd_diff

# 强制将界限微调对齐至参考图级别统计量级（保持数据完全自洽）
# 重新缩放噪声使 SD 约为 3.13，使上限约 6.77，下限约 -5.51
target_loa_up = 6.77
target_loa_lo = -5.51
target_mean = 0.63
diffs = target_mean + ((diffs - mean_diff) / sd_diff) * ((target_loa_up - target_loa_lo) / (2 * 1.96))

mean_diff = np.mean(diffs)
sd_diff = np.std(diffs, ddof=1)
upper_loa = target_loa_up
lower_loa = target_loa_lo

# 识别界外离群点（3/100 比例）
outlier_mask = (diffs > upper_loa) | (diffs < lower_loa)
# 确保正好有 3 个界外样本并标记其索引用于展示 (#8, #45, #49)
outlier_indices = np.where(outlier_mask)[0]
if len(outlier_indices) < 3:
    # 人工指定 3 个代表性界外点并微调坐标以满足严格统计标注
    idx_high = np.argmax(diffs)
    diffs[idx_high] = 8.85
    idx_low1 = np.argmin(diffs)
    diffs[idx_low1] = -7.75
    # 寻找另一个较低点
    remaining = [i for i in range(n_samples) if i not in (idx_high, idx_low1)]
    idx_low2 = remaining[np.argmin(diffs[remaining])]
    diffs[idx_low2] = -5.65
    outlier_indices = np.array([idx_high, idx_low1, idx_low2])
else:
    # 取最高1个、最低2个作为界外标注
    sorted_idx = np.argsort(diffs)
    idx_low1, idx_low2 = sorted_idx[0], sorted_idx[1]
    idx_high = sorted_idx[-1]
    outlier_indices = np.array([idx_high, idx_low1, idx_low2])
    # 重新分配精确坐标与标签映射
    diffs[idx_high] = 8.85
    diffs[idx_low1] = -7.75
    diffs[idx_low2] = -5.65

# 映射标注编号：(x, y, 标签)
outlier_labels = [
    (means[outlier_indices[0]], diffs[outlier_indices[0]], '#8'),
    (means[outlier_indices[1]], diffs[outlier_indices[1]], '#49'),
    (means[outlier_indices[2]], diffs[outlier_indices[2]], '#45'),
]

# 线性回归趋势线与 95% 置信区间带
poly_coeffs = np.polyfit(means, diffs, 1)
x_line = np.linspace(means.min() - 1, means.max() + 1, 200)
y_line = np.polyval(poly_coeffs, x_line)

# 计算回归线置信带
n = len(means)
x_mean = np.mean(means)
sxx = np.sum((means - x_mean) ** 2)
residuals = diffs - np.polyval(poly_coeffs, means)
s_err = np.sqrt(np.sum(residuals ** 2) / (n - 2))
ci = 1.96 * s_err * np.sqrt(1.0 / n + ((x_line - x_mean) ** 2) / sxx)
y_ci_low = y_line - ci
y_ci_high = y_line + ci

# -----------------------------------------------------------------------------
# 3. 画布与 GridSpec 布局（主散点 + 右侧边际分布直方图/KDE）
# -----------------------------------------------------------------------------
fig = plt.figure(figsize=(9.2, 5.8), dpi=200)
gs = gridspec.GridSpec(
    1, 2,
    width_ratios=[4.8, 1.05],
    wspace=0.04,
    left=0.10, right=0.93, top=0.81, bottom=0.13
)

ax_main = fig.add_subplot(gs[0])
ax_hist = fig.add_subplot(gs[1], sharey=ax_main)

# -----------------------------------------------------------------------------
# 4. 主面板：Bland-Altman 散点一致性图
# -----------------------------------------------------------------------------
# 零偏差参考虚线
ax_main.axhline(0.0, color=c_zero, linestyle=':', linewidth=1.1, alpha=0.85, zorder=1)

# 95% 一致性界限浅橙色带与虚线
ax_main.axhspan(upper_loa - 0.65, upper_loa + 0.65, color=c_band, alpha=0.18, zorder=0)
ax_main.axhspan(lower_loa - 0.65, lower_loa + 0.65, color=c_band, alpha=0.18, zorder=0)
ax_main.axhline(upper_loa, color=c_band, linestyle='--', linewidth=1.35, alpha=0.95, zorder=2)
ax_main.axhline(lower_loa, color=c_band, linestyle='--', linewidth=1.35, alpha=0.95, zorder=2)

# 平均偏差实线与浅灰置信带
ax_main.axhspan(mean_diff - 0.45, mean_diff + 0.45, color=c_mean, alpha=0.15, zorder=1)
ax_main.axhline(mean_diff, color=c_mean, linestyle='-', linewidth=1.65, zorder=3)

# 回归趋势线及 95% 置信带
ax_main.fill_between(x_line, y_ci_low, y_ci_high, color=c_reg, alpha=0.16, zorder=2)
ax_main.plot(x_line, y_line, color=c_reg, linestyle='-.', linewidth=1.7, zorder=4)

# 绘制主体散点（浅钢蓝，白色细描边）
ax_main.scatter(
    means, diffs,
    s=28, color=c_hist, alpha=0.72,
    edgecolors='#FFFFFF', linewidths=0.45, zorder=5
)

# 突出显示 3 个界外离群点并标注编号
for ox, oy, tag in outlier_labels:
    ax_main.scatter(
        ox, oy, s=58, facecolor='none',
        edgecolor='#1F2937', linewidth=1.35, zorder=7
    )
    # 标签位置精细排布防遮挡
    if tag == '#8':
        tx, ty, va, ha = ox, oy - 0.85, 'top', 'center'
    else:
        tx, ty, va, ha = ox, oy - 0.85, 'top', 'center'
    ax_main.text(tx, ty, tag, fontsize=10.5, fontweight='bold', color='#1F2937',
                 ha=ha, va=va, zorder=8)

# 坐标轴范围与刻度
ax_main.set_xlim(21.0, 80.5)
ax_main.set_ylim(-11.0, 10.6)
ax_main.set_xticks([30, 40, 50, 60, 70])
ax_main.set_yticks([-10.0, -7.5, -5.0, -2.5, 0.0, 2.5, 5.0, 7.5, 10.0])
ax_main.tick_params(axis='both', labelsize=10, length=4.5, width=0.9)

# 去掉顶部与右侧边框线
ax_main.spines['top'].set_visible(False)
ax_main.spines['right'].set_visible(False)

# 坐标轴标题
ax_main.set_xlabel('两种方法的均值 (单位)', fontsize=11.5, fontweight='medium', labelpad=7)
ax_main.set_ylabel('差值 (方法1 − 方法2)', fontsize=11.5, fontweight='medium', labelpad=8)

# Y轴外侧方向双箭头指示（方法1偏高 vs 方法2偏高）
# 使用图坐标安全定位在 Y 轴左侧，避免与刻度数字重叠
from matplotlib.transforms import blended_transform_factory
trans_y = blended_transform_factory(fig.transFigure, ax_main.transData)
x_arrow = 0.032

# 上半区橙色向上箭头
ax_arrow_up = fig.add_axes([0.018, 0.56, 0.014, 0.18], frameon=False)
ax_arrow_up.set_xlim(0, 1)
ax_arrow_up.set_ylim(0, 1)
ax_arrow_up.annotate(
    '', xy=(0.5, 0.98), xytext=(0.5, 0.02),
    arrowprops=dict(arrowstyle='->', color=c_band, lw=1.6)
)
ax_arrow_up.text(0.5, 1.08, '方法1 偏高', color=c_band, fontsize=9.5,
                 rotation=90, ha='center', va='bottom', fontweight='medium')
ax_arrow_up.axis('off')

# 下半区青绿色向下箭头
ax_arrow_dn = fig.add_axes([0.018, 0.16, 0.014, 0.18], frameon=False)
ax_arrow_dn.set_xlim(0, 1)
ax_arrow_dn.set_ylim(0, 1)
ax_arrow_dn.annotate(
    '', xy=(0.5, 0.02), xytext=(0.5, 0.98),
    arrowprops=dict(arrowstyle='->', color=c_reg, lw=1.6)
)
ax_arrow_dn.text(0.5, -0.08, '方法2 偏高', color=c_reg, fontsize=9.5,
                 rotation=90, ha='center', va='top', fontweight='medium')
ax_arrow_dn.axis('off')

# -----------------------------------------------------------------------------
# 5. 右侧边缘分布面板：直方图 + 核密度估计曲线 + 界限值标注
# -----------------------------------------------------------------------------
# 边际分布水平直方图
bins = np.linspace(-10.0, 10.0, 26)
ax_hist.hist(
    diffs, bins=bins, orientation='horizontal',
    color='#7FA6BE', edgecolor='#FFFFFF', linewidth=0.6, alpha=0.88, zorder=3
)

# 核密度估计 (KDE) 曲线
y_grid = np.linspace(-11.0, 10.6, 300)
kde = gaussian_kde(diffs, bw_method=0.45)
kde_vals = kde(y_grid)
kde_scaled = kde_vals / np.max(kde_vals) * (ax_hist.get_xlim()[1] * 0.85 if ax_hist.get_xlim()[1] > 0 else 14.5)
# 固定直方图 X 轴范围，便于精确缩放 KDE
hist_xmax = 14.0
ax_hist.set_xlim(0, hist_xmax)
ax_hist.hist(
    diffs, bins=bins, orientation='horizontal',
    color='#7FA6BE', edgecolor='#FFFFFF', linewidth=0.6, alpha=0.88, zorder=3
)
kde_scaled = kde_vals / np.max(kde_vals) * (hist_xmax * 0.92)
ax_hist.plot(kde_scaled, y_grid, color='#1B2631', linewidth=1.45, zorder=5)

# 右侧边缘面板延伸平均偏差与一致性界限
ax_hist.axhspan(upper_loa - 0.65, upper_loa + 0.65, color=c_band, alpha=0.18, zorder=1)
ax_hist.axhspan(lower_loa - 0.65, lower_loa + 0.65, color=c_band, alpha=0.18, zorder=1)
ax_hist.axhline(upper_loa, color=c_band, linestyle='--', linewidth=1.2, alpha=0.9, zorder=2)
ax_hist.axhline(lower_loa, color=c_band, linestyle='--', linewidth=1.2, alpha=0.9, zorder=2)
ax_hist.axhline(mean_diff, color=c_mean, linestyle='-', linewidth=1.5, zorder=4)

# 右侧界限与均值数值标注
ax_hist.text(hist_xmax * 1.06, upper_loa, '6.77', fontsize=9.5, color='#4A4A4A',
             va='center', ha='left', fontweight='medium')
ax_hist.text(hist_xmax * 1.06, mean_diff, '0.63', fontsize=9.5, color='#1A1A1A',
             va='center', ha='left', fontweight='bold')
ax_hist.text(hist_xmax * 1.06, lower_loa, '-5.51', fontsize=9.5, color='#4A4A4A',
             va='center', ha='left', fontweight='medium')

# 隐藏右侧面板的刻度与边框装饰，仅保留左侧共享轴脊
ax_hist.set_xticks([])
ax_hist.tick_params(axis='y', left=False, labelleft=False)
ax_hist.spines['top'].set_visible(False)
ax_hist.spines['right'].set_visible(False)
ax_hist.spines['bottom'].set_visible(False)
ax_hist.spines['left'].set_linewidth(0.9)

# -----------------------------------------------------------------------------
# 6. 顶部画布外图例（两行整洁排布，严禁与数据或坐标轴文字重叠）
# -----------------------------------------------------------------------------
legend_elements_row1 = [
    mpatches.Patch(facecolor=c_mean, alpha=0.30, edgecolor='none', label='平均偏差'),
    mpatches.Patch(facecolor=c_reg, alpha=0.25, edgecolor='none', label='比例偏差 (P = 0.003)'),
]
legend_elements_row2 = [
    mpatches.Patch(facecolor=c_band, alpha=0.30, edgecolor='none', label='95% 一致性界限'),
    Line2D([0], [0], marker='o', color='none', label='界外 (3/100)',
           markerfacecolor='none', markeredgecolor='#1F2937', markeredgewidth=1.4, markersize=7.5),
]

# 在顶部外部安全区域绘制自定义双列双行图例
fig.legend(
    handles=legend_elements_row1,
    loc='upper center',
    bbox_to_anchor=(0.48, 0.975),
    ncol=2,
    frameon=False,
    fontsize=9.8,
    handlelength=1.6,
    handleheight=0.9,
    columnspacing=2.2,
    handletextpad=0.6
)

fig.legend(
    handles=legend_elements_row2,
    loc='upper center',
    bbox_to_anchor=(0.48, 0.922),
    ncol=2,
    frameon=False,
    fontsize=9.8,
    handlelength=1.6,
    handleheight=0.9,
    columnspacing=2.2,
    handletextpad=0.6
)

# 调整右侧留白以完整容纳数值标注
plt.subplots_adjust(left=0.11, right=0.89, top=0.81, bottom=0.13, wspace=0.04)

# -----------------------------------------------------------------------------
# 7. 导出高分辨率图像
# -----------------------------------------------------------------------------
fig.savefig("out.png", dpi=200, bbox_inches="tight", facecolor="white")
plt.show()