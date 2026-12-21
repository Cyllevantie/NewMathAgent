import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.ticker import FormatStrFormatter
from matplotlib.patches import Patch, Rectangle
from scipy.stats import gaussian_kde

# 如果 core.figures.plot_utils 不可用，提供回退实现
try:
    from core.figures.plot_utils import get_palette, get_colormap
except Exception:
    def get_palette(name='auto'):
        return [
            '#3B7EA1', '#E08A3C', '#6AA84F', '#C0504D',
            '#8064A2', '#4BACC6', '#F79646', '#2C4D75'
        ]

    def get_colormap():
        return plt.cm.viridis

# ==============================================================================
# 全局样式与原生动态配色接口
# ==============================================================================
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False
plt.rcParams['figure.facecolor'] = '#FFFFFF'
plt.rcParams['axes.facecolor'] = '#FFFFFF'
plt.rcParams['axes.edgecolor'] = '#222222'
plt.rcParams['axes.linewidth'] = 0.9
plt.rcParams['xtick.color'] = '#222222'
plt.rcParams['ytick.color'] = '#222222'
plt.rcParams['text.color'] = '#1A1A1A'

np.random.seed(42)

PALETTE = get_palette('auto')
CMAP = get_colormap()

# 离散分组主色严格取自 PALETTE[0..5]
COL_TREATED = PALETTE[1]          # 处理组：暖橙/琥珀色系
COL_MATCHED = PALETTE[0]          # 匹配后/匹配对照组：主蓝青色系
COL_CONTROL_ALL = '#D2D5DA'       # 对照-全部：中性灰
COL_BALANCE_BAND = '#D9EEF6'      # |SMD| < 0.1 浅蓝平衡带
COL_RANDOM_BAND = '#BFC5CC'       # 随机分配 95% 范围带
COL_ZEBRA_A = '#F2F4F7'           # 表格斑马纹浅灰
COL_ZEBRA_B = '#FAFBFD'           # 表格斑马纹极浅灰
COL_LINE = '#333333'              # 基准连线色

# ==============================================================================
# 原创合成数据：锂离子电池循环寿命与热稳定性 PSM 协变量平衡指标
# ==============================================================================
covariates = [
    ("初始内阻 (mΩ)", 0.352, 0.042, 0.95),
    ("电解液注液系数 (g/Ah)", 0.468, 0.018, 1.02),
    ("负极压实密度 (g/cm³)", 0.284, 0.035, 1.04),
    ("化成截止电压 (V)", 0.242, 0.024, 0.96),
    ("隔膜孔隙率 (%)", 0.575, 0.031, 1.01),
    ("冷却液流量 (L/min)", 0.384, 0.016, 1.03),
    ("环境平均温度 (°C)", 0.412, 0.022, 0.88),
]
avg_pre, avg_post, avg_vr = 0.388, 0.027, 0.98

# 1. 对照-全部 (n = 881)
ps_ctrl_all = np.clip(
    np.random.beta(2.1, 4.4, 881) * 0.92 + 0.02,
    0.01, 0.98
)
# 2. 处理组 (n = 319)：整体向高倾向得分偏移
ps_treated = np.clip(
    np.random.beta(3.6, 3.4, 319) * 0.92 + 0.04,
    0.01, 0.98
)
# 3. 对照-匹配 (n = 295)：分布向处理组对齐
ps_ctrl_matched = np.clip(
    np.random.beta(3.3, 3.5, 295) * 0.90 + 0.04,
    0.01, 0.96
)

bins = np.linspace(0.0, 1.0, 23)
bin_centers = 0.5 * (bins[:-1] + bins[1:])
hist_treated, _ = np.histogram(ps_treated, bins=bins)
hist_ctrl_all, _ = np.histogram(ps_ctrl_all, bins=bins)
hist_ctrl_matched, _ = np.histogram(ps_ctrl_matched, bins=bins)

# 核密度估计 (KDE) 用于叠加曲线
kde_x = np.linspace(0.01, 0.95, 300)
kde_treated = gaussian_kde(ps_treated, bw_method=0.32)(kde_x)
kde_ctrl_all = gaussian_kde(ps_ctrl_all, bw_method=0.32)(kde_x)
kde_ctrl_matched = gaussian_kde(ps_ctrl_matched, bw_method=0.32)(kde_x)

kde_treated_scaled = kde_treated / np.max(kde_treated) * np.max(hist_treated) * 1.08
kde_ctrl_all_scaled = kde_ctrl_all / np.max(kde_ctrl_all) * np.max(hist_ctrl_all) * 0.92
kde_ctrl_matched_scaled = kde_ctrl_matched / np.max(kde_ctrl_matched) * np.max(hist_treated) * 0.92

# ==============================================================================
# 画布与 GridSpec 布局
# ==============================================================================
fig = plt.figure(figsize=(12.2, 9.0), dpi=200)
gs_outer = gridspec.GridSpec(
    2, 1,
    height_ratios=[1.48, 1.0],
    hspace=0.26,
    left=0.075, right=0.855, top=0.91, bottom=0.085
)

# 面板 (a)
gs_a = gs_outer[0].subgridspec(
    1, 3,
    width_ratios=[0.205, 0.585, 0.265],
    wspace=0.025
)
ax_a_left = fig.add_subplot(gs_a[0])
ax_a_main = fig.add_subplot(gs_a[1])
ax_a_right = fig.add_subplot(gs_a[2])

# 面板 (b)
gs_b = gs_outer[1].subgridspec(
    1, 2,
    width_ratios=[0.79, 0.21],
    wspace=0.08
)
ax_b = fig.add_subplot(gs_b[0])
ax_b_leg = fig.add_subplot(gs_b[1])

# ==============================================================================
# 面板 (a) 构建
# ==============================================================================
n_cov = len(covariates)
y_rows = np.arange(n_cov, 0, -1, dtype=float)
y_avg = 0.0
ylim_a = (-1.05, 8.25)

for ax in (ax_a_left, ax_a_main, ax_a_right):
    ax.set_ylim(ylim_a)
    ax.set_yticks([])

# ---- 1. 行背景条纹与分隔线 ----
for idx, y in enumerate(y_rows):
    bg_color = COL_ZEBRA_A if idx % 2 == 0 else COL_ZEBRA_B
    for ax in (ax_a_left, ax_a_main, ax_a_right):
        rect = Rectangle(
            (0 if ax is not ax_a_main else -0.015, y - 0.46),
            1.0 if ax is not ax_a_main else 0.675,
            0.92,
            facecolor=bg_color,
            edgecolor='#E2E6EB',
            linewidth=0.5,
            zorder=0,
            clip_on=False
        )
        ax.add_patch(rect)

for ax in (ax_a_left, ax_a_main, ax_a_right):
    rect_avg = Rectangle(
        (0 if ax is not ax_a_main else -0.015, y_avg - 0.46),
        1.0 if ax is not ax_a_main else 0.675,
        0.92,
        facecolor='#FFFFFF',
        edgecolor='#CCCCCC',
        linewidth=0.7,
        zorder=0,
        clip_on=False
    )
    ax.add_patch(rect_avg)
    ax.axhline(y_avg - 0.46, color='#222222', lw=1.15, zorder=2)

# ---- 2. 左侧列：协变量名称 ----
ax_a_left.set_xlim(0, 1)
ax_a_left.axis('off')

for y, (name, _, _, _) in zip(y_rows, covariates):
    ax_a_left.text(
        0.08, y, name,
        ha='left', va='center',
        fontsize=10.5, color='#1A1A1A', zorder=5
    )
ax_a_left.text(
    0.08, y_avg, "平均",
    ha='left', va='center',
    fontsize=10.5, fontweight='bold', color='#111111', zorder=5
)
ax_a_left.text(
    0.08, 7.72, "协变量",
    ha='left', va='center',
    fontsize=11.5, fontweight='bold', color='#1A1A1A'
)

# ---- 3. 中间区：Love Plot 主体 ----
ax_a_main.set_xlim(-0.015, 0.66)
ax_a_main.axvspan(0.0, 0.10, color=COL_BALANCE_BAND, alpha=0.72, zorder=1)
ax_a_main.axvspan(0.088, 0.112, color=COL_RANDOM_BAND, alpha=0.52, zorder=2)
ax_a_main.axvline(0.10, color='#6C879A', linestyle='--', linewidth=1.15, zorder=3)
ax_a_main.axvline(0.00, color='#7F8C8D', linestyle=':', linewidth=0.9, zorder=2)

ax_a_main.text(
    0.025, 7.72, "平衡区",
    ha='left', va='center',
    fontsize=11.5, fontweight='bold', color='#1E6B8A'
)

all_plot_rows = [(y, pre, post) for y, (_, pre, post, _) in zip(y_rows, covariates)]
all_plot_rows.append((y_avg, avg_pre, avg_post))

for row_idx, (y, pre, post) in enumerate(all_plot_rows):
    is_avg = (y == y_avg)
    lw_line = 1.45 if is_avg else 1.05
    lw_post = 1.85 if is_avg else 1.45

    ax_a_main.plot(
        [0.0, pre], [y, y],
        color=COL_LINE, linewidth=lw_line, zorder=4
    )
    ax_a_main.scatter(
        pre, y,
        s=62 if is_avg else 54,
        facecolor='#FFFFFF', edgecolor='#1A1A1A',
        linewidth=1.55, zorder=5
    )
    ax_a_main.plot(
        [0.0, post], [y, y],
        color=COL_MATCHED, linewidth=lw_post, zorder=6
    )
    ax_a_main.scatter(
        post, y,
        s=48 if is_avg else 42,
        facecolor=COL_MATCHED, edgecolor=COL_MATCHED,
        linewidth=1.0, zorder=7
    )

ax_a_main.spines['top'].set_visible(False)
ax_a_main.spines['right'].set_visible(False)
ax_a_main.spines['left'].set_visible(False)
ax_a_main.spines['bottom'].set_color('#222222')
ax_a_main.spines['bottom'].set_linewidth(1.0)

ax_a_main.set_xticks([0.00, 0.15, 0.30, 0.45, 0.60])
ax_a_main.xaxis.set_major_formatter(FormatStrFormatter('%.2f'))
ax_a_main.tick_params(axis='x', which='major', labelsize=10, length=3.8, pad=3)
ax_a_main.set_xlabel("标准化均值差 |SMD|", fontsize=11.5, labelpad=7, color='#1A1A1A')

# ---- 4. 右侧列：对齐数值表 ----
ax_a_right.set_xlim(0, 1)
ax_a_right.axis('off')

ax_a_right.text(
    0.05, 7.72, "|SMD| 匹配前后",
    ha='left', va='center',
    fontsize=11.5, fontweight='bold', color='#1A1A1A'
)
ax_a_right.text(
    0.74, 7.72, "方差比",
    ha='center', va='center',
    fontsize=11.5, fontweight='bold', color='#1A1A1A'
)

for y, (_, pre, post, vr) in zip(y_rows, covariates):
    ax_a_right.text(
        0.05, y, f"{pre:.3f} → {post:.3f}",
        ha='left', va='center',
        fontsize=10.5, color='#1A1A1A'
    )
    ax_a_right.text(
        0.74, y, f"{vr:.2f}",
        ha='center', va='center',
        fontsize=10.5, color='#1A1A1A'
    )

ax_a_right.text(
    0.05, y_avg, f"{avg_pre:.3f} → {avg_post:.3f}",
    ha='left', va='center',
    fontsize=10.5, fontweight='bold', color='#111111'
)
ax_a_right.text(
    0.74, y_avg, f"{avg_vr:.2f}",
    ha='center', va='center',
    fontsize=10.5, fontweight='bold', color='#111111'
)

# ---- 5. 面板角标与图例 ----
ax_a_left.text(
    0.0, 1.145, "(a)",
    transform=ax_a_left.transAxes,
    ha='left', va='bottom',
    fontsize=13.5, fontweight='bold', color='#111111'
)

legend_handles_a = [
    plt.Line2D([0], [0], marker='o', color='#1A1A1A', markerfacecolor='#FFFFFF',
               markeredgecolor='#1A1A1A', markersize=7, linestyle='-',
               linewidth=1.0, label='匹配前'),
    plt.Line2D([0], [0], marker='o', color=COL_MATCHED, markerfacecolor=COL_MATCHED,
               markeredgecolor=COL_MATCHED, markersize=6.5, linestyle='-',
               linewidth=1.2, label='匹配后'),
]

ax_a_main.legend(
    handles=legend_handles_a,
    loc='lower right', bbox_to_anchor=(1.0, 1.015),
    ncol=2, frameon=False, fontsize=10,
    handlelength=1.8, columnspacing=1.2
)

# ==============================================================================
# 面板 (b) 构建：倾向得分镜像分布
# ==============================================================================
ax_b.bar(
    bin_centers, hist_treated, width=(bins[1] - bins[0]) * 0.92,
    color=COL_TREATED, edgecolor='#B5691E', linewidth=0.6,
    alpha=0.88, label='处理组', zorder=3
)
ax_b.bar(
    bin_centers, -hist_ctrl_all, width=(bins[1] - bins[0]) * 0.92,
    color=COL_CONTROL_ALL, edgecolor='#9AA1A8', linewidth=0.6,
    alpha=0.85, label='对照-全部', zorder=2
)
ax_b.bar(
    bin_centers, -hist_ctrl_matched, width=(bins[1] - bins[0]) * 0.92,
    color=COL_MATCHED, edgecolor='#255570', linewidth=0.6,
    alpha=0.85, label='对照-匹配', zorder=4
)

ax_b.plot(kde_x, kde_treated_scaled, color=COL_TREATED, linewidth=1.8, zorder=6)
ax_b.plot(kde_x, -kde_ctrl_all_scaled, color='#8C949C', linewidth=1.4,
          linestyle='--', zorder=5)
ax_b.plot(kde_x, -kde_ctrl_matched_scaled, color=COL_MATCHED, linewidth=1.8, zorder=7)

ax_b.axhline(0.0, color='#222222', linewidth=1.0, zorder=8)

ax_b.set_xlim(0.0, 1.0)
y_top = max(np.max(hist_treated), np.max(kde_treated_scaled)) * 1.15
y_bot = max(np.max(hist_ctrl_all), np.max(hist_ctrl_matched),
            np.max(kde_ctrl_all_scaled), np.max(kde_ctrl_matched_scaled)) * 1.15
ax_b.set_ylim(-y_bot, y_top)

ax_b.spines['top'].set_visible(False)
ax_b.spines['right'].set_visible(False)
ax_b.spines['left'].set_color('#222222')
ax_b.spines['bottom'].set_color('#222222')
ax_b.set_xlabel("倾向得分", fontsize=11.5, labelpad=6, color='#1A1A1A')
ax_b.set_ylabel("频数 (处理组 ↑ / 对照组 ↓)", fontsize=11.0, labelpad=6,
                color='#1A1A1A')
ax_b.tick_params(axis='both', which='major', labelsize=10, length=3.8, pad=3)

ax_b.text(-0.08, 1.06, "(b)", transform=ax_b.transAxes,
          ha='left', va='bottom', fontsize=13.5, fontweight='bold',
          color='#111111')

# 右侧独立图例区
ax_b_leg.axis('off')
legend_handles_b = [
    Patch(facecolor=COL_TREATED, edgecolor='#B5691E', alpha=0.88, label='处理组'),
    Patch(facecolor=COL_CONTROL_ALL, edgecolor='#9AA1A8', alpha=0.85, label='对照-全部'),
    Patch(facecolor=COL_MATCHED, edgecolor='#255570', alpha=0.85, label='对照-匹配'),
]
ax_b_leg.legend(
    handles=legend_handles_b,
    loc='center left', bbox_to_anchor=(-0.05, 0.5),
    frameon=False, fontsize=10.5, handlelength=1.6,
    labelspacing=1.0
)

plt.savefig("rc_077_psm_r0.png", dpi=200, bbox_inches='tight')
plt.show()